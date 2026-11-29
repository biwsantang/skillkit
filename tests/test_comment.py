import io
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

ACTION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import comment


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeApi:
    """Records calls and replays canned comment lists."""

    def __init__(self, existing=None, error=None):
        self.existing = existing or []
        self.error = error
        self.calls = []

    def __call__(self, request, timeout=None):
        if self.error:
            raise self.error
        body = json.loads(request.data) if request.data else None
        self.calls.append((request.get_method(), request.full_url, body))
        payload = self.existing if request.get_method() == "GET" else {"id": 1}
        return Response(json.dumps(payload).encode())


FAIL = {
    "status": "FAIL",
    "passed": 3,
    "failed": 2,
    "warnings": 1,
    "findings": ["rule-a plugins/x: bad `name`", "rule-b plugins/y: worse"],
}
PASS = {"status": "PASS", "passed": 4, "failed": 0, "warnings": 0, "findings": []}


class BodyTests(unittest.TestCase):
    def test_pass_has_counts_and_no_findings(self):
        body = comment.build_body(PASS, "https://example.test/run")
        self.assertTrue(body.startswith(comment.MARKER))
        self.assertIn("✅ Marketplace validation passed", body)
        self.assertIn("| Passed skills | 4 |", body)
        self.assertNotIn("Blocking findings", body)
        self.assertIn("[Open validation run](https://example.test/run)", body)

    def test_fail_lists_escaped_findings_and_truncates(self):
        many = dict(FAIL, findings=[f"rule {i}" for i in range(8)])
        body = comment.build_body(many)
        self.assertIn("❌ Marketplace validation failed", body)
        self.assertIn("… and 3 more in the job log.", body)
        self.assertIn("bad \\`name\\`", comment.build_body(FAIL))
        self.assertNotIn("Open validation run", body)

    def test_error_without_findings_shows_detail_and_unknown_counts(self):
        body = comment.build_body(
            {
                "status": "ERROR",
                "passed": None,
                "failed": None,
                "warnings": None,
                "findings": [],
                "detail": "boom",
            }
        )
        self.assertIn("could not complete", body)
        self.assertIn("| Failed checks | — |", body)
        self.assertIn("- boom", body)


class PublishTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def env(self, head="o/r", base="o/r", event="pull_request", token="t"):
        path = Path(self.dir.name) / f"event-{head.replace('/', '_')}-{event}.json"
        path.write_text(
            json.dumps(
                {
                    "pull_request": {"number": 7, "head": {"repo": {"full_name": head}}},
                    "repository": {"full_name": base},
                }
            )
        )
        return {
            "MARKETPLACE_COMMENT_TOKEN": token,
            "GITHUB_EVENT_NAME": event,
            "GITHUB_EVENT_PATH": str(path),
        }

    def test_creates_when_no_existing_comment(self):
        api = FakeApi()
        out = comment.publish("body", self.env(), api)
        self.assertEqual(out, "created the validation comment")
        self.assertEqual([c[0] for c in api.calls], ["GET", "POST"])
        self.assertIn("/repos/o/r/issues/7/comments", api.calls[1][1])

    def test_updates_the_marked_bot_comment_only(self):
        other = {"id": 5, "user": {"type": "User"}, "body": comment.MARKER}
        mine = {"id": 9, "user": {"type": "Bot"}, "body": comment.MARKER + " old"}
        api = FakeApi([other, mine])
        out = comment.publish("new", self.env(), api)
        self.assertEqual(out, "updated the validation comment")
        method, url, body = api.calls[-1]
        self.assertEqual(method, "PATCH")
        self.assertTrue(url.endswith("/issues/comments/9"))
        self.assertEqual(body, {"body": "new"})

    def test_skips_without_calling_the_api(self):
        cases = {
            "no token": self.env(token=""),
            "fork": self.env(head="fork/r"),
            "wrong event": self.env(event="pull_request_target"),
            "no event": {"MARKETPLACE_COMMENT_TOKEN": "t"},
        }
        for name, env in cases.items():
            with self.subTest(name):
                api = FakeApi()
                self.assertTrue(comment.publish("b", env, api).startswith("skipped the PR comment"))
                self.assertEqual(api.calls, [])

    def test_api_errors_never_raise(self):
        forbidden = urllib.error.HTTPError("u", 403, "Forbidden", {}, None)
        self.addCleanup(forbidden.close)
        self.assertIn("HTTP 403", comment.publish("b", self.env(), FakeApi(error=forbidden)))
        self.assertIn(
            "skipped",
            comment.publish("b", self.env(), FakeApi(error=urllib.error.URLError("down"))),
        )


if __name__ == "__main__":
    unittest.main()
