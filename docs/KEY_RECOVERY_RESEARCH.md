# Riemann Encabulator: blinded educational key-recovery study

## Status and scope

This document is the protocol and report shell for a reproducible experiment. Braced fields such as `{{RUN_ID}}` and tables containing `PENDING` are populated only from the frozen benchmark artifacts. They are not results.

The study asks one narrow question:

> Does the Riemann Encabulator's mathematical architecture provide a measurable advantage over exhaustive search and the best applicable conventional educational solver when the task is to recover a withheld key?

The null hypothesis is that it does not. A correct encryption, decryption, digest, signature check, or certificate replay is not key recovery. Modern-algorithm known-answer tests are compatibility checks in a separate experiment and cannot support a key-recovery claim.

Every recovery target is an independently generated, deliberately weakened, non-production educational system with a bounded keyspace. The study must not accept real ciphertext, wallets, account identifiers, captured traffic, third-party keys, or production-strength recovery requests.

## Claims this experiment may and may not establish

The experiment may establish, for the exact revision, host, cases, budgets, and solver configurations recorded in its artifacts:

- literal or equivalence-class key recovery rates;
- measured time, memory, operations, preprocessing, and certificate costs;
- scaling over the tested educational keyspaces;
- independent certificate replay and deterministic-data reproducibility;
- a positive, null, or negative paired comparison against named baselines.

It cannot establish that production cryptography is weakened, that an asymptotic advantage follows from a finite benchmark, that a faster implementation is a mathematical advance, or that successful known-answer tests recover any key.

## Tested systems

The key-recovery track contains six families: Hill 2x2, Vigenere, small-alphabet monoalphabetic substitution, S-DES, toy RSA, and a toy substitution-permutation network. Each family has multiple declared difficulty levels and both structured and randomly generated controls. Exact parameters, keyspace cardinalities, observation types, seeds, and acceptance rules are part of the public manifest, not prose inferred after the run.

The compatibility track contains public known-answer vectors for AES-128, AES-256, ChaCha20, RSA-2048, Poly1305, SHA-256, and SHA-3. It reports vector computation and comparison only.

## Experimental roles and trust boundary

The pipeline uses separate roles even when one command orchestrates them:

1. **Generator** creates public challenge records and a private answer file. It has no dependency on solver modules.
2. **Committer** canonicalizes both records, publishes the public challenges, and publishes only the SHA-256 commitment to the private answers.
3. **Solver runner** receives a directory containing the public file, solver package, and run configuration. It does not receive the answer file, generator state, secret seed, or a path that resolves to them.
4. **Freezer** canonicalizes solver outputs and records their SHA-256 hashes before answers are made available.
5. **Revealer/evaluator** checks the answer commitment, scores the already-frozen outputs, replays certificates, and writes raw measurements.
6. **Reporter** derives tables and the dashboard from raw measurements without rerunning or modifying solver outputs.

The event ledger is append-only at the application level. Each event includes the preceding event hash, canonical payload hash, UTC timestamp, tool revision, and phase. A valid run has the order `generated -> committed -> solved -> frozen -> revealed -> evaluated -> reported`; an absent, duplicated, or reordered phase invalidates the run.

### Canonicalization and commitments

Canonical JSON uses UTF-8 encoded JSON with object keys sorted, separators `,` and `:`, no insignificant whitespace, no NaN or infinity, and a final newline excluded from the digest. The commitment is lowercase SHA-256 over those canonical bytes. The evaluator refuses to score when:

- the revealed answer hash differs from the pre-solve commitment;
- a public challenge hash differs from the solver input hash;
- a solver-output hash differs from the freeze ledger;
- an identifier is missing, duplicated, or belongs to another run;
- a solver reports a key not in the challenge's declared key domain.

Hash commitments prevent unnoticed changes; they are not signatures or external attestations.

## Challenge generation

### Independence

The generator is a separate module and process. It may import cipher primitives shared with an independent forward oracle, but it may not import a solver, scoring heuristic, Encabulator adapter, benchmark result, or previous answer file. A dependency test and source scan enforce that boundary.

Each run records two seeds:

- a public layout seed for family, difficulty, control type, plaintext length, and ordering;
- a private answer seed used only to sample keys and any withheld randomness.

The public manifest records the digest of the private seed, never its value. Reproducibility is demonstrated after reveal by regenerating answers in a clean process and matching the committed answer bytes.

### Case construction

For every family and difficulty, the manifest declares:

- finite key domain and exact keyspace cardinality;
- observation model (for example known plaintext/ciphertext pairs or a public modulus);
- structured or random control classification;
- generator revision and forward-oracle revision;
- maximum solver work, wall time, and memory;
- equivalence definition and ambiguity policy;
- expected certificate type;
- permitted preprocessing shared by all solvers.

Structured cases exercise algebraic structure intentionally available from the public observations. Random controls sample from the same declared domain without selecting for any solver. Cases are shuffled after generation.

### Ambiguity and equivalent keys

Before a case enters the scored set, an independent bounded enumerator evaluates every key in the declared educational keyspace against every public observation.

- If exactly one literal key matches, the case is `unique`.
- If multiple keys match but the challenge definition explicitly treats them as functionally equivalent, the complete matching set (or an independently checkable canonical representation) is committed as the equivalence class.
- If multiple non-equivalent keys match, the case is rejected before solver execution and appears in the rejection ledger with `ambiguous_non_equivalent`.
- If no key matches, the case is rejected as a generator/oracle defect.

Two success rates are retained: **literal recovery**, requiring the planted secret bytes, and **functional recovery**, accepting a member of the committed equivalence class. The primary key-recovery endpoint is literal recovery on unique cases. Equivalent-key cases are reported separately and never silently converted into exact successes.

## Solvers and fairness

Each accepted case is presented unchanged to three solver classes.

### Exhaustive baseline

The exhaustive baseline enumerates the declared key domain in canonical order and validates each candidate against all observations. It records candidates tested and forward-oracle operations. It is the completeness oracle for bounded cases, not automatically the fastest baseline.

### Conventional educational baseline

The conventional solver is selected before reveal per family: modular linear algebra or direct known-plaintext recovery where applicable, constraint propagation for substitution, bounded differential/filtering or enumeration for the toy block systems, and the declared standard educational factoring method for toy RSA. Its algorithm and tuning values are recorded in the run manifest. It may fall back to exhaustive enumeration, but fallback work is charged.

### Encabulator route

The Encabulator route receives the same public observations. It may construct exact reductions, observables, quotient representations, search partitions, or certificates exposed by the pinned Encabulator revision. Every transformation must be source-bound and replayable. Candidate testing that remains after the mathematical reduction is charged to this route.

The route reports separately:

- input parsing and shared preprocessing;
- Encabulator-specific preprocessing and proposal work;
- residual search and candidate validation;
- certificate construction and serialization;
- independent certificate verification;
- total end-to-end cost.

No work may be moved into an unmetered warm-up, cached from the answer generator, or omitted because another solver computed it first. Shared immutable parsing may be measured once only if all three totals include the same allocated cost; otherwise each solver runs in a fresh process and pays its own cost.

## Isolation and leakage controls

The solver subprocess runs in a newly created directory containing only its executable sources, the public challenge file, and a write-only output location. The answer file and private seed are outside that directory. The harness clears unrelated environment variables, uses explicit arguments, disables network access where the host permits, and records the directory inventory before and after the solve.

Automated controls fail the run if solver source or output contains:

- the private seed, planted-key field names, answer-file path, or answer commitment preimage;
- imports from generator or reveal modules;
- undeclared files opened outside the solver directory;
- challenge-specific hard-coded answers or a lookup keyed by challenge digest;
- outputs written after the freeze event.

Positive leakage controls deliberately expose a sentinel secret to a test solver; the harness must detect the access. Negative controls show that ordinary public input and output access remain allowed.

## Measurement protocol

### Recorded metrics

One raw row per `run x repetition x challenge x solver` records:

- disposition: recovered, equivalent, open, timeout, resource limit, rejected, or error;
- literal and functional recovery booleans;
- candidate count and algorithm-specific exact operation counters;
- total operations plus a versioned operation-counter schema;
- wall and CPU nanoseconds for preprocessing, search, certificate generation, verification, and total;
- peak resident memory and measurement method;
- certificate byte count, construction status, replay status, and replay reason;
- public input, output, certificate, executable/source, and configuration hashes;
- host, interpreter/compiler, revision, repetition, and deterministic seed identifiers.

Operation totals are comparable only when they count the same primitive under the same schema. Rational additions, modular multiplications, S-box lookups, and candidate encryptions are therefore retained as separate counters. A combined number may summarize implementation work but cannot by itself prove a mathematical advantage.

### Timing and memory

Each solver executes in a fresh process. A recorded, unscored warm-up verifies that the interpreter and files are available; it cannot process scored challenges. Scored order is randomized by public seed and balanced across repetitions. CPU affinity, power policy, host load sample, runtime versions, and timer source are recorded when available.

Peak memory uses the same operating-system measurement for all solvers on a host. Unsupported measurements are `null`, never zero. Timeouts and memory limits are fixed in the manifest before answer reveal.

### Repetition and reproducibility

Functional outputs must be deterministic for a fixed challenge and solver configuration. Timings are repeated `{{REPETITIONS}}` times per case after the unscored warm-up. Repetition count is fixed before reveal. A second clean execution regenerates public challenges, answer commitments, frozen outputs, certificates, and summary rows; deterministic artifacts must match byte for byte, while timings are compared statistically.

The report records all attempted runs. Failed runs are not discarded; infrastructure failures are distinguished from solver failures by predeclared reasons.

## Certificate requirements

A certificate is accepted only when a verifier independent of the proposing route:

1. binds to the exact public challenge digest and claimed recovered key or equivalence class;
2. recomputes every required cipher observation using the independent forward oracle;
3. checks route-specific identities or reductions;
4. rejects a changed key, changed observation, changed challenge identifier, and changed certificate field for the expected reason;
5. completes within its declared limits.

Certificate correctness is reported independently from key-recovery correctness. A valid certificate for a wrong or non-unique proposition is not a recovered planted key.

## Statistical analysis plan

### Primary comparison

Correctness gates performance. A route cannot claim advantage at a difficulty/family cell if its literal recovery rate is lower than the best baseline or if any accepted result fails certificate replay. Among correctness-matched cases, the primary paired endpoint is end-to-end CPU time including route-specific preprocessing and certificate construction. Wall time, peak memory, candidate count, operation vectors, and verifier time are secondary endpoints.

For every solver pair and family/difficulty cell, report:

- number of accepted, rejected-before-run, completed, timed-out, and errored cases;
- exact literal and functional recovery proportions with 95% Wilson intervals;
- median paired ratio and geometric mean paired ratio for positive-valued cost metrics;
- a 95% percentile bootstrap interval over cases for the median paired ratio;
- individual case ratios and raw values, not only aggregates;
- scaling fits only when at least three distinct keyspace sizes completed.

Ratios use `Encabulator / baseline`; below 1 favors the Encabulator. Zero denominators are not adjusted silently and are analyzed as counts. Family-level multiple comparisons use Holm correction. Effect size and interval width matter; a small p-value alone does not establish a meaningful advantage.

### Decision rule

The architecture is credited with a demonstrated advantage only if all of the following hold in a predeclared cell:

1. literal recovery and certificate replay are not worse than the best applicable baseline;
2. the full 95% interval for the primary paired cost ratio is below 1;
3. the improvement survives inclusion of preprocessing and certificate generation;
4. the same direction appears in the independent rerun;
5. ablation shows that removing the named mathematical reduction removes most of the gain;
6. inspection excludes information leakage, solver-specific caching, and a mere implementation-language advantage.

Otherwise the result is classified as `no demonstrated advantage`, `inconclusive`, or `Encabulator disadvantage`. A finite advantage is not called asymptotic without a justified model and observed scaling range.

### Distinguishing mathematics from implementation

Each Encabulator result has two controls:

- an **algorithm-preserving implementation control** runs the same residual search and data structures without the Encabulator reduction;
- a **reduction ablation** keeps the implementation but replaces the mathematical reduction with the identity transformation.

A gain present only against slower code is an implementation optimization. A gain caused by favorable case ordering, early lucky keys, timing noise, or excluded setup is a benchmark artifact. A gain that persists in operation counts, paired timings, the ablation, random key order controls, and a clean rerun may be attributed to the named finite reduction for the tested domain.

## Modern cryptographic compatibility track

The known-answer runner loads vector bytes and provenance from its own module. It computes the named operation, compares exact output bytes, and records input/vector/output/source hashes. It does not invoke key-recovery solvers or share summary fields with them.

| Primitive | Vector provenance | Result | Interpretation |
| --- | --- | --- | --- |
| AES-128 | public standard vector recorded in artifact | PENDING | computation only |
| AES-256 | public standard vector recorded in artifact | PENDING | computation only |
| ChaCha20 | public standard vector recorded in artifact | PENDING | computation only |
| RSA-2048 | public standard vector recorded in artifact | PENDING | computation/verification only |
| Poly1305 | public standard vector recorded in artifact | PENDING | computation only |
| SHA-256 | public standard vector recorded in artifact | PENDING | hashing only |
| SHA-3 | public standard vector recorded in artifact | PENDING | hashing only |

Passing this table means the implementation matched known answers. It is not evidence that any modern key was recovered or that any production primitive was broken.

## Results

### Run identity

| Field | Frozen value |
| --- | --- |
| Run ID | `{{RUN_ID}}` |
| Encabulator revision/tree | `{{ENCABULATOR_REVISION}}` / `{{ENCABULATOR_TREE}}` |
| Public challenge SHA-256 | `{{PUBLIC_SHA256}}` |
| Pre-solve answer commitment | `{{ANSWER_COMMITMENT}}` |
| Frozen solver-output SHA-256 | `{{OUTPUT_SHA256}}` |
| Revealed answer SHA-256 | `{{REVEALED_SHA256}}` |
| Raw benchmark SHA-256 | `{{RAW_SHA256}}` |
| Repetitions | `{{REPETITIONS}}` |
| Host/runtime | `{{HOST_RUNTIME}}` |

### Recovery correctness

| Family | Difficulty | Accepted cases | Exhaustive literal | Conventional literal | Encabulator literal | Equivalent-key cases | Ambiguous cases rejected |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Hill | all | PENDING | PENDING | PENDING | PENDING | PENDING | PENDING |
| Vigenere | all | PENDING | PENDING | PENDING | PENDING | PENDING | PENDING |
| Substitution | all | PENDING | PENDING | PENDING | PENDING | PENDING | PENDING |
| S-DES | all | PENDING | PENDING | PENDING | PENDING | PENDING | PENDING |
| Toy RSA | all | PENDING | PENDING | PENDING | PENDING | PENDING | PENDING |
| Toy SPN | all | PENDING | PENDING | PENDING | PENDING | PENDING | PENDING |

### Performance and scaling

`{{PERFORMANCE_TABLES_FROM_RAW_DATA}}`

No prose conclusion is written until these tables are derived from the committed raw rows. Report both favorable and unfavorable cells, timeouts, counterexamples, and sensitivity to key enumeration order.

### Certificates and reproducibility

| Check | Result |
| --- | --- |
| Positive certificate replays | PENDING |
| Changed-key rejections | PENDING |
| Changed-observation rejections | PENDING |
| Foreign-goal rejections | PENDING |
| Deterministic artifact replay | PENDING |
| Independent rerun direction | PENDING |

### Negative results and limitations

`{{NEGATIVE_RESULTS_FROM_EVALUATOR}}`

At minimum, this section must disclose families where the Encabulator reduced no search, produced overhead, timed out, or merely certified a result found conventionally. It must also disclose counter schemas that could not be normalized and host measurements that were unavailable.

Built-in limitations remain even after a clean run: tiny educational keyspaces, chosen observation models, finite samples, a single Encabulator revision, solver-engineering differences, finite scaling ranges, and host-dependent timings. Public deterministic seeds aid replay but are not evidence of representative real cryptanalytic workloads.

## Final assessment

`{{FINAL_ASSESSMENT_FROM_DECISION_RULE}}`

The permitted assessments are:

- **demonstrated finite advantage** — only for named cells satisfying every decision criterion;
- **no demonstrated advantage** — correctness may hold, but the primary interval or ablation does not support advantage;
- **inconclusive** — resource limits, sample size, ambiguity, or measurement defects prevent a decision;
- **demonstrated disadvantage** — correctness is lower or end-to-end costs are reliably higher.

The assessment must explicitly separate key recovery, certificate verification, and modern known-answer compatibility.

## Reproduction checklist

1. Pin the repository revision and verify the source/tree hashes.
2. Run the harness tests, including leakage sentinels and changed-goal controls.
3. Generate and commit challenges; record the answer commitment before solving.
4. Run all solver classes in isolated directories and freeze their outputs.
5. Reveal answers, verify the commitment, enumerate matching keys, and score frozen outputs.
6. Replay positive and negative certificates in an independent process.
7. Repeat timings as declared and perform a clean deterministic rerun.
8. Generate the CSV/JSON report and HTML dashboard only from frozen raw data.
9. Verify every published artifact hash and preserve the rejected-case ledger.
