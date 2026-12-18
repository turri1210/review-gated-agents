"""Offline agent orchestration exercise. All actions stay in memory."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Request:
    reference: str
    failures: int
    total: int
    runbook: str


@dataclass(frozen=True)
class Finding:
    action: str
    reason: str


Agent = Callable[[Request], Finding]
Reviewer = Callable[[str], str]


def reliability(case: Request) -> Finding:
    action = "escalate" if case.failures * 10 >= case.total else "monitor"
    return Finding(action, f"{case.failures}/{case.total} jobs failed")


def policy(case: Request) -> Finding:
    if case.runbook == "critical":
        return Finding("escalate", "Critical workflow requires review")
    if case.runbook == "standard":
        return Finding("monitor", "Standard workflow allows monitoring")
    raise ValueError("Unknown runbook")


class Coordinator:
    """Single caller, parallel analysis, sequential review and commit."""

    def __init__(self, agents: tuple[Agent, Agent] = (reliability, policy)):
        self.agents = agents
        self.committed: dict[str, tuple[Request, str]] = {}

    def run(self, case: Request, review: Reviewer) -> dict:
        previous = self.committed.get(case.reference)
        if previous:
            return {"status": "duplicate" if previous[0] == case else "conflict"}
        if not case.reference or case.total <= 0 or not 0 <= case.failures <= case.total:
            return {"status": "invalid_input"}
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(agent, case) for agent in self.agents]
            try:
                reports = [future.result() for future in futures]
            except Exception:
                return {"status": "agent_failed"}
        if len(reports) != 2 or any(
            not isinstance(r, Finding)
            or r.action not in ("monitor", "escalate")
            or not isinstance(r.reason, str)
            or not r.reason.strip()
            for r in reports
        ):
            return {"status": "invalid_output"}

        action = "escalate" if any(r.action == "escalate" for r in reports) else "monitor"
        proposal = {"case": case.reference, "action": action,
                    "evidence": [r.reason for r in reports]}
        token = f"approve {case.reference} {action}"
        prompt = json.dumps(proposal, indent=2) + f"\nType '{token}' to simulate, or Enter to decline: "
        try:
            approved = review(prompt) == token
        except (EOFError, KeyboardInterrupt):
            approved = False
        if not approved:
            return {"status": "declined", **proposal}
        self.committed[case.reference] = (case, action)
        return {"status": "simulated", **proposal}


CASES = {
    "routine": Request("DEMO-01", 1, 100, "standard"),
    "disagreement": Request("DEMO-02", 1, 100, "critical"),
    "failure": Request("DEMO-03", 1, 100, "unknown"),
}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=CASES)
    parser.add_argument("--replay", action="store_true")
    args = parser.parse_args()
    coordinator = Coordinator()
    for _ in range(2 if args.replay else 1):
        print(json.dumps(coordinator.run(CASES[args.scenario], input)))
