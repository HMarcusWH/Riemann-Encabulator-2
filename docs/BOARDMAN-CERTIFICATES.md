# Reproduce a convergence certificate

[Specification](BOARDMAN.md) · [Proof rules](BOARDMAN-THEOREMS.md) · [Limits](BOARDMAN-LIMITATIONS.md)

Use the [installed solver](SOLVER.md) from the same commit as the verifier. Save the original request independently of the answer. Here is a complete example for an unbounded recurrence family. The coefficients in the `u` direction repeat, while the other recurrence has a nilpotent shift of order two. Every nonzero coefficient at $(u,v)$ gives a differential on page $u+v$. There are arbitrarily late pages and a uniform bound on $v$ for these differentials.

```json
{
  "goal": {
    "format": "encabulator/solver-goal-v1",
    "kind": "convergence.strong",
    "method": "convergence_boardman",
    "data": {
      "couple": {
        "grading": "cohomological",
        "bars": [
          {"model":"recurrence_grid","prime":5,"u":[1],"v":[0,0],"seed":[[1,2]],"degree":0}
        ]
      },
      "target": "colimit",
      "theorem": "8.2",
      "obstruction": "crossing"
    }
  },
  "objective": {
    "scope": "presented_convergence",
    "conclusion": {"strong_convergence": true, "boardman_applied": true},
    "allowed_assumptions": []
  },
  "mode": "auto",
  "limits": {"construct_work":10000000,"replay_work":100000,"max_bits":65536,"max_attempts":2}
}
```

Pass this object to `goal_plan` and `goal_solve` or save it as `request.json` and run the following in a fresh directory with `encabulator-solver` on the path.

```sh
encabulator-solver expect --request request.json > expected.json
encabulator-solver plan --request request.json
encabulator-solver solve --request request.json --out result
encabulator-solver check --case result --expect request.json
```

For the second reviewer use `case_replay` with the contents of `result/replay.json` after checking its expected values against your original input. The [file workflow](SOLVER.md) imports the same record into a portable case with a separate expectation.

## Interpretation

- The outer record binds the goal and its objective independently. The provider binds the canonical mathematical input, rule registry and Lean source. The offline source audit checks the Lean digest against its pinned identity. A substituted subject, scope, target, route, proof or conclusion fails.
- Inspect `status`, `objective_met` and the checked conclusion. The outer `checked` status means that the returned mathematical facts replayed. A verified inconclusive diagnosis is still inconclusive for the theorem. A false predicate can meet an objective asking to verify its negation.
- Each inferred application of 8.2 expects four independently replayed parents in order. Use `boardman_exact_v1`, `boardman_target_v1`, `boardman_cycles_v1` and either `boardman_W_v1` or `boardman_crossing_v1`. The parent IDs are lowercase. Parent goal data must agree exactly, including the grading, basis order and probes. The conditional premise must refer to the requested target. A hint or scheduling dependency has no force as a premise.
- The [five-node examples](../companions/solver/tests/test_boardman.py) run over stdio, swap each premise for a valid result on another couple, drop each edge, and reorder the proof. Only the original proof can satisfy the joint objective. A standalone theorem request reconstructs all premises itself.
- Native checking reconstructs mathematical invariants and compares all bindings. For a comparison map it also accepts the same graph serialized with another pair order. The Python verifier checks the mathematics from scratch. Neither checker interprets untrusted Lean programs.

The actual proof policy, certificate scope and issue qualification are separate. A positive answer does not authorize a release or confer an independent review status.
