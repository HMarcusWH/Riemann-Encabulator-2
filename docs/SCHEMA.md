# Key-recovery artifact schema

This document defines the logical schema for the blinded educational key-recovery artifacts. Implementations may publish JSON Schema files as an additional validation layer; these invariants remain normative.

## Canonical encoding

All hash-bound JSON is encoded as UTF-8 with sorted object keys, compact `,` and `:` separators, ASCII escaping enabled, finite JSON numbers only, and no trailing newline in the hashed byte sequence. Digests are lowercase 64-character SHA-256 hex strings. Durations are non-negative integer nanoseconds. Byte counts and operation counts are non-negative integers.

Identifiers are ASCII strings unique within a run. Enumerated values are case-sensitive. Unknown fields are rejected in hash-bound envelopes unless the envelope declares a newer schema version.

## `public-challenges.json`

Top-level fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `format` | string | `encabulator-key-recovery-public/1` |
| `run_id` | string | Unique run identifier |
| `generator` | object | Source revision, tree hash, runtime, public layout seed |
| `private_seed_commitment` | digest | Hash of the private seed envelope |
| `created_utc` | string | RFC 3339 timestamp; excluded from deterministic replay comparison when declared |
| `cases` | array | Ordered public challenge objects |

Every case contains:

| Field | Type | Meaning |
| --- | --- | --- |
| `case_id` | string | Unique stable identifier |
| `family` | enum | `hill`, `vigenere`, `substitution`, `sdes`, `toy_rsa`, `toy_spn` |
| `difficulty` | string | Declared parameter tier |
| `control` | enum | `structured` or `random` |
| `key_domain` | object | Domain encoding, cardinality, canonical enumeration order |
| `observations` | object | Family-specific public data only |
| `limits` | object | Wall, CPU/work, memory, certificate limits |
| `equivalence` | object | Equivalence rule name and parameters |
| `expected_certificate` | string | Required certificate format |
| `case_sha256` | digest | Hash of the case with this field omitted |

The public schema rejects fields named `secret`, `answer`, `private_seed`, or `planted_key` at any depth.

## `private-answers.json`

Top-level fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `format` | string | `encabulator-key-recovery-answers/1` |
| `run_id` | string | Must match public run |
| `public_sha256` | digest | Canonical public envelope digest |
| `private_seed` | string | Revealed only after freeze |
| `answers` | array | One answer per generated case, including rejected cases |

Each answer has `case_id`, canonical `literal_key`, optional `equivalent_keys` or a canonical equivalence-class certificate, forward-oracle outputs, generator trace digest, and `answer_sha256`. The equivalence set must be complete within the declared bounded key domain. The committed answer-envelope digest is published before solvers run.

## `solver-output.json`

Top-level fields:

| Field | Type | Meaning |
| --- | --- | --- |
| `format` | string | `encabulator-key-recovery-solver-output/1` |
| `run_id` | string | Run identity |
| `solver` | object | Name, class, revision, source hash, configuration hash |
| `public_sha256` | digest | Exact solver input |
| `started_utc` / `finished_utc` | string | Audit timestamps, not benchmark durations |
| `results` | array | Exactly one result per accepted public case |

Each result contains `case_id`, `status`, optional `recovered_key`, `candidate_count`, versioned `operations` object, timing phases, memory fields, optional certificate path/hash/bytes, diagnostics, and `result_sha256`. Allowed statuses are `recovered`, `open`, `timeout`, `resource_limit`, `unsupported`, and `error`. A key on any status other than `recovered` is invalid. The output must not contain answer data for another case.

## `freeze.json`

| Field | Type | Meaning |
| --- | --- | --- |
| `format` | string | `encabulator-key-recovery-freeze/1` |
| `run_id` | string | Run identity |
| `public_sha256` | digest | Public input |
| `answer_commitment` | digest | Commitment published before solve |
| `outputs` | array | Solver name, output digest, byte count, completion status |
| `frozen_utc` | string | Freeze timestamp |
| `ledger_head` | digest | Hash of latest pre-reveal event |

After this envelope is written, solver outputs are immutable. Reveal fails if any output digest or byte count changes.

## `rejected-cases.json`

This envelope records cases excluded before solver timing. Each record contains `case_id`, family, difficulty, reason, matching-key count, enumeration certificate hash, and public/answer record hashes. Reasons include `ambiguous_non_equivalent`, `no_matching_key`, `domain_mismatch`, `forward_oracle_disagreement`, and `generator_error`. Rejected cases remain visible in totals.

## `raw-results.json` and `raw-results.csv`

The JSON envelope has format `encabulator-key-recovery-results/1`, run hashes, counter-schema registry, host metadata, and a `rows` array. The CSV is a lossless flattened projection for analysis. One row represents one `run_id x repetition x case_id x solver` tuple.

Required row groups:

- **identity:** run, repetition, case, family, difficulty, control, solver, solver class;
- **binding:** public, case, answer, solver source/configuration, output, certificate hashes;
- **correctness:** disposition, literal recovery, functional recovery, matching-key count, certificate replay status;
- **work:** candidates, typed operation counters, preprocessing/search/certificate/verification/total CPU and wall nanoseconds;
- **resources:** peak RSS bytes, method, timeout and memory limits;
- **diagnostics:** exit code, failure category, deterministic-output flag, leakage-control status.

`total_*` must equal the sum of the declared mutually exclusive timing phases or include an explicit `unattributed_*` field. Missing measurements are JSON `null` and empty CSV cells, never zero. Counter objects name a schema such as `candidate-validation/1` or `exact-rational/1`; unlike counters are not summed as if they were identical operations.

## `certificate.json`

Every certificate envelope contains:

| Field | Type | Meaning |
| --- | --- | --- |
| `format` | string | Versioned certificate format |
| `run_id`, `case_id` | string | Bound identities |
| `solver_output_sha256` | digest | Frozen proposal containing the claimed key |
| `public_case_sha256` | digest | Exact proposition input |
| `claim` | object | Recovered key or equivalence-class claim |
| `witness` | object | Route-specific finite witness/reduction |
| `source` | object | Encabulator revision/tree and rule identities |
| `limits` | object | Construction and verification limits |
| `certificate_sha256` | digest | Hash with this field omitted |

The verifier emits a separate receipt. A receipt contains status, proposition hashes, verifier source hash, typed checks performed, operations, duration, and expected rejection reason when used as a control. Allowed positive status is `accepted`; negative controls require `rejected`, not `error` or `resource_limit`.

## `kat-results.json`

This compatibility-only envelope has format `encabulator-crypto-kat/1`. Each vector record contains primitive, variant, vector identifier, standards provenance URL/citation, input and expected-output hashes, actual output, pass boolean, implementation source hash, and duration. It has no recovered-key field and must not be joined to recovery success counts.

## `ledger.jsonl`

Each line is one canonical JSON event:

| Field | Type | Meaning |
| --- | --- | --- |
| `sequence` | integer | Starts at zero and increments by one |
| `phase` | enum | `generated`, `committed`, `solved`, `frozen`, `revealed`, `evaluated`, `reported` |
| `payload_sha256` | digest | Hash of the referenced phase artifact |
| `previous_event_sha256` | digest/null | Null only for sequence zero |
| `event_sha256` | digest | Hash of the event with this field omitted |
| `created_utc` | string | RFC 3339 audit timestamp |

A phase may have multiple `solved` events only when their solver identities differ. `revealed` cannot precede a complete `frozen` event. Ledger validation is a prerequisite for reporting.

## `summary.json`

The summary is a pure derivation from validated raw rows. It contains run/artifact hashes, case-flow counts, correctness by family/difficulty/solver, paired performance statistics and intervals, certificate-control counts, reproducibility checks, KAT results under a separate key, decision-rule outcomes, limitations, and the raw-data digest. It contains no timing value not traceable to raw rows.

The HTML dashboard embeds or loads this summary and displays the raw-data digest. The report and dashboard are invalid if they disagree with `summary.json`.
