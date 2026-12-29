# Alpha.11 implementation and qualification

Start with the [source example](ALPHA11.md). The [coverage table](ALPHA11-COVERAGE.md) lists the available theorem translators. The [measurement record](../verification/measurements/alpha11/README.md) separates decided goals, expected stops and replay. Publication has [additional requirements](ALPHA11_RELEASE_CHECKLIST.md).

## From a filtered source to a result

| Package | What to exercise | Scope and evidence |
|---|---|---|
| A00 | [J06 contract](../companions/solver/tests/alpha11/J06-v2.question.json) | Five source-bound nodes. A prefix cannot establish the conclusion. The original independent subproblems remain a stopped control. |
| A01 | [Finite target](../companions/boardman/lean/FiniteFilteredTarget.lean) | Construct cycles modulo boundaries with their filtration. F2, F3 and F7 retain the degree-one torsion. |
| A02 | [Rust source derivation](../companions/solver/src/composition/contracted.rs) | Replay projections, inclusions, induced maps and level changes on the original and reduced sources. |
| A03 | [Independent source checker](../verification/check_contracted_convergence.py) and [Lean generator](../verification/check_composition_contracted.py) | Bind the complete source, target, inference parents, compiler, imported modules and regenerated statement. A transport theorem alone cannot close a source goal. |
| A04 | [Installed stdio gate](../companions/solver/tests/alpha11/stdio_gate.py) | Producer and reviewer use separate environments. The reviewer can check with only the wheel and compiler. A missing compiler leaves a formal request unavailable. |
| A05 | [Portable handoff](../companions/solver/tests/test_composition_handoff.py) and [linked review](../companions/solver/tests/test_linked_workflow.py) | J06 v2 reuses the same source proof from the saved reduction prefix. All 31 strategies can hand off original questions and evidence. Six support the older research-case format. |
| A06 | [Causal assembly](../companions/boardman/lean/CausalAssembly.lean) | Product and completion support delayed residuals. The formal matrix translator needs its division and kernel-projection identities. An arbitrary rational-series residual can still be open. |
| A07 | [Finite support](../companions/boardman/lean/CausalSupport.lean) | DS1 succeeds. DS2 has a nonzero repeated class and refutes completeness. IF2 stays open under contraction. IF2-P requires a different, explicitly authorized projected obstruction. |

## Elimination, lifting and convergence

| Package | What to exercise | Scope and evidence |
|---|---|---|
| A08 | [Pivot proposals](../companions/solver/src/ic_causal/pivot.rs) and [causal controls](../companions/solver/tests/test_ic_causal.py) | Automatic width through seven. Supplied rank through 42 subject to work and coefficient bounds. The independent replayer follows the selected minor. Polynomial shears have arithmetic replay. The formal source translator rejects unsupported shears. |
| A09 | [Indexed compression](../companions/boardman/lean/IndexedCompression.lean) and [completion](../companions/boardman/lean/Completion.lean) | Finite heads and two polynomial tails use verified weight gaps. A total assembly requires its own comparison. A levelwise result alone has degreewise scope. |
| A10 | [Variable lag](../companions/boardman/lean/VariableLag.lean) and [growing cyclic groups](../companions/boardman/lean/TorsionLag.lean) | The integer stream admits exceptional coefficients and square-index changes. The rank-changing product has a separate registered order-two presentation. Its positive example has two nonzero adjacent maps. Its negative control fails at level zero. |
| A11 | [Stable sweep](../companions/boardman/lean/StableSweep.lean) and [controls](../companions/boardman/lean/SweepExamples.lean) | A bound for each quotient controls projection, inclusion, homotopy and composites. The executable sweep uses a registered product recursion. General local finiteness is a proof obligation. |
| A12 | [Joint lifts](../companions/solver/src/lifts/mod.rs) | Solve a single signed system modulo all declared relations. A pure tensor requires factors. Inconsistency requires a separator in the selected ring. |
| A13 | [Tower sections](../companions/boardman/lean/TowerSections.lean) and [stream tests](../companions/solver/tests/alpha11/test_streams.py) | Polynomial sections, constant product differences and square resets have distinct objectives. The square-reset proof works even when no right section exists. |
| A14 | [Conditions](../companions/solver/tests/test_conditions.py) | Derive the parameter constraints, check the source correspondence, then specialize. An empty condition can be a verified negative answer. A failed sufficient test cannot refute convergence. |
| A15 | [Limit comparison](../companions/boardman/lean/ZeroThreadLimit.lean) and [source tests](../companions/solver/tests/alpha11/test_sources.py) | The two targets have distinct criteria. Retain the requested direction and evidence for the actual outer maps. A nonzero obstruction group alone does not decide the limit question. |
| A16 | [Registered adapter](../verification/check_ic_external.py) | Integral symmetric bars with diagonal or exponential radius require the qualified source, coefficient ring, grading and target. New adapters require review of the decoder, validator and proof modules. A JSON declaration name supplies no theorem. |

## Search, mathematical extensions and delivery

| Package | What to exercise | Scope and evidence |
|---|---|---|
| A17 | [Search tests](../companions/solver/tests/alpha11/test_search.py) | Check 63 small combinations of rule permissions, hints and limits. Retry legal minors after residual failure, account for prior work on resume, reject forged evidence and leave prescribed pivots fixed. Only registered rules participate in search. |
| A18 | [J07](../companions/solver/examples/linked/J07.json) | Verify the signed LP point, label order, kernel and normalized pairing. A smaller-support exclusion or proved lower bound is required for minimality. |
| A19 | [K coordinates](../companions/solver/tests/alpha11/test_coordinates.py) and [extensions](../companions/solver/tests/alpha11/test_extensions.py) | Smith representatives, split rational comparisons, elementary operations, symbols and finite flags have scoped conclusions. The order-eight prediction for the third K-group of the field with three elements requires a separate comparison theorem. |
| A20 | [Operad](../companions/solver/src/homological/operad.rs) and [page products](../companions/solver/src/homological/pages.rs) | Finite normalized actions reach arity four at low degree and degree three at arity two. The strict positive-arity augmentation covers the supported rank-one models. A bounded table is insufficient for a general all-arity extension. |
| A21 | [Installed scenarios](../companions/solver/tests/alpha11/test_installed.py) | Discover and plan using the matching profile. Keep the goal unchanged on review. The J05 tensor supplies the coefficient for a split comparison. Quotient comparison, overlap and global vanishing remain obligations. |
| A22 | [Campaigns and timings](../verification/measurements/alpha11/README.md) | Two seeds, an independent reader, four negative controls per decisive response, the 48 historical questions and separate installed trials. The open controls test refusal behavior. |
| A23 | [Package manifest](../verification/release-packages-alpha11.json), [Rust SDK](../verification/measurements/alpha11/sdk.py) and [release checklist](ALPHA11_RELEASE_CHECKLIST.md) | The solver client is a separate SDK. Local packages and hosted previews are development evidence. The [release record](RELEASE_STATUS.md#alpha11-release-evidence) links the main qualification, publication and public download checks. |
