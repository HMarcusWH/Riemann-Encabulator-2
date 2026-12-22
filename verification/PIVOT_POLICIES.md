# Exact pivot-order experiment

Keep the first eligible row as the default in [the Rust kernel](../src/elimination.rs).
The two alternative policies avoided some overflows on the stress cases but
also lost cases the original order handled. They changed thousands of pivot
witnesses on small matrices. This is a separate comparison of row choices
for integer inputs. It does not change the core, its workspace, certificate
format or order of capacity errors.

## Reproduce

Run from the repository root with Python 3.12. The fast test runs the empty
cases, six small ternary rectangles and the entire stress set. The optional
comparison adds every ternary 3 by 3 matrix and measures Python allocations.

~~~sh
python3 -B verification/test_pivot_policies.py
python3 -B verification/compare_pivot_policies.py
~~~

To check the first-row order against the public Rust library, build the
existing [P20a production probe](p20a/production_probe.rs) and pass its
path to the comparison. The following Bash commands use a separate target
directory. Use the executable's .exe suffix on Windows.

~~~sh
work=$(mktemp -d)
cargo +1.100.1 build --lib --locked --offline --target-dir "$work/target"
rustc +1.100.1 --edition=2021 \
  --extern "riemann_encabulator=$work/target/debug/libriemann_encabulator.rlib" \
  -L "dependency=$work/target/debug/deps" verification/p20a/production_probe.rs \
  -o "$work/probe"
python3 -B verification/compare_pivot_policies.py --rust-probe "$work/probe"
~~~

The JSON report goes to standard output. Any nonexact division, inconsistent
rank or determinant, invalid pivot witness or disagreement with the optional
native probe fails the run. The native comparison covers the small set. Its
probe independently checks each rank certificate and compares the two Rust
determinant implementations on square inputs.

## Policies and measurements

Every arm advances left to right, skips zero columns and processes zero
multipliers with the required scale change. Only the row choice differs.

| Policy | First selection key | Second selection key |
|---|---|---|
| first | First remaining row with a nonzero pivot | None |
| width | Largest predicted product or difference width in the next update | New nonzero entries |
| fill | New nonzero entries | Largest predicted width |

For each scored candidate the code looks at one trailing update. A nonzero
product uses the sum of its operand magnitude widths as an upper bound.
A zero product needs zero bits. Subtraction can require one extra bit if
both products are nonzero. A formerly zero entry becomes nonzero exactly
when the second product is nonzero. Exact division by a nonzero prior pivot
preserves this property. Ties use pivot magnitude width and then the
current row position. Both scored policies inspect all eligible rows.
The experiment caps each axis at 12 and every input entry at signed i128.

The instrumented Python recurrence uses arbitrary precision. It records
the first operation outside the signed i128 range and separately outside
the 2,048-bit unsigned magnitude range, including the final swap sign.
It continues after each simulated failure to validate the entire path.
Reported peak widths, fills, exact divisions, scored rows, swaps and times
therefore cover the complete integer trace. They exclude rational row
clearing, dependency reconstruction and rank-certificate resource limits.
A simulated completion describes the arithmetic stages in this experiment.

An independent rational Gaussian elimination using the last eligible row
gives rank and determinant. For small squares an explicit Leibniz sum
supplies a second determinant check. A separate rational pass for each
policy replays the original row and column indices and verifies each
signed bordered minor as the product of successive rational pivots.
It checks the number of row swaps, the final rank and determinant parity.

Elapsed nanoseconds include Python scoring, arithmetic and instrumentation,
without oracle work. Each stress input runs once more with tracemalloc to
record peak traced bytes per policy, excluding the existing matrix and
oracle allocations. The repeated trace must match. These single-run
observations depend on the machine and interpreter. They do not predict
native runtime, native scratch usage or operation throughput.

## Observed results

The small inventory consists of the empty square and both empty rectangular
orientations, the [P20a ternary cases](p20a/oracle.py) of sizes 1×1, 1×2,
2×1, 2×2, 2×3, 3×2 and all ternary 3×3 matrices. All 21,246 first-row
traces agreed with the native public rank, selected indices and applicable
determinant. Each of the three policies passed independent mathematical
replay on every small and stress input.

The stress inventory has four fixed controls, a 12×12 maximal diagonal,
and 128 deterministic matrices from seed 17017. The generated inputs vary
order, row scale, sparsity and row dependence.

| Policy | Changed small traces | Small fills | Stress i128 completions | Gained / lost vs first | Stress narrower / wider | Stress fills |
|---|---:|---:|---:|---:|---:|---:|
| first | 0 | 11,440 | 45 / 133 | 0 / 0 | 0 / 0 | 893 |
| width | 7,472 | 2,432 | 50 / 133 | 6 / 1 | 92 / 6 | 666 |
| fill | 7,376 | 2,048 | 49 / 133 | 6 / 2 | 84 / 11 | 384 |

The 2,048-bit model completed 132 of 133 stress inputs in each arm.
All three reached a 2,794-bit intermediate on the maximal diagonal.
No policy reduced the number of exact divisions on these sets. Treat the
scored variants as research options when proposing alternate witnesses.
Callers that depend on the documented first-row path keep that contract.
