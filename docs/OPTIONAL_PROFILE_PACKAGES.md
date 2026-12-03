# Offline consumption of the six optional Rust profiles

The staged-profile workflow packages the finite core and each optional profile
with Cargo 1.85.1. On Linux, Windows and macOS, a separate application consumes
the normalized packages at their exact versions and runs these checks.

| Profile | Consumer assertion |
| --- | --- |
| Arbitrary precision | Add one to a 129-bit integer with a caller-selected bit limit. |
| Exact complex | Multiply the imaginary unit by itself over exact rationals. |
| Finite combinatorics | Distinguish a nonzero interlacing determinant from the equal-coordinate case. |
| Integer lattice | Verify the Smith certificate of a signed matrix and check compatible and incompatible right-hand sides. |
| Multivariate | Evaluate a sparse two-variable monomial at signed integer coordinates. |
| Validated real | Check both endpoints of an interval product and the reciprocal result for an interval containing zero. |

The external application runs in debug mode on the minimum Rust version 1.85.0
and in release mode on 1.85.1. The workflow also checks the extracted core and
the five fixed-capacity libraries individually for `thumbv7em-none-eabi`. The
allocation-backed arbitrary-precision profile uses the host target.

## Reproduce the package check

The [external consumer](../verification/profile_package_consumer.rs) constructs a compact Smith log, replays it on the original integer matrix, and checks literal-ramp and Euler–Maclaurin evidence using the packaged validated-real crate. The profile test suites exercise Hermite logs, malformed input, resource limits and the mathematical boundary cases. See the [integer-lattice](../profiles/integer-lattice/README.md) and [validated-real](../profiles/validated-real/README.md) guides for the wire records, worked examples and supported domains.

Install the two Rust toolchains and the embedded target. Fetch the locked Num
dependencies, then run the offline build into a fresh output directory with
Python 3.12 or later.

```sh
rustup toolchain install 1.85.0 --profile minimal
rustup toolchain install 1.85.1 --profile minimal --target thumbv7em-none-eabi
cargo +1.85.1 fetch --manifest-path profiles/arbitrary-precision/Cargo.toml --locked
python3 -B verification/replay_profile_packages.py --out /tmp/encabulator-profile-evidence
```

The runner creates a private Cargo directory source from the locked upstream
dependencies and the extracted Encabulator archives. The external application
declares version dependencies and resolves everything from that source. Its
generated lockfile must match the complete expected version and checksum set
before either build runs.

Each host archives the seven original `.crate` files, the consumer lockfile
and `replay.json`. The report records the checkout commit, archive SHA-256
and byte size, original and normalized lockfile digests, consumer source and
lockfile digests, and compiler identities. A downstream job reads the raw
archives from all three hosts, rehashes them, checks their internal VCS
commit and normalized lockfile, and requires identical archives, probe and
consumer lock for the exact run and attempt. These are technical preview
receipts for the tested commit. Independent production admission follows the
[release qualification procedure](RELEASE_QUALIFICATION.md).
