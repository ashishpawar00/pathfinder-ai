/* Pathfinder AI — plan visuals: 30-day route, weekly time split, skills progress.
   Everything is built from the plan the server returned plus the student's own answers. */
(function () {
  const SVG_NS = "http://www.w3.org/2000/svg";
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const svg = (tag, attrs) => {
    const node = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs || {})) node.setAttribute(k, v);
    return node;
  };

  /* ---------- 1. 30-day route ---------- */
  function renderRoute(box, plan, data) {
    const matches = plan.career_matches || [];
    const top = matches[0];
    const steps = (plan.first_30_days || []).slice(0, 4);
    const route = el("ol", "route-steps");

    const start = el("li", "route-node start");
    start.append(el("span", "route-dot"), el("strong", null, "You are here"), el("small", null, data.education));
    route.append(start);

    const weekNames = steps.length === 3 ? ["Days 1–10", "Days 11–20", "Days 21–30"] : ["Week 1", "Week 2", "Week 3", "Week 4"];
    steps.forEach((step, i) => {
      const li = el("li", "route-node week");
      li.append(el("span", "route-dot", String(i + 1)), el("strong", null, weekNames[i]), el("p", null, step));
      route.append(li);
    });

    const goal = el("li", "route-node goal");
    goal.append(el("span", "route-dot"), el("strong", null, top ? top.title : "Your goal"), el("small", null, top ? `${top.score}% match` : data.goals));
    route.append(goal);
    box.replaceChildren(route);

    const others = matches.slice(1);
    if (others.length) {
      const alt = el("p", "route-alt");
      alt.append(el("span", null, "Other routes open to you: "));
      others.forEach((m, i) => {
        alt.append(el("b", null, `${m.title} (${m.score}%)`));
        if (i < others.length - 1) alt.append(document.createTextNode(" and "));
      });
      box.append(alt);
    }
  }

  /* ---------- 2. Weekly time split ---------- */
  const HOURS = { "4–6 hours per week": 5, "7–12 hours per week": 10, "More than 12 hours per week": 14 };
  const SPLIT = [
    { key: "learn", label: "Learn the skills", share: 0.4 },
    { key: "build", label: "Build a project", share: 0.3 },
    { key: "apply", label: "Apply and prepare", share: 0.2 },
    { key: "network", label: "Meet people in the field", share: 0.1 },
  ];
  const roundHalf = (n) => Math.max(0.5, Math.round(n * 2) / 2);
  const fmtH = (n) => `${String(n).replace(".5", "½")} h`;

  function weekSplit(timeAvailable) {
    const total = HOURS[timeAvailable] || 6;
    return { total, parts: SPLIT.map((s) => ({ ...s, hours: roundHalf(total * s.share) })) };
  }

  function renderWeek(box, data) {
    const { total, parts } = weekSplit(data.time_available);
    const bar = el("div", "week-bar");
    bar.setAttribute("role", "img");
    bar.setAttribute("aria-label", parts.map((p) => `${p.label}: ${p.hours} hours`).join(", "));
    parts.forEach((p) => {
      const seg = el("span", `seg ${p.key}`);
      seg.style.flexGrow = p.hours;
      seg.append(el("b", null, fmtH(p.hours)));
      bar.append(seg);
    });
    const legend = el("ul", "week-legend");
    parts.forEach((p) => {
      const li = el("li");
      li.append(el("i", `swatch ${p.key}`), el("span", null, p.label), el("b", null, fmtH(p.hours)));
      legend.append(li);
    });
    const perDay = roundHalf(total / 6);
    const note = el("p", "viz-note", `About ${fmtH(total)} a week, or roughly ${fmtH(perDay)} a day over six days, with one day off.`);
    box.replaceChildren(bar, legend, note);
  }

  /* ---------- 3. Skills progress ---------- */
  const STOP = new Set(["and", "the", "with", "for", "basics", "basic", "one", "your", "from", "into", "using", "skills", "skill", "deeply", "fundamentals", "tools", "platform",
    "learning", "learn", "model", "models", "evaluation", "deploying", "deployment", "building", "build", "development", "advanced", "intro", "introduction", "principles", "work", "working", "management", "strategy", "basics)"]);
  const words = (text) => (String(text).toLowerCase().match(/[a-z0-9+#.]{2,}/g) || []).map((w) => w.replace(/\.$/, "")).filter((w) => w.length > 2 && !STOP.has(w));

  function skillStatus(skills, data) {
    const known = new Set(words(`${data.interests} ${data.strengths} ${data.education} ${data.goals}`));
    return skills.map((skill) => ({ skill, started: words(skill).some((w) => known.has(w)) }));
  }

  function renderSkills(box, plan, data) {
    const status = skillStatus(plan.skills_to_build || [], data);
    const done = status.filter((s) => s.started).length;
    const total = status.length || 1;

    const ring = svg("svg", { viewBox: "0 0 120 120", class: "skill-ring", role: "img", "aria-label": `${done} of ${total} skills already started` });
    const r = 50, c = 2 * Math.PI * r;
    ring.append(svg("circle", { cx: 60, cy: 60, r, class: "ring-track" }));
    const arc = svg("circle", { cx: 60, cy: 60, r, class: "ring-fill", "stroke-dasharray": `${(done / total) * c} ${c}`, transform: "rotate(-90 60 60)" });
    ring.append(arc);
    const t1 = svg("text", { x: 60, y: 58, class: "ring-num" }); t1.textContent = `${done}/${total}`;
    const t2 = svg("text", { x: 60, y: 78, class: "ring-cap" }); t2.textContent = "started";
    ring.append(t1, t2);

    const list = el("ul", "skill-list");
    status.forEach((s) => {
      const li = el("li", s.started ? "started" : "todo");
      li.append(el("i"), el("span", null, s.skill), el("small", null, s.started ? "You mentioned this" : "To learn"));
      list.append(li);
    });
    const wrap = el("div", "skills-wrap");
    wrap.append(ring, list);
    const note = el("p", "viz-note", "Based on the words in your answers. Start with the skills marked “To learn”.");
    box.replaceChildren(wrap, note);
  }

  window.PathfinderVisuals = {
    render(plan, data) {
      renderRoute(document.querySelector("#route-viz"), plan, data);
      renderWeek(document.querySelector("#week-viz"), data);
      renderSkills(document.querySelector("#skills-viz"), plan, data);
    },
    weekSplit,
    skillStatus,
  };
})();
