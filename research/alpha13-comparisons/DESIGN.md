# How to compare RE2 and a competing stack

[Results](../../verification/measurements/2026-12-30-peers/README.md) · [Run instructions](README.md) · [Existing performance measurements](../../docs/PERFORMANCE.md)

## Keep the evidence in separate groups

| Group | Question | Material | Evidence required |
|---|---|---|---|
| Public software survey | What is already available? | [60 entries](catalogue/software.csv) with 88 distinct links | Attribute each feature to the particular tool, project or paper. Recheck dated statements before claiming novelty. |
| Individual operations | Can another library do the calculation? | [16 families and 18 compositions](catalogue/tasks.csv), [62 proposed variants](catalogue/variants.csv), [component programs](anchors/README.md) | Equivalent problem, supplied method, domain, precision, residual and output semantics |
| Combined mathematics | What work connects the operations? | [17 named questions](panel.py), [24-level sweep](sweep.py), [raw proofs](../../verification/measurements/2026-12-30-peers/peer.json) | End-to-end derivation or an explicit open result with the original hypothesis retained |
| Replay | Can a separate process verify a stored result? | [Moved-case replay](replay.py), [focused controls](c06/tests.py) | Original question retained independently, no producer calls, rejection of changed claims |
| MCP | Did the right call run and retain its meaning? | [Stdio transport](wire.py), [seven-profile checks](routes.py), [selector inventory](catalogue/routes.json) | Discovery, call admission, dispatch, fresh review and actual verdict reported separately |
| Candidate qualification | Is the implementation ready? | [480 planned controls](catalogue/targets.csv) and the existing release suite | Actual run records tied to a revision, installed versions, host and proof artifacts |

The software catalogue includes related packages within the same ecosystem. Evidence labelled Run means at least one local calculation, Docs indicates public documentation, Paper attributes results to authors, and Project indicates a repository or a research demonstration. The task table records which part ran. Custom programming demonstrates reproducibility. A fully supported equivalent workflow would additionally demonstrate comparable integration. Neither absence from a manual nor absence from this survey establishes impossibility.

The target inventory records the single-PR design from 30 December 2026. Its source archive SHA-256 is `d9de21667ac492da128d5151a067dd9070e7d36b17c36fb956ef6d2b91350824`. Keep the fixture IDs stable if their purposes stay the same. Revise any mathematically incorrect oracle before turning a proposed row into a gating test. The external calculations supply independent challenges to selected targets.

## What counts as a match

Run the same input through both systems. Translate conventions before opening either result. Record the input conversion, producer and review effort, including any external proof or analytical lemma supplied by the experimenter. Retain the emitted proofs. The following comparisons define equivalence of results even if the proofs and costs differ.

| Case | Required result | Unfair shortcut |
|---|---|---|
| B07 | Derive the parameter criterion, compare the integral on the identical assignment and distinguish sum from product. Match both symbolic conditions and all eight cases. | Supplying ab=0 as an input or treating a finite list of integer pairs as an equivalence proof |
| B11 | Preserve the specified integer product and inverse, check a majorant for every input and prove an upper on the same absolute tail. Compare the upper to 1/72 and separately to the tighter recorded interval. | Reconstructing a finite impulse or assuming the predecessor estimate without establishing it |
| C06 | Same level, aperture, energies, metric, synthetic source, true entire-channel bound, quotient convention and two S5 inequalities. Charge [A,Y] when A<Y. | Comparing numerical eigenvalues to a certified bound, passing E₊ to the full-energy branch or changing the source |
| C06 control pair | Keep both branch decisions attached to their own levels. Any genuine stronger proof remains eligible after review. | Splicing the level-5 C1 result to the level-8 S5 result |
| Canonical C06 | Separate track requiring source identities, physical subspaces, all transport terms and truncation costs | Treating the synthetic operator as the canonical source or treating one level as an eventual result |

A tighter bound can change an open outcome. Retain its derivation and classify it as a stronger result. Conversely, an upper bound below a demonstrated lower witness is a discrepancy, even if a checker returned success. The B11 upper and exact extremizing prefix give a useful independent check. A returned negative answer deserves credit only when the evidence establishes a refutation. Keep unsupported, insufficient budget, failed review, missing input and mathematically open distinct.

## Measuring a release candidate

1. Freeze the panel from the dated [peer evidence](../../verification/measurements/2026-12-30-peers/peer.json) and retain only questions for the producer. Record candidate Git and package IDs, independent verifier ID, compiler, host, backend library versions and thread counts. Emit new measurements into a fresh directory.
2. Run the existing native benchmark and the applicable alpha.12 regression panels. Keep [historical samples](../../verification/measurements/alpha12/README.md) unchanged. Use separate runs for default and adaptive planning. Report total attempts, failed work, open cases and evidence limits.
3. Map each peer question into the installed composition schema, review the mapped objective against [the route table](catalogue/routes.json) and retain both questions. The competitor uses its own JSON. Direct submission of competitor proofs to an RE2 checker has no mathematical meaning.
4. Perform one warm-up and at least five measured repetitions on each side under the same machine conditions. Alternate system order. Store each sample and report paired medians with dispersion. Record cold launch, warm construction, canonical encoding, local replay, clean-process replay, client round trip, peak memory and bytes as separate quantities. Do not mix external setup or proof checking into one side only. A timeout is a censored run, never zero time.
5. Score correctness, scopes, coverage, bound tightness, rejected changes, time and memory separately. Report speed ratios only over matched, successful questions. Keep mathematical results and sample denominators visible. The current snapshot measures external construction, encoding and review plus one wire observation per case. Paired RE2 timing and memory remain pending.
6. Re-run the adversarial controls against every admitted route. Require fresh-process replay. Independently document any formal kernel claim with a compiled theorem and exactly matching assumptions. Recomputing through shared Python or Rust checks is computational evidence.
7. Append a dated folder under `verification/measurements` with the panel, raw outputs, environment, regenerated summary and differences. Make it reachable from the benchmark guide. Add a new experimental case when an old claim cannot distinguish the systems.

## Acceptance checks for MCP 0.11.0

- W71–W88 must be discoverable across all seven profiles. Resolve the 18 local entries through solver-composition and 108 handoffs from the other six profiles. Compare resource content to the guide call. Verify the actual subject, objective and rule in the proposed example. W68 must select J07 with `lp_to_support`. Preserve the generic J06 default separately.
- Separate listing, guidance, application rejection, JSON-RPC errors, open mathematical outcomes, valid unmet objectives and verified conclusions. A successful discovery test supplies no proof of execution. A successful transport with a changed subject is a failure.
- Construct a case from the retained question. For the actual candidate invoke `composition_solve` and its check action on independent sessions. Alter one input, one proof role, one claimed result and one budget at a time. Stop over-budget online work and send oversized requests to the explicit offline path. Rewrapping evidence must never erase work.
- Exercise proposed v3 journeys J09/W76, J10/W74 and J11/W75 for the common window, strip transfer and pole obstruction. Refuse crossed pairs. Retest the older linked paths with their own version restrictions.
- Track all seven profiles, the advertised 160 distinct tool names and expected installed-package variants in the release inventory. Keep planned checks separate from observed tool calls. The small competitor has only two benchmarking tools.

The 480 planned cases cover six control types for each of 62 variants and 18 compositions. They do not replace the complete MCP interface matrix, CI matrix, mandatory qualification or mathematical review of new shortcuts. See also the [earlier comparison methodology](../../docs/RECURRENCE_SOLVERS.md).
