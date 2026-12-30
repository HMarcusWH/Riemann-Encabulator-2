# Reproducing three proposed RE2 workflows with external libraries

30 December 2026 · [Benchmark suite and commands](../../../research/alpha13-comparisons/README.md) · [Raw summaries](summary.json) · [Performance guide](../../../docs/PERFORMANCE.md)

**All three mathematical examples could be reproduced using existing software and custom code.** The strongest counterexample to a claim of exclusivity was B11. The combined competitor improved on the proposed upper bound for the same infinite family. C06 succeeded with a synthetic spectral operator. A proof for the canonical source remains a separate problem.

These are results for a new comparison implementation. The RE2 baseline is [Alpha 12 with MCP 0.10.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/312cd70ce7b1c7e50c802fd6eb198ad41b45606b). Alpha 13 and MCP 0.11.0 are proposed targets. No result or runtime for a built Alpha 13 candidate appears here.

## How much code did it take?

| Scope | Physical Python lines | Nonblank lines excluding comment-only lines | What the comparison had to supply |
|---|---:|---:|---|
| B07 | 216 | 193 | Translate infinite support into cycle conditions, join the same integer assignment to the integral and review both |
| B11 | 153 | 130 | Encode a filtered inverse, induction premises, exact remainder and extremizing inputs |
| C06 | 423 | 358 | Select the window, reconstruct energy, certify a synthetic pair, fit and check a Green background and join the bounds |
| Shared Z3 adapter | 44 | 37 | Send generated arithmetic obligations to the native solver and stop on unknown or error |
| **Mathematical comparison** | **836** | **718** | Three producers, three reviewers, their shared definitions and 58 lines of inline control generators |
| Small stdio server | 35 | 26 | Expose two comparison tools through the Python MCP SDK |
| Focused tests | 289 | 244 | Stress assumptions, classifications, exact results and changed claims |
| Measurement and review drivers | 620 | 551 | Build questions, measure, export reviewer-only code, run MCP, inspect routes, sweep and audit |
| **New Python suite** | **1,780** | **1,539** | Excludes older comparisons under anchors, documentation, frozen data, dependencies and workflow YAML |

The counts come from [audit.py](../../../research/alpha13-comparisons/audit.py). Physical lines include whitespace and docstrings. The three `controls` functions span 58 lines within the 836. Removing those spans from the count leaves 778 lines. The 35-line server depends on the panel imports and SDK. The line count covers the incremental wrapper. The total is a measured implementation size on a selected grammar. It supplies no conversion to person-days, minimum effort or cost of matching the entire RE2 installation.

## Mathematical results

### B07 · An infinite shift and one analytic constraint

SymPy powered a symbolic transition matrix and integrated the square of an affine amplitude. A separate cycle traversal and exact Simpson calculation reviewed the result. Z3 searched for integer counterexamples to the joint predicate. For the two-state law with weights a,b and successor 2n+1, the direct sum requires ab=0. The product allows all pairs. The integral imposes |a|≤1 in the unit-interval example.

| (a,b) | Direct sum with energy | Product with energy | Reason |
|---|---|---|---|
| (0,7) | Yes | Yes | Zero energy and a broken cycle |
| (1,0) | Yes | Yes | Equality at the energy threshold |
| (2,0) | No | No | Energy is four |
| (1,1) | No | Yes | The direct sum excludes the infinite impulse response |

All eight reviewed verdicts matched the expected conditions. The separate tests include all 234 deterministic labelled graphs with one to three states. The [support argument](../../../research/alpha13-comparisons/b07/README.md) supplies the link from finite cycles to the infinite sequence spaces. Z3 checks the resulting formulas.

### B11 · A stronger all-input tail estimate

For $y_0=-x_0$ and $y_n=-x_n-(3n+1)x_{\lfloor n/2\rfloor}$ at $n\ge1$, assume $|y_n|\le16^n$. The comparison recovered the proposed upper bound 1/72 for the absolute weighted tail starting at 8. It then used a stronger method. Build the maximum possible magnitude at each coordinate, choose input signs that attain these magnitudes simultaneously, sum exactly through index 63 and charge all later terms to a geometric remainder.

$$
0.0078141940295416615
\le \sup_y \sum_{n\ge8}|x_n|32^{-n}
\le 0.0078141940295416618.
$$

The rational interval in [peer.json](peer.json) has width 1/5188146770730811392. The new upper bound is about **43.74% tighter** than 1/72 by relative reduction. Moving the first index to 9 changes the coarse bound to 1/144. Removing the input envelope leaves the inverse intact and the bound open. Z3 checks the index inequalities. The [induction and sharpness argument](../../../research/alpha13-comparisons/b11/README.md) explains the remaining mathematical steps.

### C06 · The same witness has to work twice

A real prime-power window feeds a synthetic matrix and a finite order-one Green calculation. For the default parameters, the progression 5,8,11,… and strict condition X>125 select level 8. Both branches pass, including the stronger 1+q test. The proof covers the complete ambient space for the synthetic family. A request to identify it with the canonical operator remains open.

A harder control fixes the synthetic shift at −1/50 and ε=1/8. Changing only the threshold gives the following results.

| Selected level | C1 established | S5 using q | S5 using 1+q | Joint result |
|---|---|---|---|---|
| 5 | Yes | Yes | Open | Open |
| 8 | Open | Yes | Yes | Open |

An attempt to join those two successes failed review. A failed sufficient estimate leaves the original inequality unresolved. The experiment selects the first admissible level and makes no claim that a later witness is impossible.

In a separate [sweep](sweep.json) with shift 1 and ε=1/4, all 24 levels 5 through 28 succeeded. The two energy enclosures agree on the 10⁻¹² grid through 27. Level 28 separates them. A second level-28 test passed at ε=1/32.

| Level 28 quantity | Result |
|---|---:|
| Full energy upper on [Y,X] | 0.004381728564 |
| Positive-part energy upper on [Y,X] | 0.004381525359 |
| Additional full energy upper on [A,Y] | 0.010989153208 |
| Squared residual upper after fitting the short background | 0.000007461040 |
| Direct Green upper q | 0.271897180877 |
| Regenerated q using the wrong energy | 0.271895422357, rejected |

The Green horizon begins at A=X/log²X. For these small levels A<Y, so charging only the original window would omit an entire interval. The competitor accounted for that interval directly. It used a six-dimensional global fit and verified the rounded background by separate integration. It did not use the proposed Euler–Maclaurin shortcut. See the [derivation](../../../research/alpha13-comparisons/c06/GREEN.md).

## Measured clocks

Linux x86-64, CPython 3.12.16, SymPy 1.14.0, python-flint 0.9.0, Z3 4.13.3.0, MCP SDK 1.29.0. Each row has one warm-up and five samples. Entries are separate medians in milliseconds. Review time uses a decoded proof in the same interpreter. JSON time covers serialization and decoding of the proof. Bytes are compact sorted UTF-8 JSON with the retained question inside. [All samples and proofs](peer.json) include the relevant source hashes. Timings on a shared machine are indicative.

| Case | Construct ms | JSON ms | Review ms | Proof bytes |
|---|---:|---:|---:|---:|
| B07 direct sum (0,7) | 2.611 | 0.059 | 7.536 | 692 |
| B07 product (0,7) | 2.058 | 0.048 | 6.592 | 692 |
| B11 from index 8 | 12.442 | 0.038 | 2.754 | 713 |
| C06 at 8 | 13.707 | 0.055 | 30.411 | 1,337 |
| C06 at 28 | 1,298.711 | 0.107 | 1,416.820 | 1,349 |

The nearly unchanged C06 proof size hides a large increase in reconstruction work. Keep elapsed time and work limits alongside evidence bytes. These clocks exclude the separate process launch, package imports, MCP framing and network access. No RE2 speed ratio is implied.

## Replay and MCP

- All 17 stored records, including negative and open outcomes, survived fresh-process replay after removing the construction functions. The reviewer rejected 44 targeted changes, 10 for B07, 20 for B11 and 14 for C06.
- The [stdio experiment](wire.json) used a fresh check-only server after shutting down the producer. All 17 construction calls and 17 valid reviews matched the offline evidence. The same 44 substitutions were rejected through the review tool. Those 78 calls exclude startup and listing. The same cases are repeated across transports.
- The computational RE2 0.10.0 baseline constructed and checked the sum condition, product condition and variable-lag inverse. The source example's formal lag request is a separate objective. These runs explicitly used `formal=false` and establish no Lean result.
- [Seven profiles](routes.json) returned 126 absent resources for W71–W88, as expected on 0.10.0. W68 directed six profiles to solver-composition. There its selector returned J06 for a J07 task. The planned 0.11.0 check must reject that mismatch even if the tool accepts the arguments.

The external reviewer shares libraries and some helper routines with its producer. A fresh process checks independence from retained state. It cannot rule out a common mathematical mistake. A formal proof, an independent implementation and a computational replay have different evidentiary scopes.
