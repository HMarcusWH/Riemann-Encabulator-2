# Blinded educational key-recovery study

This suite tests one narrow claim: whether the Riemann Encabulator provides a
measurable mathematical advantage when recovering hidden keys from bounded,
deliberately weakened teaching ciphers.

The scored systems are Hill, Vigenere, small-alphabet substitution, S-DES, toy
RSA, and a toy substitution-permutation network. Generation, exhaustive
pre-admission, solving, freezing, reveal, scoring, and replay are distinct
phases. All solver outputs are frozen before any answer is written.

AES-128/256, ChaCha20, RSA-2048, Poly1305, SHA-256, and SHA3-256 known-answer
tests form a separate compatibility track. They never count as key recovery.

## Run

```sh
python -B -m unittest discover -s tests -v
python -B -m key_recovery run --out target/key-recovery --repetitions 3
python -B -m key_recovery replay target/key-recovery
```

With no `--seed`, the parent generates a private high-entropy master seed
inside the process and reveals it only after every declared solver output is
frozen. After reveal, reproduce the deterministic challenges with:

```sh
python -B -m key_recovery run --out target/reproduction \
  --seed <study_seed_revealed_after_freeze> --repetitions 3
```

A seed known before freezing is useful for debugging or reproduction but is not
a blinded trial.

## Outputs

A successful run contains public challenges, revealed answers, canonical frozen
solver outputs, a hash-chained ledger, raw JSONL/CSV rows, summary, KAT results,
a complete Markdown report, a standalone interactive dashboard, and a manifest
of artifact hashes. The separate replay command rechecks ordering, complete-set
coverage, commitments, frozen bytes, deterministic scores, and certificates.

## Interpretation boundary

The current implementation is deliberately conservative:

- the last repetition is a held-out within-run check, not an independent clean
  rerun;
- workers are fresh processes with sanitized environments, not hostile-code OS
  sandboxes;
- generator, admission, solvers, and verifiers share audited cipher primitives;
- network access is not disabled;
- nonlinear Encabulator routes use labelled bounded enumeration;
- certificate construction is enclosed by total solver wall time, while its
  separate phase time is null unless instrumented.

Accordingly, the decision gate keeps independent-rerun, ablation, and leakage
criteria false until those experiments exist. Correct recovery or a KAT pass
cannot by itself demonstrate an architectural advantage.

Nothing here targets production cryptography, real accounts, wallets, or
third-party keys. See [the protocol](docs/KEY_RECOVERY_RESEARCH.md) and
[artifact schema](docs/SCHEMA.md).
