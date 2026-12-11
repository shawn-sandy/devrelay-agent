import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

skill = Path(__file__).resolve().parents[1] / "plugins/devrelay/skills/repository-security/scripts/audit.py"
spec = importlib.util.spec_from_file_location("audit", skill)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditTests(unittest.TestCase):
    def test_invalid(self):
        with patch.object(sys, "argv", ["audit", "owner/.."]), patch.object(audit, "get") as get, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                audit.main()
            get.assert_not_called()

    def test_wrong_repo(self):
        with patch.object(sys, "argv", ["audit", "owner/repo"]), patch.object(audit, "get", return_value={"status": "verified", "data": {"full_name": "other/repo", "default_branch": "main"}}) as get, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(audit.main(), 2)
            self.assertEqual(get.call_count, 1)

    def test_get_only_and_redaction(self):
        with patch.object(audit.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "SECRET", "HTTP 403 SECRET")) as run:
            self.assertEqual(audit.get("repos/a/b"), {"status": "unknown", "reason": "HTTP 403"})
            self.assertIn("GET", run.call_args.args[0])

    def test_sample(self):
        result = audit.sample({"status": "verified", "data": [{"secret": "DO_NOT_PRINT"}]})
        self.assertEqual(result["open_alert_sample_count"], 1)
        self.assertNotIn("DO_NOT_PRINT", str(result))
        self.assertFalse(audit.sample({"status": "verified", "data": [{}]*100})["complete"])

    def test_unknown(self):
        self.assertEqual(audit.sample({"status": "unknown", "reason": "HTTP 404"})["status"], "unknown")

    def test_full_audit(self):
        calls = []
        def fake(path):
            calls.append(path)
            if path == "repos/owner/repo":
                return {"status": "verified", "data": {"full_name": "owner/repo", "default_branch": "release/main"}}
            if "alerts" in path:
                return {"status": "verified", "data": [{"secret": "DO_NOT_PRINT"}]}
            if "rulesets" in path:
                return {"status": "verified", "data": []}
            return {"status": "unknown", "reason": "HTTP 403"}
        with patch.object(sys, "argv", ["audit", "owner/repo"]), patch.object(audit, "get", side_effect=fake), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(audit.main(), 0)
            self.assertNotIn("DO_NOT_PRINT", out.getvalue())
            self.assertFalse(any("secret-scanning/alerts" in p for p in calls))
            self.assertTrue(any("release%2Fmain" in p for p in calls))
            self.assertEqual(json.loads(out.getvalue())["checks"]["workflow_token"]["status"], "unknown")

if __name__ == "__main__":
    unittest.main()
