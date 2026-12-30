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
