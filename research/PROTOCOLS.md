# Study protocols and controls

[Research home](README.md) · [Benchmark guide](../docs/PERFORMANCE.md#research-benchmarks) · [Theorem registry](../THEOREMS.md) · [Verification](../verification/README.md)

Start with the question and the information the solver received. Read the protocol before the scores. Keep amendments, disclosed fixtures and follow-up experiments separate from the original test. For a checkout replay use the revision named by each study.

## Follow-up research kits

The [six follow-ups](kits/README.md) are exploratory. Their authors could see the original inputs and failures. The [archive manifest](kits/archive/inputs.json) fixes the source records for reanalysis. Its [audit](kits/archive/README.md) distinguishes recalculated decisions from checks of recorded summaries. The [finite study](kits/finite/README.md) keeps the original proposer and its digest intact. Lifting a cutoff changes the mathematical question, so the [all-length comparison](kits/stability/README.md) reports both constants.

For each extension record the origin, changed assumption, falsifying test and any search limit. Mutation counts measure rejection of the specified corruptions. They do not measure error rates on future inputs. The [runner](kits/replay.py) can record the arguments, versions, digests and output for a successful replay. Use the source revision under review, retain the receipt separately and cite the [scope of each claim](../THEOREMS.md#research-kits). Earlier blinded scores stand as published.

## Recurrence benchmarks

The [six comparisons](recurrence-benchmarks/README.md) include their own commands and results. Choose a study by the claim you need to test.

| Question | Study |
| --- | --- |
| Can a method recover a constant-coefficient law? | [Dense and binomial laws](recurrence-benchmarks/dense/README.md) · [Stored methods and fallback](recurrence-benchmarks/learning/README.md) |
| What if the ratio varies with the index? | [Withheld predictions](recurrence-benchmarks/poly/README.md) |
| What additional input changes the answer? | [Short prefixes with known positions](recurrence-benchmarks/short/README.md) · [Every starting state](recurrence-benchmarks/universal/README.md) |
| Where does inference fail? | [Ambiguity, sparsity and corruption controls](recurrence-benchmarks/controls/README.md) |

## Learning and reuse

| Study | Setup | Read alongside the result |
| --- | --- | --- |
| [Learning across generations](accumulation/README.md) | [Protocol](accumulation/PROTOCOL.md) · [Independent draw](accumulation/bank/PROTOCOL.md) | [Input bank](accumulation/bank/README.md) · [Pre-admission correction](accumulation/bank/AMENDMENT.md) · [Follow-up](accumulation/FOLLOWUP.md) |
| [Linear closure and composition](accumulation/rep/README.md) | [Composition protocol](accumulation/rep/PROTOCOL.md) | [Multiple of a shorter recurrence](accumulation/rep/AMENDMENT.md) |
| [Cellular automata and Rule 14](accumulation/ca/README.md) | [Supplementary protocol](accumulation/ca/PROTOCOL.md) · [Transfer to other widths](accumulation/bridge/PROTOCOL.md) | [After classification](accumulation/ca/ONE.md) · [Negative controls](accumulation/ca/followup.md) · [Critical rings](accumulation/ca/THEOREMS.md) |
| [Rule 14 stability in Lean](accumulation/lean/README.md) | [Formal check record](accumulation/lean/RESULTS.md) | [Scope of the checked result](../THEOREMS.md#rule-14-stability) |
| [Spectral transfer](accumulation/spectral/README.md) | [Supplemental protocol](accumulation/spectral/PROTOCOL.md) | [Prior art and scope](accumulation/PRIOR-ART.md) |

## Structure and reduction

The [structure study](autonomous/README.md) has a [primary protocol](autonomous/PROTOCOL.md) and a [correction for operator order](autonomous/ORDER.md). Use the [four-bank replay](autonomous/BANKS.md) to compare original and confirmation results. The [replication notes](autonomous/replication/README.md) explain which builds shared a host.

| Inputs | Generation and scoring | Protocol | Sources |
| --- | --- | --- | --- |
| Primary | [Lab](autonomous/lab/README.md) | [Frozen rules](autonomous/lab/PROTOCOL.md) | [Scientific models](autonomous/lab/SOURCES.md) |
| Confirmation | [Lab](autonomous/confirm/lab/README.md) | [Confirmation rules](autonomous/confirm/lab/PROTOCOL.md) | [Scientific models](autonomous/confirm/lab/SOURCES.md) |

| Additional test | Protocol | Results |
| --- | --- | --- |
| Analytic boundaries | [Stress tests](autonomous/boundary/PROTOCOL.md) | [Boundary cases](autonomous/boundary/README.md) |
| Implicit tensors | [Frozen design](autonomous/implicit/PROTOCOL.md) | [Implicit systems](autonomous/implicit/README.md) |
| Polynomial ODEs | [Post-disclosure comparison](autonomous/ode/PROTOCOL.md) | [ODEs](autonomous/ode/README.md) |
| Spectral coefficients | [Independent track](autonomous/spectral/PROTOCOL.md) | [Finite reduction](autonomous/spectral/README.md) |
| Signed graphs | [Census and controls](autonomous/wide/PROTOCOL.md) | [Wide inputs](autonomous/wide/README.md) |

## Sequence laws and differential equations

Start with the [theorem study](theorems/README.md), [frozen protocol](theorems/PROTOCOL.md), [methods](theorems/METHODS.md) and [referee](theorems/REFEREE.md). The [fixture bank](theorems/lab/README.md) and [admission plan](theorems/lab/PROTOCOL.md) describe the test material.

| Record | Why it matters |
| --- | --- |
| [Submission instructions](theorems/AI.md) · [BM control](theorems/BM.md) | Distinguish the supplied task subset from a specialized control introduced after scoring. |
| [Binary rings](theorems/scale/README.md) · [Scale protocol](theorems/scale/PROTOCOL.md) | Separate the original calculation from [extra tests](theorems/scale/EXTENSION.md) and [mixed extensions](theorems/scale/MIXED.md). |
| [Spectral protocol](theorems/spectral/PROTOCOL.md) · [Gram formula](theorems/spectral/README.md) | Read the [finite diagnostic](theorems/spectral/FOLLOWUP.md) before extending a claim. |
| [Stability audit](theorems/stability/PROTOCOL.md) · [Extensions](theorems/EXTENSIONS.md) | Identify questions selected after examining the evidence. |

For a claim of novelty, also read the relevant prior work on [structure](autonomous/PRIOR-ART.md), [theorems](theorems/PRIOR-ART.md) or [reuse](accumulation/PRIOR-ART.md).
