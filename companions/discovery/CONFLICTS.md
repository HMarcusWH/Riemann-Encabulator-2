# Linear conflicts and one-edit repairs

An inconsistent exact system A x = b is explained in its own row labels. The result names an inconsistent row set, proves it inclusion-minimal, and lists which single edits the caller allows could restore consistency. This is U9a of [issue #52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52).

```bash
python3 -B companions/discovery/linear_conflict.py propose PROBLEM.json --out EVIDENCE.json [--smallest]
python3 -IB verification/check_linear_conflict.py PROBLEM.json EVIDENCE.json
python3 -B companions/discovery/linear_conflict.py recurrence 1,2,9,8,16 --multiplier 2 --out PROBLEM.json
```

The proposer replays its own evidence with the checker before it writes anything. The MCP tool `linear_conflict` does the same and returns the replay. The checker searches nothing and shares no code with the proposer.

## Scope

- **Domain.** Exact rational equations only, with labelled rows. LP inequalities are a separate domain and are not covered.
- **Limits.** At most 128 rows, 1,024 columns, 16,384-bit rationals and 4,096 subsets for a smallest-cardinality proof.
- **Repair modes.** `none`, or `rhs_one`: change the right side of exactly one unprotected row.
- **Never edits the source.** A repair is a proposed value with its evidence, not a change.

## Problem

`encabulator/linear-conflict-problem-v1` has `columns`, `rows` (each `{id, coefficients: [[column, value], …], rhs}`), `protected` (row ids that must not change) and `repair`. Coefficients are sorted by column and nonzero. Values are integers or reduced rational strings.

## Evidence

`encabulator/linear-conflict-v1` binds the problem by `problem_sha256`, the SHA-256 of its canonical JSON. Its `assumptions` list is always empty.

| Status | Meaning | What the checker replays |
| --- | --- | --- |
| `consistent` | A x = b has a solution. | The point satisfies every row. |
| `inclusion_minimal` | The named rows are inconsistent, and every proper subset is consistent. | A left witness y with y A = 0 and y b ≠ 0 on exactly the support. A feasible point for the support without each row. |
| `conflict_found` | The named rows are inconsistent. Minimality is unproved. | The left witness. Deletion points are optional. |

- **Support.** Row ids in input order. The multiplier is sparse and scaled so that y b = −1.
- **Deletion points.** A point of the whole system without that row when one exists, otherwise of the support without it. Either proves that the row is needed.
- **Interruption.** A deletion pass stopped by the work budget reports `conflict_found`. It is never promoted to minimal.
- **Smallest.** With `--smallest`, the proposer scans subsets by size. The `smallest` record holds a feasible point for every subset one row smaller than the reported conflict, in lexicographic order. Inclusion-minimal and smallest are different claims.

### Repairs under `rhs_one`

Every unprotected row appears once, in input order.

- **Excluded.** The system without the row is still inconsistent. A left witness on the other rows proves it, so no value for this row can help.
- **Repairable.** A point x satisfies every other row, and the value is a_i x. Uniqueness has two forms:
  - `row_span`: λ with λ A_rest = a_i, so every solution of the other rows gives the same a_i x = λ b_rest;
  - `free`: a second point of the other rows with a different a_i x, so the row is not pinned.
- **Full replay.** The checker sets the new value and checks the point against the whole repaired system.

| Verdict | Rule |
| --- | --- |
| `no_allowed_repair` | No unprotected row is repairable. |
| `unique_repair` | Exactly one repairable row, with a row-span witness. |
| `alternatives` | Anything else. |

`no_allowed_repair` is a finite statement about one-edit repairs of this system. It is not `open`. An edit of two rows or of a coefficient is outside the claim.

## Fixtures

[`qa/integration/research-capabilities/conflicts/`](../../qa/integration/research-capabilities/conflicts/manifest.json). Regenerate with `python3 -IB qa/integration/research-capabilities/conflicts/make.py --out DIR` and compare byte for byte.

| Case | Rows | Result |
| --- | --- | --- |
| `pilot` | x = 1, y = 2, x + y = 4, z = 8 | Conflict {x, y, sum}, y = (1, 1, −1, 0), y b = −1. Deletion points (2, 2, 8), (1, 3, 8), (1, 2, 8). Repairs x → 2, y → 3, sum → 3, each unique: `alternatives`. z is excluded. |
| `pilot-protected` | x and y protected | `unique_repair`: sum → 3. |
| `pilot-all-protected` | x, y and sum protected | `no_allowed_repair`. |
| `second-conflict` | pilot and z = 7 | {x, y, sum} is still inclusion-minimal. No single edit repairs both conflicts: `no_allowed_repair`. |
| `second-conflict/smallest` | same | The smallest conflict is {z, z7}, checked against all 5 single rows. |
| `recurrence` | o = (1, 2, 9, 8, 16), windows o(k+1) − 2 o(k) = 0 protected | Residuals (0, 5, −10, 0). Conflict {obs1, obs2, win1}. `unique_repair`: obs2 → 4. |

The recurrence case uses one variable per observation, so an edit changes every window that shares it.

## Tests

- `python3 -IB -m unittest discover -s verification -p test_linear_conflict.py -v` runs the acceptance vectors, the interruption case and the mutations: a wrong multiplier, a reordered support, an infeasible or missing deletion point, a short smallest list, a wrong value, verdict or λ, a false exclusion, a false free claim and a foreign problem.
- `companions/mcp/tests/test_conflict_affine.py` covers the MCP tool.

## Not done

- **Pairing adapter.** The #52 R1 pairing rerun as a conflict source is a follow-on.
- **LP conflicts.** Inequalities need Farkas certificates with signs; `linear_program` already returns those for infeasible LPs.
