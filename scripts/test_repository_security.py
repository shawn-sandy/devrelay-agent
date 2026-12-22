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

    def audit_with(self, responses):
        """Run the audit with `responses` mapping a path fragment to data; everything else is denied."""
        calls = []
        def fake(path):
            calls.append(path)
            if path == "repos/owner/repo":
                return {"status": "verified", "data": {"full_name": "owner/repo", "default_branch": "release/main"}}
            for fragment, data in responses.items():
                if fragment in path:
                    return {"status": "verified", "data": data}
            return {"status": "unknown", "reason": "HTTP 403"}
        with patch.object(sys, "argv", ["audit", "owner/repo"]), patch.object(audit, "get", side_effect=fake), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(audit.main(), 0)
        return json.loads(out.getvalue())["checks"], calls

    def test_account_reports_login_only(self):
        checks, calls = self.audit_with({"user": {"login": "octo", "email": "DO_NOT_PRINT"}})
        self.assertIn("user", calls)
        self.assertEqual(checks["account"], {"status": "verified", "observed": {"login": "octo"}})

    def test_effective_branch_rules(self):
        rule = {"type": "required_status_checks", "ruleset_id": 7, "parameters": {"required_status_checks": [{"context": "validate"}]}}
        checks, calls = self.audit_with({"/rules/branches/release%2Fmain": [rule]})
        self.assertEqual(checks["default_branch_rules"]["sample"], [rule])
        self.assertTrue(checks["default_branch_rules"]["complete"])

    def test_recent_runs_leave_out_pull_requests(self):
        # A fork's branch can share the default branch's name, so its runs match the branch filter.
        runs = [{"name": "CI", "event": e, "conclusion": c, "display_title": "DO_NOT_PRINT"}
                for e, c in (("pull_request", "success"), ("pull_request_target", "success"), ("push", "failure"))]
        checks, calls = self.audit_with({"/actions/runs?branch=release%2Fmain": {"workflow_runs": runs}})
        self.assertEqual(checks["recent_runs"]["sample"], [{"name": "CI", "event": "push", "conclusion": "failure"}])

    def test_code_scanning_analyses_for_default_branch(self):
        analysis = {"commit_sha": "abc", "created_at": "2026-12-01T00:00:00Z", "error": ""}
        checks, calls = self.audit_with({"/code-scanning/analyses?ref=refs%2Fheads%2Frelease%2Fmain": [{**analysis, "url": "x"}]})
        self.assertEqual(checks["code_scanning_analyses"]["sample"], [analysis])

    def test_denied_or_malformed_lists_are_unknown(self):
        names = ("rulesets", "default_branch_rules", "recent_runs", "code_scanning_analyses")
        denied, _ = self.audit_with({})
        malformed, _ = self.audit_with({"rules": {}, "actions/runs": [], "analyses": {}})
        for name in names:
            with self.subTest(name=name):
                self.assertEqual(denied[name], {"status": "unknown", "reason": "HTTP 403"})
                self.assertEqual(malformed[name]["status"], "unknown")
                self.assertNotIn("sample", malformed[name])

    def test_full_page_is_incomplete(self):
        checks, _ = self.audit_with({"/rules/branches/": [{"type": "deletion"}] * 100})
        self.assertFalse(checks["default_branch_rules"]["complete"])

if __name__ == "__main__":
    unittest.main()
