"""Tests for kit/collector-agent/check_collect_report.py (standard library unittest)."""

import io
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT))

import check_collect_report as ccr  # noqa: E402

EXAMPLE = KIT / "examples" / "report.md"
PROBE = KIT / "tests" / "fixtures" / "bad-report.md"

ITEM = """\
## Disk usage

**Source:** `df -h /srv`

```
/dev/sdb1  100G  91G  9G  92% /srv
```

**Location:** output of the command, 2026-05-03T09:00+02:00
"""
GOOD = ITEM + "\n## Not found / limits\n\nNone.\n"


def rules(report):
    return {f.rule for f in ccr.check(report)}


class ShippedFiles(unittest.TestCase):
    def test_example_follows_the_format(self):
        self.assertEqual(ccr.check(EXAMPLE.read_text(encoding="utf-8")), [])

    def test_negative_probe_hits_every_rule(self):
        documented = set(re.findall(r"^  ([a-z-]+) {2,}", ccr.__doc__, re.MULTILINE))
        self.assertEqual(len(documented), 7)
        self.assertEqual(rules(PROBE.read_text(encoding="utf-8")), documented)

    def test_agent_definition_names_the_checked_lines(self):
        text = (KIT / "collector.md").read_text(encoding="utf-8")
        for marker in ("`**Source:**`", "`**Location:**`", f"`## {ccr.LIMITS}`"):
            with self.subTest(marker):
                self.assertIn(marker, text)


class Structure(unittest.TestCase):
    def test_good_report(self):
        self.assertEqual(rules(GOOD), set())

    def test_crlf(self):
        self.assertEqual(rules(GOOD.replace("\n", "\r\n")), set())

    def test_nothing_found_is_a_valid_report(self):
        self.assertEqual(rules("## Not found / limits\n\n`grep -n x f` returned nothing.\n"), set())

    def test_missing_limits(self):
        self.assertEqual(rules(ITEM), {"no-limits"})

    def test_empty_limits(self):
        self.assertEqual(rules(ITEM + "\n## Not found / limits\n\n"), {"no-limits"})

    def test_limits_with_only_a_sample_block(self):
        self.assertEqual(rules(ITEM + "\n## Not found / limits\n\n```\nsample line\n```\n"), set())

    def test_limits_not_last(self):
        self.assertEqual(rules("## Not found / limits\n\nNone.\n\n" + ITEM), {"limits-not-last"})

    def test_source_must_quote_a_command(self):
        self.assertEqual(rules(GOOD.replace("`df -h /srv`", "the disk tool")), {"no-source"})

    def test_missing_source(self):
        self.assertEqual(rules(GOOD.replace("**Source:** `df -h /srv`\n", "")), {"no-source"})

    def test_missing_excerpt(self):
        report = GOOD.replace("```\n/dev/sdb1  100G  91G  9G  92% /srv\n```\n", "The disk is 92% full.\n")
        self.assertEqual(rules(report), {"no-excerpt"})

    def test_empty_code_block_is_no_excerpt(self):
        report = GOOD.replace("/dev/sdb1  100G  91G  9G  92% /srv\n", "\n")
        self.assertEqual(rules(report), {"no-excerpt"})

    def test_missing_location(self):
        report = GOOD.replace("**Location:** output of the command, 2026-05-03T09:00+02:00\n", "")
        self.assertEqual(rules(report), {"no-location"})

    def test_heading_inside_a_code_block_is_text(self):
        report = GOOD.replace("/dev/sdb1  100G  91G  9G  92% /srv\n", "## not a section\n")
        self.assertEqual(rules(report), set())


class Conclusions(unittest.TestCase):
    def test_diagnosis_in_prose(self):
        for phrase in ("The root cause is the disk.", "This means the job failed.",
                       "I recommend a cleanup.", "Most likely a full disk."):
            with self.subTest(phrase):
                self.assertEqual(rules(GOOD.replace("None.", f"None.\n\n{phrase}")), {"conclusion"})

    def test_quoted_logs_may_say_anything(self):
        report = GOOD.replace("/dev/sdb1  100G  91G  9G  92% /srv", "ERROR the root cause is unknown")
        self.assertEqual(rules(report), set())

    def test_phrase_inside_a_command_is_not_a_conclusion(self):
        report = GOOD.replace("`df -h /srv`", "`grep -n 'root cause' notes.md`")
        self.assertEqual(rules(report), set())

    def test_word_boundaries(self):
        self.assertEqual(rules(GOOD.replace("None.", "None. Prefixed lines: tofixture.")), set())


class Masking(unittest.TestCase):
    def test_value_masked_is_fine(self):
        report = GOOD.replace("/dev/sdb1  100G  91G  9G  92% /srv", "API_TOKEN=********\npassword: ****")
        self.assertEqual(rules(report), set())

    def test_key_masked(self):
        for line in ("********=abc", "[REDACTED]: abc", '{"xxxx": "abc"}'):
            with self.subTest(line):
                report = GOOD.replace("/dev/sdb1  100G  91G  9G  92% /srv", line)
                self.assertEqual(rules(report), {"masked-key"})


class CommandLine(unittest.TestCase):
    def run_main(self, *args, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        old, sys.stdin = sys.stdin, io.StringIO(stdin)
        try:
            with redirect_stdout(out), redirect_stderr(err):
                code = ccr.main(list(args))
        finally:
            sys.stdin = old
        return code, out.getvalue(), err.getvalue()

    def test_example_exits_0(self):
        self.assertEqual(self.run_main(str(EXAMPLE))[0], 0)

    def test_probe_exits_1(self):
        self.assertEqual(self.run_main(str(PROBE))[0], 1)

    def test_stdin(self):
        self.assertEqual(self.run_main("-", stdin=GOOD)[0], 0)

    def test_missing_file_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.run_main(str(Path(tmp) / "nowhere.md"))[0], 2)


if __name__ == "__main__":
    unittest.main()
