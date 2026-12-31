"""Turn one learner's choices into a realistic, editable career exploration plan.

This is recommendation logic over an authored catalog, not a career aptitude model.
Generating a plan never calls a model, makes a network request or stores free text.
"""
from __future__ import annotations

from math import ceil
from typing import Any
from urllib.parse import urlsplit

from knowledge import DOMAINS


# One short first-session exercise and one observable capstone check per field.
# The three agentic tracks have deliberately different exercises, not just labels.
FIELD_PRACTICE = {
    "workflow-automation": (
        "Sketch one trigger, one human approval and one useful result.",
        "Replay a sample request twice. Show where approval happens and why the second run doesn't repeat the action.",
    ),
    "tool-using-agents": (
        "Write down one question and the exact information a read-only tool would need to answer it.",
        "Demonstrate a successful read-only tool call and a missing result. The agent should ask for help rather than invent an answer.",
    ),
    "multi-agent-coordination": (
        "Give a planner and a reviewer one shared example. Write the handoff between them in a single sentence.",
        "Trace one handoff and compare the result with a single-worker baseline on the same task. Explain when a second worker is unnecessary.",
    ),
    "agentic-ai": (
        "Write one task, the action the assistant may take, and the point where a person must decide.",
        "Show one successful task and one safe stop. Keep a short trace of the decisions, using sample data.",
    ),
    "llm-rag": (
        "Pick a short document you can share. Write one question it answers and one it cannot answer.",
        "Use a small fixed set of sample requests. Show a useful answer and a case where uncertainty should be visible to the reader.",
    ),
    "applied-ml": (
        "Choose a small public or synthetic dataset. Name the input, the prediction and a simple baseline.",
        "Compare your model with a simple baseline on held-out examples; include one error and a plausible reason for it.",
    ),
    "data": (
        "Create five sample rows and write one question the resulting dataset should answer.",
        "Show where one sample record came from and what happens when a value is missing; document the assumptions behind the output.",
    ),
    "backend": (
        "Write one example request, the expected response and one input your service should reject.",
        "Show one end-to-end request and one invalid request with predictable responses. Include steps another developer can run locally.",
    ),
    "cybersecurity": (
        "Use a fictional service. List what needs protecting, who should have access and what evidence demonstrates that policy.",
        "Use synthetic records in an authorized demo. Show how a reviewer distinguishes a real concern from a false alert without exposing private data.",
    ),
    "cloud": (
        "Sketch a tiny service and label one signal that tells you whether it is healthy.",
        "Show a repeatable setup, one observable health signal and a recovery or rollback step in your own test environment.",
    ),
    "frontend": (
        "Sketch one screen at phone width and trace the main task using only a keyboard.",
        "Demonstrate the main interaction at two viewport sizes using a keyboard, including its empty or error state.",
    ),
    "ux": (
        "Choose one person and one task. Sketch the first and last steps, then state what success would look like.",
        "Show the task before and after a design revision. Explain one observation that led to the change.",
    ),
    "mobile": (
        "Draw two phone screens and the action that moves between them. Decide what happens without connectivity.",
        "Demonstrate the main task on a phone or emulator and show how the experience handles a missing connection or interrupted task.",
    ),
    "product": (
        "Write a one-sentence description of the user's problem and an observation that would challenge your assumption.",
        "Connect one feature decision to user evidence or an explicitly labeled assumption. Show what you would test next.",
    ),
    "operations": (
        "Map a small process. Mark the person, the handoff and one place work can get stuck.",
        "Walk a typical case and an exception through the process. Show who owns the next action at each handoff.",
    ),
}
DEFAULT_PRACTICE = (
    "Pick a small example and describe the change a person should be able to see when it works.",
    "Show the intended outcome on a representative example, then document what happens when an assumption isn't met.",
)

# A goal changes the last deliverable and its definition of done.
GOALS = {
    "explore": (
        "a small experiment to decide whether you enjoy the work",
        "Record what felt interesting, what felt tedious, and one adjacent track you'd try before committing.",
        "Add a keep-or-change decision to your demo notes.",
    ),
    "job": (
        "a portfolio piece you can explain in an interview",
        "A reviewer can follow a two-minute demo and find a short case study covering the problem, your contribution and one trade-off.",
        "Package a short case study and a two-minute walkthrough alongside the demo.",
    ),
    "product": (
        "a prototype someone else can try",
        "Write one realistic user task, give a tester a way to try it, and record what would make you revise the prototype.",
        "Include one user task, a feedback prompt and a short list of changes to try next.",
    ),
    "switch": (
        "a bridge from work you already know into this field",
        "Write down one skill you brought from another role, where it shows up in the demo, and one gap to practise next.",
        "Publish a skills-bridge note with your demo: prior strength, new responsibility and the next skill to develop.",
    ),
}
LEVELS = {
    "new": ("Start with an example", "a guided first attempt, with time to practise the foundations", 1.30, 1.08),
    "some": ("Check your foundations", "a short checkpoint before you extend what you already know", 0.85, 1.00),
    "built": ("Benchmark what works", "a quick baseline before you spend most of your time on the harder decisions", 0.55, 0.90),
}

# Never turn unreviewed project text into instructions. A short, curated theme can
# still personalize a learner-proposed idea, even when it isn't in the catalog.
CUSTOM_THEMES = (
    (("travel", "trip", "itinerary"), "Travel planning"),
    (("invoice", "receipt"), "Invoice and receipt review"),
    (("study", "student", "learning", "tutor"), "Study support"),
    (("ticket", "helpdesk", "support desk"), "Support requests"),
    (("meeting", "notes", "minutes"), "Meeting notes"),
    (("book", "library", "reading"), "Reading and discovery"),
    (("calendar", "schedule", "appointment"), "Scheduling"),
    (("inventory", "stockroom"), "Inventory"),
    (("inbox", "email"), "Inbox organization"),
    (("museum", "gallery"), "Exhibit discovery"),
    (("music", "playlist"), "Music discovery"),
)

# For the current catalog, every track has its own field exercise and check. Each
# role is an example to investigate, not a suitability judgment or job promise.
TRACK_WORK = {
    "workflow-automation": ("Workflow automation developer", *FIELD_PRACTICE["workflow-automation"]),
    "tool-using-agents": ("AI application developer", *FIELD_PRACTICE["tool-using-agents"]),
    "multi-agent-coordination": ("Applied AI engineer", *FIELD_PRACTICE["multi-agent-coordination"]),
    "retrieval": ("Search relevance engineer", "Write a question one document can answer and another question outside the collection.", "Return a supporting passage for the first question and say when no document supports an answer."),
    "llm-evaluation": ("AI evaluation engineer", "Write two candidate replies to the same request. State one rule that makes one more useful than the other.", "Run two candidate outputs against the same fixed examples; explain one disagreement rather than hiding it in an average."),
    "forecasting": ("Forecasting analyst", "Sketch a short series in date order. Use the last known value to predict the next one.", "Compare against a simple forecast on later dates only. Make it clear which information was available at prediction time."),
    "classification": ("Machine learning engineer", "Label five sample inputs by hand and note a case that could reasonably fit two labels.", "Evaluate on held-out examples, inspect one incorrect label and explain the cost of that mistake to the end user."),
    "data-engineering": ("Data engineer", "Write a schema for five sample rows and include one repeated row and one missing value.", "Rerun the same sample batch without duplicating records and make one rejected row traceable to its source."),
    "analytics": ("Data analyst", "Name the decision, who makes it, and the numerator and denominator of one metric they need.", "Trace one displayed metric back to its rows and show a case where the apparent trend changes after segmentation."),
    "api-engineering": ("Backend developer", "Sketch a single resource, an example request and the response for an invalid state change.", "A peer can run the service locally, complete a sample request and see a clear response when that request cannot be accepted."),
    "distributed-jobs": ("Backend systems engineer", "Draw a job moving from queued to complete, including where a retry resumes.", "Interrupt a sample worker and replay the job. Show that the outcome is recorded once and that a failed job remains inspectable."),
    "detection": ("Security operations analyst", "Write two fictional activity records: one expected event and one that merits a review. Explain the distinction.", "Use synthetic records to demonstrate an alert and a benign look-alike; include what a reviewer would need before drawing a conclusion."),
    "secure-development": ("Application security engineer", "Draw a fictional application's data flow. Mark who may read a record and when it should be deleted.", "Use sample accounts to verify the documented allow and deny cases and show that logs omit sensitive values."),
    "infrastructure": ("Platform engineer", "Sketch a repeatable local release. Separate the configuration that changes from the code that doesn't.", "A second person can reproduce the same local release and return to the previous working version from the notes."),
    "reliability": ("Site reliability engineer", "Choose one user-visible operation and define a clear success signal for it.", "Show how a known delay or failure changes your signal, then explain what a responder should verify before taking action."),
    "interactive-ui": ("Frontend engineer", "Draw the default, selected and empty states for a single interaction.", "A visitor can complete the main interaction on a phone-width screen and with a keyboard; the focus position stays understandable."),
    "web-performance": ("Web performance engineer", "Pick one representative screen and record a baseline using the same viewport and network settings you will retest.", "Measure the same screen before and after one change under comparable conditions. Note a case where the trade-off might not be worthwhile."),
    "research": ("UX researcher", "Name one thing you need to learn and draft two neutral questions about what someone actually does.", "Separate observations from interpretations in a short evidence table; flag unresolved questions and protect participants' privacy."),
    "interaction-design": ("Interaction designer", "Sketch what happens before, during and after one lightweight task, including one wrong turn.", "Show the main task and a recoverable error in a prototype, and point to a revision grounded in feedback or a labeled assumption."),
    "android": ("Android developer", "Sketch one Android screen and what should remain after leaving and reopening it.", "Show the primary flow in an emulator or on a device and verify what happens after a restart or loss of connectivity."),
    "cross-platform": ("Mobile application developer", "Sketch a small flow at two screen sizes. Mark the pieces that should behave the same.", "Demonstrate the flow at two device sizes, and distinguish what was tested on a real device, emulator or browser."),
    "discovery": ("Product manager", "Write down one user problem and one observation that would be evidence against your idea.", "Present an assumption, a low-cost way of checking it and what evidence would make you change course."),
    "product-analytics": ("Product analyst", "Write one product question, one event definition and one case that should be excluded from the denominator.", "Reproduce the metric from sample events and explain why an observed association is not proof a feature caused a change."),
    "process-improvement": ("Operations analyst", "Draw the current handoff and mark the point where an item might wait for someone else.", "Compare the old and revised process on the same sample case and state one risk introduced by the change."),
    "service-design": ("Service designer", "Map one user's action to the person or system working behind the scenes at that moment.", "Trace an ordinary case and a service failure through the blueprint and make the owner of each recovery step clear."),
}


def _number(value: Any, default: int, maximum: int = 80) -> int:
    if isinstance(value, bool):
        return default
    try:
        # Do not silently turn e.g. 0.5, -2 or 1e10 into a valid weekly budget.
        n = int(str(value).strip())
    except (TypeError, ValueError, OverflowError):
        return default
    return n if 0 < n <= maximum else default


def _topics(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value] if value.strip() else []
    return [s for s in value if isinstance(s, str) and s.strip()] if isinstance(value, (list, tuple)) else []


def _custom_theme(title: Any) -> str:
    if not isinstance(title, str):
        return ""
    # All returned strings are authored; never echo arbitrary learner prose.
    from re import findall
    words = {w for w in findall(r"[a-z]+", title[:160].lower())}
    return next((name for terms, name in CUSTOM_THEMES if any(all(word in words for word in term.split()) for term in terms)), "")


def _resources(track: dict, title: str) -> list[dict[str, str]]:
    # Only the internally authored catalog supplies links, never context or the tutor.
    url = track.get("source")
    if isinstance(url, str):
        parts = urlsplit(url)
        if parts.scheme == "https" and parts.hostname and not parts.username and not parts.password:
            return [{"label": f"{title} · reference guide", "url": url}]
    return []


def _discovery(domain_title: str, track_titles: list[str], weekly: int) -> dict:
    suggestions = track_titles[:2]
    pair = " and ".join(suggestions) if len(suggestions) == 2 else "two kinds of work you might enjoy"
    title = "Two small work samples"
    study_hours = 2
    week_count = ceil(study_hours / weekly)
    return {
        "domain_title": domain_title, "track_title": "Explore your direction", "career_direction": None, "weekly_hours": weekly,
        "weeks": week_count, "total_hours": study_hours,
        "summary": f"Compare {pair} through a small, reversible experiment before choosing a specialization.",
        "why": ["A specific catalog track hasn't been confirmed yet; this is an exploration plan, not a career match."],
        "project": {"title": title, "brief": "Try the same small problem from two different roles.", "acceptance": ["Keep one small output from each attempt and a note about which work you want to repeat."]},
        "stages": [{"id": "discovery", "title": "Try two ways of working", "topics": suggestions or ["Work samples", "Reflection"],
            "deliverable": "Two short samples and a note explaining what to try next.", "hours": study_hours, "weeks": week_count, "start_week": 1, "end_week": week_count}],
        "resources": [], "next_action": f"Compare {pair}; choose one small task to try from each.",
        "disclaimer": "This is an exploration plan, not an aptitude assessment or employment prediction.",
    }


def build_roadmap(context: dict) -> dict:
    """Build fresh, JSON-serializable output without mutating the learner or catalog."""
    ctx = context if isinstance(context, dict) else {}
    weekly = _number(ctx.get("weekly_hours"), 4)
    domain_id, track_id = ctx.get("domain_id"), ctx.get("track_id")
    domain = DOMAINS.get(domain_id, {}) if isinstance(domain_id, str) else {}
    tracks = domain.get("tracks", {})
    track = tracks.get(track_id, {}) if isinstance(track_id, str) else {}
    domain_title = domain.get("title", "Career exploration")
    if not track:
        return _discovery(domain_title, [t["title"] for t in tracks.values()], weekly)

    track_title = track["title"]
    exp = ctx.get("experience") if ctx.get("experience") in tuple(LEVELS) else "new"
    goal = ctx.get("goal") if ctx.get("goal") in tuple(GOALS) else "explore"
    level_label, level_reason, first_scale, later_scale = LEVELS[exp]
    objective, goal_check, goal_submission = GOALS[goal]
    education_note = track.get("education_note") if isinstance(track.get("education_note"), str) else domain.get("education_note") if isinstance(domain.get("education_note"), str) else ""
    base_role, base_exercise, base_field_check = TRACK_WORK.get(track_id, (None, *FIELD_PRACTICE.get(domain_id, DEFAULT_PRACTICE)))
    def authored(key, fallback):
        value = track.get(key)
        return value if isinstance(value, str) and value.strip() else fallback
    role, exercise, field_check = authored("career_role", base_role), authored("first_action", base_exercise), authored("acceptance_check", base_field_check)
    if education_note and goal == "job":
        objective = "an exploration portfolio sample to discuss with a teacher or career adviser"
        goal_check = "Describe the sample, what you learned and the formal study or supervised training you would still need. It is not job qualification evidence."
        goal_submission = "Include a short reflection and questions to ask a qualified adviser about further study."
    elif education_note and goal == "product":
        objective = "a safe learning demonstration, not a professional service"
        goal_check = "Use only low-risk, fictional, public or synthetic examples and explain the limits of your educational demonstration."
        goal_submission = "Include a note explaining how this educational sample differs from real professional practice."
    projects = track.get("projects", [])
    pid, typed_title = ctx.get("project_id"), ctx.get("project_title")
    selected = next((p for p in projects if (pid and p.get("id") == pid) or (isinstance(typed_title, str) and typed_title.casefold().strip() == p["title"].casefold())), None)
    has_custom = bool(pid or typed_title)
    if selected is None and not has_custom and projects:
        selected = projects[0]
    if selected:
        project_title, brief = selected["title"], selected["brief"]
    else:
        theme = _custom_theme(typed_title)
        project_title = (f"{theme}: {track_title}" if theme else f"Your {track_title} prototype")
        brief = f"Create a safe educational sample using fictional, public or synthetic material to explore {track_title.lower()}. Do not attempt professional practice." if education_note else f"Use a small, shareable example for your own idea. Define one outcome, then demonstrate it using {track_title.lower()}."

    skills = _topics(track.get("skills"))
    milestones = track.get("milestones") or [{"title": "Make one working slice", "topics": skills[:2], "deliverable": "One working example with a repeatable check.", "hours": 4}]
    stages = []
    elapsed = 0

    def add_stage(stage_id: str, title: str, topics: list, deliverable: str, hours: int) -> None:
        nonlocal elapsed
        start = elapsed // weekly + 1
        elapsed += hours
        end = ceil(elapsed / weekly)
        stages.append({"id": stage_id, "title": title, "topics": list(topics), "deliverable": deliverable,
                       "hours": hours, "weeks": end - start + 1, "start_week": start, "end_week": end})

    for i, item in enumerate(milestones):
        topics = _topics(item.get("topics")) or skills[:2]
        base = _number(item.get("hours"), 4, 5000)
        hours = max(1, ceil(base * (first_scale if i == 0 else later_scale)))
        title, artifact = item["title"], item["deliverable"].rstrip()
        if i == 0:
            title = f"{level_label}: {title}"
            extension = {
                "new": "Start with one worked example; repeat it in your own words.",
                "some": "Try it unaided first; revisit only the step that blocks you.",
                "built": "Reuse a prior sample if you have one. Record one failure case or decision worth improving.",
            }[exp]
            artifact = f"{artifact} {extension}"
        add_stage(f"stage-{i + 1}", title, topics, artifact, hours)

    # Separate capstone from guided work: here the selected project and career goal
    # change what is actually handed in, not only what the user sees as a heading.
    final_hours = {"explore": 3, "switch": 5, "job": 6, "product": 7}[goal] + (2 if exp == "built" else 0)
    final_topics = skills[-2:] or [track_title]
    add_stage("capstone", project_title, final_topics, f"{brief.rstrip()} {goal_submission}", final_hours)
    level_check = {
        "new": "A peer can reproduce the simplest working example by following your short instructions.",
        "some": "Show one variation that wasn't in the example and explain what had to change.",
        "built": "Compare the result to a baseline on the same inputs and explain one trade-off, including a case that still fails.",
    }[exp]
    next_action = f"First 20 minutes on {project_title}: {exercise}"
    if exp == "built":
        next_action += " Start from an existing example if possible and capture the baseline before changing it."
    if exp == "some":
        next_action += " Try it from memory, then identify one gap."
    return {
        "domain_title": domain_title, "track_title": track_title,
        "career_direction": role,
        **({"education_note": education_note} if education_note else {}),
        "summary": f"Build {project_title} as {objective}. Start with {stages[0]['topics'][0] if stages[0]['topics'] else track_title} and finish with something you can demonstrate.",
        "why": [f"You narrowed {domain_title} to {track_title}, so the practice focuses on that work rather than the whole field.",
                f"Your starting point calls for {level_reason}." + (f" One related role to explore: {role}." if role else ""),
                f"At {weekly} {'hour' if weekly == 1 else 'hours'} a week, {elapsed} hours of practice fit into about {ceil(elapsed / weekly)} {'week' if ceil(elapsed / weekly) == 1 else 'weeks'}. The last step is designed as {objective}."],
        "weekly_hours": weekly, "weeks": ceil(elapsed / weekly), "total_hours": elapsed,
        "project": {"title": project_title, "brief": brief, "acceptance": [field_check, level_check, goal_check]},
        "stages": stages, "resources": _resources(track, track_title), "next_action": next_action,
        "disclaimer": "A starting plan based on the preferences you shared, not an aptitude test or a job guarantee. Hours are estimates; adjust them after your first session." + (" This short plan is for exploration, not a degree, license, certification, admission decision, or substitute for supervised professional training." if education_note else ""),
    }
