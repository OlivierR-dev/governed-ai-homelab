"""Tests for kit/label-gate/gate.py and its example workflow (standard library unittest)."""

import copy
import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT))

import gate  # noqa: E402

ELIGIBLE = json.loads((KIT / "examples" / "eligible.json").read_text(encoding="utf-8"))
REFUSED = KIT / "tests" / "fixtures" / "refused"
WORKFLOW = (KIT / "agent-on-label.yml").read_text(encoding="utf-8")


def rules(data):
    return {r.rule for r in gate.decide(data)}


def variant(change):
    data = copy.deepcopy(ELIGIBLE)
    change(data)
    return data


class Fixtures(unittest.TestCase):
    def test_example_is_eligible(self):
        self.assertEqual(gate.decide(ELIGIBLE), [])

    def test_every_refusal_reason_has_a_fixture(self):
        documented = set(re.findall(r"^  ([a-z-]+) {2,}", gate.__doc__, re.MULTILINE))
        self.assertEqual({p.stem for p in REFUSED.glob("*.json")}, documented)

    def test_each_fixture_is_refused_for_its_own_reason_only(self):
        for path in sorted(REFUSED.glob("*.json")):
            with self.subTest(path.stem):
                data = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(rules(data), {path.stem})


class Rules(unittest.TestCase):
    def test_maintain_permission_is_enough(self):
        self.assertEqual(rules(variant(lambda d: d.update(sender_permission="maintain"))), set())

    def test_read_permission(self):
        self.assertEqual(rules(variant(lambda d: d.update(sender_permission="read"))), {"sender-permission"})

    def test_labels_as_plain_strings(self):
        self.assertEqual(rules(variant(lambda d: d["issue"].update(labels=["agent-ok"]))), set())

    def test_every_blocking_label(self):
        for name in gate.BLOCKING_LABELS:
            with self.subTest(name):
                data = variant(lambda d: d["issue"]["labels"].append({"name": name}))
                self.assertEqual(rules(data), {"blocking-label"})

    def test_several_reasons_are_all_reported(self):
        def change(d):
            d["event"]["sender"]["type"] = "Bot"
            d["issue"]["labels"].append({"name": "agent-working"})
        self.assertEqual(rules(variant(change)), {"bot-sender", "locked"})

    def test_missing_sender_type_is_refused(self):
        self.assertEqual(rules(variant(lambda d: d["event"]["sender"].pop("type"))), {"bot-sender"})


class DoneWhen(unittest.TestCase):
    def test_filled_item(self):
        self.assertTrue(gate.has_done_when("## Done when\n\n- [ ] `make test` passes\n"))

    def test_checked_item(self):
        self.assertTrue(gate.has_done_when("## Done when\n* [x] `make test` passes\n"))

    def test_crlf(self):
        self.assertTrue(gate.has_done_when("## Done when\r\n\r\n- [ ] `make test` passes\r\n"))

    def test_empty_items_from_the_template(self):
        self.assertFalse(gate.has_done_when("## Done when\n\n- [ ]\n- [ ]\n"))

    def test_item_inside_a_comment(self):
        self.assertFalse(gate.has_done_when("## Done when\n<!--\n- [ ] `make test` passes\n-->\n"))

    def test_item_under_another_section(self):
        self.assertFalse(gate.has_done_when("## Done when\n\nTBD\n\n## Context\n- [ ] `make test` passes\n"))

    def test_plain_bullet_is_not_a_criterion(self):
        self.assertFalse(gate.has_done_when("## Done when\n- it works\n"))

    def test_no_section_or_no_body(self):
        self.assertFalse(gate.has_done_when("- [ ] `make test` passes\n"))
        self.assertFalse(gate.has_done_when(None))
        self.assertFalse(gate.has_done_when(""))


class BadInput(unittest.TestCase):
    def test_malformed_inputs_raise(self):
        bad = [
            [],
            {"event": {}, "issue": {}},
            variant(lambda d: d["issue"].update(labels="agent-ok")),
            variant(lambda d: d["issue"].update(labels=[{"color": "red"}])),
            variant(lambda d: d["issue"].update(body=42)),
        ]
        for data in bad:
            with self.subTest(data=str(data)[:60]):
                with self.assertRaises(gate.BadInput):
                    gate.decide(data)


class CommandLine(unittest.TestCase):
    def run_main(self, path):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = gate.main([str(path)])
        return code, out.getvalue(), err.getvalue()

    def test_eligible_exits_0(self):
        code, out, _ = self.run_main(KIT / "examples" / "eligible.json")
        self.assertEqual((code, out.strip()), (0, "eligible"))

    def test_refused_exits_1(self):
        code, out, _ = self.run_main(REFUSED / "locked.json")
        self.assertEqual(code, 1)
        self.assertIn("[locked]", out)

    def test_bad_json_and_missing_file_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "broken.json"
            broken.write_text("{not json", encoding="utf-8")
            self.assertEqual(self.run_main(broken)[0], 2)
            self.assertEqual(self.run_main(Path(tmp) / "nowhere.json")[0], 2)


class ExampleWorkflow(unittest.TestCase):
    """The template must keep its guards: a refactor that drops one fails here."""

    def test_agent_job_needs_an_explicit_eligible(self):
        self.assertIn("    needs: gate\n    if: needs.gate.outputs.eligible == 'true'\n", WORKFLOW)

    def test_gate_job_filters_before_a_runner_starts(self):
        for guard in ("github.event.label.name == 'agent-ok'",
                      "github.event.issue.pull_request == null",
                      "github.event.issue.state == 'open'",
                      "github.event.sender.type == 'User'"):
            with self.subTest(guard):
                self.assertIn(guard, WORKFLOW)

    def test_one_run_per_issue(self):
        self.assertIn("group: agent-issue-${{ github.event.issue.number }}", WORKFLOW)
        self.assertIn("cancel-in-progress: false", WORKFLOW)

    def test_no_default_permissions(self):
        self.assertRegex(WORKFLOW, r"(?m)^permissions: \{\}$")

    def test_gate_exit_codes_fail_closed(self):
        self.assertIn('0) echo "eligible=true"', WORKFLOW)
        self.assertIn('*) echo "::error::the gate could not decide', WORKFLOW)

    def test_labels_match_the_gate(self):
        self.assertIn(f"--add-label {gate.LOCK_LABEL}", WORKFLOW)
        self.assertIn(f"== '{gate.TRIGGER_LABEL}'", WORKFLOW)


if __name__ == "__main__":
    unittest.main()
