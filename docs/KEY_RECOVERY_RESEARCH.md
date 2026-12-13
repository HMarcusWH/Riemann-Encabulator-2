# Riemann Encabulator: blinded educational key-recovery protocol

## Research question

Does the Riemann Encabulator's mathematical architecture provide a measurable
advantage over exhaustive search and the best applicable conventional
educational solver when the task is to recover a withheld key?

The null hypothesis is that it does not. Encryption, decryption, hashing,
signature verification, certificate replay, or matching a public known-answer
vector is not key recovery.

All recovery targets are independently generated, deliberately weakened,
bounded teaching systems. The harness does not accept production ciphertext,
accounts, wallets, captured traffic, third-party keys, or production-strength
recovery requests.

## Scored systems

The recovery track contains six families:

- Hill 2x2;
- Vigenere;
- small-alphabet monoalphabetic substitution;
- Simplified DES (S-DES);
- toy RSA over declared prime intervals;
- a toy substitution-permutation network.

Every family is generated at easy, medium, and hard tiers with structured and
random controls. The declared finite domain and exact cardinality are part of
each public challenge.

A separate compatibility track runs public vectors for AES-128, AES-256,
ChaCha20, RSA-2048, Poly1305, SHA-256, and SHA3-256. These rows have no
recovered-key field and never enter a recovery denominator or advantage
decision.

## Roles and data flow

One command orchestrates distinct fresh processes:

1. The parent creates a high-entropy private master seed internally when
   `--seed` is omitted.
2. A generator worker receives only one domain-separated derived seed and
   returns a public challenge plus a private answer.
3. A separate exhaustive admission worker receives only the public challenge.
   It must establish a unique matching key (or the explicitly declared complete
   equivalence class) and agree with the withheld answer before commitment.
4. The parent publishes the public challenge and a salted SHA-256 commitment to
   the private answer. The master seed, answer, and commitment salt remain in
   parent memory.
5. Each solver runs in a fresh worker process with only the public challenge in
   its request. Its canonical output is written once and frozen by digest.
6. Only after the complete declared challenge-by-solver output set is frozen
   does the parent write answers to disk, reveal the master seed, score the
   frozen outputs, and invoke certificate verifiers.
7. A separate `replay` invocation rechecks artifact hashes, ledger order,
   complete-set identities, commitments, frozen bytes, deterministic scoring,
   and certificate verification.

The generator, solvers, forward oracle, and verifiers share audited educational
cipher primitives. Generation does not consume solver results or tuning.
Process separation prevents accidental answer passing; it is not a hostile-code
operating-system sandbox.

## Seed and commitment policy

The authoritative workflow does not contain or pass a fixed study seed. With no
`--seed` argument, the parent generates 256 bits of entropy after startup, so
the seed is absent from the repository, workflow inputs, environment, and
command line before freezing.

Generator seeds and 32-byte answer-commitment salts are domain-separated
SHA-256 derivations of that private master seed. The commitment is SHA-256 over
a domain tag, the salt, and canonical private-answer bytes. The master seed and
salt are disclosed only in the post-freeze answer artifacts and manifest.

An explicit `--seed` is supported for post-reveal reproduction and tests. A
run whose seed was publicly known before the freeze barrier is reproducible but
must not be described as blinded.

Commitments detect changes; they are not signatures or third-party
attestations.

## Independence, ambiguity, and equivalent keys

The exhaustive admission worker evaluates the declared bounded domain before a
case is committed. The run aborts rather than scores a case when:

- no key matches all public observations;
- multiple non-equivalent keys match;
- the admitted key or equivalence class disagrees with the private answer;
- the enumerated candidate count disagrees with the declared keyspace.

Literal recovery requires the committed planted key. Functional recovery is
reported separately and accepts only a member of a complete, predeclared
equivalence class. Ambiguity is never silently turned into success.

The generator and admission worker share the forward primitive implementation.
That is an explicit limitation: this study does not provide a second,
independently authored cipher oracle.

## Freeze and replay invariants

Canonical JSON uses sorted keys, compact separators, ASCII escaping, finite
numbers, and SHA-256 digests over bytes without the file's final newline.

The ledger is hash chained. Replay requires:

- unique public and answer identifiers;
- exactly one freeze barrier;
- exactly one freeze event and file for every declared
  `challenge_id x solver` pair;
- every freeze before the barrier;
- the barrier's `answers_revealed` value equal to zero;
- exactly one reveal for every challenge after the barrier;
- exactly one scored row for every declared pair after reveal;
- manifest hashes, commitments, frozen bytes, and ledger links all match;
- recomputed deterministic score fields equal the published rows;
- recorded full wall/CPU/operation/memory totals satisfy their historical
  solver-plus-verifier arithmetic before fresh verifier timings are ignored;
- the evidence-derived summary, decision fields, negative results and
  limitations recompute from the validated rows;
- `results.csv` is the byte-exact `_flatten_result` projection of those
  validated JSONL rows, so dashboard/workflow reporting cannot diverge;
- recorded control claims match the actual trust boundary (including no
  hostile-code sandbox and no executed leakage sentinel);
- every claimed certificate passes its verifier again.

Verification duration is intentionally recomputed and is excluded from the
byte-for-byte score comparison. A changed key, challenge, observation,
certificate, score row, freeze order, or ledger link invalidates replay.

## Solvers and attribution

Each admitted public challenge is sent unchanged to:

- a canonical exhaustive enumerator;
- the best declared conventional educational method;
- the Encabulator route.

For Hill, Vigenere, and substitution, the Encabulator adapter may use its exact
linear or bounded modular architecture and produces replayable certificates.
For S-DES, toy RSA, and toy SPN, the adapter currently uses explicitly labelled
bounded enumeration. Those nonlinear rows set
`encabulator_math_used = false` and cannot support an architectural claim.

Toy-RSA enumeration charges every unordered distinct prime pair in the
inclusive declared interval, including candidates incompatible with the public
exponent. The workflow rejects any Encabulator toy-RSA row whose candidate
count differs from the declared domain.

For modular linear lifting, a rationally ambiguous exact branch is never treated
as proof that no bounded integer solution exists or that another candidate is
unique. Until bounded feasibility of that affine branch is established, the
overall modular result remains `open` unless two distinct completed bounded
candidates already prove ambiguity.

## Measurements

One raw row per challenge and solver records:

- exact, equivalent, and public-observation recovery outcomes;
- candidate count and versioned operation categories;
- worker wall and CPU time;
- preprocessing and solve time when measured;
- solver and certificate-verification operations;
- peak traced memory when measured;
- certificate presence, replay result, bytes, and error reason;
- public, answer-commitment, frozen-output, and source bindings.

The solver's total wall time encloses preprocessing, search, candidate
validation, certificate construction, and serialization. A separate
`certificate_generation_ns` value is JSON `null` unless that phase was
instrumented; it is never invented as zero. Certificate verification is
measured separately and included in the full end-to-end wall and operation
totals. Missing, timed-out, or unavailable measurements are JSON `null` and
empty CSV cells, never zero.

Logical counters from different schemas are not added as though a rational
operation, S-box lookup, modular multiplication, and candidate encryption were
the same unit. Wall time is host-dependent and can demonstrate only a finite
result on the recorded revision and host.

## Repetition and statistics

The default run contains three independently generated challenge repetitions
per family, difficulty, and control. The last repetition is a held-out
within-run check. It is not called an independent clean rerun.

The primary paired ratio is:

`Encabulator full wall cost / fastest successful conventional-or-exhaustive baseline`.

The primary estimate is the median ratio on non-held-out repetitions with a
deterministic percentile-bootstrap 95% interval. Held-out direction is reported
separately. Null measurements and unsuccessful baseline rows do not become
zero-cost observations. The dashboard likewise preserves empty/null resource
fields as unavailable; only explicit numeric zero is treated as a measured zero.

A second clean execution is required before the
`independent_rerun_same_direction` criterion may be true. The current
single-run summary therefore leaves that criterion false.

## Decision rule

A demonstrated finite mathematical advantage requires all seven fields to be
present and true:

1. Encabulator literal recovery is not worse than the best baseline;
2. every accepted Encabulator certificate replays;
3. the complete primary 95% cost-ratio interval is below one;
4. preprocessing and certificate costs are fully accounted for;
5. a separate clean rerun has the same direction;
6. an architecture ablation attributes the gain to the named mathematics;
7. leakage, caching, and implementation-only explanations are excluded.

Missing evidence yields `inconclusive`. A failed required criterion yields
`no demonstrated advantage`. Lower correctness or a reliably higher complete
cost yields `demonstrated disadvantage`.

This implementation conservatively keeps
`ablation_supports_mathematics = false`,
`independent_rerun_same_direction = false`, and
`leakage_excluded = false` until those experiments actually exist. Successful
recovery or known-answer computation cannot override that gate.

## Trust boundary and limitations

Workers use a temporary current directory and a small allowlist of inherited
environment variables. They do not receive the answer object or private seed
through their request. However:

- workers run as the same operating-system user as the parent;
- the package source remains importable;
- network access is not disabled by this Python harness;
- no syscall, container, VM, or hostile-code boundary is claimed;
- generator, admission, solvers, and verifiers share cipher primitives;
- no independent implementation or external attestation is supplied;
- certificate-generation phase timing may be unavailable even though total
  solver wall time encloses it;
- the keyspaces, observations, and samples are deliberately tiny and synthetic;
- a single host and finite range cannot establish asymptotic behavior.

Because adversarial leakage controls and OS isolation are not implemented,
`leakage_excluded` is false. This limitation prevents a positive
architectural claim; it does not convert a failed or slower result into an
advantage.

## Modern compatibility boundary

The KAT runner must pass exactly seven named public vectors and produce
`kat_results.json`. The workflow fails if a vector or required deliverable is
missing. A pass means compatible public computation only. It does not recover a
hidden key or weaken a production primitive.

## Required deliverables

A successful authoritative run produces and preserves:

- `challenges.jsonl`;
- `answers.revealed.jsonl`;
- one canonical file per frozen solver output under `frozen/`;
- `ledger.jsonl`;
- `results.jsonl` and `results.csv`;
- `summary.json`;
- `kat_results.json`;
- `research-report.md`;
- standalone `dashboard.html`;
- `manifest.json` binding the artifacts.

The workflow replays the packet before upload and commit. Generated evidence is
placed under `results/key-recovery/` only after every gate passes.

## Reproduction

Authoritative blinded run:

```sh
python -B -m unittest discover -s tests -v
python -B -m key_recovery run --out target/key-recovery --repetitions 3
python -B -m key_recovery replay target/key-recovery
```

Post-reveal deterministic reproduction:

```sh
python -B -m key_recovery run --out target/reproduction \
  --seed <study_seed_revealed_after_freeze> --repetitions 3
python -B -m key_recovery replay target/reproduction
```

The second command is reproducible evidence, not a new blinded trial.
