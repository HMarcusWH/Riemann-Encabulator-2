# Beilinson–Soulé transfer to RE2

[Upstream 222d120](https://github.com/HMarcusWH/beilinson-soule-encabulator/tree/222d12022a27f716b5cfa8b3d488f16bb63ef71a) · [Earlier extraction](RESEARCH_EXTRACTION_MAP.md#relation-reduction-and-obstructions) · [Checker](../verification/check_flag_descent.py) · [Tests](../verification/test_flag_descent.py)

Given a finite dictionary of chambers with declared face decompositions, RE2 can construct the two-rank rational matrix, find a filling or a separating functional on small inputs, and replay either certificate. The geometric comparison, the completeness of the dictionary and the general vanishing problem remain outside the certificate. The upstream results below are research arguments for review. The computations check finite identities.

## What changed upstream

The earlier RE2 pencil calculations already distinguished a gap in one dictionary from a gap after admitting more moves. The new work shows which side equations a finite search must keep.

| Upstream step | What to keep in a reusable search |
| --- | --- |
| [First failure, §4](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/FIRST-ORBIT.md#4-a-universal-test) and [moving the line](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/GENERIC-LINE.md) | Fix the characteristic, weight, degree, pointed curve, group lift and orbit cycle. A transfer can grow support. In rank six a generic suspension leaves five opposite panels per moved flag. |
| [Two punctures, §§4–6](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/TWO-PUNCTURES.md) | The elliptic test needs both $c=(1-\tau)d_1A$ and $d_2A=0$. In [the finite model](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/two_punctures.py), admitting one column violating the side equation falsely turns coverage of 7 out of 8 into complete coverage. |
| [Double boundaries](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/DOUBLE-BOUNDARIES.md) and [anchored pairs](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/ANCHOR-PAIRS.md) | Eightfold repetition gives 16-term columns in rank 48. Restricting to 100 pattern pairs still allows infinitely many geometric choices. Record simultaneous orbits. Two separately matching labels can hide a coupled residual. |
| [Puncture transfer, §5](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/PUNCTURE-TRANSFER.md#5-using-the-same-primitive-on-both-sides) and [active cubes](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/ACTIVE-CUBES.md) | Ordinary transfer uses rank $4m+1$ for $m$ punctures. Passing to direct sums of actual diagrams and retracting to graph cycles yields a separate additive rank-six estimate. Preserve the comparison to the same primitive. |
| [Additive flags, §4](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/ADDITIVE-FLAGS.md#4-the-matrix) | For $r=n+2$, keep only indecomposable chamber columns. Send each signed face to at most one upper panel or lower chamber row. Retain all affine types in the lower rows, including those absent from the target. |

## How to run the test

From the RE2 root, use the [two-column goal](../qa/integration/beilinson-soule/flag-descent/joint.goal.json) and its [certificate](../qa/integration/beilinson-soule/flag-descent/joint.evidence.json). Removing the second column gives the [restricted goal](../qa/integration/beilinson-soule/flag-descent/obstructed.goal.json) with a [dual witness](../qa/integration/beilinson-soule/flag-descent/obstructed.evidence.json).

```sh
d=qa/integration/beilinson-soule/flag-descent
f=verification/check_flag_descent.py
python3 -IB "$f" compile "$d/joint.goal.json"
python3 -IB "$f" propose "$d/joint.goal.json"
for name in joint obstructed; do
  python3 -IB "$f" check "$d/$name.goal.json" "$d/$name.evidence.json"
done
python3 -IB verification/test_flag_descent.py
python3 -IBOO verification/test_flag_descent.py
```

The goal format is `encabulator/flag-descent-goal-v1`. Its `rank` is the upper rank. Each entry in `columns` is `[module, id, faces]`, an indecomposable chamber with exactly one face per omitted position in cyclic type order starting at zero. Use the same module and orbit labels exactly when the corresponding objects are identified. The checker treats this as the premise `flag-decompositions-and-orbit-labels-as-supplied`. Each `target` entry is `[module, orbit, coefficient]` on a lower row. Unlisted rows have target zero.

| Face at position $i$ | Contribution |
| --- | --- |
| `["panel", orbit]` | Upper row keyed by the chamber module, omitted position and panel orbit, with coefficient $(-1)^i$. |
| `["split", ranks]` | No row. The positive block ranks must add to $r$ and each must be at most $r-2$. |
| `["line", j, module, offset, orbit]` | One line and an indecomposable rank-$(r-1)$ block. The line changes from $j$ to $j+1$ cyclically. The projected type of vertex $k$ is $(\mathrm{offset}+k-[j<k])\bmod(r-1)$. Use the lower module and the lower type at vertex zero. A repeated type requires a null orbit and contributes zero. |

Only $j=i$ or $j=i-1\pmod r$ survives. In these cases the retained types are a cyclic rotation starting at $t=\mathrm{offset}+[i=0\land j=r-1]$ modulo $r-1$. Rotating $r-1$ letters one place has sign $(-1)^{r-2}$. Hence the complete signed coefficient is $(-1)^{i+t(r-2)}$. This constant-time rule handles the periodic end without sorting. The test compares it with explicit deletion and inversion counting at every offset for ranks 4 through 12. Ranks 4 and 5 exercise the combinatorics. The cited first-failure application uses $n\ge 2q\ge4$.

`compile_system(goal)` returns the ordered labels, sparse matrix $M$, right-hand side $v=(0,b)$ and goal digest. Both input and target-only labels are included. `propose(goal)` uses [the conflict solver](../companions/discovery/linear_conflict.py). `check(goal, evidence)` rebuilds the matrix and calls [the linear checker](../verification/check_linear.py) with the enclosed `solve` certificate. Its two outcomes are **filled** when $Mx=v$, and **separated** when $y^TM=0$ and $y^Tv\ne0$. Support counts the nonzero entries of the returned witness. It need not be minimal. External solvers can supply the same `solve` format with the compiled `goal_sha256` alongside it.

**Limits.** Rank 4–64, up to 4,096 columns and 40,000 faces, at most 4,096 target terms, printable labels of 1–128 characters, 16 MiB per CLI input. Use nonzero integers up to 256 bits or canonical rational strings of at most 256 characters. Each vector's common denominator is limited to 4,096 bits. The optional dense proposal allows up to 256 columns, 1,024 rows and ten million solver work units. A refusal supplies no mathematical verdict.

## Replays and limits of transfer

The staircase test builds all 120 simplex columns independently from the 240 oriented boundary facets of a five-cube. The 240 interior rows must vanish simultaneously. Deleting a simplex yields a separator. Reversing a coefficient fails replay. Even a label change that leaves the numerical matrix unchanged invalidates the stored goal binding.

To reproduce the upstream finite checks, run the following from the pinned Beilinson–Soulé checkout with RE2 in the sibling directory `re2`. These use [RE2 relative image and joint cancellation](../verification/check_relative_image.py). Upstream requires assertions enabled.

```sh
for script in stable_flags panel_orbits two_punctures double_boundaries anchor_pairs puncture_transfer active_cubes; do
  python3 -IB "roadmap/$script.py" --engine ../re2 || exit 1
done
```

All seven passed against RE2 revision `d5c6fc4`. The last script reported 84 active boundary terms, 12 active filling terms, 636 omission/step pairs and the same 120/240/240 box counts. The new RE2 test is self-contained and adds a dual certificate for the missing simplex.

**Performance.** Run `python3 -IB verification/test_flag_descent.py --benchmark` in RE2. On x86-64 CPython 3.12.16, median time across seven batches of all zero-offset position pairs was 338 ns per face at rank 6 and 297 ns at rank 48. Literal projection and inversion counting took 1,616 and 8,541 ns respectively. This measures only the classifier. Solving and geometric identification are separate costs.

**Where the Zeta workflow transfers.** [The source comparison](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/CLOSURE.md#checking-both-bounds-on-the-same-input) requires a fixed witness and quotient, explicit dependencies, a specialization chosen after the threshold and an upper bound independent of the desired conclusion. For [the elliptic comparison](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/EXECUTION.md) the proposed lower bound under nonvanishing is $c_b\log\log p$. The available upper bound $O_z(q_v^4)$ leaves room for both. A uniform bound or $o(\log\log p)$ on infinitely many good reductions of the same target would suffice. The all-weight route separately needs witnesses for every first failure or the corresponding [cofinal bound](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/222d12022a27f716b5cfa8b3d488f16bb63ef71a/roadmap/COFINAL-FILLINGS.md). A finite separator excludes only the specified columns.

## Matrix loops after the additive flag test

[PR 28](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/28) merged as [05996ed](https://github.com/HMarcusWH/beilinson-soule-encabulator/commit/05996ed682c0a0b7a8ad92cf0e6d6c7b13665afd) with the same tree as the tested revision `f2783e6`. The [edge presentation, §§2–6](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f2783e612fbe20cf46b6fd7fb1beca17d8cd96a6/roadmap/MATRIX-LOOPS.md#5-the-edge-equation) concerns $K_4^{(2)}$ of a smooth projective curve's function field over $\overline{\mathbb Q}$, subject to the stated rank-two comparison. On ordered noncommuting pairs form $D(g,h)=[g]+[h]-[gh]$ after stabilizer identifications, retaining the inversion sign. Lift the graph cycle to $b_3$, solve $Dp_2=\partial b_3$, then take $e=\partial p_2$. A filling needs $e=\partial k_2+\sum_i a_i e_i$ with $Dk_2=0$ on every square and $e_i$ from diagonal translations. Without the square constraint the edge equation always has a filling. The mixed-trace control also shows why separately admissible tuples need a fresh joint check.

The [unipotent family, §§1–4](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f2783e612fbe20cf46b6fd7fb1beca17d8cd96a6/roadmap/MATRIX-BOX.md) uses traces $2,\tau+cy,\tau+dy$ with the first matrix nonidentity, $c\ne d$, $\tau\notin\{0,2,-2\}$ and two or three simple zeros of $y$ away from its only pole. Each fixed path has length two. The full box is $[0,2]^m$. A change of basis separates ordinary cycles from cycles killed by each signed orbit map. The argument gives a terminating reduction for this family. Generation of arbitrary classes by this family or by diagonal images remains open.

**Reusable check.** For boundary $d$ and signed orbit projections $p_1,p_2$, feed B9 the original square columns $(d_2,p_2)$, treating the second component as exterior. Put $(d_1,p_1)$ on the inside edges. On each exterior row take minus the induced boundary from the first signed representative. B9 checks every column against that choice, including squares killed by projection. Its rank difference $\operatorname{rank}(d_2,p_2)-\operatorname{rank}p_2$ measures $d_2(\ker p_2)$ directly. This avoids constructing a basis for the square kernel. The method generalizes to finite chain maps over $\mathbb Q$ whenever the induced boundary is supplied or reconstructed and verified.

The [standalone RE2 reconstruction](../qa/integration/beilinson-soule/matrix-box/README.md) independently enumerates the orbits and constructs the signed kernel generators using only this repository. It cross-checks the covered dimension with the rank of the stacked maps.

Run from the [tested checkout](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f2783e612fbe20cf46b6fd7fb1beca17d8cd96a6/roadmap/matrix_loops.py) with RE2 in the sibling directory `re2`. The first command runs upstream B4/B9/B10 and the second independently checks the coverage calculation using the same orbit labels.

```sh
python3 -IB roadmap/matrix_loops.py --engine ../re2
python3 -IB - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, "roadmap")
import matrix_loops as m
re = m.load_engine(Path("../re2"))
for width in (2, 3):
    edges, squares = m.cells(1, width), m.cells(2, width)
    dims = []
    for group in m.subgroups(width):
        orbit = {t: m.signed_orbit(t, group) for t in edges + squares}
        inside = [("e", e) for e in edges]
        nxt = {("e", e): {("v", v): a for v, a in m.boundary(e).items()} |
               {("p", p): a for p, a in orbit[e].items()} for e in edges}
        cols = []
        for f in squares:
            b = m.boundary(f)
            col = {("e", e): a for e, a in b.items()}
            for q, sign in orbit[f].items():
                col["q", q] = sign
                nxt.setdefault(("q", q), {("p", p): -sign*a for p, a in m.apply(orbit, b).items()})
            cols.append(col)
        result = re.coverage(inside, cols, nxt)
        assert result["missing"] == 0
        dims.append(result["covered"])
    print(width, len(dims), min(dims), max(dims))
PY
```

Both methods gave zero missing dimensions across all 5 two-direction patterns (dimensions 3–4) and all 131 three-direction patterns (17–28). The upstream run also checked 126 full-column-rank jet matrices modulo 1009 with at most nine columns, and the four associativity circuits with a one-dimensional kernel. Reversed incidences, a changed sign and a missing basis circuit were rejected. These checks cover finite linear algebra. The geometric identifications and generation question require separate arguments.
