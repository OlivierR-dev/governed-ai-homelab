"""Tests for kit/agents-md/check_report.py (standard library unittest)."""

import io
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT))

import check_report  # noqa: E402

EXAMPLES = KIT / "examples"
FIXTURES = KIT / "tests" / "fixtures"

GOOD = """\
## Changes
- `a.py`: one line
- `tests/test_a.py`: its test

## Verification
    $ python -m unittest
    OK

## Not done
Nothing.
"""
DIFF = {"a.py", "tests/test_a.py"}


def rules(report, changed=DIFF):
    return {f.rule for f in check_report.check(report, set(changed))}


class ShippedFiles(unittest.TestCase):
    def test_example_report_is_consistent(self):
        changed = (EXAMPLES / "changed-files.txt").read_text(encoding="utf-8").split()
        report = (EXAMPLES / "report.md").read_text(encoding="utf-8")
        self.assertEqual(rules(report, changed), set())

    def test_negative_probe_hits_every_planted_defect(self):
        changed = (FIXTURES / "bad-changed-files.txt").read_text(encoding="utf-8").split()
        report = (FIXTURES / "bad-report.md").read_text(encoding="utf-8")
        self.assertEqual(rules(report, changed), {
            "unknown-section", "unreported-change", "claimed-not-in-diff",
            "verification-no-command", "not-done-empty",
        })

    def test_agents_md_sample_report_is_valid(self):
        # The sample in AGENTS.md section 6 must pass the checker it documents.
        text = (KIT / "AGENTS.md").read_text(encoding="utf-8")
        sample = re.search(r"```markdown\n(.*?)\n```", text, re.DOTALL).group(1)
        self.assertEqual(rules(sample, {"path/to/file.py", "tests/test_file.py"}), set())


class Sections(unittest.TestCase):
    def test_good_report(self):
        self.assertEqual(rules(GOOD), set())

    def test_crlf_report(self):
        self.assertEqual(rules(GOOD.replace("\n", "\r\n")), set())

    def test_missing_section(self):
        self.assertEqual(rules(GOOD.replace("## Not done\nNothing.\n", "")), {"missing-section"})

    def test_unknown_section(self):
        self.assertEqual(rules(GOOD + "\n## Summary\nDone.\n"), {"unknown-section"})

    def test_heading_inside_a_fence_is_text(self):
        report = GOOD.replace("    $ python -m unittest\n    OK\n",
                              "```\n$ cat notes.md\n## Summary\n```\n")
        self.assertEqual(rules(report), set())

    def test_text_before_the_first_section_is_ignored(self):
        self.assertEqual(rules("Closes #1\n\n" + GOOD), set())

    def test_empty_not_done(self):
        self.assertEqual(rules(GOOD.replace("Nothing.\n", "\n")), {"not-done-empty"})


class DiffAgreement(unittest.TestCase):
    def test_unreported_change(self):
        self.assertEqual(rules(GOOD, DIFF | {"b.py"}), {"unreported-change"})

    def test_claimed_but_not_committed(self):
        self.assertEqual(rules(GOOD, {"a.py"}), {"claimed-not-in-diff"})

    def test_empty_diff(self):
        self.assertIn("empty-diff", rules(GOOD, set()))

    def test_plain_mentions_are_not_claims(self):
        report = GOOD.replace("- `a.py`: one line\n", "- `a.py`: one line, see also `c.py`\n")
        self.assertEqual(rules(report), set())

    def test_star_bullets(self):
        self.assertEqual(rules(GOOD.replace("- `", "* `")), set())


class Verification(unittest.TestCase):
    def test_claim_without_command(self):
        report = GOOD.replace("    $ python -m unittest\n    OK\n", "All tests pass.\n")
        self.assertEqual(rules(report), {"verification-no-command"})

    def test_command_without_output(self):
        report = GOOD.replace("    OK\n", "")
        self.assertEqual(rules(report), {"verification-no-output"})

    def test_command_followed_by_another_command(self):
        report = GOOD.replace("    $ python -m unittest\n", "    $ make\n    $ python -m unittest\n")
        self.assertEqual(rules(report), {"verification-no-output"})

    def test_command_at_the_end_of_a_fence(self):
        report = GOOD.replace("    $ python -m unittest\n    OK\n", "```\n$ git diff --exit-code\n```\n")
        self.assertEqual(rules(report), {"verification-no-output"})

    def test_silent_command_with_exit_code(self):
        report = GOOD.replace("    $ python -m unittest\n    OK\n",
                              "```\n$ git diff --exit-code; echo \"exit $?\"\nexit 0\n```\n")
        self.assertEqual(rules(report), set())


class CommandLine(unittest.TestCase):
    def run_main(self, *args, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        old_stdin, sys.stdin = sys.stdin, io.StringIO(stdin)
        try:
            with redirect_stdout(out), redirect_stderr(err):
                code = check_report.main(list(args))
        finally:
            sys.stdin = old_stdin
        return code, out.getvalue(), err.getvalue()

    def test_example_exits_0_with_stdin(self):
        changed = (EXAMPLES / "changed-files.txt").read_text(encoding="utf-8")
        code, out, _ = self.run_main(str(EXAMPLES / "report.md"), "-", stdin=changed)
        self.assertEqual(code, 0)
        self.assertIn("0 finding(s)", out)

    def test_probe_exits_1(self):
        code, _, _ = self.run_main(str(FIXTURES / "bad-report.md"), str(FIXTURES / "bad-changed-files.txt"))
        self.assertEqual(code, 1)

    def test_unreadable_file_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = self.run_main(str(Path(tmp) / "nowhere.md"), "-")
        self.assertEqual(code, 2)
        self.assertIn("error", err)

    def test_two_stdin_inputs_exit_2(self):
        code, _, _ = self.run_main("-", "-")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
