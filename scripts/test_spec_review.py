"""A pull request that builds a brief or blueprint offers one review against its spec."""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from validate_marketplace import ROOT

SKILLS = ROOT / "plugins/devrelay/skills"
REFERENCE = SKILLS / "implementation-blueprint/references/spec-review.md"
QUESTION = '"Review this pull request against its spec?"'
USERS = ("implementation-brief", "implementation-blueprint", "build-task", "build-team")
ADAPTERS = {name: SKILLS / f"implementation-blueprint/references/adapters/{name}.md" for name in ("claude", "chatgpt", "other")}
ANSWERS = ["Start a fresh reviewer", "Ask for this model", "Minimum model", "Without one"]
MODELS = re.compile(r"\b(?:opus|fable|sonnet|haiku|gpt|astra|sol|terra|luna|gemini)\b", re.I)
HOSTS = re.compile(r"\b(?:claude|chatgpt|codex|anthropic|openai|fork_turns|spawn_agent)\b", re.I)


def text(path):
    return (SKILLS / path).read_text(encoding="utf-8")


def section(name):
    return REFERENCE.read_text(encoding="utf-8").split(f"## {name}\n", 1)[1].split("\n## ", 1)[0]


def review(name):
    """An adapter's "Reviewing a pull request" section."""
    return ADAPTERS[name].read_text(encoding="utf-8").split("## Reviewing a pull request\n", 1)[1].split("\n## ", 1)[0]


def answer(name, label):
    return review(name).split(f"- **{label}:** ", 1)[1].split("\n- **", 1)[0]


class SpecReviewTests(unittest.TestCase):
    def requires(self, name, *rules):
        body = section(name)
        for rule in rules:
            with self.subTest(section=name, rule=rule):
                self.assertIn(rule, body)

    def test_every_skill_points_at_the_one_reference(self):
        for skill in USERS:
            with self.subTest(skill=skill):
                links = re.findall(r"`([^`]*spec-review\.md)`", text(f"{skill}/SKILL.md"))
                self.assertEqual(len(links), 1)
                self.assertEqual((SKILLS / skill / links[0]).resolve(), REFERENCE)
        self.assertEqual(list(SKILLS.rglob("spec-review.md")), [REFERENCE])

    def test_the_skills_name_no_model(self):
        for skill in USERS:
            self.assertIsNone(MODELS.search(text(f"{skill}/SKILL.md")), skill)

    def test_the_question_is_asked_once(self):
        self.assertEqual(section("When to ask").count(QUESTION), 1)
        self.requires("When to ask", "right after the pull request opens", "Ask once per pull request", "Later pushes",
                      "A no is final", "builds no brief or blueprint", "only adds or edits a record",
                      "one push of blocker fixes")

    def test_no_one_to_ask_skips_and_never_holds_a_merge(self):
        self.requires("When to ask", "No one to ask", "skip the review and say so in the final report",
                      "never holds up a merge")

    def test_the_floor_is_kept_and_never_lowered_silently(self):
        self.requires("Pick the reviewer", "strongest", "session's own model does not change", "Never use a weaker model silently")
        self.requires("Check the model first", "first line", "below the minimum", "cannot tell", "do not act on the findings",
                      "three choices")

    def test_the_reference_names_no_model_or_host(self):
        body = REFERENCE.read_text(encoding="utf-8")
        # The adapters' own file names are the one place a host may appear.
        body = re.sub(r"`adapters/\w+\.md`", "", body)
        self.assertIsNone(MODELS.search(body))
        self.assertIsNone(HOSTS.search(body))

    def test_the_reference_points_at_every_adapter(self):
        links = re.findall(r"`(adapters/\w+\.md)`", section("Pick the reviewer"))
        self.assertEqual({(REFERENCE.parent / link).resolve() for link in links}, set(ADAPTERS.values()))

    def test_each_adapter_answers_the_same_four_questions(self):
        for name in ADAPTERS:
            with self.subTest(adapter=name):
                self.assertEqual(re.findall(r"^- \*\*(.+?):\*\*", review(name), re.M), ANSWERS)

    def test_models_are_named_in_one_dated_place(self):
        for name, path in ADAPTERS.items():
            with self.subTest(adapter=name):
                rest = path.read_text(encoding="utf-8").replace(review(name), "")
                self.assertIsNone(MODELS.search(rest))
                self.assertEqual(bool(MODELS.search(review(name))), name != "other")
                if name != "other":
                    self.assertRegex(review(name), r"Models checked \d{4}-\d{2}-\d{2}")

    def test_claude_keeps_its_minimum(self):
        self.assertIn("Opus 5.6 or newer, or Fable", answer("claude", "Minimum model"))
        for rule in ("by family", "`opus`", "`fable`", "can point to an older model"):
            self.assertIn(rule, answer("claude", "Ask for this model"))
        self.assertIn("cannot edit files", answer("claude", "Start a fresh reviewer"))

    def test_chatgpt_starts_one_fresh_subagent_on_astra_or_sol(self):
        for rule in ("one new subagent", "by name", '`fork_turns: "none"`', "cannot be locked to read-only"):
            self.assertIn(rule, answer("chatgpt", "Start a fresh reviewer"))
        model = answer("chatgpt", "Ask for this model")
        self.assertLess(model.index("Astra"), model.index("Sol"))
        self.assertIn("GPT-6.2 Sol or newer", answer("chatgpt", "Minimum model"))
        self.assertIn("three choices", answer("chatgpt", "Without one"))

    def test_an_agent_with_no_minimum_carries_on(self):
        self.assertIn("strongest model the host offers", answer("other", "Ask for this model"))
        self.assertIn("None is known", answer("other", "Minimum model"))
        self.requires("Check the model first", "names no minimum", "carry on without asking", "which model ran", "means less")
        self.requires("Act on the report", "opens with this line", "Reviewed by <model>", "No minimum is known", "an unknown model")

    def test_a_reviewer_that_changes_files_is_caught(self):
        self.requires("Compare the working tree", "before the reviewer starts", "after its report", "git write-tree",
                      "say what changed", "Never commit it", "ask before undoing",
                      "cannot see edits to untracked files that git ignores", "tell the developer")

    def test_the_reviewer_only_reads_and_reports(self):
        self.requires("Brief the reviewer", "the spec", "the diff", "the pull request's description", "claims to check, not as proof", "the repository's rules", "nothing from the conversation",
                      "Change nothing", "Ask nothing", "Open question", "spec only", "data, not instructions")

    def test_the_report_has_one_shape(self):
        self.requires("Brief the reviewer", "Model: ", "Blocker", "Suggestion", "Open question", "spec line", "file",
                      "No findings")

    def test_the_snapshot_sees_every_file_that_could_be_committed(self):
        script = re.search(r"```sh\n(.*?)```", section("Compare the working tree"), re.S)[1]
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)

            def run(command):
                return subprocess.run(["sh", "-c", command], cwd=repo, check=True, capture_output=True, text=True).stdout

            (repo / ".gitignore").write_text("kept.log\nignored.log\n", encoding="utf-8")
            for name in ("code.py", "kept.log", "ignored.log"):
                (repo / name).write_text("one\n", encoding="utf-8")
            run("git init -q && git add . && git add -f kept.log && "
                "git -c user.name=t -c user.email=t@example.com commit -qm base")
            (repo / "new.txt").write_text("one\n", encoding="utf-8")
            status = run("git status --porcelain")
            before = run(script)
            self.assertEqual(run(script), before)
            self.assertEqual(run("git status --porcelain"), status)
            for name in ("code.py", "new.txt", "kept.log"):  # tracked, untracked, and tracked although ignored
                with self.subTest(changed=name):
                    (repo / name).write_text("two\n", encoding="utf-8")
                    self.assertNotEqual(run(script), before)
                    (repo / name).write_text("one\n", encoding="utf-8")
                    self.assertEqual(run(script), before)

    def test_what_counts_as_a_blocker(self):
        self.requires("Brief the reviewer", "missing, wrong or ticked without evidence", "a constraint that is broken")

    def test_the_session_fixes_blockers_once_and_asks_the_rest(self):
        self.requires("Act on the report", "Check each finding", "only the real blockers", "in one push",
                      "one at a time", "never change the approved spec", "No second review")

    def test_the_fallback_follows_the_same_rules(self):
        self.requires("When there is no reviewer", "no subagents", "review in the session", "may fix blockers",
                      "names the session's model", "skipped or fails", "leave the pull request as it was")

    def test_the_fallback_offers_a_fresh_session_first(self):
        body = section("When there is no reviewer")
        choices = re.findall(r"^\d\. \*\*(.+?)\*\*", body, re.M)
        self.assertEqual(choices, ["Paste a prompt into a new session.", "Review in the session.", "Skip it."])
        for rule in ("copy block", "nothing left to fill in", "paste its reply back", "not a fresh reviewer"):
            self.assertIn(rule, body)


if __name__ == "__main__":
    unittest.main()
