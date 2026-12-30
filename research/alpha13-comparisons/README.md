# Alpha 13 and MCP 0.11.0 comparison suite

[Matched Alpha 13 results](../../verification/measurements/alpha13/RESULTS.md#external-software) · [Original external measurements](../../verification/measurements/2026-12-30-peers/README.md) · [Benchmark design](DESIGN.md) · [Software catalogue](catalogue/software.csv) · [Mathematical tasks](catalogue/tasks.csv) · [Earlier matched calculations](anchors/README.md)

**What would it take to reproduce three workflows outside RE2?** We implemented three examples using SymPy, FLINT/Arb, Z3 and the Python MCP SDK. The combined competitor uses 836 Python lines for the mathematical constructions, reviewers, inline controls and Z3 interface. A minimal server adds 35. The complete new experiment, including focused tests and drivers, uses 1,780 lines. These are measurements of one solution on bounded input grammars. An implementation matching all RE2 profiles, proof formats and release guarantees would require further work.

| Question | Existing libraries handled | Custom implementation handled |
|---|---|---|
| [B07 · Parameter and energy](b07/README.md) | Symbolic matrix powers and integration, integer counterexample checks | The infinite support criterion, sequence-space distinction, intersection on the same pair and independent review |
| [B11 · Variable-lag tail](b11/README.md) | Symbolic solving, summation and arithmetic step lemmas | Filtered inverse, induction, extremizing input signs and exact tail charge |
| [C06 · Common window](c06/README.md) | Factorization, real balls, matrix solves, polynomial integration | Window selection, two energy calculations, synthetic parity, [Green transport](c06/GREEN.md), open results and joint replay |

The comparison matches a finite C06 example with a synthetic spectral source. The stronger canonical inequality remains outside its scope. B11 improves on the sufficient fixture value by about 43.74%. The original RE2 observations came from Alpha 12 and MCP 0.10.0. For the built Alpha 13 candidate, see the [matched experiment](../../verification/measurements/alpha13/README.md#external-software) and [alternating driver](paired.py).

## Run the competing implementation

Use an isolated Python 3.12 environment. The following commands assume Linux and start at the repository root. The [dependency pins](requirements.txt) are separate from the RE2 installer. The recorded run used the system Z3 shared library at version 4.13.3.0. These instructions select the library in the matching wheel.

```sh
cd research/alpha13-comparisons
python3.12 -m venv /tmp/re2-peer-env
. /tmp/re2-peer-env/bin/activate
python -m pip install --only-binary=:all: -r requirements.txt
Z3_LIBRARY=$(python -c 'from pathlib import Path; import z3; print(Path(z3.__file__).parent / "lib" / "libz3.so")')
test -f "$Z3_LIBRARY"
export Z3_LIBRARY
out=$(mktemp -d)
GREEN_STRESS=1 python -B -m unittest -v b07.tests b11.tests c06.tests c06.green_tests
python -B run.py --samples 5 --out "$out/peer.json"
python -B replay.py "$out/peer.json"
python -B sweep.py --out "$out/sweep.json"
python -B wire.py --out "$out/wire.json"
python -B audit.py "$out" > "$out/summary.json"
```

Keep the output directory. Review one recorded file directly with `python -B replay.py ../../verification/measurements/2026-12-30-peers/peer.json`. The script exports temporary modules without their construction functions, starts another Python process and rechecks the supplied inputs against the fixed panel. It also reapplies the deliberate substitutions.

The [manual benchmark workflow](../../.github/workflows/measured-benchmarks.yml) has an opt-in `compare_peers` job. It records new results as an independent artifact. Its default is off. The older Rust job and its artifact remain separate. The optional job exercises the external implementation only.

## Probe the RE2 baseline

Use another clean checkout at the [pinned commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/312cd70ce7b1c7e50c802fd6eb198ad41b45606b). From the comparison directory with the environment above, run

```sh
base=$(mktemp -d)
git worktree add --detach "$base" 312cd70ce7b1c7e50c802fd6eb198ad41b45606b
build=$(mktemp -d)
cargo build --locked --release --manifest-path "$base/companions/mcp/native/Cargo.toml" --target-dir "$build" --bin encabulator-mcp-native --bin encabulator-solver
native="$build/release/encabulator-mcp-native"
out=$(mktemp -d)
python -B wire.py --baseline "$base" --native "$native" --out "$out/wire.json"
python -B routes.py --baseline "$base" --native "$native" --out "$out/routes.json"
```

The baseline probe uses the source Python server with a prebuilt native backend. Keep the two binaries together. Baseline mode expects absent new routes and the historical W68 selector mismatch. The ordinary candidate mode enforces the opposite expectation.

## Check the candidate

Install MCP 0.11.0 separately with its normal backends. From the comparison virtual environment, the route client and installed server need to use the intended Python interpreter. The candidate mode starts `sys.executable -IB -m encabulator_mcp`, so use an environment that can run both. Run `python -B routes.py --out "$out/candidate-routes.json"` with a fresh output name. The probe checks the server version, seven profiles, resource and guide agreement, handoffs, the corrected W68 journey and the 18 proposed selectors against [independent expectations](catalogue/routes.json). A missing or misdirected entry fails this probe. It does not award mathematical credit for navigation.

For a matched performance comparison, use [the candidate protocol](DESIGN.md) to freeze equivalent questions, construct and review actual RE2 certificates, and report open cases and checks alongside time. A faster known-answer lookup or an envelope with missing costs is ineligible.

## Technical references

- [SymPy number theory](https://docs.sympy.org/latest/modules/ntheory.html) and [symbolic matrices](https://docs.sympy.org/latest/modules/matrices/matrices.html)
- [FLINT real balls](https://python-flint.readthedocs.io/en/latest/arb.html) and [ball matrices](https://python-flint.readthedocs.io/en/latest/arb_mat.html)
- [Z3 C API](https://z3prover.github.io/api/html/group__capi.html) and [arithmetic](https://microsoft.github.io/z3guide/docs/theories/Arithmetic/)
- [Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk) and [RE2 composition interfaces](../../companions/mcp/COMPOSITION.md)
