"""Offline API and web integration checks.

Run from the source root: python -m unittest discover -s tests -v
Every test uses an isolated SQLite database and a disabled external model server.
"""
import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('script', 'img'):
            src = attrs.get('src')
        elif tag == 'link' and attrs.get('rel') in ('icon', 'stylesheet'):
            src = attrs.get('href')
        else:
            return
        if src and not urlsplit(src).netloc and not urlsplit(src).scheme:
            self.urls.add(src)


class ApiIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        bank = json.loads((ROOT/'data'/'curriculum.json').read_text(encoding='utf-8'))
        cls.bank = {q['id']: q for q in bank['questions']}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, {
            'SKILLPATH_DB_PATH': str(Path(tmp.name)/'test.sqlite3'),
            'SKILLPATH_LOCAL_LLM': '0',
            'SKILLPATH_SECURE_COOKIE': '0',
        })
        env.start()
        self.addCleanup(env.stop)
        from app.main import app
        self.app = app
        self.client = self.fresh_client()

    def fresh_client(self):
        client = TestClient(self.app)
        client.__enter__()
        self.addCleanup(client.__exit__, None, None, None)
        return client

    def ok(self, response):
        self.assertEqual(response.status_code, 200, response.text[:750])
        return response.json()

    def start(self, client=None):
        return self.ok((client or self.client).post('/api/session', json={}))

    def dash(self, client=None):
        return self.ok((client or self.client).get('/api/dashboard'))

    def issue(self, skill=None):
        return self.ok(self.client.get('/api/next', params={'skill_id': skill} if skill else {}))

    def payload(self, q, right=True):
        correct = self.bank[q['id']]['correct_choice']
        return {'question_id': q['id'], 'issuance_id': q['issuance_id'],
                'choice': correct if right else (correct+1) % len(q['choices'])}

    def grade(self, q, right=True):
        return self.ok(self.client.post('/api/answer', json=self.payload(q, right)))

    def test_health_and_model_provenance(self):
        h = self.ok(self.client.get('/api/health'))
        self.assertEqual(h['status'], 'ok')
        self.assertFalse(h['tutor']['configured'])
        m = self.ok(self.client.get('/api/model'))
        self.assertEqual(h['model']['id'], m['id'])
        self.assertTrue(m['source']['url'].startswith('https://'))
        self.assertIn('ASSISTments', m['source']['name'])
        self.assertEqual(m['evaluation_status'], 'held_out_learners')
        self.assertGreater(m['train_learners'], 0)
        self.assertGreater(m['test_attempts'], 0)
        for name in ('bkt', 'baseline'):
            self.assertGreaterEqual(m['metrics'][name]['log_loss'], 0)
            self.assertLessEqual(m['metrics'][name]['brier'], 1)

    def test_routes_require_learner(self):
        for path in ('/api/dashboard', '/api/next', '/api/skills/arithmetic'):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 401)
        for path, payload in [('/api/answer', {'question_id': 'sample', 'choice': 0}),
                              ('/api/tutor', {'question_id': 'sample', 'mode': 'hint'})]:
            with self.subTest(path=path):
                self.assertEqual(self.client.post(path, json=payload).status_code, 401)

    def test_bootstrap_session_dashboard(self):
        res = self.client.post('/api/session', json={})
        session = self.ok(res)
        self.assertIn('httponly', res.headers['set-cookie'].lower())
        self.assertEqual(session, self.start())
        d = self.dash()
        self.assertEqual(d['learner']['id'], session['learner_id'])
        self.assertEqual(d['stats'], {'attempts': 0, 'correct': 0, 'streak': 0})
        self.assertEqual(d['recent'], [])
        self.assertTrue(d['recommended']['reason'])
        self.assertEqual(d['recommended']['skill_id'], 'arithmetic')
        self.assertEqual({s['id'] for s in d['skills']},
                         {'arithmetic','fractions','decimals','percentages','algebra','geometry'})
        for s in d['skills']:
            self.assertLessEqual(0, s['mastery'])
            self.assertLessEqual(s['mastery'], 1)
            self.assertEqual(s['attempts'], 0)

    def test_question_projection_and_lesson(self):
        self.start()
        q = self.issue()
        for key in ('id', 'skill_id', 'choices', 'prompt', 'lesson', 'kind', 'difficulty', 'title', 'issuance_id'):
            self.assertTrue(q.get(key), key)
        for key in ('correct_choice', 'explanation', 'solution', 'answer', 'answer_key'):
            self.assertNotIn(key, q)
        self.assertGreaterEqual(len(set(q['choices'])), 2)
        self.assertEqual(self.issue(), q, 'Reloading an unanswered exercise must reuse the ticket.')
        s = self.ok(self.client.get('/api/skills/' + q['skill_id']))
        self.assertEqual(q['lesson'], s['lesson'])

    def test_model_transitions_and_history(self):
        self.start()
        q = self.issue()
        first = self.grade(q)
        self.assertIs(first['correct'], True)
        self.assertLess(first['mastery_before'], first['mastery_after'])
        self.assertEqual(first['correct_choice'], self.bank[q['id']]['correct_choice'])
        self.assertTrue(first['explanation'])
        self.assertEqual(self.dash()['stats']['streak'], 1)
        q2 = self.issue(q['skill_id'])
        self.assertNotEqual(q2['id'], q['id'])
        second = self.grade(q2, False)
        self.assertIs(second['correct'], False)
        self.assertAlmostEqual(first['mastery_after'], second['mastery_before'])
        self.assertLess(second['mastery_after'], second['mastery_before'])
        d = self.dash()
        self.assertEqual(d['stats'], {'attempts': 2, 'correct': 1, 'streak': 0})
        self.assertEqual([r['question_id'] for r in d['recent']], [q2['id'], q['id']])
        s = next(s for s in d['skills'] if s['id'] == q['skill_id'])
        self.assertAlmostEqual(s['mastery'], second['mastery_after'])
        self.assertEqual(second['next_recommendation'], d['recommended'])

    def test_retry_is_idempotent_even_for_parallel_submissions(self):
        self.start()
        q = self.issue()
        data = self.payload(q)
        # Independent HTTP clients mimic a browser repeating a request while its first is still in flight.
        peers = [self.fresh_client() for _ in range(3)]
        for client in peers:
            client.cookies.update(self.client.cookies)
        with ThreadPoolExecutor(max_workers=len(peers)) as pool:
            results = list(pool.map(lambda c: self.ok(c.post('/api/answer', json=data)), peers))
        self.assertEqual(results, [results[0]] * len(results))
        conflict = self.client.post('/api/answer', json=self.payload(q, False))
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(self.dash()['stats']['attempts'], 1)

    def test_stale_retry_does_not_grade_a_reissued_question(self):
        self.start()
        first = self.issue('arithmetic')
        self.grade(first)
        count = sum(q['skill_id'] == 'arithmetic' for q in self.bank.values())
        for _ in range(count * 3):
            q = self.issue('arithmetic')
            if q['id'] == first['id']:
                break
            self.grade(q)
        else:
            self.fail('A finite question bank should revisit practiced questions.')
        self.assertNotEqual(first['issuance_id'], q['issuance_id'])
        attempts = self.dash()['stats']['attempts']
        self.grade(first)  # a delayed retry for the old attempt
        self.assertEqual(self.dash()['stats']['attempts'], attempts)
        self.assertEqual(q['issuance_id'], self.issue('arithmetic')['issuance_id'])
        self.grade(q, False)
        self.assertEqual(self.dash()['stats']['attempts'], attempts + 1)

    def test_names_are_optional_and_never_used_as_account_credentials(self):
        session = self.ok(self.client.post('/api/session', json={'name': 'Test Alias'}))
        self.assertNotEqual(session['name'], 'Test Alias')
        self.assertNotEqual(session['name'], session['learner_id'])
        self.assertNotIn('Test Alias', self.client.get('/api/dashboard').text)
        self.assertIn('no-store', self.client.get('/api/dashboard').headers['cache-control'])

    def test_prerequisite_recommendation_uses_repeated_evidence(self):
        self.start()
        d = self.dash()
        self.assertTrue(any(not s['ready'] for s in d['skills']))
        self.grade(self.issue('arithmetic'))
        d = self.dash()
        self.assertTrue(all(not s['ready'] for s in d['skills'] if 'arithmetic' in s['prerequisites']))
        self.grade(self.issue('arithmetic'))
        d = self.dash()
        self.assertTrue(any(s['ready'] and 'arithmetic' in s['prerequisites'] for s in d['skills']))
        recommended = next(s for s in d['skills'] if s['id'] == d['recommended']['skill_id'])
        self.assertTrue(recommended['ready'])
        self.assertNotEqual(recommended['id'], 'arithmetic')

    def test_unissued_questions_and_other_learners_are_isolated(self):
        a = self.start()
        q = self.issue()
        other = self.fresh_client()
        b = self.start(other)
        self.assertNotEqual(a['learner_id'], b['learner_id'])
        self.assertEqual(other.post('/api/answer', json=self.payload(q)).status_code, 409)
        self.assertEqual(other.post('/api/tutor', json={'question_id': q['id'], 'mode': 'hint'}).status_code, 409)
        self.grade(q)
        self.assertEqual(self.dash(other)['recent'], [])
        self.assertEqual(self.dash(other)['stats']['attempts'], 0)

    def test_persistence_and_erasure(self):
        session = self.start()
        self.grade(self.issue())
        self.assertTrue(Path(os.environ['SKILLPATH_DB_PATH']).is_file())
        other = self.fresh_client()  # new client and application lifespan with the same stored credential
        other.cookies.update(self.client.cookies)
        d = self.dash(other)
        self.assertEqual(d['learner']['id'], session['learner_id'])
        self.assertEqual(d['stats']['attempts'], 1)
        self.ok(other.delete('/api/session'))
        self.assertEqual(self.client.get('/api/dashboard').status_code, 401)
        self.assertNotEqual(self.start()['learner_id'], session['learner_id'])
        self.assertEqual(self.dash()['stats']['attempts'], 0)

    def test_curated_tutor_before_and_after_grading(self):
        self.start()
        q = self.issue()
        payload = {'question_id': q['id'], 'mode': 'hint'}
        hint = self.ok(self.client.post('/api/tutor', json=payload))
        self.assertEqual(hint, {'source': 'curated', 'text': self.bank[q['id']]['hint']})
        payload['mode'] = 'explain'
        self.assertEqual(self.client.post('/api/tutor', json=payload).status_code, 409)
        self.grade(q, False)
        after = self.ok(self.client.post('/api/tutor', json=payload))
        self.assertEqual(after, {'source': 'curated', 'text': self.bank[q['id']]['explanation']})

    def test_invalid_requests_leave_progress_unchanged(self):
        self.start()
        q = self.issue()
        for choice in (-1, len(q['choices']), True, '0'):
            with self.subTest(choice=choice):
                self.assertEqual(self.client.post('/api/answer', json={**self.payload(q), 'choice': choice}).status_code, 422)
        self.assertEqual(self.client.get('/api/next', params={'skill_id': 'not-a-skill'}).status_code, 404)
        self.assertEqual(self.client.get('/api/skills/not-a-skill').status_code, 404)
        self.assertEqual(self.client.post('/api/tutor', json={'question_id': q['id'], 'mode': 'bad'}).status_code, 422)
        self.assertEqual(self.dash()['stats']['attempts'], 0)

    def test_frontend_entry_and_local_assets_are_served(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.headers['content-type'].startswith('text/html'))
        self.assertIn('SkillPath', r.text)
        assets = Assets()
        assets.feed(r.text)
        self.assertTrue(assets.urls)
        for url in sorted(assets.urls):
            with self.subTest(url=url):
                asset = self.client.get(url)
                self.assertEqual(asset.status_code, 200)
                self.assertTrue(asset.content)
                self.assertFalse(asset.headers['content-type'].startswith('text/html'))
        missing = self.client.get('/api/no-such-endpoint')
        self.assertEqual(missing.status_code, 404)
        self.assertTrue(missing.headers['content-type'].startswith('application/json'))


if __name__ == '__main__':
    unittest.main()
