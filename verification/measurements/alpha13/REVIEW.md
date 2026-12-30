# Alpha 13 review regressions

The review found three ways a user could get the wrong answer from an otherwise valid-looking record. A missing decision could pass an objective, a valid input could be ruled out before evaluation, and an infeasible request could be admitted. The checks below cover the mathematical result, the admissible inputs and the client’s interpretation of each outcome.

## Read the result correctly

A scalar path `[t]` on `[−1,1]` has one root. The bracket test can show existence by counting signs at the two ends. That count alone leaves uniqueness undecided. An independently checked record can therefore have `existence=true` and `unique=null`. A request for `unique=false` remains unmet. The same applies to a request for `unique=true` or `unique=null`.

The [SDK](../../../companions/python-sdk/README.md) exposes the result as `objective_met`. A client can request an assessment of an inconclusive bracket without asserting the missing decision. The [installed handoff tests](../../../companions/solver/tests/end_to_end.py) include both a crossing and a tangency. The [producer-free SDK tests](../../../companions/python-sdk/tests/test_solver.py) check 40 combinations against the stored proofs.

## Findings and controls

The identifiers refer to follow-up reports on [PR 79](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/79). They are separate from the [implementation audit](AUDIT.md).

| ID | Input or condition | Required behavior |
| --- | --- | --- |
| A13-01 | Observation 2 at a unit atom at 4, second positive moment | Normalize by the square root of the coordinate. The result is 1. Reject nonpositive support for this normalization. |
| A13-02 | Equal and opposite exponential terms with a common shift | Combine by rate and degree before extracting poles. The zero transform has no poles. |
| A13-03 | Zero polynomial and zero power model at exponent zero | Use the unit integrand in both representations. |
| A13-04 | Scalar crossing and tangency | Keep unproved decisions open across the native result, composition, portable case and MCP. |
| A13-05 | Narrow rational interval near 1/3 | Bound the width after rounding the endpoints outwards. |
| A13-06 | Strings, malformed atoms, wrong array lengths or model shapes | Check each type before reconstruction. Valid alternatives must survive replay. |
| A13-07 | Progression that first hits at 2⁶⁴ | Calculate the first hit in a wider integer type without overflow. |
| A13-08 | Finite Bernoulli bound at level 307 | Admit compatible horizons, independently verify the divisor identity and bind the same short prefix. |
| A13-09 | Laurent poles at −1/2 and −9/16 | Use radius 1/48 to separate the poles and check it on replay. |
| A13-10 | First cofinal hit at 2,000,001 | Return the hit. Respect any explicit upper bound on a finite search. |
| A13-11 | Modified CLI exit or outcome in any of 200 added fixtures | Reject the changed record by fixture identity, exit and semantics. |
| A13-12 | Goals embedded in all 18 compositions | Validate the actual goals against installed discovery on positive and unmet paths. |
| A13-13 | Oversized rationals and restricted bit budgets | Stop before issuing a certificate that the independent checker cannot parse within policy. |
| A13-14 | Positive rational arguments within 10⁻¹⁰⁰⁰ of one | Enclose the logarithm with rational bounds and retain the correct sign. |
| A13-15 | Integer encoded as a scalar or as a closed point | Preserve tie information across both encodings. |
| A13-16 | Two new polynomial cases in the installed MCP suite | Compare 528 test identities, including required per-host outcomes and declared skips. |
| A13-17 | Unproved bracket fields in the Python SDK | An unresolved field cannot satisfy an objective even if the request contains a literal null. |
| A13-18 | Bernoulli progression with origin 7, stride 100 and cap 307 | Choose 307 directly. Return an open plan with zero attempts when the cap excludes all admissible points. |
| A13-19 | Expanded common windows from 354 to 400 | Detect the unavoidable work before integration and suggest `shared_cells_v1`. Keep charging every replay. |
| A13-20 | Centered operators at levels 382, 383 and 400 | Accept both build and apply through 42,001 coordinates. Refuse 42,002. |

The same review tightened two neighboring checks. The split residual includes the widths of all three serialized operands. Integer scale fields reject Boolean values even where Python compares a Boolean equal to an integer.

## Reproduce the checks

Use a [matching source tree and installation](../../../docs/ALPHA13_RELEASE_CHECKLIST.md#reproduce-the-source-checks). Keep output outside the checkout. The full offline campaign records **480** planned semantic observations. Its additional regression checks use separate records, so changes to the number of diagnostic inputs leave the 480-row denominator intact.

| Evidence | What to inspect |
| --- | --- |
| [Direct invariants](../../../companions/solver/tests/calculus_invariants.py) and [input mutations](../../../companions/solver/tests/calculus_domains.py) | Arithmetic, serialized bounds, representation changes, domain and replay limits |
| [Installed composition checks](../../../companions/solver/tests/calculus_composition.py) | Typed nested questions, tampered proofs and the two formal children |
| [Window controls](../../../companions/solver/tests/calculus_window_domains.py) | A dense prime sieve checks 224 plans against the native and independent planners. The maximum-dimension general action is also compared coordinate by coordinate with a direct formula. |
| [Six finite proofs](../../../companions/solver/tests/calculus_bernoulli.py) | Standalone Green, expanded, shared and progression-selected proofs at 307 plus shared endpoints 289 and 400 |
| [Measurement mutations](test_results.py) and [platform expectations](platforms.py) | Identity, exit, semantic result, coverage and host policy |

At level 307 the exact upper bound is `15368772114031361527064732231/79228162514264337593543950336`, below `97/500`. Each common-window example here uses the synthetic source. Its `canonical_source` obligation stays open. The [canonical action](RESULTS.md#canonical-level-307) uses a separate question.

To understand why a layout can be blocked even with an otherwise valid level, see [the first-hit rule and work calculation](../../../docs/SOLVER_COMPOSITION.md#choose-a-green-method). A plan that fits the lower bound still needs successful construction and independent replay.
