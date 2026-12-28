# Prepare the successor scope worklist

The draft worklist gives reviewers one editable row for every observed
scope member. It binds the inventory to a candidate commit and tree, the
exact predecessor scope, and the compiler and test evidence collected from
a detached checkout. The header carries authority `OBSERVED_REVIEW_INPUT`,
status `PROPOSED`, and `release_authorized: false`.

The [Production scope draft workflow](../../.github/workflows/production-scope-draft.yml)
collects this evidence on Linux for pushes to `main` and the listed staging
branches. A pull request into `main` triggers it when the scope tooling,
workflow, selection or fragments listed in its path filter change.
You can also dispatch it with a full candidate SHA and predecessor SHA.
By default it uses the workflow commit and the pre-solver snapshot pinned
in the [production-2 selection](production-selection.json).
Each workflow run checks the exact candidate and predecessor Git identities
before invoking the collector.

Download the ZIP for `production-scope-draft-<candidate>-<run-id>-<attempt>`
from the specific workflow run. Compare the ZIP's SHA-256 with the workflow
summary. Then verify the seven extracted files before editing the worklist.

```sh
cd /path/to/extracted/draft
sha256sum --check SHA256SUMS
python3 -B -I /path/to/encabulator/verification/prepare_production_draft.py check .
```

The hosted job allows 30 minutes and accepts up to 32 MiB per file and
64 MiB of draft inputs in total. Archives are kept for seven days.
The collector records a module identity for the private scalar kernel and
checks its private declaration in `src/wide.rs`. Its implementation-only
declarations are omitted from the source export census. Compiler-observed
exports still participate in the export comparison. Other unparsed source
files remain visible in the review notes.

The collector only records observations and produces editable review inputs.
Production scope approval and release authorization follow the separate
[qualification procedure](README.md#additive-production-epochs).

Run the collector locally from the full Git checkout with Python 3.12 or
later, Rust 1.100.1 and inspection nightly `nightly-2025-03-20`. Choose a
new output directory. The collector executes the candidate library and its
reference runner in a temporary detached worktree.

```sh
base=d8aec001050055fcd77eca3ce668f6d3580a2c91
candidate=$(git rev-parse HEAD)
work=$(mktemp -d)
out="$work/draft"
python3 -B -I verification/prepare_production_draft.py collect \
  --base-commit "$base" --candidate-commit "$candidate" --out "$out"
python3 -B -I verification/prepare_production_draft.py check "$out"
```

The local output contains these seven files. The hosted draft archive also
includes `SHA256SUMS`. When the authored ownership checks pass, the workflow
uploads a separate `production-proposal-<candidate>-<run-id>-<attempt>`
archive. Compare the candidate and materialized trees in `PROPOSAL.json`
and check the listed file digests against that exact checkout. Both hosted
archives have seven-day retention.

| File | Purpose |
|---|---|
| `observation.json` | Exact Git and toolchain identities, member observations, prior authored rows, conflicts, and evidence digests |
| `review-worklist.json` | Editable selection fields and one review row per observed identity |
| `rustdoc.json` | Raw output from the pinned Rustdoc JSON schema 42 compiler |
| `rust-debug.log`, `rust-release.log` | Sequential Rust debug and release logs with the observed test and case ownership |
| `reference-normal.json`, `reference-optimized.json` | Python stdout and the tracked emitter path and line for every exact case |

Use the observations to locate module and API members, compiler shapes,
actual Rust tests, Python oracle emitters, fixture rows, recipes, package
paths and protected blobs. Existing authored contracts, source bindings
and controls appear as separate review hints. Tests with neither a case
marker nor an authored control ID still have an editable classification.
Fixture calls that generate their inputs programmatically retain their
actual Rust test and Python emitter, with editable fixture-path fields.
The summary lists package additions, protected changes and cookbook recipes
that still need a fragment owner under `missing_authored_owners`. It compares
the observed candidate against the predecessor and the authored fragments.

Edit `review-worklist.json`. Keep the identity keys and fill the review
fields with the selected scope, reviewed rationale, expected signatures,
case ownership and source authority. Use the protected-file rows to record
the affected contract IDs and old/new object changes. Run `check` again
after edits. It checks the artifact digests, key coverage and identity
binding. A fresh `collect` observes another candidate or repeats the
runtime checks. Review the logical member rows when comparing repeated
collections, since Cargo logs include execution paths and durations.

For `fe9ddf4`, the collector covers 80 source files, 3,278 exported API
items, 2,762 exact cases, 324 Rust test locators, 32 fixture files, 87
previously authored controls, 45 recipes, 215 package paths, and 189
protected paths. Compiler exports and source-scanned declarations agree.
One private arithmetic file has a source-scanner exception recorded
alongside its exact Git identity.

Transfer reviewed choices to canonical authored fragments, then follow
the [additive production epoch procedure](README.md#additive-production-epochs)
to generate, compare and independently review the successor selection.
Approval and release authorization use their own externally supplied
inputs. The draft collector and its checker always return proposed status.
