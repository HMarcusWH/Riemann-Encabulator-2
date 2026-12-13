# Replaying the four matrix banks

The driver covers the primary control and science banks and their confirmations. It preserves the original word order in the primary evidence. The deterministic amendment in [ORDER.md](ORDER.md) applies only to the confirmation pair. The separate wide, implicit and spectral experiments have their own replay procedures.

## Verify the archived evidence

Run from the directory containing `banks.py`, with Python 3.12 and the supplied `native` source directory in place. This mode uses the Python standard library and requires no compilation. It writes intermediate files in a temporary directory.

```sh
python3 -IB banks.py
```

The driver authenticates file contents relative to the pinned local digests. It checks both hash manifests, the primary and confirmation commitment bindings and the four frozen record digests. It stages the original and amended source trees separately. For each bank it verifies the input, raw timing ledger, certificate archive and all four source hashes in `freeze.json`. The score checker validates every generator commitment and every available proof, tests the portfolio proofs against altered claims, evaluates both orders of multiplication and reconstructs the score files in temporary storage. It requires byte equality for `cases.csv`, `timings.csv` and `order-results.json`.

This reproduces the arithmetic and grouping of the original timings. Independent wall-clock measurements will vary. The recorded memory files lie outside the frozen source, proof and raw-ledger hashes.

## Repeat all four searches

Use Linux with rustup, Rust 1.85.1, a host linker, and Cargo's registry packages for the checked-in lockfiles already available locally. The CPU affinity and memory controls use Linux facilities. The selected output directory must be new. To retain the fresh run outside the archived evidence, use a new directory such as the one below.

```sh
destination=$(mktemp -d)
python3 -IB banks.py --full "$destination/replay"
```

The full mode first completes the archive check. For each pair it then creates an empty temporary Cargo target and builds the staged native solver and stock helper with `--offline --locked --release --jobs 1`. The primary and confirmation pairs do not share a target. The supervisor pins the replay to CPU 4 when available or to the first allowed CPU. The solver processes one bank at a time, with a 512 MiB address-space cap and the original 120-second response timer. The driver allows 300 seconds for each build.

Each solver is a separate Python process. Its stage contains the public inputs, solver sources, native dependencies and protocol files. No answer directory is copied into the stage. The process is launched with the absolute public input, fresh output, solver and helper paths. This arrangement separates ordinary inputs on one host. It provides no filesystem security boundary, secret trust mechanism or external timestamp. The answer files are now disclosed, so replay cannot recreate the historical blinding.

After all four searches finish, the driver verifies fresh source and executable digests against the files actually used. Rebuilding in different paths or environments can change executable digests. The driver requires each fresh `certificates.json` to match its archived counterpart byte for byte. It also compares all per-round fields except elapsed nanoseconds. It then rechecks all fresh proofs and regenerates the outputs.

| Fresh output | Comparison |
| --- | --- |
| `primary/evidence/{control,science}/` | Per-bank raw data, memory, frozen receipt and deterministic proofs |
| `confirm/evidence/{control,science}/` | Same records after the word-order amendment |
| `cases.csv` and `order-results.json` | Byte-identical to the archive |
| `timings.csv` | Newly measured medians and ranges |

The original archive remains untouched. A failed command exits nonzero. If only a partial new output exists, keep it for diagnosis and select another new destination for the next full attempt.

## Reading the order discrepancy

The initial solver applied cyclic indices in chronological order to a column. The generator interpreted them as the written matrix product and applied the rightmost matrix first. Of 56 primary controls, 17 differ under these conventions. All 16 primary science cases agreed. The original raw-answer score retains the mismatch. The confirmation uses a new draw with the written-product order. The 16 canonical science models recur with shuffled identifiers, so they do not constitute 16 further independent scientific models. Both rounds check the universal rank claim separately from agreement on the two finite words.
