# D1 matched H13 residual timing

The measured operation computes the exact reduced squared residual
$\lVert H - \tau I\rVert_F^2$ for the zero-factor order-13 Hilbert workload.
Both lanes prepare their typed operands before timing. Each repetition traverses
the same 169 cells in row-major order, subtracts the shift at the 13 diagonal
cells, and accumulates the exact sum of squares as reduced rationals. After each
timed repetition, the harness compares the normalized result and retained width
against the Python reference. The reference checks its reduced-rational result
against the independent anti-diagonal and trace identity.
[Protocol](../../verification/d1_scalar_timing_protocol.json) ·
[Exact reference](../../verification/d1_preview.py)

The protocol fixes four warmup rounds and 12 measured rounds with 16 repetitions
per lane in each round, alternating which lane runs first. Rust 1.85.1 runs at
optimization level 3 on a single logical CPU of an x86-64 Linux AMD EPYC 9V74
host. Each reported sample divides the timed sum for a round by its repetition
count. The raw receipt records those sums, the prepared rational slot sizes and
observed component widths. The two kernels count their arithmetic temporary
widths separately. A slot size is the size of one prepared rational's inline
representation. The timing interval covers residual arithmetic.
The recorded source hashes match commit `6114b55`.
[Raw measurements](../../verification/d1/receipts/scalar-linux-x86_64.json)

| Shift | Checked i128 median [range], μs | Fixed 4,096-bit median [range], μs |
| --- | ---: | ---: |
| 1 | 17.682 [17.367–21.968] | 384.727 [370.066–409.789] |
| 1/2 | 17.496 [17.400–18.736] | 378.048 [363.022–461.310] |
| 1/13 | 17.620 [17.453–20.944] | 391.951 [368.378–405.462] |

All 1,152 measured repetitions matched the exact reference. Checked i128 had
the shorter time range on each fixture and used 32-byte rational slots.
The 64-bit-limb reference used 1,056-byte slots. The results support the cheaper
checked i128 route for this exact H13 operation, whose required retained widths
were 69, 67 and 70 bits. The owner calls for recording heavy arithmetic when
an operation requires it. Other fixture sizes and the complete scaling
certificate have distinct verification and resource envelopes.

The separate scalar driver stages byte-identical copies of the existing kernel
modules and appends one adapter invocation to each rational module in a
temporary directory. The archived solver protocol and its input file digests
remain independent of this driver.

```sh
python3 -B verification/run_d1_scalar_timing.py --json target/d1-scalar-timing-dry.json
python3 -B verification/run_d1_scalar_timing.py --measure \
  --protocol-sha256 "$PROTOCOL_SHA256" \
  --implementation-sha256 "$IMPLEMENTATION_SHA256" \
  --json target/d1-scalar-timing.json
```

The dry check exercises the exact same computation with the clocks disabled.
It rejects a changed reference result and a duplicate fixture ID. Use the two
digests printed by the reviewed dry run for the measured command.
