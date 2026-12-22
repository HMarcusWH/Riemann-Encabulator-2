# Optional Encabulator exact solve helper

The discovery companion may call this host executable to solve a proposed finite rational system using the unmodified Encabulator 2.0 core. It prepares and checks a rank certificate, computes one solution or an inconsistency witness, and checks that result against the matrix and right-hand side it received. The companion's independent verifier still checks the complete route and its original mathematical target. In particular, if this executable receives a reduced system, it can verify its reduced solution but cannot prove that the reduction was sound.

## Build and test

From the integrated Encabulator 2.0 repository root, with Rust 1.100.1 or later and a linker, run

```text
cargo build --release --offline --locked --manifest-path companions/discovery/native/Cargo.toml
cargo test --release --offline --locked --manifest-path companions/discovery/native/Cargo.toml
```

By default the executable is `companions/discovery/native/target/release/encabulator-discovery-native` with `.exe` on Windows. The path dependency points at the repository root. No registry dependencies or changes to the mathematical core are required.

## Stream protocol

Each standard input line has the row count `m`, column count `n`, the `m*n` entries of A in row order, then the `m` entries of the right-hand side b. Both dimensions are between 1 and 24. Use canonical base-10 signed integers or reduced `numerator/denominator` tokens with positive denominators. Integers and their `/1` encodings are both accepted. Use ASCII whitespace to delimit tokens. A line may contain at most 50,000 bytes including a terminating newline when present.

| Reply | Meaning |
|---|---|
| `consistent` and n fractions | Checked Ax = b for this one x. Free coordinates can exist. |
| `inconsistent` and m fractions | Checked Aᵀy = 0 and bᵀy ≠ 0 for this y. |
| `refused input-format` | Malformed frame, wrong token count, or invalid or unreduced fraction. |
| `refused dimension-limit`, `refused frame-limit` | Request exceeds the helper's size limits. |
| `refused input-capacity`, `refused rank-capacity`, `refused solve-capacity` | A component, intermediate rank operation, or intermediate solve or check exceeds the core's fixed-width arithmetic. |
| `refused native-validation` | An unexpected internal error or failed native check. |

Replies use reduced fractions with explicit denominators, including for integers. A refusal supplies no conclusion about consistency or infeasibility. A later well-formed frame can proceed after a refusal.

```text
2 2 2 0 0 3 1 -2
2 1 1 1 0 1
```

The first request returns `consistent 1/2 -2/3`. The second returns `inconsistent -1/1 1/1`, using the difference between two copies of the same left-hand side.

## Finite signed prefixes

Run `cargo run --locked --release -- --signed-prefix-v1 4096 1200000000 20000000`
from this directory. The arguments are a power of two from 4 through 4096,
a logical work ceiling and a payload byte ceiling. The adapter rejects
oversized requests before allocating the sieve. The default solve protocol
is unchanged.

The JSON output holds a zero sentinel followed by sums of μ over the strict
intervals k² < n < 9k²/8 for 1 ≤ k < H. The integer upper index is
floor((9k² − 1)/8). The byte estimate includes the i8 sieve and i64 output
vector. It excludes process overhead and serialized JSON. Work is a conservative
sieve and sweep bound. Neither measure is a timing or RSS measurement. Use
`qa/integration/filter/regenerate.py --host PATH --out NEW_DIRECTORY`
from the repository root for the independent endpoint and budget checks.
