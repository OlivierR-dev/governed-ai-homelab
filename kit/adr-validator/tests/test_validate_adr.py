"""Tests for kit/adr-validator/validate_adr.py (standard library unittest)."""

import datetime as dt
import io
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT))

import validate_adr  # noqa: E402

EXAMPLES = KIT / "examples"
BROKEN = KIT / "tests" / "fixtures" / "broken"
NOW = dt.datetime(2026, 6, 1, 12, 0, tzinfo=dt.timezone.utc)

VALID = """\
+++
id = "ADR-0001"
title = "A valid record"
status = "accepted"
date = 2026-05-01
rationale = "recorded"

[[verification]]
command = "cat VERSION"
read_only = true
observed = "1"
observed_at = 2026-05-02T10:00:00+00:00
+++

## Rationale

Because.
"""


def rules(findings):
    return {f.rule for f in findings}


class CorpusTest(unittest.TestCase):
    """Write records to a temporary directory, validate them, return the rules hit."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name, text):
        path = self.dir / name
        path.write_text(textwrap.dedent(text), encoding="utf-8")
        return path

    def check(self, *records):
        files = [self.write(name, text) for name, text in records]
        return rules(validate_adr.validate(files, now=NOW))

    def check_one(self, text, name="ADR-0001-a-record.md"):
        return self.check((name, text))


class ShippedCorpora(unittest.TestCase):
    def test_examples_are_valid(self):
        files, errors = validate_adr.collect([str(EXAMPLES)])
        self.assertEqual(errors, [])
        self.assertGreaterEqual(len(files), 5)
        self.assertEqual(validate_adr.validate(files), [])

    def test_negative_probe_hits_every_planted_defect(self):
        files, _ = validate_adr.collect([str(BROKEN)])
        found = rules(validate_adr.validate(files, now=NOW))
        expected = {
            "verification-missing",    # ADR-0101
            "rationale-invented",      # ADR-0102
            "superseded-by-unknown",   # ADR-0103
            "verification-read-only",  # ADR-0104
            "verification-timestamp",  # ADR-0104
            "unknown-key",             # ADR-0105
            "missing-key",             # ADR-0105
        }
        self.assertEqual(found, expected)

    def test_every_probe_file_is_rejected_on_its_own(self):
        for path in sorted(BROKEN.glob("ADR-*.md")):
            with self.subTest(path.name):
                self.assertNotEqual(validate_adr.validate([path], now=NOW), [])


class RecordRules(CorpusTest):
    def test_valid_record_passes(self):
        self.assertEqual(self.check_one(VALID), set())

    def test_accepted_without_verification(self):
        text = VALID.split("[[verification]]")[0] + "+++\n\n## Rationale\n\nBecause.\n"
        self.assertEqual(self.check_one(text), {"verification-missing"})

    def test_proposed_without_verification_is_fine(self):
        text = VALID.split("[[verification]]")[0].replace('"accepted"', '"proposed"') + "+++\n\n## Rationale\n\nx\n"
        self.assertEqual(self.check_one(text), set())

    def test_unknown_status(self):
        self.assertEqual(self.check_one(VALID.replace('"accepted"', '"done"')), {"status"})

    def test_unknown_key_and_missing_key(self):
        self.assertEqual(self.check_one(VALID.replace("status =", "staus =")),
                         {"unknown-key", "missing-key"})

    def test_bad_type(self):
        self.assertEqual(self.check_one(VALID.replace("date = 2026-05-01", 'date = "2026-05-01"')), {"bad-type"})

    def test_decision_date_must_be_a_plain_date(self):
        text = VALID.replace("date = 2026-05-01", "date = 2026-05-01T00:00:00+00:00")
        self.assertIn("bad-type", self.check_one(text))

    def test_future_decision_date(self):
        text = VALID.replace("date = 2026-05-01", "date = 2026-07-01")
        self.assertEqual(self.check_one(text), {"date", "verification-before-decision"})

    def test_id_format_and_file_name(self):
        self.assertEqual(self.check_one(VALID.replace('"ADR-0001"', '"ADR-1"')), {"id-format"})
        self.assertEqual(self.check_one(VALID, name="ADR-0002-other.md"), {"id-file-name"})
        self.assertEqual(self.check_one(VALID, name="ADR-0001_Bad Name.md"), {"file-name"})

    def test_front_matter_problems(self):
        self.assertEqual(self.check_one("# no front matter\n"), {"front-matter"})
        self.assertEqual(self.check_one('+++\nid = "ADR-0001"\n'), {"front-matter"})
        self.assertEqual(self.check_one("+++\nid = = 1\n+++\n"), {"front-matter"})

    def test_rationale_recorded_needs_a_section(self):
        text = VALID.replace("## Rationale\n\nBecause.\n", "## Context\n\nx\n")
        self.assertEqual(self.check_one(text), {"rationale-missing"})

    def test_rationale_recorded_with_empty_section(self):
        text = VALID.replace("Because.\n", "\n## Consequences\n\nx\n")
        self.assertEqual(self.check_one(text), {"rationale-missing"})

    def test_rationale_lost_without_section_passes(self):
        text = VALID.replace('"recorded"', '"lost"').replace("## Rationale\n\nBecause.\n", "## Context\n\nx\n")
        self.assertEqual(self.check_one(text), set())

    def test_rationale_lost_with_section_is_invented(self):
        self.assertEqual(self.check_one(VALID.replace('"recorded"', '"lost"')), {"rationale-invented"})

    def test_unknown_rationale_value(self):
        self.assertEqual(self.check_one(VALID.replace('"recorded"', '"guessed"')), {"rationale"})


class VerificationRules(CorpusTest):
    def test_write_command(self):
        self.assertEqual(self.check_one(VALID.replace("read_only = true", "read_only = false")),
                         {"verification-read-only"})

    def test_missing_field(self):
        self.assertEqual(self.check_one(VALID.replace('observed = "1"\n', "")), {"missing-key"})

    def test_unknown_field(self):
        self.assertEqual(self.check_one(VALID.replace('observed = "1"', 'observed = "1"\nby = "me"')),
                         {"unknown-key"})

    def test_empty_output(self):
        self.assertEqual(self.check_one(VALID.replace('observed = "1"', 'observed = "  "')),
                         {"verification-empty"})

    def test_naive_timestamp(self):
        self.assertEqual(self.check_one(VALID.replace("T10:00:00+00:00", "T10:00:00")),
                         {"verification-timestamp"})

    def test_date_only_timestamp(self):
        self.assertEqual(self.check_one(VALID.replace("2026-05-02T10:00:00+00:00", "2026-05-02")), {"bad-type"})

    def test_future_timestamp(self):
        self.assertEqual(self.check_one(VALID.replace("2026-05-02T10", "2026-06-02T10")),
                         {"verification-future"})

    def test_evidence_older_than_the_decision(self):
        self.assertEqual(self.check_one(VALID.replace("2026-05-02T10", "2026-04-30T10")),
                         {"verification-before-decision"})

    def test_verification_must_be_tables(self):
        text = VALID.split("[[verification]]")[0] + 'verification = ["trust me"]\n+++\n\n## Rationale\n\nx\n'
        self.assertEqual(self.check_one(text), {"bad-type"})


class SupersessionRules(CorpusTest):
    OLD = VALID.replace('"accepted"', '"superseded"\nsuperseded_by = "ADR-0002"')
    NEW = VALID.replace('"ADR-0001"', '"ADR-0002"').replace('"accepted"', '"accepted"\nsupersedes = ["ADR-0001"]')

    def test_consistent_pair_passes(self):
        self.assertEqual(self.check(("ADR-0001-old.md", self.OLD), ("ADR-0002-new.md", self.NEW)), set())

    def test_successor_missing_from_corpus(self):
        self.assertEqual(self.check(("ADR-0001-old.md", self.OLD)), {"superseded-by-unknown"})

    def test_successor_does_not_list_it(self):
        new = self.NEW.replace('\nsupersedes = ["ADR-0001"]', "")
        self.assertEqual(self.check(("ADR-0001-old.md", self.OLD), ("ADR-0002-new.md", new)),
                         {"supersession-mismatch"})

    def test_superseded_record_still_marked_accepted(self):
        self.assertEqual(self.check(("ADR-0001-old.md", VALID), ("ADR-0002-new.md", self.NEW)),
                         {"supersession-mismatch"})

    def test_supersedes_unknown_record(self):
        self.assertEqual(self.check(("ADR-0002-new.md", self.NEW)), {"supersedes-unknown"})

    def test_superseded_without_successor(self):
        old = self.OLD.replace('\nsuperseded_by = "ADR-0002"', "")
        self.assertEqual(self.check(("ADR-0001-old.md", old)), {"superseded-by-missing"})

    def test_successor_on_a_live_record(self):
        text = VALID.replace('"accepted"', '"accepted"\nsuperseded_by = "ADR-0002"')
        self.assertIn("superseded-by-status",
                      self.check(("ADR-0001-old.md", text), ("ADR-0002-new.md", self.NEW)))

    def test_duplicate_id(self):
        self.assertEqual(self.check(("ADR-0001-a.md", VALID), ("ADR-0001-b.md", VALID)), {"duplicate-id"})


class CommandLine(CorpusTest):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = validate_adr.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_valid_corpus_exits_0(self):
        code, out, _ = self.run_main(str(EXAMPLES))
        self.assertEqual(code, 0)
        self.assertIn("0 finding(s)", out)

    def test_broken_corpus_exits_1(self):
        code, out, _ = self.run_main(str(BROKEN))
        self.assertEqual(code, 1)
        self.assertIn("[verification-missing]", out)

    def test_empty_corpus_exits_2(self):
        code, _, err = self.run_main(str(self.dir))
        self.assertEqual(code, 2)
        self.assertIn("empty corpus", err)

    def test_missing_path_exits_2(self):
        code, _, err = self.run_main(str(self.dir / "nowhere"))
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

    def test_non_adr_files_in_a_directory_are_ignored(self):
        self.write("README.md", "# not a record\n")
        self.write("ADR-0001-a-record.md", VALID)
        code, out, _ = self.run_main(str(self.dir))
        self.assertEqual(code, 0)
        self.assertIn("1 record(s)", out)


if __name__ == "__main__":
    unittest.main()
