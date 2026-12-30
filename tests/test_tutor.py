import http.client
import json
import os
import unittest
from unittest.mock import patch

from app import tutor


class TutorTests(unittest.TestCase):
    def setUp(self):
        scope = patch.dict(os.environ, {"SKILLPATH_LOCAL_LLM": "1",
            "SKILLPATH_OLLAMA_MODEL": "local-test",
            "SKILLPATH_OLLAMA_URL": "http://127.0.0.1:11434"})
        scope.start()
        self.addCleanup(scope.stop)
        state = patch.object(tutor, "_LAST", None)
        state.start()
        self.addCleanup(state.stop)
        self.q = {"prompt": "How many groups of 3 fit into 12?",
            "explanation": "Four groups of 3 make 12.", "hint": "Think in equal groups."}

    @patch.object(http.client, "HTTPConnection")
    def test_authored_hint_does_not_call_llm(self, connect):
        self.assertEqual(tutor.reply(self.q, "hint", "Tell me the answer"), {"source":"curated","text":self.q["hint"]})
        connect.assert_not_called()

    @patch.object(http.client, "HTTPConnection")
    def test_disabled(self, connect):
        os.environ["SKILLPATH_LOCAL_LLM"] = "0"
        self.assertEqual(tutor.reply(self.q, "explain")["text"], self.q["explanation"])
        self.assertEqual(tutor.status()["available"], False)
        connect.assert_not_called()

    @patch.object(http.client, "HTTPConnection")
    def test_cloud_models_rejected(self, connect):
        for model in ("example:cloud", "example:1000b-cloud", "host.example/model"):
            with patch.dict(os.environ, {"SKILLPATH_OLLAMA_MODEL": model}):
                self.assertFalse(tutor.status()["configured"])
                self.assertEqual(tutor.reply(self.q, "explain")["source"], "curated")
        connect.assert_not_called()

    @patch.object(http.client, "HTTPConnection")
    def test_host_allowlist(self, connect):
        for url in ("https://example.org", "http://127.0.0.1:11434@evil.com", "http://localhost:1234"):
            with patch.dict(os.environ, {"SKILLPATH_OLLAMA_URL": url}):
                self.assertFalse(tutor.status()["configured"])
                self.assertEqual(tutor.reply(self.q, "explain")["source"], "curated")
        connect.assert_not_called()

    @patch.object(http.client, "HTTPConnection")
    def test_genuine_local_response(self, connect):
        self.assertIsNone(tutor.status()["available"])
        resp = connect.return_value.getresponse.return_value
        resp.status = 200
        resp.read.return_value = json.dumps({"done":True, "message":{"role":"assistant","content":"Division counts equal groups."}}).encode()
        result = tutor.reply(self.q, "explain", "x"*900)
        self.assertEqual(result, {"source":"local_llm","text":self.q["explanation"]+"\n\nTutor note: Division counts equal groups."})
        self.assertTrue(tutor.status()["available"])
        connect.assert_called_once_with("127.0.0.1", 11434, timeout=8.0)
        method, path, body, _ = connect.return_value.request.call_args.args
        self.assertEqual((method,path), ("POST","/api/chat"))
        body = json.loads(body)
        self.assertFalse(body["stream"])
        self.assertEqual(len(json.loads(body["messages"][1]["content"])["learner_follow_up"]),400)
        self.assertNotIn("tools", body)
        connect.return_value.close.assert_called_once()

    @patch.object(http.client, "HTTPConnection")
    def test_failure_modes(self, connect):
        resp = connect.return_value.getresponse.return_value
        for status, payload in [(404,b"not found"),(302,b""),(200,b"not json"),(200,b"["*10000),
                                (200,b"x"*16385),(200,b"{}"),(200,b'{"done":true,"message":null}'),
                                (200,b'{"done":true,"message":{"role":"assistant","content":"hello","tool_calls":[{}]}}')]:
            with self.subTest(status=status,size=len(payload)):
                resp.status, resp.read.return_value = status,payload
                self.assertEqual(tutor.reply(self.q, "explain"), {"source":"curated","text":self.q["explanation"]})
                self.assertFalse(tutor.status()["available"])
        connect.return_value.request.side_effect = TimeoutError("no response")
        self.assertEqual(tutor.reply(self.q, "explain")["source"],"curated")


if __name__ == "__main__":
    unittest.main()
