# Review-gated agents

What happens when a healthy-looking metric hides a critical workflow failure? This offline Python demo runs two deterministic agents against the same synthetic incident. A coordinator resolves disagreement, displays the evidence and waits for a person to authorize a simulated action.

The agents are rule-based stand-ins. No language model, network, API key or external system is involved.

## Try the disagreement case

Python 3.10+ and the standard library are sufficient. From this directory run

```sh
python demo.py disagreement --replay
```

One out of 100 jobs failed. The reliability agent recommends monitoring because the error rate is below 10%. The runbook agent recommends escalation because the workflow is critical. Either agent can raise the priority.

Type `approve DEMO-02 escalate` to confirm the exact case and action. The first result is simulated and replaying the same incident returns a duplicate status. Press Enter instead to decline. A declined proposal has no committed result and can be reviewed again.

```mermaid
flowchart LR
  I[Incident] --> R[Reliability]
  I --> P[Runbook]
  R --> G{Validate both}
  P --> G
  G -->|Invalid| S[Stop]
  G -->|Valid| D[Resolve priority]
  D --> H{Human review}
  H -->|Decline| S
  H -->|Approve| M[In-memory record]
```

## Exercise the controls

```sh
python demo.py routine
python demo.py failure
python -m unittest -v
```

The routine case proposes monitoring. An unknown runbook fails before human review. The tests cover concurrency, decision boundaries, missing confirmation, unexpected agent actions, duplicate attempts and conflicting payloads.

## Design boundaries

Each agent receives an immutable request and returns a finding. Only the coordinator records an outcome. To test another implementation, inject two callables into `Coordinator` and run the same fixtures. A model-backed adapter would need explicit data handling rules, output parsing, timeouts and evaluation against an independent reference set.

This exercise assumes one caller and trusted local fixtures. The approval prompt demonstrates a workflow, without authenticating the reviewer. Replay protection lasts only for the lifetime of one coordinator instance. A real deployment would require authenticated approvals bound to the full proposal, durable atomic deduplication and a recovery strategy for partial failures.

## License

Pending author decision. No reuse license has been granted.
