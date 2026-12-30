# How to read the benchmarks

[Project](../README.md) · [Guides by task](README.md) · [Complete document index](DOCUMENT_INDEX.md)

<a id="scientific-evaluation"></a>
<a id="which-recurrence-solver-should-i-use"></a>
<a id="rust-performance"></a>

## Which benchmark answers your question?

[Alpha 13 comparison experiments](../research/alpha13-comparisons/README.md) use SymPy, FLINT/Arb, Z3 and the Python MCP SDK to reproduce three workflows. The [matched comparison](../verification/measurements/alpha13/RESULTS.md#seventeen-matched-questions) covers 17 questions. The two implementations agree on 13, RE2 gives tighter tail bounds on two, and RE2 leaves two open. The external implementation records a missing premise and a search with no hit for those two inputs. The specialized Python implementation is faster on these tasks. The comparison separates proof construction, independent replay and delivery through MCP.

[Rust benchmarks](PERFORMANCE.md#rust-benchmarks) · [Research benchmarks](PERFORMANCE.md#research-benchmarks)

### Alpha 13 and MCP 0.11.0

To check compatibility, compare [the callable and command inventories](../verification/measurements/alpha13/SURFACE.md). To assess speed, the [later Linux run](../verification/measurements/alpha13/RESULTS.md#linux-repeat-on-the-assembled-checkout) gives two timings for each of the highlighted gains and slowdowns.

To compare proof construction with a specialized calculation, start with the [17 matched questions](../verification/measurements/alpha13/RESULTS.md#seventeen-matched-questions). For elapsed time at the client, use the installed measurements in the [same report](../verification/measurements/alpha13/RESULTS.md). Compare only rows that use the same input, process lifetime, answer and verification requirements. The [replay guide](../verification/measurements/alpha13/README.md) lists the controls and sample hashes.

### Alpha 12

[Alpha.12 benchmarks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c/verification/measurements/alpha12/README.md) cover native Rust, installed tool calls and deterministic discovery. On 72 held-out cases adaptive selection decided 45 against 36 for the standard route. It used 84 attempts against 72 and left 27 cases unresolved. On the 50-target recurrence panel, direct planning with replay was slightly faster than automatic batching.

### Earlier solver studies

In the [63-case arithmetic panel](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/RESEARCH_METHODS.md#replay-intervals-independently), the checker established 39 optimum proofs, one interval with equal endpoints and 23 strict intervals. [Refinement](PERFORMANCE.md#proof-construction-and-filter-bounds) narrowed all 23, reducing the largest relative gap from 9.97 × 10⁻⁸ to 1.09 × 10⁻¹⁵.

The [alpha.10 development benchmarks](../verification/measurements/workflows/README.md) keep the original 48 questions separate from 21 budget and scope challenges. The opt-in completion-first planner decided **16 of 21** compared with 11 under the original policy. Two searches stayed open, two lacked required evidence and one input was invalid.

| Question | Measured result |
| --- | --- |
| [Did the solver decide the original questions?](../verification/measurements/pr64/README.md#replay-the-48-proofs) | **48/48** across 24 templates. The 26 positive certificates and 22 obstructions matched the independent answers. The earlier run decided 40. |
| [Did the methods work with different parameters?](../verification/measurements/pr64/README.md#additional-parameter-checks) | **327/327** additional distinct inputs, including 192 interacting complexes. These use the same templates and are counted separately. |
| [Could a second MCP client check the answers?](../verification/measurements/pr64/README.md#replay-the-48-proofs) | **48/48** receipts matched without native workers. The reviewer rejected all 48 modified proofs and all 48 substitutions onto other requests. |
| [What did a solve cost?](../verification/measurements/pr64/README.md#current-solver-and-transport-clocks) | On the primary panel the median was 12.28 ms offline and 244.93 ms over MCP. Independent review took 2.26 ms offline and 241.59 ms over MCP. |

From the repository root, run `python -IBS verification/measurements/pr64/closure.py` to check the original requests and their stored proofs with the Python standard library. The results are computational certificates. The [Lean workflow](CAUSAL-COMPRESSION.md) covers a narrower set of objectives.

### Published alpha.9 benchmarks

The [alpha.9 replay](../verification/measurements/alpha9/README.md) runs the earlier workloads against Rust `2.0.0-alpha.9` and MCP `0.7.0`. The [tables](../verification/measurements/alpha9/RESULTS.md) give the timings, denominators and controls. The [replay guide](../verification/measurements/alpha9/README.md#which-version-ran) pairs each original study with its alpha.9 replay. All times come from a shared Linux host.

| Question | Alpha.9 result | Comparison |
| --- | --- | --- |
| [Can RE2 recover a minimum recurrence?](../verification/measurements/alpha9/RESULTS.md#recurrence-and-request-timing) | **1,400/1,400** with exact fallback | Screening alone verified 1,171. Direct Hankel and Berlekamp–Massey each verified all 1,400. |
| [Does more search help?](../verification/measurements/alpha9/RESULTS.md#coverage-and-proof-outcomes) | **1,770/3,456** held-out goals at 600 units | The default found 1,554. Opt-in span search kept every hit and spent 7.9% more aggregate work. Both found 3,456 at 100,000 units. |
| [Do duplicate LP columns matter?](../verification/measurements/alpha9/RESULTS.md#coverage-and-proof-outcomes) | **96/96** certificates with two solves | PR 58 certified 26/96 with reduction. Full columns certified 1/96 in both runs. |
| [Can the planner prove the collinear Gram case?](../verification/measurements/alpha9/samples/proof.json) | **4/4** routes established the claim | Each route rejected both wrong goals. Three routes still stopped at the single-unit budget. |
| [How much faster is sparse replay?](../verification/measurements/alpha9/RESULTS.md#sparse-replay-against-pr-58) | **62.26–70.60×** for 512 sparse directions in two runs | At 16 directions the range was 2.46–2.61×. The dense control measured 1.02–1.06×. |
| [What does a fresh process cost?](../verification/measurements/alpha9/RESULTS.md#workflow-comparisons) | Rank-six replay sped up **8.66–8.78×** in process | With a fresh process per certificate the speedup was 4.17–4.51×. |
| [How does Rust compare with alpha.8?](../verification/measurements/alpha9/RESULTS.md#rust-calls) | Median paired change of **−0.73%** across 19 core calls and **−0.51%** across 29 profile calls | Use the individual workload rows. These small shifts do not establish an overall speedup. |
| [Should I batch requests?](../verification/measurements/alpha9/RESULTS.md#recurrence-and-request-timing) | Transfer-first search over 50 targets took **2.650 s** with replay in a batch and **2.998 s** separately | All four methods verified all 50. Batched automatic selection took 2.438 s and direct fitting took 2.634 s. |

For a mathematical claim, start with the [proof or witness](../THEOREMS.md). The [research studies](../research/README.md) distinguish reruns of disclosed tasks from original blind evaluations. The [campaign records](../verification/measurements/alpha9/README.md#research-outcomes) preserve the cases where a route missed, stopped or abstained.

<details>
<summary>Why the theorem study reports both 50/71 and 51/71</summary>

Recursive Rust and a Python implementation of the same strategy using SymPy returned identical proposals. An independent checker verified **50 results** (31 sequence laws and 19 differential-equation results). The [24 Lean proofs](../THEOREMS.md#integer-trajectories) cover a subset of those 31 laws.

The [extra proof](../research/theorems/data/predictions.json) came from an order-11 recurrence. Single-pass Rust tried higher orders directly. The hybrid method recovered the same law through a generating function. Both reached **51/71** on the [same blinded tasks](../research/theorems/README.md#findings).

</details>

[Study protocols](../research/PROTOCOLS.md) · [Original experiments and controls](../research/README.md#read-the-original-studies)

[Solver guide](RECURRENCE_SOLVERS.md) · [Matched inputs](PERFORMANCE.md#recurrence-solvers-on-matched-inputs) · [Ratio replay](PERFORMANCE.md#native-ratio-replay) · [Release comparison](PERFORMANCE.md#published-source-versus-alpha3) · [Reproduce the comparisons](../research/recurrence-benchmarks/README.md)
