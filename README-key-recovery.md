# Blinded educational key-recovery study

This study asks one narrow question: does the Riemann Encabulator provide a
measurable mathematical advantage when recovering hidden keys from bounded,
deliberately weakened teaching ciphers?

The scored systems are Hill, Vigenere, small-alphabet substitution, S-DES,
toy RSA, and a toy substitution-permutation network. Challenge generation,
solver execution, output freezing, and answer reveal are separate phases.
Modern AES, ChaCha20, RSA-2048, Poly1305, SHA-256, and SHA-3 known-answer
tests are a separate compatibility check and never count as key recovery.

## Reproduce

```sh
python -m unittest discover -s tests -v
python -m key_recovery run --out target/key-recovery --seed blinded-key-recovery-v1 --repetitions 3
python -m key_recovery replay target/key-recovery
```

The output directory contains public challenges, revealed answers, frozen
solver outputs, a hash-chained ledger, raw CSV/JSONL measurements, a complete
Markdown report, a standalone interactive dashboard, KAT results, and a
manifest of artifact hashes.

Nothing here targets production cryptography, accounts, wallets, or third-party
keys. See [the protocol](docs/KEY_RECOVERY_RESEARCH.md) and
[machine-readable schemas](docs/SCHEMA.md).
