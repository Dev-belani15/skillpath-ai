"""Replayable career discovery, without a model service or learner database."""
from __future__ import annotations

import re
import unicodedata
from typing import Any
from knowledge import DOMAINS

MAX_TURNS = 20
MAX_ANSWER = 400
GOAL_CHOICES = {"explore": "Explore the field", "job": "Prepare for a first job",
                "product": "Build a useful product", "switch": "Switch careers"}
EXPERIENCE_CHOICES = {"new": "Starting from scratch", "some": "I've tried the basics",
                      "built": "I've built something independently"}
PHASES = ("interest", "focus", "experience", "goal", "project", "time", "complete")


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold()).encode("ascii", "ignore").decode()
    value = value.replace("'", "").replace("’", "").replace("&", " and ")
    return " ".join(re.findall(r"[a-z0-9]+", value))


def has(text, phrase):
    phrase = norm(phrase)
    return bool(phrase) and f" {phrase} " in f" {text} "


def _route_text(raw):
    """Route only on affirmed preferences, not on an interest the user ruled out."""
    text = norm(raw)
    # Prefer the subject on the left in "A rather than/instead of B".
    text = re.split(r"\b(?:rather than|instead of)\b", text, 1)[0]
    moved = re.search(r"\b(?:switch|switching|move|change|pivot) from .+? to (.+)", text)
    if moved:
        text = moved[1]
    # "I don't like X but I want Y" and "I like X but not Y" both retain X/Y correctly.
    text = re.sub(r"\bnot (?:only|just)\b", "", text)
    deny = r"\b(?:not interested|not into|not sure about|not keen|no interest in|dont (?:really )?(?:like|want|enjoy)|do not (?:like|want)|never liked|dislike|hate|anything (?:but|except)|not|except|avoid)\b"
    text = text.replace("anything but", "anything except")
    clauses = re.split(r"\b(?:but|actually|however|instead i|although)\b|(?=\bi (?:like|prefer|want|love)\b)", text)
    good = []
    for part in clauses:
        left = re.split(deny, part, 1)[0].strip()
        if left and left not in {"i", "im", "i am", "i do", "i have", "i would", "im really"}:
            good.append(left)
    return (good[-1] if re.search(r"\b(?:actually|but|however)\b", text) else " and ".join(good)) if good else ""


def _score(text, alias):
    a = norm(alias)
    if not a or not text:
        return 0
    if text == a:
        return 12 + min(4, len(a.split()))
    if has(text, a):
        return 6 + min(4, len(a.split())) + min(2, len(a) // 7)
    return 0


# Small, inspectable paraphrase layer for descriptions of work rather than job titles.
# A phrase can match only an entry that exists in the current catalogue.
_PARAPHRASES = {
    "agentic-ai": ["agents that act", "ai agents", "agent based ai", "autonomous assistants", "agent that calls apis", "agent that calls an api", "agent that calls tools", "agents to work together"],
    "applied-ml": ["ml", "predictive analytics"],
    "llm-rag": ["chat with my documents", "chat with documents", "grounded answers"],
    "workflow-automation": ["automate a workflow", "automate workflows", "automating workflows",
                            "repetitive tasks", "boring repetitive tasks", "automating a repeatable workflow", "repeatable workflow", "workflow", "automate repetitive office tasks", "repetitive office tasks", "automating repetitive tasks", "chain steps", "automate repetitive work"],
    "multi-agent-coordination": ["multiagent", "multi agent", "several agents", "coordinate agents",
                                 "multiple agents", "agents working together", "agents talk to each other",
                                 "agents hand off", "a team of agents", "agents to coordinate", "agents to work together", "agents work together", "agents collaborate"],
    "tool-using-agents": ["giving one assistant tools", "assistant tools", "give an assistant tools", "calls tools", "calls apis", "agent that calls apis", "agent that calls an api", "tools", "call tools", "use tools", "uses tools", "call apis", "tool calling",
                          "assistant that calls an api", "function calling", "agent that uses tools"],
    "retrieval": ["search my documents", "search documents", "find relevant passages", "find evidence", "inside documents"],
    "llm-evaluation": ["compare model answers", "evaluate llm answers", "measure answer quality", "test its answers", "test whether its answers", "test the answers", "answers hold up"],
    "forecasting": ["predict future demand", "forecast sales", "predict tomorrow", "time series", "forecast", "forecast what happens next"],
    "classification": ["classify text", "predict a category", "label examples", "category", "recognize which category"],
    "analytics": ["business dashboards", "explain patterns", "finding a pattern", "find a pattern"], "data-engineering": ["data pipelines", "clean and combine data", "data pipeline", "reliable pipeline", "messy data"],
    "api-engineering": ["design an api", "build apis", "backend apis"],
    "distributed-jobs": ["background workers", "background tasks", "worker queues", "jobs in the background", "workers"],
    "detection": ["spot suspicious activity", "investigate alerts", "analyze security logs", "analyse security logs", "security alert", "investigate alerts"],
    "secure-development": ["protect apps", "secure coding", "build secure apps", "handles data more safely", "application is designed", "design secure software"],
    "infrastructure": ["infrastructure as code", "provision infrastructure", "repeatable cloud infrastructure"], "reliability": ["keep services running", "handle outages", "stay reliable"],
    "interactive-ui": ["animated interfaces", "interactive websites", "web interface feels", "web interface"], "web-performance": ["make websites faster", "speed up a website", "make it faster", "page is slow"],
    "research": ["interview users", "usability study", "interview people"], "interaction-design": ["prototype interfaces", "design interactions", "prototype a clearer interaction"],
    "android": ["native android", "kotlin app"], "cross-platform": ["ios and android", "android and ios"],
    "discovery": ["validate an idea", "product discovery", "which user problem", "problem is worth solving"], "product-analytics": ["understand user retention", "conversion funnels", "product data"],
    "process-improvement": ["fix bottlenecks", "improve a process", "fix a bottleneck"], "service-design": ["map service journeys", "design a service", "customer moves through a service"],
}


def _rank(text, items):
    results = []
    for key, item in items.items():
        labels = [key.replace("_", " "), item.get("title", ""), *item.get("aliases", []), *_PARAPHRASES.get(key, [])]
        score = max((_score(text, label) for label in labels), default=0)
        if score:
            results.append((score, key))
    return sorted(results, key=lambda pair: -pair[0])


def _matches(rank):
    if not rank:
        return []
    # If two names are explicitly mentioned in a sentence, never quietly pick one.
    return [key for score, key in rank if score >= rank[0][0] - 2]


def _uncertain(t):
    return any(has(t, s) for s in ("not sure", "unsure", "no idea", "dont know", "idk",
                                    "undecided", "help me choose", "anything", "surprise me"))


def _domain_matches(text):
    if text in ("ai", "i like ai", "artificial intelligence", "tech", "coding", "technology", "computers"):
        return []
    # Exact domain names win over a subsidiary track with a coincidentally matching alias.
    direct = _rank(text, DOMAINS)
    if direct:
        # An explicit "A and/or B" is a real choice, not won by the longest career title.
        named = []
        for part in re.split(r"\b(?:and|or|versus|vs)\b", text):
            ranks = _rank(part, DOMAINS)
            if ranks:
                named.extend(_matches(ranks))
        if len(set(named)) > 1:
            return list(dict.fromkeys(named))
        return _matches(direct)
    by_track = []
    for key, domain in DOMAINS.items():
        track = _rank(text, domain["tracks"])
        if track:
            by_track.append((track[0][0], key))
    return _matches(sorted(by_track, key=lambda p: -p[0]))


def _broad_ai_choices(raw, route, matches):
    ai_keys = [k for k in ("agentic-ai", "llm-rag", "applied-ml") if k in DOMAINS]
    # Only expand a true umbrella term, never a concrete "agentic AI"/RAG request.
    if not (has(route, "ai") or has(route, "artificial intelligence")) or any(k in ai_keys for k in matches):
        return None
    excluded = set()
    negative = re.findall(r"\b(?:not|except|avoid|dislike|dont like|rather than|instead of)\s+([^,;.?!]+)", raw.casefold())
    for part in negative:
        excluded.update(_matches(_rank(norm(part), DOMAINS)))
    possibilities = [k for k in (*ai_keys, *matches) if k not in excluded]
    return [DOMAINS[k]["title"] for k in possibilities] or None


def _choice(text, mapping):
    rank = _rank(text, mapping)
    picks = _matches(rank)
    return picks[0] if len(picks) == 1 else None


def _experience(raw):
    t = norm(raw)
    neg_built = r"\b(?:never|not|havent|hadnt|didnt|have yet to|yet to) (?:really |actually |ever )?(?:built|build|coded|code|written|write|programmed|program|tried|try|used|use|shipped|ship|followed|follow)\b"
    # A learner who has actually done tutorials but has not independently shipped a project
    # has some practice. A negated tutorial ("I've never followed a tutorial") is not practice.
    guided = r"\b(?:following|followed|tried|did|completed|finished|watched|worked through) (?:a |some |one |several |an online )?(?:guided (?:project|exercise)|tutorials?)\b"
    if re.search(guided, t) and not re.search(r"\b(?:never|not|havent|didnt) (?:even )?(?:followed|tried|did|completed|finished|watched|worked through)\b", t):
        return "some"
    if re.search(neg_built, t) or re.search(r"\b(?:no (?:prior |coding |practical )?(?:experience|background)|dont know how to|dont have experience|first time|total beginner|have not done)\b", t):
        return "new"
    if re.search(r"\b(?:not a beginner|not new)\b", t):
        return "some"
    if any(has(t, p) for p in ("followed a tutorial", "followed tutorials", "following tutorials", "with help", "with a tutorial", "a guided project", "hello world")):
        return "some"
    refs = {
        "new": {"title": EXPERIENCE_CHOICES["new"], "aliases": ["beginner", "new", "none", "zero", "from scratch", "complete beginner", "no coding", "just starting", "starting out", "newbie", "not yet"]},
        "some": {"title": EXPERIENCE_CHOICES["some"], "aliases": ["some", "basic", "basics", "intermediate", "tried", "tutorial", "tutorials", "played with", "little experience", "little bit", "know python", "know javascript", "learning python", "familiar", "small scripts", "know how to code"]},
        "built": {"title": EXPERIENCE_CHOICES["built"], "aliases": ["built", "shipped", "deployed", "implemented", "production", "professional", "advanced", "experienced", "independently", "on my own", "already made", "created my own"]},
    }
    return _choice(t, refs)


def _goal(raw):
    t = _route_text(raw)
    refs = {
        "explore": {"title": GOAL_CHOICES["explore"], "aliases": ["explore", "curious", "for fun", "learn for fun", "try it", "exploration", "personal interest", "learn more", "see if i like it"]},
        "job": {"title": GOAL_CHOICES["job"], "aliases": ["job", "internship", "get hired", "placement", "portfolio", "first role", "employment", "entry level", "interview"]},
        "product": {"title": GOAL_CHOICES["product"], "aliases": ["product", "app", "build a tool", "build something", "startup", "business", "automate my", "solve a problem", "own project", "application"]},
        "switch": {"title": GOAL_CHOICES["switch"], "aliases": ["switch", "pivot", "career change", "transition careers", "change careers", "changing careers", "transition into", "change fields", "new career"]},
    }
    return _choice(t, refs)


_NUMS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
         "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12,
         "fifteen": 15, "twenty": 20}
def _hours(raw):
    t = raw.casefold().strip().replace("–", "-").replace("’", "'")
    if re.search(r"-\s*\d", t) and not re.search(r"\d\s*-\s*\d", t):
        return None
    for word, value in _NUMS.items():
        t = re.sub(rf"\b{word}\b", str(value), t)
    # Ranges must be narrowed by the learner, not silently converted.
    nums = re.findall(r"(?<![\d.])\d+(?:\.\d+)?(?![\d.])", t)
    if len(nums) != 1 or "." in nums[0] or re.search(r"\b(month|months|mins?|minutes?)\b", t):
        return None
    if re.search(r"\b(daily|every day|per day|a day|each day)\b", t):
        n = int(nums[0]) * 7
    elif re.fullmatch(r"\s*\d+\s*", t) or re.search(r"\b(hours?|hrs?|h|week|weekly)\b|\d\s*h\b", t):
        n = int(nums[0])
    else:
        return None
    return n if 1 <= n <= 80 else None


def _domain(ctx):
    return DOMAINS.get(ctx.get("domain_id"), {})


def _track(ctx):
    return _domain(ctx).get("tracks", {}).get(ctx.get("track_id"), {})


def _track_flavor(track):
    words = norm(" ".join([track.get("title", ""), *track.get("aliases", [])]))
    if any(has(words, s) for s in ("multi agent", "multiagent", "multiple agents", "agent teams")):
        return "Have you ever built agents that hand work to one another, followed a tutorial, or would this be your first agent team?"
    if any(has(words, s) for s in ("workflow", "workflow automation", "automate workflows", "workflows")):
        return "Have you connected two steps in an automated workflow yourself, tried a guided example, or are you starting from scratch?"
    if any(has(words, s) for s in ("tool calling", "tool use", "function calling", "tool using")):
        return "Have you made an agent call a tool yourself, tried a guided example, or would this be your first tool call?"
    return None


_FOCUS_PROMPTS = {
    "agentic-ai": "When you picture an AI agent at work, what interests you most: automating a repeatable workflow, giving one assistant tools, or getting several agents to coordinate?",
    "llm-rag": "Would you rather help a language model find evidence inside documents, or test whether its answers actually hold up?",
    "applied-ml": "Would you rather forecast what happens next, such as tomorrow’s demand, or teach a model to recognize which category an example belongs to?",
    "data": "Which part of working with data appeals more: getting messy data into a reliable pipeline, or finding a pattern and explaining it to someone?",
    "backend": "What would you rather build behind an application: the APIs that handle requests, or workers that finish jobs in the background?",
    "cybersecurity": "Would you rather investigate what triggered a security alert, or change how an application is designed so it handles data more safely?",
    "cloud": "Would you rather create repeatable cloud infrastructure, or help a running service stay reliable when things go wrong?",
    "frontend": "Would you rather shape how a web interface feels when people interact with it, or diagnose why a page is slow and make it faster?",
    "ux": "When a screen frustrates someone, would you rather interview people to find out why, or prototype a clearer interaction and try it out?",
    "mobile": "Would you rather go deep on a native Android app or build a shared experience for both iOS and Android?",
    "product": "Would you rather discover which user problem is worth solving, or use product data to see whether a change helped people?",
    "operations": "Would you rather fix a bottleneck in a team's process or redesign how a customer moves through a service?",
}


def _display(ctx, stage):
    d, tr = _domain(ctx), _track(ctx)
    if stage == "interest":
        return "What would you like to build, understand, or get better at? Tell me in your own words.", [x["title"] for x in DOMAINS.values()]
    if stage == "focus":
        ts = [x["title"] for x in d["tracks"].values()]
        opts = ", ".join(ts[:-1]) + (" or " if len(ts) > 1 else "") + ts[-1]
        return _FOCUS_PROMPTS.get(ctx["domain_id"], f"What draws you to {d['title']}: {opts}? Describe the part you want to try."), ts
    if stage == "experience":
        example = tr["skills"][0] if tr.get("skills") else tr["title"]
        q = _track_flavor(tr) or f"For {tr['title']}, think about {example}. Have you used it in your own project, tried it with guidance, or not yet?"
        return q, list(EXPERIENCE_CHOICES.values())
    if stage == "goal":
        level = ctx["experience"]
        if level == "new":
            q = f"For your first {tr['title']} project, what would make it worth learning: trying the field, preparing for a job, building a product, or changing careers?"
        elif level == "some":
            q = f"You’ve tried the basics. Where do you want {tr['title']} to take you next: a portfolio for work, a product, a career switch, or more exploration?"
        else:
            q = f"With a build already behind you, what should your next {tr['title']} project demonstrate: job readiness, a working product, a career transition, or a new idea?"
        return q, list(GOAL_CHOICES.values())
    if stage == "project":
        opener = {"new": "For a guided first build", "some": "To turn your practice into an independent build",
                  "built": "For a build you can evaluate and extend"}[ctx["experience"]]
        purpose = {"explore": "which idea would you be most curious to try", "job": "which project would you want to walk an interviewer through",
                   "product": "which problem would you most like to solve for a real user", "switch": "which project could connect your past experience to this field"}[ctx["goal"]]
        options = [p["title"] for p in tr["projects"]]
        return f"{opener}, {purpose} in {tr['title']}: {' or '.join(options)}?", options
    if stage == "time":
        return f"For “{ctx['project_title']}”, how many hours can you realistically protect each week? One number is enough.", ["2 hours/week", "5 hours/week", "10 hours/week"]
    return "", []


def _reset_domain(ctx, did):
    ctx.clear()
    ctx.update(domain_id=did, domain_title=DOMAINS[did]["title"])


def _reset_track(ctx, tid):
    if "track_id" in ctx:
        for k in ("experience", "goal", "project_id", "project_title", "project_brief", "weekly_hours"):
            ctx.pop(k, None)
    ctx.update(track_id=tid, track_title=_domain(ctx)["tracks"][tid]["title"])


def _put_project(ctx, p):
    ctx.update(project_id=p["id"], project_title=p["title"], project_brief=p["brief"])


def _ordinal(text, keys):
    words = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"]
    for i, key in enumerate(keys):
        if i < len(words) and (text in {words[i], str(i+1), "the "+words[i]+" one", words[i]+" one",
                                      "option "+str(i+1), "option "+words[i], "the "+words[i]}):
            return key
    return None


def _advance(ctx, stage, raw, previous_choices):
    text = norm(raw)
    route = _route_text(raw)
    d = _domain(ctx)
    tr = _track(ctx)
    # Branch corrections may arrive instead of the expected answer.
    explicit = bool(re.search(r"\b(actually|instead|prefer|switch to|change to|rather do|more interested in|i like|interested in|want to learn)\b", text))
    dids = _domain_matches(route)
    shorthand = any(norm(d0["title"]) == route for d0 in DOMAINS.values())
    # "I'd prefer to build a product" answers a goal; it isn't a switch to product
    # management. Likewise "I like the research desk" names a local capstone.
    on_topic = ((stage == "goal" and _goal(raw))
                or (stage == "focus" and _rank(route, d.get("tracks", {})))
                or (stage == "project" and _rank(route, {p["id"]: p for p in tr.get("projects", [])})))
    directional = bool(re.search(r"\b(actually|instead|switch to|change to|more interested in|want to learn)\b", text))
    switch_intent = (explicit or shorthand) and (not on_topic or directional or shorthand)
    if stage != "interest" and switch_intent and len(dids) > 1 and any(k != ctx.get("domain_id") for k in dids):
        return "interest", ("You mentioned more than one direction. Which should we follow from here?",
                            [DOMAINS[k]["title"] for k in dids])
    if stage != "interest" and switch_intent and len(dids) == 1 and dids[0] != ctx.get("domain_id"):
        _reset_domain(ctx, dids[0])
        ts = _matches(_rank(route, _domain(ctx)["tracks"]))
        if len(ts) == 1 and not shorthand:
            _reset_track(ctx, ts[0])
            return "experience", None
        return "focus", None
    if stage not in ("interest", "focus") and d:
        ts = _matches(_rank(route, d["tracks"]))
        if len(ts) == 1 and ts[0] != ctx.get("track_id") and (explicit or route == norm(d["tracks"][ts[0]]["title"])):
            _reset_track(ctx, ts[0])
            return "experience", None

    if stage in ("interest", "focus"):
        items = DOMAINS if stage == "interest" else d["tracks"]
        matches = dids if stage == "interest" else _matches(_rank(route, items))
        ids = [k for name in previous_choices for k,item in items.items() if item["title"] == name]
        selected = _ordinal(text, ids)
        if stage == "interest" and not selected:
            ai_choices = _broad_ai_choices(raw, route, matches)
            if ai_choices:
                return stage, ("AI covers several kinds of work. Which direction would you rather try first?", ai_choices)
        if selected:
            matches = [selected]
        if len(matches) != 1:
            choices = [items[k]["title"] for k in matches] if matches else [it["title"] for it in items.values()]
            if matches:
                msg = "I heard more than one direction. Which one should guide the next question?"
            elif _uncertain(text):
                msg = ("Let’s narrow it down. Which of these would you spend an hour exploring first?"
                       if stage == "interest" else f"No commitment needed. Which of these {d['title']} directions would you try first?")
            else:
                msg = ("I couldn’t confidently match that to a learning path. Pick a direction below, or describe something you’d like to make."
                       if stage == "interest" else f"I couldn’t tell which part of {d['title']} you meant. Which option is closest?")
            return stage, (msg, choices)
        if stage == "interest":
            _reset_domain(ctx, matches[0])
            # Honor a concrete track named in the first answer; don't re-ask it.
            ts = _matches(_rank(route, _domain(ctx)["tracks"]))
            if len(ts) == 1 and not any(route == norm(name) for name in [ctx["domain_title"], *_domain(ctx).get("aliases", [])]):
                _reset_track(ctx, ts[0])
                return "experience", None
            return "focus", None
        _reset_track(ctx, matches[0])
        return "experience", None
    if stage == "experience":
        v = _ordinal(text, EXPERIENCE_CHOICES) or _experience(raw)
        if v:
            ctx["experience"] = v
            return "goal", None
        return stage, ("Which is closest: this is new, you’ve used a tutorial, or you’ve already built something yourself?", list(EXPERIENCE_CHOICES.values()))
    if stage == "goal":
        v = _ordinal(text, GOAL_CHOICES) or _goal(raw)
        if v:
            ctx["goal"] = v
            return "project", None
        return stage, ("You don't have to commit to a career. Choose ‘Explore the field’ if you want to test it, or tell me what outcome you want.", list(GOAL_CHOICES.values()))
    if stage == "project":
        projects = {p["id"]: p for p in tr["projects"]}
        picks = _matches(_rank(route, projects))
        ids = [k for name in previous_choices for k,item in projects.items() if item["title"] == name]
        p = _ordinal(text, ids) or (picks[0] if len(picks) == 1 else None)
        if p:
            _put_project(ctx, projects[p])
            return "time", None
        choices = [projects[k]["title"] for k in picks] if picks else [proj["title"] for proj in projects.values()]
        return stage, ("Which build sounds closer? " + " ".join(f"{proj['title']}: {proj['brief']}" for proj in projects.values() if proj["title"] in choices), choices)
    if stage == "time":
        v = _hours(raw)
        if v is not None:
            ctx["weekly_hours"] = v
            return "complete", None
        return stage, ("Give me one whole number from 1 to 80 hours per week. If your time varies, choose the lower end you can sustain.", _display(ctx, stage)[1])
    return stage, None


def _carry_explicit(ctx, stage, raw):
    """Record unambiguous details volunteered early, so people don't have to repeat them."""
    t = norm(raw)
    if ctx.get("track_id") and "experience" not in ctx:
        if re.search(r"\b(?:i (?:am |m )?(?:a |an )?(?:beginner|new|experienced)|im (?:a |an )?(?:beginner|new)|i(?:ve)? (?:already |never )?(?:built|deployed|shipped|followed)|no (?:prior )?experience|starting from scratch)\b", t):
            exp = _experience(raw)
            if exp:
                ctx["experience"] = exp
    if ctx.get("domain_id") and "goal" not in ctx:
        # Explicit aims only; avoid inferring a job goal from e.g. "job queues".
        if any(has(t, label) for label in ("get a job", "find a job", "get hired", "get an internship", "switch careers",
                                                "change careers", "for a career switch", "build my own product", "launch my product",
                                                "start a business", "learn for fun", "just exploring")):
            aim = _goal(raw)
            if not aim and has(t, "just exploring"):
                aim = "explore"
            if aim:
                ctx["goal"] = aim
    if ctx.get("domain_id") and "weekly_hours" not in ctx and re.search(r"\b(week|weekly|daily|every day|per day|a day)\b", t):
        hours = _hours(raw)
        if hours:
            ctx["weekly_hours"] = hours
    while stage in {"experience", "goal", "time"} and {"experience": "experience", "goal": "goal", "time": "weekly_hours"}[stage] in ctx:
        stage = {"experience": "goal", "goal": "project", "time": "complete"}[stage]
    return stage


def next_turn(history: list[str]) -> dict[str, Any]:
    """Return the next contextual prompt, or a finished learner context. Never persist raw replies."""
    if not isinstance(history, list) or len(history) > MAX_TURNS:
        raise ValueError("History must be a list of at most 20 replies.")
    if any(not isinstance(a, str) or len(a) > MAX_ANSWER for a in history):
        raise ValueError(f"Each reply must be text of at most {MAX_ANSWER} characters.")
    ctx, transcript = {}, []
    stage = "interest"
    clarify = None
    for raw in history:
        if stage == "complete":
            break
        q, choices = clarify if clarify else _display(ctx, stage)
        transcript.append({"question": q, "answer": raw})
        prior_stage = stage
        stage, clarify = _advance(ctx, stage, raw, choices)
        if clarify is None and prior_stage != "complete":
            stage = _carry_explicit(ctx, stage, raw)
    question, suggestions = clarify if clarify else _display(ctx, stage)
    return {"done": stage == "complete", "question": question, "suggestions": suggestions,
            "phase": "clarify" if clarify else stage, "context": ctx, "transcript": transcript}
