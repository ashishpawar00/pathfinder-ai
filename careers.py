"""Curated career knowledge base for Pathfinder AI.

This file powers three things:
1. Explainable career matching (keyword scoring -> match % + reasons).
2. Retrieval-augmented prompting: the top matches are given to the LLM as
   grounded context, so even small local models give relevant answers.
3. An offline guidance engine that works with no AI model at all.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class CareerPath:
    id: str
    title: str
    keywords: tuple[str, ...]
    roles: tuple[str, ...]
    skills: tuple[str, ...]
    first_steps: tuple[str, ...]
    resources: tuple[tuple[str, str], ...]  # (label, url)
    entry_routes: str
    education_hints: tuple[str, ...] = field(default_factory=tuple)


CAREERS: tuple[CareerPath, ...] = (
    CareerPath(
        id="software",
        title="Software Development",
        keywords=("coding", "programming", "software", "developer", "app", "website", "web", "java", "python",
                  "javascript", "react", "backend", "frontend", "logic", "problem solving", "build", "computer"),
        roles=("Junior Software Developer", "Web Developer", "Backend Developer Intern", "QA / Test Engineer"),
        skills=("One language deeply (Python, Java or JavaScript)", "Data structures & algorithms", "Git and GitHub",
                "SQL databases", "REST APIs"),
        first_steps=("Pick one language and solve 2 easy coding problems daily on LeetCode or GeeksforGeeks",
                     "Build and deploy one small project (to-do app or portfolio site) and push it to GitHub",
                     "Learn Git basics and make your GitHub profile presentable",
                     "Apply to 5 internships on Internshala or LinkedIn with your project link"),
        resources=(("freeCodeCamp", "https://www.freecodecamp.org/"),
                   ("NPTEL programming courses", "https://nptel.ac.in/"),
                   ("GeeksforGeeks practice", "https://www.geeksforgeeks.org/")),
        entry_routes="Campus placements, internships (Internshala, LinkedIn), open-source contributions, hackathons.",
        education_hints=("b.tech", "btech", "bca", "mca", "cse", "computer", "it", "diploma"),
    ),
    CareerPath(
        id="data",
        title="Data Analytics",
        keywords=("data", "excel", "analysis", "analytics", "numbers", "statistics", "sql", "dashboard", "power bi",
                  "tableau", "charts", "maths", "math", "reports", "insights", "business"),
        roles=("Data Analyst", "Business Analyst", "MIS Executive", "Reporting Analyst"),
        skills=("Advanced Excel", "SQL", "Power BI or Tableau", "Basic statistics", "Python (pandas)"),
        first_steps=("Complete an Excel pivot tables + lookup functions tutorial and practise on a public dataset",
                     "Learn SQL SELECT, JOIN and GROUP BY on a free SQL practice site",
                     "Build one dashboard in Power BI from a Kaggle dataset and share screenshots on LinkedIn",
                     "Write a one-page case study explaining 3 insights from your dashboard"),
        resources=(("Kaggle Learn", "https://www.kaggle.com/learn"),
                   ("Microsoft Learn: Power BI", "https://learn.microsoft.com/training/powerplatform/power-bi"),
                   ("SWAYAM", "https://swayam.gov.in/")),
        entry_routes="Analyst internships, MIS roles in mid-size companies, campus hiring at IT services firms.",
        education_hints=("statistics", "commerce", "b.com", "bsc", "economics", "maths"),
    ),
    CareerPath(
        id="ai_ml",
        title="AI & Machine Learning",
        keywords=("ai", "artificial intelligence", "machine learning", "ml", "deep learning", "neural", "nlp",
                  "computer vision", "llm", "data science", "model", "python", "research"),
        roles=("ML Engineer Intern", "Data Scientist (Junior)", "AI Application Developer", "ML Ops Trainee"),
        skills=("Python with NumPy and pandas", "scikit-learn and model evaluation", "Linear algebra & probability basics",
                "Deep learning with PyTorch or TensorFlow", "Deploying models with FastAPI"),
        first_steps=("Revise Python + pandas and finish one Kaggle beginner competition notebook",
                     "Train a classification model with scikit-learn and explain its accuracy and confusion matrix",
                     "Build a small AI app (e.g. chatbot or image classifier) and deploy it with FastAPI or Streamlit",
                     "Publish the project on GitHub with a clear README and demo video"),
        resources=(("Kaggle Learn", "https://www.kaggle.com/learn"),
                   ("NPTEL: Machine Learning courses", "https://nptel.ac.in/"),
                   ("fast.ai Practical Deep Learning", "https://course.fast.ai/")),
        entry_routes="AI/ML internships, research assistant roles at colleges, Kaggle portfolio, product startups.",
        education_hints=("ai", "ml", "aiml", "data science", "b.tech", "cse"),
    ),
    CareerPath(
        id="design",
        title="UI/UX & Graphic Design",
        keywords=("design", "creative", "creativity", "drawing", "art", "ui", "ux", "figma", "canva", "photoshop",
                  "visual", "colours", "colors", "user experience", "branding", "illustration"),
        roles=("UI/UX Designer (Junior)", "Graphic Designer", "Product Design Intern", "Visual Designer"),
        skills=("Figma", "Design principles (layout, typography, colour)", "User research basics", "Prototyping",
                "Portfolio presentation"),
        first_steps=("Learn Figma basics and redesign one screen of an app you use daily",
                     "Do a 3-day UI challenge (e.g. login, profile, checkout screens)",
                     "Create a Behance or Dribbble profile with 3 case studies",
                     "Ask 3 people to test your design and note their feedback"),
        resources=(("Google UX Design (Coursera, financial aid available)", "https://www.coursera.org/professional-certificates/google-ux-design"),
                   ("Figma Learn", "https://help.figma.com/hc/en-us/categories/360002051613"),
                   ("Canva Design School", "https://www.canva.com/designschool/")),
        entry_routes="Design internships, freelance gigs, agencies, startups; portfolio matters more than degree.",
        education_hints=("design", "fine arts", "bdes", "architecture"),
    ),
    CareerPath(
        id="marketing",
        title="Digital Marketing & Content",
        keywords=("marketing", "social media", "instagram", "content", "writing", "seo", "ads", "brand",
                  "communication", "youtube", "blog", "storytelling", "creative", "sales"),
        roles=("Digital Marketing Executive", "Content Writer", "Social Media Manager", "SEO Analyst"),
        skills=("SEO basics", "Copywriting", "Google Analytics", "Social media strategy", "Paid ads (Google/Meta)"),
        first_steps=("Finish the free Google Digital Garage fundamentals course",
                     "Start a small blog or Instagram page on one topic and post 3 times a week",
                     "Write 3 sample articles or ad copies and save them as a portfolio",
                     "Offer to run social media for a local shop or college club"),
        resources=(("Google Digital Garage", "https://learndigital.withgoogle.com/digitalgarage"),
                   ("HubSpot Academy", "https://academy.hubspot.com/"),
                   ("Meta Blueprint", "https://www.facebook.com/business/learn")),
        entry_routes="Agency internships, freelancing, startups, in-house marketing teams.",
        education_hints=("bba", "mba", "mass communication", "journalism", "ba"),
    ),
    CareerPath(
        id="cyber",
        title="Cybersecurity",
        keywords=("security", "cyber", "hacking", "ethical hacking", "network", "linux", "privacy", "networking",
                  "firewall", "penetration", "soc"),
        roles=("SOC Analyst (L1)", "Security Analyst Intern", "Network Support Engineer", "Vulnerability Assessment Trainee"),
        skills=("Networking fundamentals (TCP/IP)", "Linux command line", "Security basics (OWASP Top 10)",
                "SIEM tools", "Scripting with Python or Bash"),
        first_steps=("Learn networking basics: IP addressing, ports and common protocols",
                     "Practise Linux commands daily for one week",
                     "Complete beginner rooms on TryHackMe and document what you learned",
                     "Read the OWASP Top 10 and explain each risk in your own words on LinkedIn"),
        resources=(("TryHackMe", "https://tryhackme.com/"),
                   ("Cisco Networking Academy", "https://www.netacad.com/"),
                   ("OWASP Top 10", "https://owasp.org/www-project-top-ten/")),
        entry_routes="SOC analyst roles in IT services firms, network support jobs, CTF competitions, certifications.",
        education_hints=("b.tech", "bca", "it", "diploma", "networking"),
    ),
    CareerPath(
        id="cloud",
        title="Cloud & DevOps",
        keywords=("cloud", "aws", "azure", "devops", "linux", "server", "docker", "kubernetes", "deployment",
                  "automation", "infrastructure"),
        roles=("Cloud Support Associate", "DevOps Intern", "System Administrator", "Site Reliability Trainee"),
        skills=("Linux administration", "One cloud platform (AWS/Azure/GCP)", "Docker", "CI/CD with GitHub Actions",
                "Basic scripting"),
        first_steps=("Create a free-tier cloud account and host a static website",
                     "Learn Docker by containerising a simple app",
                     "Set up a GitHub Actions pipeline that tests and deploys your app",
                     "Start preparing for a foundational cloud certification"),
        resources=(("AWS Skill Builder", "https://skillbuilder.aws/"),
                   ("Microsoft Learn: Azure Fundamentals", "https://learn.microsoft.com/training/azure/"),
                   ("Docker Get Started", "https://docs.docker.com/get-started/")),
        entry_routes="Cloud support roles, IT services firms, certification-led hiring, startups.",
        education_hints=("b.tech", "bca", "it", "diploma"),
    ),
    CareerPath(
        id="teaching",
        title="Teaching & Education",
        keywords=("teaching", "teach", "explaining", "helping people", "mentoring", "children", "students",
                  "education", "patience", "tutoring", "training", "speaking"),
        roles=("Subject Tutor", "Edtech Content Creator", "Corporate Trainer (Junior)", "School Teacher (with B.Ed)"),
        skills=("Subject expertise", "Lesson planning", "Public speaking", "Online teaching tools", "Student assessment"),
        first_steps=("Tutor 1–2 students (online or offline) in a subject you are strong in",
                     "Record a 5-minute explainer video and ask for feedback",
                     "Check eligibility for B.Ed / CTET if you want a school teaching career",
                     "Apply to edtech platforms for part-time tutor or content roles"),
        resources=(("SWAYAM teacher education courses", "https://swayam.gov.in/"),
                   ("DIKSHA", "https://diksha.gov.in/"),
                   ("CTET official site", "https://ctet.nic.in/")),
        entry_routes="Tutoring, coaching institutes, edtech companies, B.Ed + CTET for schools.",
        education_hints=("ba", "bsc", "b.ed", "msc", "ma"),
    ),
    CareerPath(
        id="finance",
        title="Finance & Accounting",
        keywords=("finance", "accounts", "accounting", "money", "tally", "gst", "banking", "investment", "stock",
                  "commerce", "tax", "audit", "numbers"),
        roles=("Accounts Executive", "Financial Analyst Trainee", "Banking Associate", "Tax / GST Assistant"),
        skills=("Tally / accounting software", "GST and taxation basics", "Advanced Excel", "Financial statements",
                "Financial modelling basics"),
        first_steps=("Learn Tally basics and record sample entries for a small business",
                     "Understand GST returns using official GST portal tutorials",
                     "Practise reading a company's balance sheet and P&L",
                     "Prepare for bank exams or apply for accounts internships"),
        resources=(("NISM certifications", "https://www.nism.ac.in/"),
                   ("GST portal tutorials", "https://tutorial.gst.gov.in/"),
                   ("Zerodha Varsity", "https://zerodha.com/varsity/")),
        entry_routes="Accounts roles at CA firms, banking exams (IBPS/SBI), finance internships, NBFCs.",
        education_hints=("b.com", "bcom", "commerce", "mba", "ca", "bba"),
    ),
    CareerPath(
        id="healthcare",
        title="Healthcare & Life Sciences",
        keywords=("health", "medical", "biology", "hospital", "care", "nursing", "pharmacy", "patients",
                  "helping people", "science", "lab"),
        roles=("Medical Lab Technician", "Healthcare Administrator", "Clinical Research Coordinator", "Pharma Sales Associate"),
        skills=("Medical terminology", "Lab / clinical procedures", "Patient communication", "Healthcare software",
                "Research documentation"),
        first_steps=("List healthcare roles that match your current qualification",
                     "Shadow or volunteer at a local clinic or hospital for a week",
                     "Take a free course on clinical research or healthcare management",
                     "Prepare a CV highlighting science subjects and care experience"),
        resources=(("SWAYAM health courses", "https://swayam.gov.in/"),
                   ("WHO OpenWHO", "https://openwho.org/"),
                   ("Skill India Digital", "https://www.skillindiadigital.gov.in/")),
        entry_routes="Hospitals, diagnostic labs, pharma companies, clinical research organisations.",
        education_hints=("bsc", "biology", "pharmacy", "nursing", "b.pharm", "mbbs"),
    ),
    CareerPath(
        id="government",
        title="Government & Public Sector Jobs",
        keywords=("government", "sarkari", "upsc", "ssc", "psc", "mppsc", "railway", "bank exam", "public service",
                  "stable job", "civil services", "police", "defence"),
        roles=("SSC / Railway Clerk", "Bank PO / Clerk", "State PSC Officer", "Civil Services Aspirant"),
        skills=("Quantitative aptitude", "Reasoning", "English & Hindi comprehension", "General awareness",
                "Time management for exams"),
        first_steps=("Download the official syllabus and exam calendar for 1–2 target exams",
                     "Solve one previous-year paper to find your weak areas",
                     "Follow a fixed daily timetable: aptitude, reasoning, current affairs",
                     "Read one newspaper daily and keep short notes"),
        resources=(("SSC official site", "https://ssc.gov.in/"),
                   ("UPSC official site", "https://upsc.gov.in/"),
                   ("IBPS", "https://www.ibps.in/")),
        entry_routes="Competitive exams (SSC, IBPS, RRB, UPSC, state PSC); stable but competitive.",
        education_hints=("graduate", "ba", "bsc", "b.com"),
    ),
    CareerPath(
        id="agri",
        title="Agriculture & Agri-Tech",
        keywords=("agriculture", "farming", "farmer", "crop", "soil", "agri", "rural", "food", "dairy",
                  "horticulture", "village", "environment"),
        roles=("Agri-Tech Field Executive", "Agricultural Officer (via exams)", "Farm Data Analyst", "Agri Startup Associate"),
        skills=("Crop & soil science basics", "Farmer communication in local language", "Data collection apps",
                "Agri supply chain basics", "Government schemes knowledge"),
        first_steps=("Study 3 key government schemes for farmers (e.g. PM-KISAN, soil health card)",
                     "Visit a local Krishi Vigyan Kendra or agri input shop and learn real farmer problems",
                     "Explore agri-tech startups and their entry-level openings",
                     "Build a small project, e.g. crop price tracker or advisory chatbot"),
        resources=(("ICAR", "https://icar.org.in/"),
                   ("Agricoop (Ministry of Agriculture)", "https://agriwelfare.gov.in/"),
                   ("SWAYAM agriculture courses", "https://swayam.gov.in/")),
        entry_routes="Agri-tech startups, agri input companies, state agriculture exams, FPOs.",
        education_hints=("agriculture", "bsc agri", "b.sc agriculture", "horticulture"),
    ),
    CareerPath(
        id="business",
        title="Entrepreneurship & Business",
        keywords=("business", "startup", "entrepreneur", "own company", "selling", "sales", "leadership",
                  "management", "negotiation", "ideas", "freelance", "shop"),
        roles=("Business Development Executive", "Startup Founder's Office Associate", "Sales Associate", "Operations Executive"),
        skills=("Sales & negotiation", "Customer research", "Basic accounting", "Digital marketing", "Pitching"),
        first_steps=("Talk to 10 potential customers about one problem you want to solve",
                     "Write a one-page business idea using the Lean Canvas",
                     "Sell a small product or service to your first 3 customers",
                     "Explore Startup India resources and college incubation cells"),
        resources=(("Startup India", "https://www.startupindia.gov.in/"),
                   ("Y Combinator Startup School", "https://www.startupschool.org/"),
                   ("HubSpot Academy: Sales", "https://academy.hubspot.com/")),
        entry_routes="Sales and BD roles, founder's office jobs, college incubators, small ventures.",
        education_hints=("bba", "mba", "b.com", "commerce"),
    ),
    CareerPath(
        id="core_engineering",
        title="Core Engineering (Mechanical / Electrical / Civil)",
        keywords=("mechanical", "electrical", "civil", "machines", "electronics", "circuits", "construction",
                  "autocad", "manufacturing", "robotics", "iot", "hardware", "embedded"),
        roles=("Graduate Engineer Trainee", "Site Engineer", "Design Engineer (CAD)", "Maintenance Engineer"),
        skills=("AutoCAD / SolidWorks", "Core subject fundamentals", "Industrial safety", "MS Excel for engineering",
                "Embedded/IoT basics (for electronics)"),
        first_steps=("Revise 3 core subjects that interviewers ask most in your branch",
                     "Complete an AutoCAD or relevant software course and design one component",
                     "Apply for apprenticeships through the government apprenticeship portal",
                     "Prepare for GATE or PSU recruitment if interested in public sector"),
        resources=(("NPTEL engineering courses", "https://nptel.ac.in/"),
                   ("Apprenticeship India", "https://www.apprenticeshipindia.gov.in/"),
                   ("Skill India Digital", "https://www.skillindiadigital.gov.in/")),
        entry_routes="Graduate engineer trainee roles, apprenticeships, PSUs via GATE, manufacturing firms.",
        education_hints=("mechanical", "electrical", "civil", "ece", "eee", "diploma", "polytechnic"),
    ),
)

CAREERS_BY_ID = {career.id: career for career in CAREERS}


def _normalise(text: str) -> str:
    return " " + re.sub(r"[^a-z0-9.+#ऀ-ॿ ]+", " ", text.lower()) + " "


def _contains(haystack: str, needle: str) -> bool:
    return f" {needle} " in haystack


def match_careers(interests: str, strengths: str, goals: str, education: str, top_n: int = 3) -> list[dict]:
    """Score every career path against the profile and return the best matches.

    Interests and goals are weighted higher than strengths; education adds a
    small bonus. Scores are converted to a friendly 0-100 match percentage.
    """
    fields = {
        "interests": (_normalise(interests), 3.0),
        "goals": (_normalise(goals), 3.0),
        "strengths": (_normalise(strengths), 2.0),
    }
    edu = _normalise(education)
    scored = []
    for career in CAREERS:
        score = 0.0
        hits: list[str] = []
        for _, (text, weight) in fields.items():
            for keyword in career.keywords:
                if _contains(text, keyword):
                    score += weight
                    if keyword not in hits:
                        hits.append(keyword)
        for hint in career.education_hints:
            if _contains(edu, hint):
                score += 1.5
                break
        scored.append((score, career, hits))

    scored.sort(key=lambda item: item[0], reverse=True)
    best = scored[0][0] or 1.0
    results = []
    for score, career, hits in scored[:top_n]:
        # Map to a readable percentage band (55-96%) so the UI stays honest:
        # no profile is ever a "100%" certain fit.
        percent = 55 + round(41 * (score / best)) if score > 0 else 50
        why = (f"Matches your mention of {', '.join(hits[:4])}." if hits
               else "A broad, beginner-friendly path worth exploring.")
        results.append({
            "id": career.id,
            "title": career.title,
            "score": min(percent, 96),
            "why": why,
            "resources": [{"label": label, "url": url} for label, url in career.resources],
        })
    return results


def offline_plan(name: str, matches: list[dict], time_available: str, language: str = "en") -> dict:
    """Build a complete guidance plan from the knowledge base, without any LLM."""
    top = [CAREERS_BY_ID[m["id"]] for m in matches]
    primary = top[0]
    roles: list[str] = []
    for career in top:
        for role in career.roles[:2]:
            if role not in roles:
                roles.append(role)
    roles = roles[:4]
    if language == "hi":
        return {
            "headline": f"{name}, {primary.title} आपके लिए एक मज़बूत शुरुआत हो सकती है",
            "profile_summary": (f"आपकी रुचियों और क्षमताओं के आधार पर {primary.title} सबसे नज़दीकी दिशा है। "
                                f"{top[1].title} और {top[2].title} भी अच्छे विकल्प हैं। "
                                f"आप हर सप्ताह {time_available} दे सकते हैं, इसलिए योजना छोटे और नियमित कदमों पर आधारित है।"),
            "best_fit_roles": roles,
            "first_30_days": list(primary.first_steps[:4]),
            "skills_to_build": list(primary.skills[:5]),
            "next_step": f"आज ही पहला कदम उठाएँ: {primary.first_steps[0]}.",
        }
    return {
        "headline": f"{name}, {primary.title} looks like a strong place to start",
        "profile_summary": (f"Based on your interests and strengths, {primary.title} is your closest match, with "
                            f"{top[1].title} and {top[2].title} as good alternatives. With {time_available.lower()}, "
                            f"this plan focuses on small, consistent actions. Typical entry routes: {primary.entry_routes}"),
        "best_fit_roles": roles,
        "first_30_days": list(primary.first_steps[:4]),
        "skills_to_build": list(primary.skills[:5]),
        "next_step": f"Start today: {primary.first_steps[0].rstrip('.')}.",
    }


def grounding_context(matches: list[dict]) -> str:
    """Compact knowledge-base context injected into the LLM prompt (RAG)."""
    lines = []
    for m in matches:
        career = CAREERS_BY_ID[m["id"]]
        lines.append(f"- {career.title} (match {m['score']}%): roles: {', '.join(career.roles)}; "
                     f"key skills: {', '.join(career.skills[:4])}; entry routes: {career.entry_routes}")
    return "\n".join(lines)
