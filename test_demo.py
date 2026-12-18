from dataclasses import replace
from threading import Barrier
from unittest import TestCase

from demo import CASES, Coordinator, Finding


class PipelineTests(TestCase):
    def setUp(self):
        self.flow = Coordinator()
        self.case = CASES["routine"]

    def test_parallel_execution(self):
        gate = Barrier(2, timeout=3)

        def agent(case):
            gate.wait()
            return Finding("monitor", "Fixture")

        result = Coordinator((agent, agent)).run(self.case, lambda _: "")
        self.assertEqual(result["status"], "declined")

    def test_disagreement_and_replay(self):
        case = CASES["disagreement"]
        result = self.flow.run(case, lambda _: "approve DEMO-02 escalate")
        self.assertEqual(result["status"], "simulated")
        self.assertEqual(self.flow.run(case, self.fail)["status"], "duplicate")
        changed = replace(case, failures=2)
        self.assertEqual(self.flow.run(changed, self.fail)["status"], "conflict")

    def test_wrong_approval(self):
        for reply in ("", "yes", "approve DEMO-02 monitor", "approve DEMO-01 escalate"):
            result = self.flow.run(self.case, lambda _: reply)
            self.assertEqual(result["status"], "declined")
            self.assertFalse(self.flow.committed)

    def test_missing_input(self):
        def closed(_):
            raise EOFError
        self.assertEqual(self.flow.run(self.case, closed)["status"], "declined")
        self.assertFalse(self.flow.committed)

    def test_failed_agent(self):
        result = self.flow.run(CASES["failure"], self.fail)
        self.assertEqual(result["status"], "agent_failed")
        self.assertFalse(self.flow.committed)

    def test_unexpected_action(self):
        bad = lambda _: Finding("delete", "Unexpected")
        flow = Coordinator((bad, bad))
        self.assertEqual(flow.run(self.case, self.fail)["status"], "invalid_output")
        self.assertFalse(flow.committed)

    def test_invalid_case(self):
        case = replace(self.case, total=0)
        self.assertEqual(self.flow.run(case, self.fail)["status"], "invalid_input")

    def test_threshold(self):
        for failures, expected in [(9, "monitor"), (10, "escalate")]:
            case = replace(self.case, failures=failures)
            self.assertEqual(self.flow.run(case, lambda _: "")["action"], expected)
