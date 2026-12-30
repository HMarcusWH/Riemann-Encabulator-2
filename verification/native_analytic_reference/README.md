# Independent native analytic reference

The Linux comparison runs the public validated-real replay functions in a Rust process. A separate CPython process computes 256-bit Arb reference balls with the hash-pinned python-flint 0.8.0 wheel. The release binary and the product crates have no FLINT or Python dependencies. The fixture pin fixes the zeta-23-lean source revision and dictionary identifiers independently of the Rust constants.

| Adapter | Checked outputs | Cases |
| --- | --- | --- |
| Compact exponential literal ramp | Half-autocorrelation, zero and real Fourier frequencies, pole sum, prime sum, centered literal value | 68 successful replays include all 63 integer windows, extremal and signed frequencies, exact square roots, fractional shifts and both sides of the support endpoint. Seven cases require a specific native rejection. |
| Right-endpoint Euler–Maclaurin | Exact partial sum, three Bernoulli values, signed remainder, real integer zeta | 34 successful replays include every exponent 2–6, cutoffs 1 and 16, exact integer endpoints and both sides of an integer on the finest allowed denominator. Seven cases require a specific native rejection. |

For the oscillatory ramp channel, Arb integrates the compact exponential in closed form as a complex transform and takes half its squared magnitude. Successive ratios of `lcm(1,…,n)` give the von Mangoldt prime-power weights. Arb supplies the logarithms and Euler's constant. Known rational values, including non-dyadic singletons, use exact fractions. For the power sum, Arb evaluates zeta directly. Subtracting that value from the independently evaluated rational main term gives the signed remainder.

Each native lower endpoint must be at most the reference lower endpoint, and the native upper endpoint must be at least the reference upper endpoint. The comparison converts directed Arb endpoints to exact dyadic fractions before checking both inequalities. The four exact power-sum outputs must match as singletons. Input controls exercise both sides of the domain, resource bounds, mismatched pins and self-consistent incomplete evidence. Intersection-only controls catch comparisons that accept a reference extending beyond either endpoint.

## Reproduce

Use the repository root, an x86-64 glibc Linux host, CPython 3.12.10 and rustup with Rust 1.100.1. The Linux wheel digest is pinned in `requirements.txt`. [Published wheel and checksums](https://pypi.org/project/python-flint/0.8.0/#files)

```sh
profile=verification/native_analytic_reference
work=$(mktemp -d)
python3.12 -m venv "$work/venv"
"$work/venv/bin/python" -m pip install --only-binary=:all: --no-deps --require-hashes -r "$profile/requirements.txt"
rustup toolchain install 1.100.1 --profile minimal
"$work/venv/bin/python" -B "$profile/stage.py" "$work/probe"
cargo +1.100.1 build --release --locked --offline --target-dir "$work/target" --manifest-path "$work/probe/Cargo.toml"
"$work/venv/bin/python" -B "$profile/check.py" --probe "$work/target/release/native-analytic-reference-probe" --out "$work/reference.json"
```

The probe embeds the compiler identity supplied by Cargo at build time. The comparison checks the release and confirms the binary hash is stable through replay. Older receipts that queried a separate Rust 1.85.1 installation do not establish which compiler produced the binary.

The receipt includes the checkout, source and binary digests, compiler, Python and FLINT versions, precision, fixture pins, native endpoints, directed reference endpoints and typed rejections. CI archives it for each successful run. This comparison covers the six finite literal channels and the real bounded Euler–Maclaurin specialization on the listed cases. Qualification of analytic sources and spectral tail evidence have separate requirements.

## Bounded arithmetic audit

The original 102 positive calls yield 612 interval checks. Both before and after the endpoint change the 14 negative calls must return the designated errors. A Rust 1.85.1 build is a compatibility check only. To exercise the provenance guard, build a second probe with Cargo 1.85.1 into a fresh target and pass that path to `check.py` from the 1.100.1 environment. It must reject the old build before processing any cases.

```sh
probe="$work/target/release/native-analytic-reference-probe"
"$work/venv/bin/python" -B "$profile/grid.py" --probe "$probe" --out "$work/grid.json"
"$work/venv/bin/python" -B "$profile/cutoffs.py" --probe "$probe" --out "$work/cutoffs.json"
```

The CI grid checks every exponent 2–6 at each multiple of 1/256 from 1 to 16. Exact fractions give the twelve endpoints, then Arb verifies containment. It also checks 2,205 compact exponential examples. The grid for the previous arithmetic (`--baseline` on a probe using the old arithmetic with the compiler stamp) has 15,371 successful Euler calls. At exponent 6 and cutoff 2835/256 the old computation overflowed before cancellation. The current computation returns all six intervals and preserves the exact earlier outputs. For the other 3,833 refusals an independent reduced numerator or denominator exceeds the public type. The current code returns `EndpointOutOfRange` in those cases. The offline cutoff audit enumerates all reduced denominators through 256 and checks endpoint equality or the precise range refusal. No floating-point fallback or unbounded public result is involved.

CI uploads the reference, the grid, a source archive and their checksums together. The standard receipt records its own source hashes. A current run cannot establish the compiler used for historical receipts.

| Exponent | Exact endpoints returned | Reduced endpoint outside the type |
| --- | ---: | ---: |
| 2 | 299,221 | 0 |
| 3 | 299,221 | 0 |
| 4 | 255,693 | 43,528 |
| 5 | 195,251 | 103,970 |
| 6 | 145,634 | 153,587 |

These counts come from a Windows x86-64 consumer built with Rust 1.100.1. All 1,496,105 comparisons with exact fractions agreed. The full-domain sweep tests representability. Arb comparisons use the separate bounded grid.
