from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "contracts" / "sla_arbiter.py"
SOURCE = CONTRACT_PATH.read_text(encoding="utf-8")

sys.modules.pop("genlayer", None)
sys.modules["genlayer"] = importlib.import_module("fake_genlayer")
from fake_genlayer import Address, gl, reset_stub  # noqa: E402

spec = importlib.util.spec_from_file_location("sla_arbiter", CONTRACT_PATH)
module = importlib.util.module_from_spec(spec)
sys.modules["sla_arbiter"] = module
assert spec.loader is not None
spec.loader.exec_module(module)
SLAArbiter = module.SLAArbiter
normalize_decision = module.normalize_decision
CONSENSUS_PRINCIPLE = module.CONSENSUS_PRINCIPLE

AWS_EVENT = "https://aws.amazon.com/message/12721/"
GITHUB_STATUS = "https://www.githubstatus.com/api/v2/status.json"
CLAUSE_BREACH = (
    "Unplanned impairment of core control-plane APIs, such as EC2 launch or "
    "describe APIs or console login, lasting more than 60 minutes in a primary "
    "region is a breach of this availability clause."
)
CLAUSE_LIVE = (
    "If the official live status document reports all systems operational and "
    "the status indicator is none, the service is compliant with this "
    "availability clause."
)


def decision_json(verdict: str, **fields: str) -> str:
    payload = {
        "verdict": verdict,
        "source_quote": fields.get("source_quote", "increased error rates and latencies"),
        "rationale": fields.get("rationale", "The fetched text supports this verdict."),
    }
    return json.dumps(payload)


def open_standard_case(contract: SLAArbiter, url=AWS_EVENT, clause=CLAUSE_BREACH) -> str:
    before = int(contract.case_count())
    contract.open_case(url, clause)
    return "sa-" + str(before + 1)


class SLAArbiterTests(unittest.TestCase):
    def setUp(self) -> None:
        reset_stub()
        gl.nondet.web.pages = {
            AWS_EVENT: "Official service event summary. EC2 APIs experienced increased error rates and latencies starting at 7:33 AM PST. Console login failures continued for several hours until full restoration in the afternoon.",
            GITHUB_STATUS: '{"status":{"indicator":"none","description":"All Systems Operational"}}',
        }
        self.contract = SLAArbiter()
        self.contract.__init__()

    def test_open_case_is_open_with_empty_verdict(self) -> None:
        case_id = open_standard_case(self.contract)
        record = self.contract.get_case(case_id)
        self.assertEqual(record["status"], "OPEN")
        self.assertEqual(record["verdict"], "")
        self.assertEqual(record["status_page_url"], AWS_EVENT)
        self.assertEqual(list(self.contract.list_case_ids()), [case_id])
        self.assertEqual(int(self.contract.case_count()), 1)

    def test_rejects_non_https_and_short_clause(self) -> None:
        with self.assertRaises(Exception):
            self.contract.open_case("http://aws.amazon.com/message/12721/", CLAUSE_BREACH)
        with self.assertRaises(Exception):
            self.contract.open_case("javascript:alert(1)", CLAUSE_BREACH)
        with self.assertRaises(Exception):
            self.contract.open_case(AWS_EVENT, "short")
        self.assertEqual(int(self.contract.case_count()), 0)

    def test_adjudicate_stores_consensus_result(self) -> None:
        case_id = open_standard_case(self.contract)
        gl.nondet.next_prompt_result = decision_json("BREACHED")
        self.contract.adjudicate(case_id)
        record = self.contract.get_case(case_id)
        self.assertEqual(record["status"], "SETTLED")
        self.assertEqual(record["verdict"], "BREACHED")
        self.assertIn("fetched text", record["rationale"])
        self.assertEqual(record["consensus_principle"], CONSENSUS_PRINCIPLE)
        self.assertIs(gl.eq_principle.last_fn is not None, True)
        self.assertEqual(gl.eq_principle.last_principle, CONSENSUS_PRINCIPLE)
        self.assertEqual(len(gl.nondet.prompts), 1)
        self.assertIn(AWS_EVENT, gl.nondet.prompts[0])
        self.assertIn(CLAUSE_BREACH, gl.nondet.prompts[0])

    def test_verdict_comes_from_consensus_not_url_or_keywords(self) -> None:
        """An official multi-hour outage URL must still store COMPLIANT if consensus says so."""
        case_id = open_standard_case(self.contract)
        gl.nondet.next_prompt_result = decision_json(
            "COMPLIANT",
            rationale="The leader and validators agreed the fetched text meets the clause.",
        )
        self.contract.adjudicate(case_id)
        record = self.contract.get_case(case_id)
        self.assertEqual(record["verdict"], "COMPLIANT")
        self.assertNotIn("lookup", record["rationale"].lower())

    def test_unclear_when_fetch_fails_and_consensus_says_unclear(self) -> None:
        case_id = open_standard_case(self.contract, url="https://example.com/not-a-status-page")
        gl.nondet.web.fail_urls.add("https://example.com/not-a-status-page")
        gl.nondet.next_prompt_result = decision_json(
            "UNCLEAR",
            source_quote="",
            rationale="The status source could not be read, so the text is insufficient.",
        )
        self.contract.adjudicate(case_id)
        self.assertEqual(self.contract.get_settlement(case_id)["verdict"], "UNCLEAR")
        self.assertIn("[FETCH_FAILED]", gl.nondet.prompts[0])

    def test_cannot_adjudicate_twice_or_unknown(self) -> None:
        case_id = open_standard_case(self.contract)
        gl.nondet.next_prompt_result = decision_json("BREACHED")
        self.contract.adjudicate(case_id)
        with self.assertRaises(Exception):
            self.contract.adjudicate(case_id)
        with self.assertRaises(Exception):
            self.contract.adjudicate("sa-missing")

    def test_normalize_decision_accepts_fenced_json(self) -> None:
        raw = """```json
        {"verdict": "compliant", "source_quote": "a", "rationale": "c"}
        ```"""
        self.assertEqual(normalize_decision(raw)["verdict"], "COMPLIANT")
        with self.assertRaises(Exception):
            normalize_decision({"verdict": "YES"})

    def test_source_uses_comparative_web_consensus(self) -> None:
        self.assertIn("gl.eq_principle.prompt_comparative", SOURCE)
        self.assertIn("gl.nondet.web.render", SOURCE)
        self.assertIn("gl.nondet.exec_prompt", SOURCE)
        self.assertNotIn("prompt_non_comparative", SOURCE)
        lowered = SOURCE.lower()
        self.assertNotIn("status_matrix", lowered)
        self.assertNotIn("hostname_table", lowered)
        assign_block = SOURCE.split("def adjudicate")[1]
        self.assertIn('stored.verdict = decision["verdict"]', assign_block)
        self.assertNotIn("BREACHED if", assign_block.split("def evaluate")[0])


if __name__ == "__main__":
    unittest.main()
