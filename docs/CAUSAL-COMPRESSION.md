# Interacting integral complexes

Use this workflow when a differential can couple different periods, when a map must respect relations, or when an inverse tower has torsion. For a finite cochain complex of arbitrary supported length or independent copies over the integers, start with [blockwise integral compression](INTEGRAL-COMPRESSION.md). The [IC00–IC13 plan](INTEGRAL-COMPRESSION-PLAN.md) explains the scope of each extension.

## Try a calculation

Start the [MCP server](../companions/mcp/README.md#compose-several-checked-steps) from this checkout with `--profile solver-composition`. Call `engine_status` with `{"guide":"composition:causal_complex"}`. Send its `arguments` to `composition_plan`, then to `composition_solve`. Save the original request independently. Give a second client the same request, `"action":"check"` and the full `proof`. The reviewing client needs the matching Python package and no native producer.

| Model guide | Shipped question | Replayed answer |
| --- | --- | --- |
| `composition:causal_complex` | [Does the completed complex converge strongly?](../companions/solver/examples/composition/causal_complex.json) | Yes. One target coordinate survives at the origin and a class of order two survives at every subsequent period. |
| `composition:presented_map` | [Does the image contain the prescribed element?](../companions/solver/examples/composition/presented_map.json) | Yes. The image has index two, so this does not prove surjectivity. |
| `composition:integral_tower` | [Does the derived inverse limit vanish?](../companions/solver/examples/composition/integral_tower.json) | Yes. The images stabilize after two periods. The inverse limit has order three. |

At the outer level `checked` means independent replay succeeded. Read `verification.conclusion.status` on solve and `conclusion.status` on check. Only `certified` meets the requested positive objective. An `obstructed` answer identifies a specific failure. An `unknown` answer may still contain useful partial results. A missing provider, exhausted budget, malformed input or rejected certificate is a separate operational outcome.

## Why assembly matters

The [48 checked requests](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/measurements/pr64/README.md#replay-the-48-proofs) exercise this distinction. RE2 can now find a block when there is no scalar unit, undo reversible polynomial shears and use a one-way projection to certify incompleteness. The [implementation plan](CAUSAL-CLOSURE.md) explains how the original requests are scored.

Write $z$ for the right shift, inserting a zero at the origin. The first example has two different cells in each period and two coefficient matrices. Its differential and reduced differential are

$$
D(z)=\begin{pmatrix}1-z & 1\\1-z & 1+2z\end{pmatrix},
\qquad S(z)=1+2z-(1-z)(1-z)^{-1}=2z.
$$

Solving $(1-z)u=v$ requires prefix sums. On a product this works for every sequence. In the prefix topology the completion of the direct sum is that product. But the impulse $(1,0,\ldots)$ has preimage $(1,1,\ldots)$, outside the direct sum. All finite prefixes can pass even when the inverse on finite support fails.

Change the nested subject and plan each question again. A proof for one assembly cannot be reused for another.

| Edit to the shipped question | Objective | Status and reason |
| --- | --- | --- |
| Use `product` | `strong` | `certified` with the same target as the completion |
| Use `direct_sum` | `compression` | `obstructed` because the selected pivot needs an infinite inverse |
| Use `direct_sum` | `strong` | `obstructed` because the projection $[-1\ \ 1]$ detects the repeated order-two classes of $2z$ |
| Use `direct_sum` and set $C=1$ | `strong` | `unknown` because the pivot fails and the correction $-1/(1-z)$ needs infinite support |
| Use `direct_sum` and replace both occurrences of $1-z$ by $1$ | `strong` | `obstructed` because the surviving order-two classes admit compatible prefixes with no finite-support lift |
| Use `product` and $A=1-z$, $B=C=1$, $F=0$ | `strong` | `unknown` with confirmed compression because $-1/(1-z)$ lies outside the supported target calculation |

### Encoding and proof

A `causal_complex` is a two-term complex over the nonnegative periods. The filtration at $s$ consists of sequences whose first $\max(s,0)$ periods vanish. Each of 1–8 nonempty `cells` lists three ranks `[pivot, remaining source, remaining target]` between 0 and 42 subject to the aggregate bounds. Sum these ranks to get $p,x,y$. Put all pivot coordinates first, then the remaining coordinates, preserving phase order within each group. Each of the 1–7 `bands` has $p+y$ rows and $p+x$ columns. Entry values are canonical decimal strings with at most 64 magnitude bits. Band $j$ takes input from $j$ periods earlier. Negative indices contribute zero. A period can contain arbitrary internal mixing. All its phases share one filtration level.

With an explicit pivot, $1\le p\le42$ and $0\le x,y\le6$. Count all $b$ supplied bands, including trailing zeros. For the greatest coefficient magnitude bit length $h$, admission requires both

$$p^4 b^2 \le 3\,211\,264,\qquad
(p+1)(h+\operatorname{bitlength}((p+1)b))\le2048.$$

For example, the identity with cells `[[42,0,0]]` fits in one band. Adding even one zero band exceeds the work limit. A rank of 43 is outside the domain. At seven bands rank 16 fits the work limit exactly and rank 17 exceeds it. With 42 pivot coordinates and one band, a 41-bit off-diagonal entry fits but a 42-bit entry exceeds the witness bound. The [CLI tests](../companions/solver/tests/test_ic_causal.py) build these examples and replay the admitted witnesses. Transport and request budgets still apply.

With every pivot count zero, the initial source and target widths must each be 1–7. The solver selects the first signed unit in row-major order in the constant band. On a direct sum it also checks that the same entry in every later band is zero. It swaps that row and column into the first positions at every lag. The `selected` field in the proof, conclusion and prefix gives the zero-based scalar pair `[row,column]`.

If there is no eligible scalar, the solver tries square minors of sizes 2 through $\min(7,x,y)$ in increasing size, then lexicographic row order, then lexicographic column order. The first eligible block gives `selected={"rows":[...],"columns":[...]}`. Its listed coordinates move to the front of each band. The other coordinates retain their relative order. The checker recomputes the selection. A null selection means this search found no pivot and the objective remains open. To request a specific pivot, put it first in every band and supply its rank explicitly.

Write $D=\left(\begin{smallmatrix}A&B\\C&F\end{smallmatrix}\right)$, $d=\det A$, $H=\operatorname{adj}A$ and $N=dF-CHB$. On products and completions $d(0)=\pm1$ suffices for the inverse $H/d$. The direct sum additionally requires $d$ constant. The Schur operator is $N/d$. The correction in the source inclusion is $-A^{-1}B$, the correction in the target projection is $-CA^{-1}$ and the contracting homotopy uses $A^{-1}$ on the eliminated coordinates. The recurrences use only earlier coefficients, so every smaller prefix agrees with the corresponding restriction.

The [independent checker](../verification/check_ic.py) bounds the degrees of $d,H,N$ by $pr,(p-1)r,(p+1)r$ for maximum lag $r$. It recomputes minors and bordered determinants at $(p+1)r+1$ distinct integer points, including singular evaluations. The degree bound makes this a polynomial identity test. Displayed prefixes alone provide no such guarantee.

### Target and obstructions

A successful pivot can leave a reduced operator with more than one lag. The residual proof node may supply `shears`. Each step `[axis,target,source,lag,factor]` adds the indicated multiple of $z^{\text{lag}}$ times a distinct source row or column to the target. Use `"row"` or `"column"`, zero-based indices, lag 1–42 and a nonzero signed decimal string with at most 64 magnitude bits. The inverse negates the factor. Both maps preserve filtration and finite support, so the transformed target has the same filtered cohomology. For example subtracting $z$ times the second row from the first undoes $I+zE_{12}$.

Rust tries to cancel the first discrepant coefficient, with at most 128 trials and 16 steps in a witness. Each intermediate numerator must have degree at most 42 and coefficients of at most 512 magnitude bits. The checker replays every operation on the full numerator. `integral-prefix` still returns the Schur operator in the selected coordinates before these changes. An unsuccessful normalization leaves a `strong` objective open.

When the original or transformed numerator equals $d z^k M$ for a constant integral matrix $M$, the checker independently computes the Smith factors of $M$. The zero operator uses $k=0$. In degree zero the cohomology is a sequence of kernel elements. In degree one it has $k$ initial copies of the entire target followed by a sequence of cokernel classes. Thus `head_free` counts $ky$ free coordinates **once**. The kernel rank, cokernel rank and torsion factors apply **per period**. No uniform bound on the number of input periods is assumed.

For this residual the cycle tower stabilizes and the double filtration eventually vanishes, giving `re_zero` and `w_zero`. The target still has to be complete. In the product the kernel admits a retraction by keeping the zero Smith columns in domain coordinates. The resulting target filtration is exhaustive, separated and complete. On the direct sum it is complete exactly when the repeated kernel and cokernel vanish. The finite head causes no problem. The solver reports strong convergence for the filtration on ordinary cohomology. It does not derive vanishing from transport alone.

### One-way obstruction on a direct sum

If $d(0)=\pm1$ but $d$ is nonconstant, the selected pivot fails on finite support. For `strong` only, the solver tests whether $P=-CH/d$ is an integral polynomial by exact division and multiplication back. The residual node can then carry `projection.correction` and `projection.residual` for $P$ and $S=F+PB$. The checker verifies

$$
[P\quad I]D=[0\quad S]
$$

as a polynomial identity through degree $(p+1)r$. The correction has degree at most $pr$. Both series use lag-first matrices with canonical decimal coefficients of at most 512 magnitude bits.

Suppose $S=z^k M$ and $\operatorname{coker} M$ contains a nonzero class. Put that class in each successive tail period and lift the partial sums through the lower output coordinates. The lifts give compatible prefixes in the original cohomology. A finite-support limit would map under $[P\quad I]$ to a finite-support limit in the projected cokernel, which is impossible. A finite head or a repeated kernel alone gives no such witness.

The answer has `compression=false`, `pivot_obstruction="infinite_inverse"`, `obstruction="incomplete_target"` and `convergence=null`. All Smith, RE and W data under `projected_target` describe the quotient alone. No inverse or prefix contraction is available. If this projection cannot prove incompleteness, the failed pivot by itself leaves `strong` unknown. The `compression` objective still reports the failed pivot.

### Direct sums in a convergence composition

For a `contracted_convergence` question on a colimit with automatic coordinates, the solver can also try nonconstant scalar pivots with unit constant term. Exact column divisibility filters proposals. The reviewer repeats the row operation against the original matrix. This can certify the one-way obstruction above even when automatic compression finds no inverse.

There is a second way to refute strong convergence. An invertible polynomial shear $U$ preserving the filtration can put the first column of $UD$ in the form $u(1-az)e$, with $u=\pm1$ and $a\ne0$. In the polynomial cokernel, $[e]=(az)^n[e]$ for every $n$. Thus the class belongs to every filtration step. A rational row $L$ with $L(UD)(1/a)=0$ and $Le=1$ proves that the class is nonzero. The filtration is not separated. This argument uses evaluation of polynomials and does not apply to arbitrary power series.

The `nonseparated_target` result leaves `convergence` null. It gives no Smith invariants or contraction. [Lean](../companions/boardman/lean/CausalNonseparation.lean) checks the general induction and obstruction. The individual shear, evaluation and functional are checked computationally. The [regression family](../companions/solver/tests/test_nonseparation.py) includes the $a=0$ boundary where this argument is unavailable.

## Presented groups and towers

For `presented_map` the columns of $P,Q$ generate source and target relations. A matrix $F$ must send every column of $P$ into the image of $Q$. Each ambient rank is 1–6 with 0–6 relation columns. Use one empty row per generator for a free presentation. Entries and `rhs` are canonical signed decimal strings of up to 256 magnitude bits. The [checker](../verification/check_ic_presented.py) verifies the unimodular transformations and inverses, the kernel presentation, the image, the cokernel and each deletion modulo the target relations. The retained columns are inclusion-minimal. No minimum cardinality is claimed.

- `member` asks whether $Fx+Qy=b$ has an integral solution.
- `primitive` asks whether the cokernel is torsion-free. A free part can remain.
- `section` asks for compatible lifts of the target generators, including their order relations. The [reduction modulo two](../companions/solver/examples/integral/extension.json) from $\mathbb Z/4$ onto $\mathbb Z/2$ is surjective and does not split. Every lift of the nonzero class has order four.

For `integral_tower` use modulus `"0"` for the integers or a modulus of at least two for a cyclic group. The nonempty period contains up to 16 multipliers. Both modulus and multipliers use decimal strings of at most 64 magnitude bits. Passing to every full period gives the cofinal tower with multiplier $a$ equal to their product. In modulus $m$ the images have divisors $\gcd(m,a^n)$. Stabilization gives the Mittag-Leffler condition and vanishing derived limit. On the integers a zero multiplier leaves the trivial limit and a unit leaves an infinite cyclic limit, reported as `limit_order="0"`.

For $|a|>1$ on the integers, the difference pattern $1,0,1,0,\ldots$ cannot equal $x_i-a x_{i+1}$. Iterating in pairs would force $(1-a^2)x_0-1$ to be divisible by every $a^{2n}$, hence zero, which is impossible over the integers. This proves a nonzero derived-limit class for that tower. It says nothing about an unrelated whole-plane obstruction.

## Reproduce from a checkout

Use a fresh output directory for each run. These examples use Cargo's default target directory unless `CARGO_TARGET_DIR` is set.

```sh
cargo build --release --locked --manifest-path companions/mcp/native/Cargo.toml
cli="${CARGO_TARGET_DIR:-companions/mcp/native/target}/release/encabulator-solver"
q=companions/solver/examples/composition/causal_complex.json
"$cli" compose-plan --request "$q"
python -IB companions/discovery/composition.py solve --solver "$cli" --request "$q" --out NEW_DIR
python -IB companions/discovery/composition.py check --request "$q" --proof NEW_DIR/proof.json
python -IB - "$q" <<'PY'
import json, pathlib, sys
q = json.loads(pathlib.Path(sys.argv[1]).read_bytes())
s = q["objects"][q["subject"]]
pathlib.Path("PREFIX.json").write_text(json.dumps(dict(subject=s, levels=8)))
PY
"$cli" integral-prefix --request PREFIX.json
"$cli" integral-solve --request companions/solver/examples/integral/extension.json
```

`integral-prefix` expands 1–64 coefficients for inspection, subject to the arithmetic budget. `integral-solve` takes a bare subject. Use the composition commands for the full proof, original objective and independent review.

For an individual Lean proof of **compression**, choose an explicit product or completion pivot, set the nested subject objective to `"compression"` and the outer `objective.formal` to `true`. Supply `--lean /installed/lean` to both Python commands. The [translator](../verification/check_composition_causal.py) emits the concrete coefficients and checks the filtered contraction, prefix compatibility and transport. Even in a formal compression receipt, any accompanying `convergence` fields are computational. Other new objectives use computational replay. A generic theorem or a benchmark proof never marks an arbitrary request as formally solved.

| Offline test | Coverage |
| --- | --- |
| [Presented maps](../companions/solver/tests/test_ic_presented.py) | 91 cases, 16 witness mutations, eight invalid inputs and an alternate valid lift |
| [Causal operators](../companions/solver/tests/test_ic_causal.py) | 94 solves, 12 compatible prefixes through lag 63, 11 altered certificates and ten invalid requests |
| [Pivot tests](../companions/solver/tests/ic_automatic.rs) and [independent review](../verification/test_causal_replay.py) | Nonleading blocks, ordering, exact tails, shear budgets and projection controls |
| [Composition](../companions/solver/tests/test_ic_composition.py) | Policy, budgets, towers, assembly changes and generated Lean proofs |
| [Lean qualification](../companions/boardman/tests/test_schur_lean.py) | [Contraction](../companions/boardman/lean/CausalSchur.lean), [product target and benchmark](../companions/boardman/lean/CausalTarget.lean) and [finite support](../companions/boardman/lean/CausalSupport.lean) |
| [Installed MCP](../companions/mcp/tests/test_ic_mcp.py) | Guided requests, native-free checking, altered evidence and recovery advice |
