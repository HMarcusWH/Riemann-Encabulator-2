# Replaying linked workflows

Use [check_linked_workflow.py](../verification/check_linked_workflow.py) to verify a sequence of questions and evidence without running the native solver. The independent expectation is the original question. Keep it separately from the evidence and any previous review.

To generate and retain the eight rehearsals, run the following from the repository root in the solver-composition test environment. Set `cli` to the path of the trusted `encabulator-solver` executable. Choose a new directory for the output.

```sh
python -IB companions/solver/tests/test_linked_workflow.py "$cli" --out rehearsals
```

Each subdirectory holds `question.json`, `evidence.json` and `review.json`. A resumed example also includes `prefix.json`. From a checkout with the same checkers and their Python dependencies, select one subdirectory and replay it.

```sh
python -IB verification/check_linked_workflow.py \
  --question "$example/question.json" --evidence "$example/evidence.json"
```

For a resumed example, append `--resume "$example/prefix.json"`. This checks the old prefix against the independently retained review before consuming the remaining evidence. A changed objective, budget, checker, already checked witness or parent role requires a fresh review. For a formal composition, supply the independently trusted compiler with `--lean`. Only a successful formal check of that individual composition sets its formal flag.

## Trace contract

The question has four required fields.

| Field | Meaning |
| --- | --- |
| `format` | `encabulator/linked-question-v1` |
| `journey` | One ID in the table below |
| `goals` | Object keyed by the named steps. Include each step's entire original goal, including its scope, labels and limits. |
| `max_evidence_bytes` | Positive integer up to 67,108,864. This bounds the combined evidence. Each component keeps its own arithmetic and review limits. |

The evidence object is keyed by the same step names. Supply a complete prefix, including all earlier steps. JSON key order does not affect replay. A composition step takes a composition request as its goal and the original composition proof as its evidence. Other steps take the domain-specific payloads below. All data is inline. No evidence field selects a program or file path.

| ID | Steps in order | Scope of the review |
| --- | --- | --- |
| J01 | `original`, `repair` | Direct rational contradiction followed by a separate repaired system with the same ordered labels and variables. Request `same_coefficients_v1` for the repair. W17 requires a common witness for every row and the complete system. |
| J02 | `orbit` | An orbit composition verifies the law, specialization and zero window for the specified initial state. A fitted prefix is insufficient. |
| J03 | `weil` | The fixed Weil composition reconstructs the source, bracket and shifted finite matrix. Its portable conclusion is finite positivity. |
| J04 | `moment` | A [literal energy graph](../companions/discovery/analysis/examples/graph-moment.goal.json) and graph proof carry the adjacent windows, containment, measure, strict bound and inherited hypotheses. |
| J05 | `projection`, `lift`, `coverage`, `flags` | The first three steps use the research-case adapters with inline JSON bundles. Only the signed reconstruction consumes the projection as a premise. The finite window and [flag equation](../qa/integration/beilinson-soule/flag-descent/joint.goal.json) have separate scopes. Quotient comparison, overlap and global vanishing remain open. |
| J06 | Any nonempty subset of `tower`, `compression`, `causal`, `couple` | Each composition checks its own subject. Claim strong convergence only from an explicit scoped conclusion. |
| J07 | `lp`, `export`, `support` | The standard-form optimum binds its portable statement. Separately, the labelled support problem checks a feasible kernel vector with nonzero pairing and excludes every smaller support. |
| J08 | `family`, `instance` | The parametric proof supplies the scoped implication. The second goal is an assignment, and its evidence is the recomputed specialization. Failure of a sufficient condition alone remains open. |

J07's support goal supplies `matrix`, `target`, `labels` and `max_visits`. Its proof holds `witness` as a sparse vector and `exclusion` as a support-exclusion-v1 record. An incomplete exclusion can preserve feasibility while leaving minimality unresolved. For the precise bundle names and working inputs, see [the rehearsal](../companions/solver/tests/test_linked_workflow.py).

Two optional requests for a further implication are explicitly unsupported. Set `requested_link` to `contraction_to_couple` for J06 or `lp_to_support` for J07. Each yields a named stop while retaining the checked results.

## Reading the result

- A `replayed` trace can contain a negative decision, an obstruction or a refuted instance. Inspect each claim.
- A `stopped` trace lists missing steps in `pending` and unresolved mathematical requirements in `obligations`. A `conditional` trace retains inherited assumptions.
- Invalid evidence fails verification. Only an inference edge invokes a mathematical transfer rule. Hints and schedules preserve the research history.
- The review binds the original question, each proof, parent receipts and checker identities. JSON digests use SHA-256 over UTF-8 with sorted keys, compact separators and a final line feed. Keep the original artifacts for subsequent reviews.
