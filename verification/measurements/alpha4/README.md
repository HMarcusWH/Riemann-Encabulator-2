# Alpha.4 benchmark records

On 15 December 2026 we ran the [version comparisons](../../../docs/PERFORMANCE.md) on shared Linux x86-64 hardware. Timing is descriptive. All public inputs had already been disclosed.

| Record | What to compare |
|---|---|
| [Core](core.json) and [optional profiles](profiles.json) | Raw samples and checked results from 16 alternating pairs on alpha.3 and `f1463d7`. The latter probe omits the five candidate-only controls. |
| [Node](node.json) | Nine paired samples after two warm-ups for each of six planning and six verification workloads. Both versions use the complement rule. |
| [Held-out goals](heldout.json) | Both policies at 600 construction units on each version. The input commitment covers 3,456 ordered goals. Proof digests include the stop or success decision, work and the primary and auxiliary evidence. |
| [Research](research.json) | Three pairs comparing `187d206` with `f1463d7`. The replay samples time the Python checker after reading each packet and goal. Search samples include proposal and exact admission. The dense measurement includes reading the weights. |

Run `python -B verification/test_integration.py` from the repository root to recompute the Rust and Node summaries and compare the two policy records. To regenerate the research inputs, follow the [filter panels and ordered word examples](../../../docs/RESEARCH_METHODS.md). Use one numerical library thread. Compare the same 63 packets and their charges before interpreting timings. The dense example must yield the rational vector `[117973, 33861]`.

## Comparisons with conventional methods

These studies reran their original algorithms. The study sources in `research/` were unchanged between alpha.3 and the measured candidate. The studies do not send new filter or weighted-word goals to those algorithms.

| Study | Results on the original inputs |
|---|---|
| [Structure](structure.json) · [protocol](../../../research/autonomous/README.md) | All 144 rank checks passed. The original order reproduced both requested answers in 55 of 72 cases. With corrected order, the confirmation bank reproduced 72 of 72 and all 61 available strict reductions. It reused 16 scientific models. Across 127 comparable entries, the portfolio took 3.8% and 4.0% longer than certified Krylov in two passes. It beat the stock companion in all 89 comparable entries in both passes. |
| [Theorems](theorems.json) · [protocol](../../../research/theorems/README.md) | Five automated methods ran three times on 71 tasks. Recursive Rust, plain big integers and SymPy each proved 50. Single-pass Rust and the hybrid each proved 51. The separate Berlekamp–Massey comparison proved 25 of the 46 sequence tasks. The AI submissions were rescored from the archive. |
| [Recurrences](recurrence.json) · [protocol](../../../research/accumulation/README.md) | After ten training generations, static search verified 29 of 50 systems, stored facts 27, learned methods 34 and conventional reuse 47. Hankel and Berlekamp–Massey each verified 50. Removing the five late-feedback controls left learned methods and static search tied at 29 of 45. |

The structure study used the candidate discovery helper and arithmetic profile with the original external dependency versions. The theorem and recurrence workers used their pinned arithmetic sources, which matched the candidate. The studies reproduced the archived deterministic records. Their denominators and proof obligations differ.

### Separate forward arithmetic comparison

The external `Encabulator-Evidence.zip` study used byte-identical copies of `companions/discovery/discover.py` and `verify.py` from both revisions. The [aggregate results](forward.json) cover 704 original inputs and 32 wide inputs. The rerun matched all 4,832 method results on 736 cases. It accepted 1,472 certificates and rejected all 1,472 altered controls. These were forward calculations on previously disclosed synthetic inputs.

The automatic route took longer than the specialized reference on all 736 inputs. On the 216 structured matrices, the quotient method used 67.5% fewer charged operations and 53.7% less wall time than the engine's own direct method, using geometric means of per-case ratios. The automatic route still took 22.7 times the reference time on that family. The reference and the exact certificate path do different work.
