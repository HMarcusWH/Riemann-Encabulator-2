# What transfers from Zeta-23's sixth route?

**The comparison works whenever a universal cap and a growing witness apply to the same family on a common tail.** The [new Lean proofs](../companions/discovery/gain-lean/README.md) establish this principle and a substitution rule extracted from the finite replay. Their assumptions specify the work that remains in each application.

The [five earlier endpoints](PROVENANCE.md#five-earlier-proof-compositions-in-zeta-23) share Alpöge–Claude arithmetic. The [sixth endpoint](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/S5Transfer/Tensor.lean#L41) uses OpenAI tensor arithmetic and a local comparison. This gives two arithmetic lineages across six endpoints. The [Zeta-23 catalog](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/PROOFS.md) distinguishes the five Lean and Nanoda records from the sixth Lean record. Manual admission of RH, C1 and Step 4 remains open.

## Trace the comparison

Zeta-23 [PR 342](https://github.com/HMarcusWH/zeta-23-lean/pull/342) used the [Round 8 reproduction option](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/research/round8-native-20261214/specification/BUILD.md#8-shortcuts-and-strict-alternatives). The [source lock](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/research/S5Transfer/sources.json) binds Zeta-23 `cabedaba`, OpenAI `0a7d702b` and Encabulator `d82dd206`. The isolated build excludes the upstream terminal modules and inherited arithmetic routes. The local proof uses four suppliers.

| Stage | What the proof uses | What must survive a transfer |
| --- | --- | --- |
| Detect excess | [`primeTarget`](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/OAI/NumberTheory/ExtendedRiemannHypothesis/Primes/Theorem.lean#L123) reflects a violating zero to the right, finds a Frobenius pole over a normal closure, applies a Gaussian explicit formula, selects a weight and rounds it to bands. | Failure must force arbitrarily large bad scales with fixed parameters. The same field supplies the Chebotarev hypothesis. |
| Fix the scale | [`hasDigitPrimes`](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/OAI/NumberTheory/ExtendedRiemannHypothesis/Primes/Digit/Exists.lean#L128) gives a digit prime $q>10^6$. Instantiate the preceding result for that prime to select the automorphism and [scale parameters](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/OAI/NumberTheory/ExtendedRiemannHypothesis/Primes/Scale.lean#L56). | The field and prime stay fixed. Here $m=b^J=q^u$, $J\ge100000$, $X=m^2b^{100}$, and height is $b$. |
| Cap the gain | [`arithmeticBound`](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/OAI/NumberTheory/ExtendedRiemannHypothesis/Activation/Theorem.lean#L109) fixes global and residue prices. Low and high sensors plus extraction give a cap of 5. Its [public type](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/OAI/NumberTheory/ExtendedRiemannHypothesis/Activation/Statement.lean#L27) only needs some cap $B$. | A single price pair works across admissibility budgets $C$. For each $C$, the cap applies eventually to every admissible configuration on any scale with excess. |
| Build large gain | [`gainLowerBound`](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/OAI/NumberTheory/ExtendedRiemannHypothesis/Comparison/UnboundedGain.lean#L32) constructs digit circuits. The [assembly](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/OAI/NumberTheory/ExtendedRiemannHypothesis/DigitSum/UnboundedGain.lean#L22) chooses one positive lane count for finitely many digits and telescopes across precision levels. | For the **same prices**, fix $C$ before requesting gain $R$. Every sufficiently large scale admits a witness. This construction needs no prime excess. |

The [shared definition](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/OAI/NumberTheory/ExtendedRiemannHypothesis/Comparison/Gain.lean#L52) includes the low signals, height and tag tests. For $n>0$ lanes, the gain is the final centered price less the original centered price and all low charges, divided by $n$. Dropping a charge or using a different witness changes the comparison.

[`eventual_no_excess`](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/S5Transfer/Tensor.lean#L20) takes the lower budget $C$, obtains the corresponding upper cap $B$, then requests $R=B+1$. Beyond **both** cutoffs, excess would give $B+1\le G\le B$ for the constructed witness. This rules out frequent excess. [`tensor_critical_line` and `tensor_rh`](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/S5Transfer/Tensor.lean#L33) conclude confinement and specialize it to the rational field.

## Which arguments generalize?

- **Common scales.** The [generic proof](../companions/discovery/gain-lean/Proofs.txt) only needs a transitive comparison, a request outside each cap, and scales with natural height. It allows arbitrary witness types varying by scale. The [counterexamples](../companions/discovery/gain-lean/Controls.txt) show why changing the price or choosing $C$ after $R$ fails. Two cofinal sets can be disjoint even if both meet every height.
- **Uniform selection.** The [paper construction](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/S5-Transfer.tex#L183) smooths a final moment, isolates a dominant pair, and rounds one lift per cell for every dilation at once. For finite interval problems, collect breakpoints from **all** allowable choices, then check endpoints and one point per open cell where membership is constant. A candidate may pass every dilation separately by using different lifts. Require a single selection across the full arrangement. The separation estimates, concentration bound and contour argument are problem-specific. The Lean proof uses its own scales and Gaussian reduction.
- **Consequences.** [Zero displacement](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/S5Transfer/Closed.lean#L8) follows from RH. The [fixed-order rate](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/S5Transfer/OrderOne.lean#L39) gives both inequalities simultaneously for every sufficiently large admissible horizon, yielding `S5Abs 1` and `S5Contract 1 0`. Using these as independent inputs for RH would be circular. Separately, [`final_moments_of_expansion`](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/S5Transfer/Check.lean#L28) retains [`Expansion`](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/S5Transfer/Moments.lean#L416), which needs one positive exponent saving uniform across the entire final block. A finite list of moments cannot supply that premise.

## Try the two transfer cases

Run this from the Encabulator root. The [proposer](../companions/discovery/tensor_transfer.py) supplies candidate evidence. The [checker](../verification/check_tensor_transfer.py) recomputes the mathematical claims against the original goals.

```sh
python3 -I -B - <<'PY'
from pathlib import Path
import json, sys
d = Path("companions/discovery")
sys.path[:0] = [str(d.resolve()), str(Path("verification").resolve())]
import tensor_transfer as t, check_tensor_transfer as check
for name, propose, verify in (
    ("gain-exclusion", t.propose_gain, check.check_gain),
    ("simultaneous-lifts", t.propose_lifts, check.check_lifts),
):
    goal = json.loads((d / "examples" / (name + ".json")).read_bytes())
    print(verify(goal, propose(goal)))
PY
```

The [polynomial example](../companions/discovery/examples/gain-exclusion.json) has $s=1+2i$, $n=s$ and $G=(s^2-s/2-s/2)/s=s-1$. From $s=7$ onward it gives $G\ge6$ against a proposed cap of 5. For each degree-$d$ obligation the checker reconstructs the Newton coefficients from $d+1$ exact evaluations. Nonnegative coefficients give nonnegative values at every subsequent integer index because the basis functions $\binom{j}{k}$ are nonnegative there. This is the fixed-gap step in the Lean argument. The implication from excess to the cap remains an explicit premise. The example supplies neither actual tensor prices nor a bound outside the chosen progression.

The [lift example](../companions/discovery/examples/simultaneous-lifts.json) selects option 1 in both cells, meeting all three thresholds exactly. A negative result requires exhaustive replay on the supplied choice sets. The caller must justify any reduction from a continuum to these finite scenarios. The [Beilinson–Soulé transfer](beilinson-soule-investigation.md) shows a second use for the same discipline. A filling must satisfy every side equation with one vector of coefficients.

## A faster finite calculation

In the [twelve original systems](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/replay/verify.py#L32), $P'-kP=w^{15}/15!$ for $k=1,\ldots,12$. Writing $P$ and an arbitrary right side in the divided-power basis $w^i/i!$ gives

$$
c_{r+1}=0,\qquad c_{i+1}-k c_i=b_i,\qquad c_i=(c_{i+1}-b_i)/k .
$$

For $k\ne0$, one backward pass gives the unique coefficients, including $-k^{i-r-1}$ for a single top-degree term. At $k=0$ integrate separately, allowing a higher degree and an integration constant. A general one-sided bidiagonal row $d x+e a=b$ uses $(b-ea)/d$ in dependency order. The [solver](../companions/discovery/strategy/displacement.py) can use linear arithmetic for the recurrence. Reading the dense matrix and independently checking its structure still require quadratic work.

A transfer test used $b_i=(-1)^i(i+3)/(i+2)$, $k\in\{-3/2,1/3,5,-1\}$ and dimensions 3, 5, 9, 16 and 24. All 20 structured solutions matched the recurrence exactly. The general [strategy contract](../companions/discovery/strategy/problems.py) rejected all four dimension-32 probes at its size limit. These were capacity checks.

The [Rust arbitrary-precision implementation](../profiles/arbitrary-precision/src/divided_power.rs) takes the coefficients directly in ascending degree order. It avoids the dense matrix entirely. For $n$ coefficients, construction uses $1+2n$ metered calls and low-to-high replay uses $1+3n$. The [tests](../profiles/arbitrary-precision/tests/divided_power.rs) exercise a separate family of signed inputs up to length 257. These counts measure arithmetic calls. Bit complexity still depends on the fractions.

## Reproduce the evidence

At [Zeta-23 `c60de92b`](https://github.com/HMarcusWH/zeta-23-lean/tree/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad) the following commands passed. The [archived build record](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/research/S5Transfer/verification/result.json) covers 1,397 modules at `9b8e3bf5` under Lean 4.34.1. The audit checks stored logs, staged source digests and axiom lists. A fresh endpoint compilation requires the separate [offline build](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/research/S5Transfer/README.md#run-offline).

```sh
S5=research/S5Transfer
python3 -I -B "$S5/test_build.py"
python3 -I -B "$S5/build.py" sources
python3 -I -B "$S5/verify_receipt.py"
python3 -I -B "$S5/build.py" replay
python3 -I -B "$S5/build.py" reconstruct
```

The replay queried 37 entries in a 219-node OPICA graph, checked 68 Möbius identities, a low-zero grid and disk, 16 signed moments at four horizons, 12 systems, 33 inequalities and 55 negative controls. Reconstruction matched all nine evidence files byte for byte. The [dependency checks](https://github.com/HMarcusWH/zeta-23-lean/blob/9b8e3bf5a7111ec0c03d9b7f2b3a90f2be694788/research/S5Transfer/replay/verify.py#L126) reject a cycle, a missing supplier and disallowed context. They check the declared paper graph. Lean separately checks theorem dependencies.

### Test the archived problems against another Encabulator checkout

From the Encabulator root, point `ZETA` to that Zeta-23 checkout. Only JSON data comes from Zeta-23. Running this with the [alpha.8 source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/d5c6fc410671c50657682a88e606fdebc527e5db) reproduced the 45 certificate objects from the [alpha.7 source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994) and rejected each changed goal.

```sh
ZETA=../zeta python3 -I -B - <<'PY'
import json, os, sys
from pathlib import Path
src = Path("companions/discovery").resolve()
sys.path[:0] = [str(src), str(src / "analysis")]
from strategy import engine, check
import proof_graph as graph

def read(name):
    data = Path(os.environ["ZETA"]) / "research/S5Transfer/replay/evidence"
    return json.loads((data / (name + ".json")).read_bytes())

def reject(check_goal, goal, proof):
    try:
        check_goal(goal, proof)
    except (ValueError, ArithmeticError):
        return
    raise RuntimeError("changed goal accepted")

systems, plans, proofs = map(read, ("primitive", "plans", "proofs"))
assert len(systems) == 12 and len(plans) == 33 and plans.keys() == proofs.keys()
for k, case in systems.items():
    p, e = case["problem"], case["evidence"]
    run = engine.solve(p, "structured", 1_000_000, 4096)
    assert run["status"] == "verified" and run["evidence"] == e
    assert check.admit(p, e)["result"]["solution"] == case["answer"]
    p["matrix"][1][1] = str(1 - int(k))
    reject(check.admit, p, e)
for k, p in plans.items():
    e = proofs[k]
    assert graph.construct(p)[0] == e
    result = graph.verify(p, e)
    assert result["status"] == "established" and not result["unresolved"]
    p["nodes"][0]["goal"]["coefficients"][0][0][0] = "-1"
    reject(graph.verify, p, e)
print("45 certificate matches and 45 changed goals rejected")
PY
```
