# Moving a checked proposal from MCP to a file

Keep the original `case_propose` arguments, including the goal, as `REQUEST.json`. All 19 direct proposals have an offline generation route. Both modes use the same search code. A case replays a saved result without loading that code.

## When the reply says offline

1. Read `delivery.route`. It includes the expected request and evidence digests, with placeholders for the two local filenames. Use the same installation and native configuration that generated the reply. A wheel uses Python's module launcher. A checkout uses the following form from the repository root.
2. Run the command locally. Choose a new output file. The CLI accepts only a registered adapter and JSON operands, regenerates the candidate, compares both digests and reopens the evidence for independent replay before publishing. A mismatch, an open result or a failed check leaves the destination untouched.
3. Keep the original question and a separately written expected conclusion. Inspect the returned assumptions. Put `{"file":"EVIDENCE.json"}` in the plan's `evidence` field to replay the saved result. Allow only premises you accept.

```bash
python3 -IB companions/discovery/case_producers.py --request REQUEST.json \
  --request-sha256 REQUEST_SHA256 --sha256 EVIDENCE_SHA256 --out EVIDENCE.json
```

The digests are `delivery.request_sha256` and `evidence_sha256`. Both use the [case format](CASES.md) for canonical JSON, with sorted keys, compact UTF-8 and a final newline. The request digest covers the arguments alone. Omitted and null optional arguments have the same meaning. The evidence digest is the SHA-256 of the entire output file. Even when two goals admit the same evidence, replacing the original goal fails the request check.

## Generating within a plan

For fresh proposals, use `"evidence":"propose"`. For example, save this as `plan.json` in the repository root and run `python3 -IB companions/discovery/research_case.py pack --plan plan.json --out NEW_CASE`.

```json
{
  "format": "encabulator/research-case-plan-v1",
  "source_revision": "example",
  "roots": ["law"],
  "nodes": [{
    "id": "law", "adapter": "recurrence_route", "adapter_version": 1,
    "goal": {"file": "companions/discovery/examples/recurrence-route.json"},
    "evidence": "propose", "scope": "given_initial_state",
    "parents": [], "policy": {}, "parameters": {}, "allowed_assumptions": []
  }]
}
```

For `reduction_obligations`, copy `seeds` and `source_revision` from the saved request into a node's `proposal` object. The source revision here identifies the traces. The plan's top-level revision identifies the case. The generator options never grant permission to assume a premise.

`support_enlargement` and `cubical_lift` require the absolute `ENCABULATOR_NATIVE` path. Both use a shared budget of 30 billion native work units across 1 to 16 stages. The native bridge's request, result and time limits still apply. Use [the separate file-based runner](enlargement.py) for larger stage sequences and supply its evidence to the checker. A native resource failure carries no mathematical verdict.

[The round-trip tests](../mcp/tests/test_case_producers.py) compare the direct and packed evidence, move the case and replay against fixed conclusions. The delivery test divides $10^{2000}(T^{256}-1)$ by $T-1$. The request fits in 5 KiB. The 256-coefficient answer exceeds the inline budget.
