import datetime
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/devrelay/hooks"))
spec = importlib.util.spec_from_file_location("completion", ROOT / "plugins/devrelay/hooks/completion.py")
completion = importlib.util.module_from_spec(spec)
spec.loader.exec_module(completion)


class UpdatedDate(unittest.TestCase):
    def write(self, front):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "record.md"
            text = f"---\n{front}---\n\nupdated: in the body\n"
            self.assertTrue(completion.set_front({"text": text, "path": path}, "done"))
            return path.read_text(encoding="utf-8")

    def test_status_change_refreshes_updated(self):
        today = datetime.date.today().isoformat()
        self.assertEqual(self.write("status: approved\nupdated: 2026-01-02\n"),
                         f"---\nstatus: done\nupdated: {today}\n---\n\nupdated: in the body\n")

    def test_comment_on_updated_line_is_kept(self):
        today = datetime.date.today().isoformat()
        self.assertEqual(self.write("status: approved\nupdated: 2026-01-02   # set on every change\n"),
                         f"---\nstatus: done\nupdated: {today}   # set on every change\n---\n\nupdated: in the body\n")

    def test_older_record_gains_no_date(self):
        self.assertEqual(self.write("status: approved\n"), "---\nstatus: done\n---\n\nupdated: in the body\n")


if __name__ == "__main__":
    unittest.main()
