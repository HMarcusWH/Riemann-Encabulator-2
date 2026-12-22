# From spectral research to a hidden-rank certificate

The Encabulator can determine the least possible rank of an unknown positive
semidefinite matrix from a few aggregate constraints. It constructs an attaining
example and a certificate excluding every smaller rank, without constructing
the unknown matrix.

This case study follows one complete path from a research source to an
executable method and a synthetic application outside analytic number theory.
It also separates the native Rust decision from the Python certificate and
the mathematical argument from its formalized scalar components.

[Contribution catalogue](../NOVELTY.md) · [Executable capabilities](../CAPABILITIES.md) ·
[Research extraction map](RESEARCH_EXTRACTION_MAP.md)

## 1. Research source: rank from traces and spectral information

The starting point is the rank–trace inequality in
[Anthropic's paper, Lemma 3.2](https://assets.claude.com/95c246936988e43127bc6b2ceb7077c1dad2d68e.pdf),
formalized in
[Zeta23's pinned RankTrace.lean](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/LinAlg/RankTrace.lean).
The formalization credits Anthropic. It proves the relative-weight-two
inequality for every positive common-scale coefficient, including its `c = 2`
specialization. Common-scale optimization was therefore already available
in the source mathematics.

The useful question is broader than computing the rank of a supplied matrix.
Suppose a positive semidefinite component `A` is hidden inside a Hermitian
sum `S = A + B`. What must its rank be if we know traces, an energy bound,
and how many positive eigenvalues `B` can have? Such information can survive
when the individual matrix entries are unavailable.

The underlying tools include the spectral theorem, Cauchy–Schwarz, and
completion of squares. Their computational value comes from turning a
question about all admissible matrices into a scalar inequality. The
[source correspondence and derivation](../companions/discovery/analysis/RANKBOUND.md#evidence-and-derivation)
make the inherited mathematics and the extension explicit.

## 2. Generalization: relative weights and an exact uncertainty class

For Hermitian matrices of dimension `n`, define the admissible class by

$$
A\succeq0,\qquad
\operatorname{tr}A\le a,\qquad
\operatorname{tr}(A+B)\ge T,\qquad
\|A+B\|_F^2\le F,\qquad n_+(B)\le p.
$$

Here `n₊` counts strictly positive eigenvalues with multiplicity,
`1 ≤ n`, `0 ≤ p ≤ n`, and `a,F ≥ 0`. The number `F` bounds the
**squared** Frobenius norm. The trace constraints are one-sided; replacing
them by different measurements changes the problem.

Two related additions are documented in the repository:

1. **Optimize the relative weight.** Writing `b = T − a`, the
   weighted lower bound for `F > 0` is

   $$
   \operatorname{rank}A\ \ge\
   \frac{(a+\lambda b)_+^2}{F}-p\lambda^2,\qquad \lambda\ge1.
   $$

   Rounding upward and flooring at zero gives an integer bound.
   This varies the relative weight in addition to the inherited common
   scale. The Python `trace-rank` profile derives and checks the aggregates
   from supplied factors; its input contract is different from the
   scalar-only `hidden-rank` operation.

2. **Solve the aggregate problem exactly.** The
   [hidden-rank derivation](../companions/discovery/analysis/OPTIMALITY.md)
   gives the minimum over the entire stated class, together with
   attainment and exclusion witnesses. A larger rank may be present in a
   particular object; the answer is the least rank consistent with the
   information supplied.

These are precise additions to the credited source result. Historical
priority for the resulting formulation remains unassessed.

## 3. Executable reduction: two scalar blocks

Put `t = max(T, 0)`. For each rank capacity `0 ≤ r ≤ n − p`, define

$$
E_r=\min_{0\le x\le\min(a,t)}
\left(\frac{x^2}{r}+\frac{(t-x)^2}{p}\right).
$$

An empty block can carry only zero trace: use `0²/0 = 0` and treat
a nonzero numerator over zero as infinite. For positive `r,p` the
minimizer is

$$
x=\min\left(a,\frac{tr}{r+p}\right).
$$

The least feasible rank is the first `r` with `E_r ≤ F`. If no such
capacity exists, the constraints are incompatible. If `t = 0`, the zero
pair works and the answer is zero.

**Why every admissible pair obeys this bound.** There is an
`(n − p)`-dimensional subspace on which `B` is nonpositive. Compress
`S` to that subspace and its complement. The positive part of the first
compression has trace at most `a` and at most `rank A` positive
directions. Applying Cauchy–Schwarz to the two spectra bounds the required
energy below by the scalar expression. Off-diagonal blocks add
nonnegative energy. This argument does not assume that `A` and `B`
commute.

**Why the bound is attainable.** Put `x/r` on `r` diagonal entries
of `A` and `(t − x)/p` on `p` disjoint diagonal entries of `B`.
Leave all other entries zero. The resulting pair meets the aggregate
constraints whenever `E_r ≤ F`.

**Why a certificate needs no rank search.** For slopes `0 ≤ u ≤ v`,
any competing capacity `r` must satisfy

$$
F\ge 2\big(vT-(v-u)a\big)-ru^2-pv^2.
$$

The certificate supplies slopes for `r = k − 1` when claiming a
minimum rank `k > 0`. If the right side is strictly greater than
`F`, every smaller rank is excluded as well. Replay checks that
inequality and the attaining pair directly. It does not rerun an
optimizer. The
[complete derivation and endpoint conventions](../companions/discovery/analysis/OPTIMALITY.md#exact-solution)
also cover zero capacities and infeasibility.

## 4. Native Rust: decide without materializing matrices

From a repository checkout, with Rust 1.100.1 installed, run:

~~~sh
cargo +1.100.1 run --quiet \
  --manifest-path companions/analytic-core/Cargo.toml \
  --target-dir target/analytic-core --release --locked --offline -- \
  hidden-rank 1000000000 100 100 100 1/100
~~~

Expected output:

~~~text
999900
~~~

The five arguments are `n,p,a,T,F`. The native
[`minimum_rank` implementation](../companions/analytic-core/src/lib.rs)
uses monotonicity of `E_r` to search scalar rank capacities, with at
most 31 probes over its dimension limit of one billion. Its rational
arithmetic uses checked signed 128-bit components and can refuse oversized
intermediate calculations.

The CLI returns one integer: the least feasible rank, or `-1` for
infeasibility. Invalid input and arithmetic exhaustion are errors,
not infeasibility certificates. This native command does **not** emit the
Python JSON proof format. The
[analytic-core contract](../companions/analytic-core/README.md)
specifies the input ceilings and return statuses.

## 5. Synthetic application: a hidden positive signal

Consider a synthetic signal-decomposition problem in four channels. Let
`A` represent a positive semidefinite signal operator, such as a
covariance contribution, and let `B` represent a Hermitian signed
perturbation. We assume the perturbation has at most one positive
eigenvalue. This assumption permits negative directions; it does not
assert that every admissible `B` is a covariance matrix.

Suppose independently established bounds give
`tr A ≤ 3`, `tr(A + B) ≥ 12`, and `‖A + B‖²_F ≤ 84`.
The question is how many independent positive signal directions are
necessary.

An attaining pair is

$$
A=\operatorname{diag}(1,1,1,0),\qquad
B=\operatorname{diag}(0,0,0,9).
$$

It has rank three, signal trace three, total trace twelve, and squared
energy `1 + 1 + 1 + 81 = 84`. A competing rank-two signal needs
energy at least

$$
\frac{3^2}{2}+\frac{(12-3)^2}{1}=\frac{171}{2}=85.5.
$$

Thus rank three is forced and attained. Reducing the energy ceiling to
83 makes the entire class infeasible, since the maximum useful signal
capacity is `n − p = 3` and already needs energy 84.

The same small example shows what relative-weight optimization adds.
Using its actual traces `a = 3` and `b = 9` gives:

| Evaluation | Certified rank lower bound |
| --- | ---: |
| Source expression at common scale one and relative weight two | 0 |
| Optimize the inherited common scale, keeping relative weight two | 2 |
| Optimize the common scale at equal relative weight one | 1 |
| Optimize the relative weight as well: `λ = 9` | 3 |

These controls are reproduced by the
[trace-rank tests](../companions/discovery/analysis/test_rankbound.py).
The example is a synthetic mathematical application, not an empirical
signal-processing result. Applying it to measurements requires separately
justifying the bounds and positive-index premise.

At the larger dimension, the scalar goal

~~~json
{"kind":"hidden-rank","n":1000000000,"p":100,"a":"100","T":"100","F":"1/100"}
~~~

has minimum rank `999900`. Its attaining pair has `999900` signal
entries equal to `1/10000`, `100` disjoint perturbation entries
equal to `1/10000`, and `999000000` remaining zero entries.
Here the trace cap is inactive, so the elementary expression
`E_r = 10000/(r + 100)` already explains the optimum. This large
example demonstrates the avoided representation cost; the small example
above demonstrates the stronger bound from relative weights.

## 6. Construct and replay the Python certificate

Use Python 3.12 from the repository root. The following commands create
fresh outputs in a temporary directory, keeping the checked-in samples
unchanged. The proof writer requires a new output filename.

~~~sh
run_dir=$(mktemp -d)
analysis=companions/discovery/analysis/analysis_cli.py
goal=qa/analysis/samples/31-hidden-rank.goal.json
python3 -B "$analysis" prove "$goal" "$run_dir/large.proof.json"
python3 -B "$analysis" verify "$goal" "$run_dir/large.proof.json" \
  > "$run_dir/large.result.json"
python3 -B - "$run_dir" <<'PY'
import json
import sys
from pathlib import Path

directory = Path(sys.argv[1])
report = json.loads((directory / "large.result.json").read_bytes())
result = report["results"][0]
assert report["status"] == "established" and result["feasible"]
assert result["minimum_rank"] == 999900
assert result["excluded_through_rank"] == 999899
assert result["used_energy"] == "1/100"
assert result["strict_energy_gap"] == "1/99999900"
size = len((directory / "large.proof.json").read_bytes())
assert size == 266
print(f'minimum rank: {result["minimum_rank"]}')
print(f'excluded through rank: {result["excluded_through_rank"]}')
print(f'canonical proof envelope: {size} bytes')
PY
~~~

The `prove` command first prints its JSON result. The final summary is:

~~~text
minimum rank: 999900
excluded through rank: 999899
canonical proof envelope: 266 bytes
~~~

The envelope binds the canonical goal through a SHA-256 digest. Its
mathematical witness contains the proposed rank, the signal trace, and
two dual slopes. The verifier reconstructs the diagonal blocks and checks
the strict exclusion inequality; for rank `999899` the excess energy is
exactly `1/99999900`.

The 266-byte figure describes this canonical serialized proof envelope,
including its digest and format fields. It excludes the separate goal,
the checker executable, and the mathematical development justifying the
checking rule. It is not a compressed representation of an arbitrary
billion-dimensional matrix.

The smaller examples use the same commands with
[case 29](../qa/analysis/samples/29-hidden-rank.goal.json)
and [case 30](../qa/analysis/samples/30-hidden-rank.goal.json):

| Goal | Replayed conclusion | Strict energy gap | Proof envelope |
| --- | --- | ---: | ---: |
| `n=4,p=1,a=3,T=12,F=84` | Minimum rank 3; ranks through 2 excluded | `3/2` | 238 bytes |
| `n=4,p=1,a=3,T=12,F=83` | Infeasible; capacities through 3 excluded | `1` | 230 bytes |
| `n=10⁹,p=100,a=100,T=100,F=1/100` | Minimum rank 999900 | `1/99999900` | 266 bytes |

## 7. Check rejection and understand the verification boundary

Keep the previous shell variables. Change only the claimed lower-bound
witness, leaving the goal and its digest untouched:

~~~sh
python3 -B - "$run_dir" <<'PY'
import json
import sys
from pathlib import Path

directory = Path(sys.argv[1])
proof = json.loads((directory / "large.proof.json").read_bytes())
proof["proofs"][proof["target"]]["dual"] = ["0", "0"]
(directory / "altered.proof.json").write_text(json.dumps(proof), encoding="ascii")
PY
if python3 -B "$analysis" verify "$goal" "$run_dir/altered.proof.json" \
  > "$run_dir/altered.result.json"; then
  echo "Unexpected acceptance of an altered witness" >&2
  exit 1
else
  status=$?
  test "$status" -eq 2
fi
python3 -B - "$run_dir" <<'PY'
import json
import sys
from pathlib import Path

result = json.loads((Path(sys.argv[1]) / "altered.result.json").read_bytes())
assert result["status"] == "rejected"
assert result["reason"] == "dual bound fails to exclude the competing rank"
print(result["status"] + ": " + result["reason"])
PY
~~~

Expected output:

~~~text
rejected: dual bound fails to exclude the competing rank
~~~

The separate replay path checks the supplied witness without running the
proposal algorithm. Producer and checker still share the Python module,
rational parser, envelope rules, and underlying mathematics. Separate
execution and rejection tests are evidence of that checking behavior;
they are not an organizationally independent mathematical review.

| Evidence layer | What it establishes | Remaining boundary |
| --- | --- | --- |
| [Pinned source theorem](https://github.com/HMarcusWH/zeta-23-lean/blob/f6471f0e2027e2aaaca1315e0768826ee01e5840/Zeta23/LinAlg/RankTrace.lean) | The inherited rank–trace result and its common scaling | The new relative-weight and aggregate-optimum derivations have their own obligations |
| [Written matrix argument](../companions/discovery/analysis/OPTIMALITY.md) | Necessity, attainment, and exclusion for the stated Hermitian class | The full reduction from matrices to scalar premises is not formalized in Lean here |
| [Local Lean modules](../companions/discovery/analysis/optimality-lean/README.md) | Scalar minimization, a quantitative gap, and the dual inequality | They do not prove the entire Rust or Python implementation correct |
| [Rust decision](../companions/analytic-core/src/lib.rs) and [Python certificate replay](../companions/discovery/analysis/minrank.py) | Bounded executable decisions and checks on supplied exact data | Application premises and arithmetic limits remain explicit |
| [Aggregate regression tests](../companions/discovery/analysis/test_compositions.py) and [cross-language checks](../companions/analytic-core/cross_check.py) | Finite reference comparisons, endpoint coverage, and altered-witness rejection | Regression coverage does not replace the mathematical argument or executable refinement |

## What this example demonstrates

A dense representation at dimension `10⁹` would contain `10¹⁸`
entries. The operation never receives those entries and does not reconstruct
an unknown matrix. It solves the stated aggregate problem using scalar
data, then describes an attaining pair in a few constant-value blocks.
That is where the avoided computation comes from.

A fair comparison should include a direct scalar formula or another
structure-aware solver for the same uncertainty class. Dense elimination
on a fully supplied matrix answers a different question with different
inputs. Dimensional reduction alone does not establish a runtime speedup,
and this case study introduces no new timing benchmark.

The reusable result is a research-to-computation path: extract a spectral
inequality, generalize the question it answers, derive a finite decision
procedure, and retain a short witness that another execution can check.
The [contribution catalogue](../NOVELTY.md) places this path alongside
the engine's other mathematical and architectural contributions.
