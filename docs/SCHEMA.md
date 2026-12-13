# Key-recovery artifact schema

This schema describes the files emitted by the bounded educational
key-recovery harness. All JSON objects are encoded canonically with sorted keys,
compact separators, ASCII escaping, finite values only, and a final newline
outside the hashed bytes. Digests are lowercase SHA-256 hex strings.

Missing measurements are JSON `null` and empty CSV cells. They are never
encoded as measured zero. Dashboard numeric conversion preserves that distinction:
empty/null fields remain unavailable and are excluded from numeric aggregates,
while an explicit numeric zero remains a measured zero.

## `challenges.jsonl`

One canonical object per admitted challenge:

| Field | Type | Meaning |
| --- | --- | --- |
| `format` | string | Educational challenge schema version |
| `challenge_id` | string | Unique family/difficulty/control/repetition identity |
| `family` | enum | `hill`, `vigenere`, `substitution`, `sdes`, `toy_rsa`, or `toy_spn` |
| `difficulty` | enum | `easy`, `medium`, or `hard` |
| `control` | enum | `structured` or `random` |
| `keyspace_size` | integer | Exact cardinality of the declared finite domain |
| `keyspace_definition` | string | Human-readable domain definition |
| family fields | object/array | Public observations and parameters only |
| `answer_commitment_sha256` | digest | Salted commitment to the private answer |

A public challenge must not contain the master seed, generator seed,
commitment salt, planted key, or answer object.

## `answers.revealed.jsonl`

Written only after the freeze barrier. One object per challenge:

| Field | Type | Meaning |
| --- | --- | --- |
| `challenge_id` | string | Must match exactly one public challenge |
| `secret_key` | object | Canonical planted key |
| `equivalent_keys` | array | Complete predeclared equivalent set, otherwise empty |
| `ambiguous` | boolean | True only with an explicit equivalence policy |
| `commitment_salt_hex` | string | 32-byte salt revealed after freezing |
| `generator_seed` | string | Domain-separated seed revealed after freezing |

The manifest separately reveals `study_seed_revealed_after_freeze`. An
explicitly supplied seed that was public before freezing makes the packet
reproducible but not blinded.

## `frozen/*.json`

Each file is the exact canonical output of one solver for one challenge.
Required identity fields are `format`, `challenge_id`, and `solver`.
Typical fields include `status`, `candidate`, `certificate`,
`encabulator_math_used`, `method`, and `metrics`.

Exactly one frozen file and ledger event must exist for every declared
`challenge_id x solver` pair. No frozen event may occur at or after the
barrier.

## `ledger.jsonl`

Each canonical event contains:

| Field | Type | Meaning |
| --- | --- | --- |
| `format` | string | Ledger schema version |
| `sequence` | integer | Zero-based contiguous sequence |
| `phase` | string | Protocol event name |
| `previous_event_sha256` | digest | Prior event hash, or 64 zeroes for sequence zero |
| `payload` | object | Phase-specific identities and digests |
| `event_sha256` | digest | Hash of the event without this field |

Relevant phases include `challenge_committed`,
`solver_output_frozen`, `freeze_barrier`, `answer_revealed`, and
`result_scored`. Replay requires one barrier; a complete unique freeze set
before it; complete reveals after it; and complete scored identities after
reveal.

## `results.jsonl`

One scored object per declared challenge and solver:

| Group | Fields |
| --- | --- |
| identity | `challenge_id`, `family`, `difficulty`, `control`, `solver`, `method` |
| outcome | `status`, `classification`, `exact_success`, `equivalent_success`, `recovery_success`, `candidate_observes_public` |
| ambiguity | `valid_challenge`, `ambiguous`, `keyspace_size` |
| certificate | `certificate_present`, `certificate_valid`, `certificate_error`, `certificate_verify_ns` |
| binding | `freeze_sha256`, `output_bytes`, `public_sha256`, `answer_commitment_sha256` |
| work | nested `metrics` object |
| diagnostics | `solver_error` |

The replay command recomputes scoring and certificate verification. It compares
all deterministic fields with the published row. Recomputed verification
duration is excluded from byte equality because it is a fresh measurement, but
the recorded historical full-cost totals must satisfy their original arithmetic:
solver cost plus the recorded verifier cost, and the maximum of the recorded
memory peaks. Replay also recomputes the evidence-derived summary, decision
criteria, negative results and limitations from the validated rows and rejects
summary/control claims that exceed the implemented protocol.

## Metrics

The `metrics` object may contain:

- `operations` and `operation_categories`;
- `candidate_trials` (with adapter `candidate_tests` normalized on export);
- `wall_ns`, `cpu_ns`, `preprocess_wall_ns`, and `solve_wall_ns`;
- `certificate_generation_ns`;
- `certificate_verify_cpu_ns` and verifier memory when available (wall time
  remains the row-level `certificate_verify_ns` field);
- `certificate_verify_operations`;
- `full_wall_ns`, `full_cpu_ns`, `full_operations`, and full peak memory;
- `peak_tracemalloc_bytes`; `full_peak_tracemalloc_bytes` is the authoritative end-to-end traced-memory peak when present.

The solver wall interval begins before preprocessing and ends after the solver
returns its candidate and certificate, so certificate creation and
serialization are enclosed. `certificate_generation_ns` remains `null`
unless separately instrumented. On timeout or worker failure, observed parent
wall time may be present while operations, CPU, phase times, and memory remain
`null`.

Operation-category schemas remain separate; unlike counters are not combined as
a claim of comparable mathematical work.

## `results.csv`

A flattened projection of `results.jsonl`. Empty cells represent JSON
`null`. Important aliases include:

- `operations` = `full_operations` when available;
- `wall_ns` = `full_wall_ns` when available;
- `candidate_trials` = solver `candidate_trials` or adapter
  `candidate_tests`;
- `certificate_correct` = `certificate_valid`.

The CSV and JSONL report paths must render the same full end-to-end values.
Replay regenerates this entire CSV projection from the validated JSONL rows and
requires byte-for-byte equality, including header order, row order, empty/null
encoding, candidate accounting, outcomes, and resource fields.

## `summary.json`

A deterministic derivation containing:

- run identity, repetitions, runtime, source and aggregate artifact hashes;
- case and solver counts;
- grouped recovery, time, memory, operations, and certificate results;
- paired Encabulator-to-fastest-successful-baseline ratios;
- primary bootstrap interval and held-out within-run direction;
- the seven decision criteria;
- negative results, controls, and limitations.

Within-run held-out evidence never sets
`independent_rerun_same_direction = true`. Missing Encabulator or baseline
coverage produces JSON `null` for comparison evidence and an inconclusive
assessment.

## `kat_results.json`

Compatibility-only object with exactly seven rows: AES-128, AES-256, ChaCha20,
RSA-2048, Poly1305, SHA-256, and SHA3-256. It includes `passed`, `total`,
vector provenance, and exact comparisons. It has no recovery outcome and cannot
enter the key-recovery decision.

## `manifest.json`

Contains:

- schema format and host/runtime metadata;
- generated run parameters and declared solver list;
- challenge and frozen-output counts;
- `study_seed_revealed_after_freeze`;
- SHA-256 for each preserved top-level artifact.

Replay rejects a digest mismatch, unexpected or missing frozen file, duplicate
identity, incomplete set, reordered freeze/reveal, changed score, or rejected
certificate.

## `research-report.md` and `dashboard.html`

Both are generated only from `summary.json`, `results.csv`, and
`kat_results.json`. Their assessment is derived from the seven criteria.
Caller-provided prose cannot override the decision gate. The dashboard is a
standalone HTML file and embeds the raw packet required for filtering and
export.

## Trust metadata

`controls` and `limitations` must disclose the actual boundary. The current
harness uses fresh processes, a temporary working directory, and a sanitized
worker environment, but it is not a hostile-code OS sandbox, does not disable
network access, and shares cipher primitives across roles. Consequently
`leakage_excluded` is false until adversarial controls and isolation are
implemented.
