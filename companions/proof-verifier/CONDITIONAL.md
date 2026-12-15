# Conditional spectral proofs

Positive-real filter certificates are standalone closed proofs. The conditional
language excludes all three filter rules from its nested policy and refuses
filter optima and bounds as hypotheses or consequents. Its receipt uses a distinct registry digest
that includes the closed rule table even when rules are disabled by policy.


`verify-conditional` checks a sequent whose hypotheses and required conclusion the caller supplies separately from the proof. Each hypothesis is a complete, typed proof-v1 goal atom. The policy author explicitly authorizes each one. The verifier derives the conclusion and reports every hypothesis its derivation used. A `conditional` receipt establishes the implication from those hypotheses. The hypotheses themselves can be false.

The shipped example adds the hypotheses `[4] ≥ 2I` and `[-1] ≥ -I` to obtain `[3] ≥ I` and concludes that `[3]` is positive definite. Run the following Bash commands from the repository root with the pinned Rust toolchain and Python 3. Use `python` wherever your Python 3 interpreter has that name. The commands write both policy files and the native receipt into a fresh temporary directory.

```sh
target_dir=${CARGO_TARGET_DIR:-companions/proof-verifier/target}
cargo build --locked --manifest-path companions/proof-verifier/Cargo.toml --target-dir "$target_dir"
bin="$target_dir/debug/encabulator-proof-verifier"
if [ -f "$bin.exe" ]; then bin="$bin.exe"; fi
conditional_work=$(mktemp -d)
examples=companions/proof-verifier/examples
"$bin" conditional-policy > "$conditional_work/base-policy.json"
python3 - "$conditional_work" <<'PY'
import json
import sys
from pathlib import Path
work = Path(sys.argv[1])
policy = json.loads((work / "base-policy.json").read_bytes())
policy["allowedAssumptions"] = [
    {"type": "matrixLowerBound", "matrix": [["4"]], "lowerBound": "2"},
    {"type": "matrixLowerBound", "matrix": [["-1"]], "lowerBound": "-1"},
]
(work / "policy.json").write_bytes((json.dumps(policy, indent=2, sort_keys=True) + "\n").encode())
PY
"$bin" verify-conditional "$examples/conditional-proof.json" "$examples/conditional-goal.json" \
  "$conditional_work/policy.json" > "$conditional_work/receipt.json"
cat "$conditional_work/receipt.json"
```

The verifier prints `usedAntecedentIndices: [0, 1]` and the two corresponding typed atoms in `usedAssumptions`. The library entry point is `verify_conditional(proof, goal, policy)` over canonical byte slices. Successful replay exits zero for both `conditional` and `established`. Consumers must inspect the receipt's format and status. Closed proof-v1 consumers continue to require their own receipt format.

## Wire contract

The three canonical JSON documents use the existing sorted-key, UTF-8, two-space-indented representation with one terminal line feed.

| Document | Fields |
| --- | --- |
| `riemann-encabulator/conditional-policy-v1` | `allowedAssumptions` contains distinct typed atoms. `allowedRules` selects distinct rule names from the table. `closedPolicy` is a complete closed proof-v1 policy with empty assumptions. |
| `riemann-encabulator/conditional-goal-v1` | `antecedents` lists distinct, caller-ordered atoms from the policy. `consequent` supplies the exact required result, including every matrix entry, coordinate, or bound in that atom. |
| `riemann-encabulator/conditional-proof-v1` | `steps` is a nonempty array. Each step contains its `rule` name and exactly the additional fields listed below. Premise indices count from zero and name earlier steps. Every step must contribute to the last step. |

| Rule | Other fields | Derived fact and dependencies |
| --- | --- | --- |
| `assume` | `hypothesis` | Imports the external antecedent at that zero-based index. Its dependency set contains that index. |
| `closedReplay` | `proof` | Replays a complete canonical closed proof-v1 document supplied as a JSON string including its terminal LF. The inner registry and policy check its declared result against its computed fact. The dependency set is empty. |
| `addLowerBounds` | `left`, `right` | From bounds `A ≥ aI` and `B ≥ bI` in the same dimension, computes the rational matrix `A+B` and bound `a+b`. The dependencies are the union of both inputs. |
| `weakenLowerBound` | `premise`, `lowerBound` | Keeps the matrix and accepts a canonical rational bound at most the earlier bound. Carries the premise's dependencies. |
| `positiveFromLowerBound` | `premise` | A strictly positive bound on a symmetric matrix implies positive definiteness on the same matrix. Carries the premise's dependencies. |

For each real vector $x$, a matrix lower bound means $x^T A x \ge a\,x^T x$. Adding the two inequalities proves the sum rule. Weakening follows from nonnegativity of $x^T x$. When $x\ne0$ and $a>0$, the lower bound is strictly positive.

Acceptance compares the entire derived atom with the external consequent. The disjoint `riemann-encabulator/conditional-receipt-v1` contains the root statement, sorted indices and corresponding atoms, counted work, exact proof, goal and policy digests, the combined conditional/closed registry digest and the verifier source digest. Unused authorized antecedents contribute no dependency. An empty dependency set gives `established` in this receipt format.

Both hypothesis lists are capped at 64 entries. The closed policy limits apply to the sequent, proof, nested proof documents, dimensions and rational components. Every reconstructed atom must fit the typed goal grammar. Outer and inner proof steps share a single step cap and arithmetic work meter. The sum of the canonical byte lengths of stored node results must fit `maxWireBytes`. The parser's depth, node and byte budgets apply per document. Malformed structures, unsupported rules, policy or mathematical rejection, and budget exhaustion retain distinct typed errors.

In the same shell, run the independent Python `Fraction` checker against the example and the native receipt saved above. It compares the semantic fields and three input digests.

```sh
python3 verification/check_conditional_proof.py "$examples/conditional-proof.json" \
  "$examples/conditional-goal.json" "$conditional_work/policy.json" \
  --native-receipt "$conditional_work/receipt.json"
```

The Python implementation supports the standard dimension, digit, component-bit and work ceilings. The Rust verifier applies the actual arithmetic meter and supports narrower caller limits.
