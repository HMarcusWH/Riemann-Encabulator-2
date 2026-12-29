# Lean proofs from an MCP client

Use the [full installation guide](README.md) to set up the server. In your client,
call `lean_replay` with `{"group":"local"}`. Look for `"kernel_checked":true`,
the Lean version, four entries in `axioms` and the SHA-256 digest of `Local.lean`.
For runnable arguments for any tool below, read `encabulator://examples/<tool>`.

| Tool | What happens during this call |
| --- | --- |
| `lean_recurrence` | Checks your recurrence exactly, generates a theorem and compiles it in Lean |
| `lean_replay` | Rebuilds a named group from the shipped sources and audits its declarations |
| `lean_export` | Checks a proof-v1 object against an independent goal and generates Lean source |
| `lean_receipts` | Checks recorded kernel report hashes and shows archived portable evidence |

Only the first two tools report fresh kernel checks. No tool accepts Lean code,
an executable, a module name, a directory or a download URL as an argument.

## Prove a new recurrence

For an integer matrix `A` and output row `c`, let `x(t+1) = A x(t)` and
`y(t) = c x(t)`. Call `discover_recurrence` with the matrix and output row
alone. Pass the returned coefficients, oldest first, to `lean_recurrence`
along with your original inputs. For example, this call proves
`y(t+2) = 2 y(t) + 3 y(t+1)` for every integer starting state.

```json
{
  "matrix": [["3","2"],["1","0"]],
  "output": ["1","0"],
  "coefficients": ["2","3"]
}
```

All entries must be canonical decimal integer strings from `"-999999"` through
`"999999"`. The matrix is square with dimension 1 through 8. The output has
one entry per coordinate. The coefficient list has length 0 through 8.
An empty list claims the output is always zero. A law fitted to samples or
one starting state can fail this stronger test.

The server checks the row identity with `check_recurrence`, then feeds parsed
integers to the [theorem generator](../../research/theorems/formalize.py).
A verified answer includes the exact UTF-8 `source` and its SHA-256 digest.
Save the source as `Recurrence.lean` and run
`lean -j1 --trust=0 -DwarningAsError=true Recurrence.lean` with the same
compiler to reproduce it. The theorem proves validity under the state equations.
Minimality is a separate calculation. A rejected row identity returns
`kernel_checked: false` and the index of a failing coordinate. A timeout or
compiler error leaves the claim undecided.

## Replay the repository proofs

Pass a group name to `lean_replay`. For example, `{"group":"orbit","index":13}`
selects one matrix trajectory theorem. Only `orbit` takes a nonzero index.

| Group | Proofs rebuilt | Audited declarations |
| --- | --- | ---: |
| `local` | [Local Rule 14 identities and inequalities](../../research/theorems/stability/Local.lean) | 4 |
| `ring` | [Mixed schedules and cyclic conservation](../../research/theorems/scale/Ring.lean) | 3 |
| `spectral` | [Overlap and two-site identities](../../research/theorems/spectral/Gap.lean) | 2 |
| `rule14` | [All eleven stability modules in dependency order](../../research/accumulation/lean/) | 13 |
| `orbit` | [One matrix proof](../../research/theorems/formal/Orbits.lean) per call, index 0 through 23 | 1 |
| `composition` | [Composition and conditional assumptions](../discovery/analysis/composition-lean/) | 4 |
| `slot-sum` | [Slot-sum theorems and controls](../discovery/strategy/slot-sum-lean/) | 9 |
| `gain` | [Common scales, gain exclusion, triangular substitution and five controls](../discovery/gain-lean/README.md) | 10 |

The server checks source hashes, uses a fresh temporary directory and runs
the pinned Lean 4.37.1 compiler with `--trust=0`. It rejects warnings, incomplete
axiom reports and dependencies outside `propext`, `Classical.choice` and
`Quot.sound`. An empty list means the declaration has no axiom dependencies.
The three discovery groups are fresh checks under this compiler. Their historical
audit records use a different toolchain.

## Export and compare portable evidence

Retain a typed goal independently, obtain a closed proof from `plan_proof` and
pass `{"proof": …, "goal": …}` to `lean_export`. The built-in example uses a
one-by-one positive definite matrix. The server checks the default Python
proof policy and runs the [Node.js Lean adapter](../proof-runtime/lean-adapter.mjs).
Use `adapter` set to `"signed-gram-checker"` or `"spectral-checker"` to generate
an executable premise checker for the corresponding family. The default
adapter emits a direct consumer for supported rules.

Keep both returned files, `EncabulatorExpected.lean` and
`EncabulatorConsumer.lean`, together with the manifest. Compare its
`proofSha256` and `goalSha256` to the result of `verify_proof` for the same
objects. `status: generated` means the source is ready for its separate
dependency environment. Unsupported rules and open obligations cannot
produce a verified consumer through this tool.

Call `lean_receipts` with `{}` to inspect the portable checker registry,
dependency pins and 15 archived kernel reports. The tool checks the SHA-256
of each report against its receipt. A matching claim alone cannot identify
the proof. Compare both the proof and goal digests before using a record.

The [portable kernel workflow](../../.github/workflows/lean-kernel.yml)
builds the separate Lean 4.33.0-rc2, Mathlib and Zeta dependency environment.
The local MCP installation does not download that environment or perform
those historical builds. Freshly generated source and archived reports
both carry `kernel_checked: false`.

## Installation and troubleshooting

The full installer calls [formal_setup.py](formal_setup.py) automatically.
It reuses the official Lean 4.37.1 release if available on the server's
PATH or in the standard elan toolchain directory. To select an existing
installation explicitly, set `ENCABULATOR_LEAN` to the absolute path of its
real compiler before running the installer. The required compiler commit is
`6be762c4573d467cf3159beda61a8e74cc269a36`. Keep that compiler installed
while using the server.

Otherwise, the helper selects the official release ZIP for Linux or macOS
on x86-64 or ARM64, or Windows x86-64. It verifies the SHA-256 digest before
extracting the compiler and libraries privately. Allow about 1 GB of
download and 4 GB of free space for this step alone. No system Lean setting
changes. These platform names describe the Lean component. See the
[installation guide](README.md) for whole-server prerequisites and platform
support.

- **Source digest mismatch** means a tracked proof input changed. Reinstall
  the server and its sources together from the same revision.
- **Missing compiler** means the server cannot find its configured executable.
  Check the installation paths and the compiler's `--version` output.
- **Timeout or resource failure** can indicate an insufficient process limit.
  Allow up to 180 seconds for a kernel call. Linux workers permit up to
  8 GiB of virtual address space for these tools. Composition and linked review
  set a 64 MiB Lean thread stack so auxiliary threads fit inside that limit. A lower host limit can
  prevent Lean from starting.
- **Adapter error** can mean the proof rule lacks an adapter or the selected
  checker is for another family. Run `verify_proof` first and check that
  Node.js 22 or newer is available to the server.
