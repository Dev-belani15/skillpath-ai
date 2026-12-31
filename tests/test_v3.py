"""Acceptance tests for the API-free, reply-driven career journey.

Run from the V3 root: python -m unittest discover -s tests -p test_v3.py -v
Every journey below is synthetic. No real learners, keys or external calls are used.
"""
from __future__ import annotations

import unittest
from html.parser import HTMLParser
from math import ceil
from urllib.parse import urlsplit
from unittest.mock import patch

from fastapi.testclient import TestClient

from dialogue import next_turn
from knowledge import DOMAINS
from main import app
from roadmap import build_roadmap


AGENTIC = "I like agentic AI"
WORKFLOW = "I'd like to try workflow automation"
TEAM = "Multi-agent coordination"
NEW = "I'm starting from scratch"
BUILT = "I've shipped my own project independently"
JOB = "I want to prepare for my first job"


def finish(lead, *, experience=NEW, goal=JOB, project_index=0, weekly="5 hours/week"):
    """Use human-readable replies in sequence; don't inject state into the planner."""
    history = [*lead, experience, goal]
    turn = next_turn(history)
    if turn["phase"] != "project":
        raise AssertionError(f"Expected a project choice, received {turn['phase']}: {turn['question']}")
    project = turn["suggestions"][project_index]
    history += [project, weekly]
    result = next_turn(history)
    if not result["done"]:
        raise AssertionError(f"Journey did not finish: {result['phase']}; {result['question']}")
    return history, result


class ConversationalGuidance(unittest.TestCase):
    def test_opener_then_users_exact_free_text(self):
        opening = next_turn([])
        self.assertFalse(opening["done"])
        self.assertEqual(opening["transcript"], [])
        self.assertTrue(opening["question"].strip())
        r = next_turn([AGENTIC])
        self.assertEqual(r["context"]["domain_id"], "agentic-ai")
        self.assertEqual(r["phase"], "focus")
        self.assertNotEqual(r["question"], opening["question"])
        choices = " ".join(r["suggestions"]).lower()
        self.assertIn("workflow", choices)
        self.assertIn("agent", choices)

    def test_same_opening_different_real_followups(self):
        workflow, team = (next_turn([AGENTIC, a]) for a in (WORKFLOW, TEAM))
        self.assertEqual(workflow["context"]["track_id"], "workflow-automation")
        self.assertEqual(team["context"]["track_id"], "multi-agent-coordination")
        self.assertEqual(workflow["phase"], "experience")
        self.assertEqual(team["phase"], "experience")
        self.assertNotEqual(workflow["question"], team["question"])
        self.assertIn("workflow", workflow["question"].lower())
        self.assertRegex(team["question"].lower(), r"agent|hand.?off|coordinat")
        self.assertNotEqual(next_turn([AGENTIC, WORKFLOW, NEW])["question"],
                            next_turn([AGENTIC, WORKFLOW, BUILT])["question"])

    def test_informal_track_descriptions_not_just_menu_text(self):
        interests = {
            "I want agents to work together": "multi-agent-coordination",
            "I want to build an agent that calls APIs": "tool-using-agents",
            "I want to automate repetitive office tasks": "workflow-automation",
        }
        for reply, track in interests.items():
            with self.subTest(reply=reply):
                r = next_turn([AGENTIC, reply])
                self.assertEqual(r["context"].get("track_id"), track)
                self.assertEqual(r["phase"], "experience")

    def test_experience_negation_and_guided_practice(self):
        answers = {
            "I have not built one yet": "new",
            "I have never written code": "new",
            "I tried a tutorial but never shipped anything": "some",
            "I built one by following a tutorial": "some",
            "I've already shipped one independently": "built",
        }
        for reply, expected in answers.items():
            with self.subTest(reply=reply):
                r = next_turn([AGENTIC, WORKFLOW, reply])
                self.assertEqual(r["context"].get("experience"), expected)
                self.assertEqual(r["phase"], "goal")

    def test_explicit_domain_change_discards_stale_answers(self):
        ready_for_time = finish([AGENTIC, WORKFLOW])[0][:-1]
        for phrase, domain in (("Actually I'm more interested in cybersecurity", "cybersecurity"),
                               ("I want to learn backend instead", "backend")):
            with self.subTest(domain=domain):
                r = next_turn([*ready_for_time, phrase])
                self.assertEqual(r["context"]["domain_id"], domain)
                self.assertNotEqual(r["context"].get("track_id"), "workflow-automation")
                self.assertFalse(r["done"])
                for field in ("experience", "goal", "project_id", "project_title", "weekly_hours"):
                    self.assertFalse(r["context"].get(field), field)
                self.assertNotIn("workflow automation", r["question"].lower())

    def test_refining_specialty_discards_stale_project(self):
        before = finish([AGENTIC, WORKFLOW])[0][:-1]
        r = next_turn([*before, "Actually I prefer multi-agent coordination"])
        self.assertEqual(r["context"]["domain_id"], "agentic-ai")
        self.assertEqual(r["context"]["track_id"], "multi-agent-coordination")
        self.assertEqual(r["phase"], "experience")
        self.assertFalse(r["context"].get("project_id"))

    def test_ambiguity_is_a_question_not_a_confident_label(self):
        for reply in ("I like backend and cybersecurity", "I prefer backend and applied machine learning",
                      "I make hand-bound notebooks",
                      "My notes say: <undecided> & 'still exploring'.", "I'm not sure"):
            with self.subTest(reply=reply):
                r = next_turn([reply])
                self.assertFalse(r["done"])
                self.assertFalse(r["context"].get("track_id"))
                self.assertFalse(r["context"].get("domain_id"))
                self.assertGreaterEqual(len(r["suggestions"]), 2)
                self.assertTrue(r["question"].strip())
        # Clarification is not a dead end; the replacement reply actually routes.
        self.assertEqual(next_turn(["I'm not sure", AGENTIC])["context"]["domain_id"], "agentic-ai")
        focus = next_turn([AGENTIC, "I don't know which one"])
        self.assertEqual(focus["context"]["domain_id"], "agentic-ai")
        self.assertFalse(focus["context"].get("track_id"))
        self.assertEqual(next_turn([AGENTIC, "I don't know which one", TEAM])["context"]["track_id"],
                         "multi-agent-coordination")

    def test_scoped_branches_and_replay(self):
        h, full = finish([AGENTIC, WORKFLOW])
        original = list(h)
        self.assertEqual(next_turn(h), full)
        self.assertEqual(h, original)
        self.assertEqual([entry["answer"] for entry in full["transcript"]], h)
        for i, entry in enumerate(full["transcript"]):
            self.assertEqual(entry["question"], next_turn(h[:i])["question"])
        # Replay earlier answers without mutating the previous finished result.
        changed = next_turn([AGENTIC, TEAM])
        self.assertEqual(changed["context"]["track_id"], "multi-agent-coordination")
        self.assertEqual(full["context"]["track_id"], "workflow-automation")
        self.assertFalse(next_turn([])["context"].get("domain_id"))

    def test_gives_multiple_facts_once_without_reasking(self):
        # A conversation is not a fixed six-page questionnaire: one rich reply can
        # settle several decisions. Check the saved meaning, not just fewer screens.
        opening = ("I like agentic AI. I'm a beginner, have five hours per week, "
                   "and want to automate workflows for my office.")
        after = next_turn([opening])
        self.assertEqual(after["phase"], "goal")
        self.assertEqual(after["context"]["track_id"], "workflow-automation")
        self.assertEqual(after["context"]["experience"], "new")
        self.assertEqual(after["context"]["weekly_hours"], 5)
        project = next_turn([opening, JOB])
        self.assertEqual(project["phase"], "project")
        done = next_turn([opening, JOB, project["suggestions"][0]])
        self.assertTrue(done["done"])
        self.assertEqual(build_roadmap(done["context"])["weekly_hours"], 5)

    def test_weekly_time_is_validated_and_repairable(self):
        h = finish([AGENTIC, WORKFLOW])[0][:-1]
        for bad in ("0 hours/week", "-4 hours/week", "3–15 hours/week", "45 minutes", "4000 hours/week"):
            with self.subTest(bad=bad):
                turn = next_turn(h + [bad])
                self.assertFalse(turn["done"])
                self.assertFalse(turn["context"].get("weekly_hours"))
                self.assertEqual(next_turn(h + [bad, "4 hours/week"])["context"]["weekly_hours"], 4)


class RoadmapQuality(unittest.TestCase):
    def test_branch_changes_project_and_curriculum(self):
        a, b = (build_roadmap(finish([AGENTIC, x])[1]["context"]) for x in (WORKFLOW, TEAM))
        self.assertNotEqual(a["track_title"], b["track_title"])
        self.assertNotEqual(a["project"]["title"], b["project"]["title"])
        self.assertNotEqual([s["deliverable"] for s in a["stages"]],
                            [s["deliverable"] for s in b["stages"]])
        self.assertNotEqual(a["project"]["brief"], b["project"]["brief"])

    def test_time_experience_and_project_are_real_inputs(self):
        def plan(**options):
            return build_roadmap(finish([AGENTIC, WORKFLOW], **options)[1]["context"])
        slow, quick, practiced = plan(weekly="2 hours/week"), plan(weekly="10 hours/week"), plan(weekly="2 hours/week", experience=BUILT)
        self.assertEqual(slow["weekly_hours"], 2)
        self.assertEqual(quick["weekly_hours"], 10)
        self.assertGreater(slow["weeks"], quick["weeks"])
        self.assertNotEqual(slow["stages"], practiced["stages"])
        alt = plan(weekly="2 hours/week", project_index=1)
        self.assertNotEqual(slow["project"]["title"], alt["project"]["title"])
        self.assertNotEqual(slow["project"]["brief"], alt["project"]["brief"])
        product = plan(weekly="2 hours/week", goal="I'd like to build a product")
        self.assertNotEqual(slow["project"]["acceptance"], product["project"]["acceptance"])
        self.assertNotEqual(slow["stages"][-1]["deliverable"], product["stages"][-1]["deliverable"])
        self.assertLess(practiced["stages"][0]["hours"], slow["stages"][0]["hours"])

    def test_every_catalog_specialty_reachable_and_actionable(self):
        self.assertTrue({"agentic-ai", "cybersecurity", "backend"}.issubset(DOMAINS))
        self.assertGreaterEqual(len(DOMAINS), 8)
        for domain_id, d in DOMAINS.items():
            for track_id, t in d["tracks"].items():
                with self.subTest(domain=domain_id, track=track_id):
                    _h, r = finish([d["title"], t["title"]])
                    self.assertEqual(r["context"]["domain_id"], domain_id)
                    self.assertEqual(r["context"]["track_id"], track_id)
                    p = build_roadmap(r["context"])
                    self.assertEqual(p["track_title"], t["title"])
                    self.assertEqual(p["weekly_hours"], 5)
                    self.assertGreaterEqual(p["weeks"], 1)
                    self.assertEqual(p["project"]["title"], r["context"]["project_title"])
                    self.assertTrue(p["project"]["acceptance"])
                    self.assertGreaterEqual(len(p["stages"]), 2)
                    for stage in p["stages"]:
                        self.assertTrue(stage["title"].strip())
                        self.assertTrue(stage["deliverable"].strip())
                        self.assertTrue(stage["topics"])
                        self.assertGreater(stage["hours"], 0)
                    planned_hours = sum(s["hours"] for s in p["stages"])
                    self.assertEqual(p["weeks"], ceil(planned_hours / p["weekly_hours"]))
                    self.assertEqual(p["stages"][0]["start_week"], 1)
                    self.assertEqual(p["stages"][-1]["end_week"], p["weeks"])
                    self.assertTrue(p["next_action"].strip())
                    self.assertTrue(p["resources"])
                    for resource in p["resources"]:
                        url = urlsplit(resource["url"])
                        self.assertEqual(url.scheme, "https")
                        self.assertTrue(url.hostname)
                    # This is stated-interest guidance, not an aptitude assessment.
                    self.assertFalse({"fit_score", "aptitude_score", "success_probability", "career_rank"}.intersection(p))


class PageAssets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts, self.styles = [], []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script" and a.get("src"):
            self.scripts.append(a["src"])
        if tag == "link" and "stylesheet" in a.get("rel", "").split():
            self.styles.append(a.get("href", ""))


class PublicAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def test_no_key_or_external_call_needed(self):
        opts = {"SKILLPATH_GROQ_API_KEY":"", "SKILLPATH_GROQ_MODEL":""}
        with patch.dict("os.environ", opts), patch("provider._request", side_effect=AssertionError("Unexpected outbound request")):
            health = self.client.get("/api/health")
            self.assertEqual(health.status_code, 200)
            self.assertFalse(health.json()["provider_configured"])
            self.assertFalse(health.json()["trained_career_model"])
            h, expected = finish([AGENTIC, TEAM])
            for i in range(len(h) + 1):
                api = self.client.post("/api/conversation", json={"history":h[:i]})
                self.assertEqual(api.status_code, 200, api.text)
                self.assertEqual(api.headers.get("cache-control"), "no-store")
                self.assertEqual(api.json()["phase"], next_turn(h[:i])["phase"])
            self.assertTrue(api.json()["done"])
            self.assertEqual(api.json()["context"], expected["context"])
            self.assertEqual(api.json()["roadmap"], build_roadmap(expected["context"]))

    def test_optional_interpretation_requires_consent(self):
        body = {"history":[AGENTIC], "text":"help pick a specialty"}
        with patch("provider._request", side_effect=AssertionError("Unexpected outbound request")):
            self.assertEqual(self.client.post("/api/interpret", json=body).status_code, 403)
            with patch.dict("os.environ", {"SKILLPATH_GROQ_API_KEY":"", "SKILLPATH_GROQ_MODEL":""}):
                absent = self.client.post("/api/interpret", json={**body, "consent":True})
                self.assertEqual(absent.status_code, 200)
                self.assertIsNone(absent.json()["choice"])

    def test_bounds_failed_validation_and_isolation(self):
        cases = ({"history":["one"] * 21}, {"history":["x" * 401]}, {"history":["   "]},
                 {"history":[{"answer":"new"}]}, {"history":"interest"})
        for body in cases:
            with self.subTest(kind=type(body["history"]).__name__):
                self.assertIn(self.client.post("/api/conversation", json=body).status_code, (413, 422))
        prior = self.client.post("/api/conversation", json={"history":[AGENTIC, WORKFLOW]})
        fresh = self.client.post("/api/conversation", json={"history":[]})
        self.assertEqual(prior.status_code, 200)
        self.assertEqual(fresh.status_code, 200)
        self.assertFalse(fresh.json()["context"].get("track_id"))
        self.assertFalse(fresh.json()["transcript"])

    def test_page_and_local_assets_load(self):
        html = self.client.get("/")
        self.assertEqual(html.status_code, 200)
        self.assertIn("text/html", html.headers["content-type"])
        parser = PageAssets()
        parser.feed(html.text)
        self.assertTrue(parser.scripts)
        self.assertTrue(parser.styles)
        for url in parser.scripts + parser.styles:
            if urlsplit(url).netloc:
                continue
            asset = self.client.get(url)
            self.assertEqual(asset.status_code, 200, url)
            self.assertGreater(len(asset.content), 0)
            self.assertNotIn("text/html", asset.headers["content-type"], url)


if __name__ == "__main__":
    unittest.main()
