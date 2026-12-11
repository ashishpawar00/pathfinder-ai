"""Pathfinder AI - local-first AI career guidance.

Architecture (hybrid AI):
  1. Explainable matching  - the profile is scored against a curated career
                             knowledge base (careers.py) -> top matches + reasons.
  2. Grounded generation   - the top matches are injected into the LLM prompt
                             (retrieval-augmented generation), so answers stay
                             relevant even with small local models.
  3. Resilient providers   - local Ollama models, optional DeepSeek cloud, and a
                             built-in offline engine. If one fails, the next one
                             answers, so the user always gets a plan.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from careers import CAREERS, grounding_context, match_careers, offline_plan

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
log = logging.getLogger("pathfinder")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def load_local_env() -> None:
    """Load KEY=VALUE pairs from .env without needing python-dotenv."""
    if not ENV_PATH.exists():
        return
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_local_env()
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
MODELS = {
    "fast": os.getenv("PATHFINDER_FAST_MODEL", "qwen2.5:0.5b"),
    "thoughtful": os.getenv("PATHFINDER_THOUGHTFUL_MODEL", "phi4-mini:latest"),
}
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-flash")
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "90"))
# Hosted mode (e.g. Render): no local Ollama, so only cloud + offline providers are used.
HOSTED = os.getenv("PATHFINDER_HOSTED", "").lower() in {"1", "true", "yes"}
# Max cloud (DeepSeek) plans per visitor IP per hour, to protect the API budget on a public site.
CLOUD_LIMIT_PER_HOUR = int(os.getenv("PATHFINDER_CLOUD_LIMIT", "15"))
_cloud_usage: dict[str, list[float]] = {}


def cloud_allowed(client_ip: str) -> bool:
    now = time.time()
    recent = [t for t in _cloud_usage.get(client_ip, []) if now - t < 3600]
    if len(recent) >= CLOUD_LIMIT_PER_HOUR:
        _cloud_usage[client_ip] = recent
        return False
    recent.append(now)
    _cloud_usage[client_ip] = recent
    if len(_cloud_usage) > 5000:  # keep memory bounded
        _cloud_usage.clear()
    return True

app = FastAPI(title="Pathfinder AI", version="2.0.0",
              description="Hybrid, local-first AI career guidance for Indian students.")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

Mode = Literal["fast", "thoughtful", "deepseek", "offline"]


# --------------------------------------------------------------------------- models
class GuidanceRequest(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    education: str = Field(min_length=2, max_length=160)
    interests: str = Field(min_length=2, max_length=240)
    strengths: str = Field(min_length=2, max_length=240)
    goals: str = Field(min_length=2, max_length=240)
    time_available: str = Field(min_length=2, max_length=120)
    mode: Mode = "fast"
    language: Literal["en", "hi"] = "en"

    @field_validator("name", "education", "interests", "strengths", "goals", "time_available", mode="before")
    @classmethod
    def strip_required_text(cls, value: object) -> str:
        cleaned = " ".join(str(value).split())
        if len(cleaned) < 2:
            raise ValueError("Please enter at least two non-space characters.")
        return cleaned


class Resource(BaseModel):
    label: str
    url: str


class CareerMatch(BaseModel):
    id: str
    title: str
    score: int
    why: str
    resources: list[Resource]


class GuidanceResponse(BaseModel):
    headline: str
    profile_summary: str
    best_fit_roles: list[str] = Field(min_length=3, max_length=4)
    first_30_days: list[str] = Field(min_length=3, max_length=4)
    skills_to_build: list[str] = Field(min_length=3, max_length=5)
    next_step: str
    career_matches: list[CareerMatch] = []
    model: str = ""
    source: Literal["local", "cloud", "offline"] = "local"
    notice: str = ""
    elapsed_ms: int = 0


class ProviderError(Exception):
    """A provider could not produce a plan; the next provider will be tried."""


# --------------------------------------------------------------------------- prompt
SYSTEM_PROMPT = ("You are Pathfinder, a careful career counsellor for students and early-career people in India. "
                 "You give realistic, specific, encouraging advice. You never promise jobs or salaries. "
                 "You always reply with a single valid JSON object and nothing else.")


def prompt_for(data: GuidanceRequest, context: str) -> str:
    language = "Write every value in simple Hindi using Devanagari script." if data.language == "hi" else "Write in clear, simple English."
    return f"""Create practical career guidance for this person.

PROFILE
Name: {data.name}
Education/background: {data.education}
Interests: {data.interests}
Strengths: {data.strengths}
Goal: {data.goals}
Time available: {data.time_available}

CAREER PATHS MATCHED FROM OUR KNOWLEDGE BASE (use these as grounding; prefer them unless the profile clearly points elsewhere)
{context}

RULES
- Be realistic; do not promise employment or certainty.
- Actions must be concrete and doable within the person's available time.
- Mention Indian routes where relevant (internships, campus hiring, apprenticeships, portfolios, entry-level roles).
- {language}

Return ONLY a JSON object with exactly these keys:
"headline": string (one motivating line using the person's name),
"profile_summary": string (2-3 sentences),
"best_fit_roles": array of 3-4 short role names,
"first_30_days": array of 3-4 concrete actions,
"skills_to_build": array of 3-5 skills,
"next_step": string (one encouraging concrete sentence)."""


# --------------------------------------------------------------------------- parsing
LIST_LIMITS = {"best_fit_roles": (3, 4), "first_30_days": (3, 4), "skills_to_build": (3, 5)}


def extract_json(content: str) -> dict:
    """Parse model output, tolerating code fences or extra text around the JSON."""
    content = content.strip()
    content = re.sub(r"^```(?:json)?|```$", "", content, flags=re.MULTILINE).strip()
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        start, end = content.find("{"), content.rfind("}")
        if start == -1 or end <= start:
            raise ProviderError("Model reply contained no JSON object.")
        try:
            parsed = json.loads(content[start:end + 1])
        except json.JSONDecodeError as error:
            raise ProviderError("Model reply was not valid JSON.") from error
    if not isinstance(parsed, dict):
        raise ProviderError("Model reply was not a JSON object.")
    return parsed


def _as_list(value: object) -> list[str]:
    if isinstance(value, str):
        value = [part for part in re.split(r"\n|;|•|\d+\.\s", value)]
    if not isinstance(value, list):
        return []
    items = []
    for item in value:
        if isinstance(item, dict):  # e.g. {"role": "...", "reason": "..."}
            item = next((v for v in item.values() if isinstance(v, str)), "")
        text = " ".join(str(item).split()).strip(" -*")
        if text and text not in items:
            items.append(text)
    return items


def repair_guidance(raw: dict, fallback: dict) -> dict:
    """Make imperfect model output safe: coerce types, trim or top-up lists.

    Small local models sometimes return 2 items, 6 items, or a string instead of
    a list. Instead of failing, we repair it using the knowledge-base plan.
    """
    fixed: dict = {}
    for key in ("headline", "profile_summary", "next_step"):
        value = raw.get(key)
        fixed[key] = " ".join(str(value).split()) if isinstance(value, str) and value.strip() else fallback[key]
    for key, (minimum, maximum) in LIST_LIMITS.items():
        items = _as_list(raw.get(key))
        for extra in fallback[key]:
            if len(items) >= minimum:
                break
            if extra not in items:
                items.append(extra)
        fixed[key] = items[:maximum]
    # Too little real content means the model essentially failed.
    if sum(1 for key in ("headline", "profile_summary", "best_fit_roles") if raw.get(key)) < 2:
        raise ProviderError("Model reply was missing most fields.")
    return fixed


# --------------------------------------------------------------------------- providers
def _post_json(url: str, body: dict, headers: dict, timeout: int) -> dict:
    request = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json", **headers}, method="POST")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def call_ollama(data: GuidanceRequest, model: str, context: str) -> str:
    body = {
        "model": model,
        "stream": False,
        "format": "json",
        "keep_alive": "10m",
        "options": {"temperature": 0.35, "num_predict": 600},
        "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": prompt_for(data, context)}],
    }
    try:
        result = _post_json(f"{OLLAMA_HOST}/api/chat", body, {}, OLLAMA_TIMEOUT)
        return result["message"]["content"]
    except urllib.error.HTTPError as error:
        raise ProviderError(f"Ollama rejected the request ({error.code}). Is '{model}' installed? Run: ollama pull {model}") from error
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ProviderError("Ollama is not running.") from error
    except (KeyError, ValueError) as error:
        raise ProviderError("Ollama returned an unexpected response.") from error


def call_deepseek(data: GuidanceRequest, context: str) -> str:
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise ProviderError("DeepSeek is not configured.")
    body = {
        "model": DEEPSEEK_MODEL,
        "stream": False,
        "thinking": {"type": "disabled"},
        "response_format": {"type": "json_object"},
        "max_tokens": 1200,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user", "content": prompt_for(data, context)}],
    }
    try:
        result = _post_json("https://api.deepseek.com/chat/completions", body,
                            {"Authorization": f"Bearer {api_key}"}, 60)
        return result["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as error:
        reason = "API key was rejected" if error.code in {401, 403} else f"error {error.code}"
        raise ProviderError(f"DeepSeek {reason}.") from error
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ProviderError("Could not reach DeepSeek (check internet).") from error
    except (KeyError, IndexError, ValueError) as error:
        raise ProviderError("DeepSeek returned an unexpected response.") from error


def provider_chain(mode: str) -> list[str]:
    """Order in which providers are tried for the chosen mode."""
    chains = {
        "fast": ["fast", "deepseek", "offline"],
        "thoughtful": ["thoughtful", "fast", "deepseek", "offline"],
        "deepseek": ["deepseek", "fast", "offline"],
        "offline": ["offline"],
    }
    chain = chains[mode]
    if HOSTED:
        chain = ["deepseek", "offline"] if mode != "offline" else ["offline"]
    if not os.getenv("DEEPSEEK_API_KEY"):
        chain = [step for step in chain if step != "deepseek"]
    return chain


PROVIDER_LABELS = {"fast": "Fast local model", "thoughtful": "Thoughtful local model",
                   "deepseek": "DeepSeek cloud", "offline": "Built-in offline engine"}


def get_guidance(data: GuidanceRequest, client_ip: str = "local") -> GuidanceResponse:
    started = time.perf_counter()
    matches = match_careers(data.interests, data.strengths, data.goals, data.education)
    context = grounding_context(matches)
    fallback = offline_plan(data.name, matches, data.time_available, data.language)
    failures: list[str] = []

    for step in provider_chain(data.mode):
        try:
            if step == "offline":
                plan, model, source = fallback, "Pathfinder knowledge engine", "offline"
            elif step == "deepseek":
                if not cloud_allowed(client_ip):
                    raise ProviderError("Hourly cloud AI limit reached for your network.")
                plan = repair_guidance(extract_json(call_deepseek(data, context)), fallback)
                model, source = DEEPSEEK_MODEL, "cloud"
            else:
                model = MODELS[step]
                plan = repair_guidance(extract_json(call_ollama(data, model, context)), fallback)
                source = "local"
        except ProviderError as error:
            log.warning("Provider %s failed: %s", step, error)
            failures.append(f"{PROVIDER_LABELS[step]}: {error}")
            continue
        notice = ""
        if failures:
            notice = f"{failures[0]} Your plan was created by the {PROVIDER_LABELS[step].lower()} instead."
        return GuidanceResponse(**plan, career_matches=matches, model=model, source=source, notice=notice,
                                elapsed_ms=round((time.perf_counter() - started) * 1000))
    raise RuntimeError("Offline engine should always succeed")  # pragma: no cover


# --------------------------------------------------------------------------- routes
@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/health")
def health() -> dict[str, object]:
    available_models: list[str] = []
    online = False
    try:
        if HOSTED:
            raise OSError("hosted mode: Ollama not available")
        with urllib.request.urlopen(f"{OLLAMA_HOST}/api/tags", timeout=3) as response:
            tags = json.loads(response.read().decode("utf-8"))
        available_models = [model.get("name", "") for model in tags.get("models", [])]
        online = True
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        pass
    return {
        "ok": True,
        "hosted": HOSTED,
        "version": app.version,
        "models": MODELS,
        "ollama_online": online,
        "available_models": available_models,
        "deepseek_configured": bool(os.getenv("DEEPSEEK_API_KEY")),
        "deepseek_model": DEEPSEEK_MODEL,
        "offline_engine": True,
        "career_paths": len(CAREERS),
    }


@app.get("/api/careers")
def careers() -> list[dict]:
    """The curated knowledge base, for transparency and the 'Explore careers' view."""
    return [{"id": c.id, "title": c.title, "roles": list(c.roles), "skills": list(c.skills),
             "entry_routes": c.entry_routes,
             "resources": [{"label": label, "url": url} for label, url in c.resources]} for c in CAREERS]


@app.post("/api/guide", response_model=GuidanceResponse)
def guide(data: GuidanceRequest, request: Request) -> GuidanceResponse:
    forwarded = request.headers.get("x-forwarded-for", "")
    client_ip = forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")
    return get_guidance(data, client_ip)
