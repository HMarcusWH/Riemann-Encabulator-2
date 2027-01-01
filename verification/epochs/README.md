# Qualification epochs

The [production-3 selection](production-selection.json) covers 207 bounded contracts for the [Alpha 15 candidate](../../docs/ALPHA15_RELEASE_CHECKLIST.md). It inherits the 206 contracts in [alpha.10](../../docs/RELEASE_STATUS.md#alpha10-release-evidence) and adds [the kernel projection check](../scope_fragments/kernel-projection.json). The [mathematical justification](../../docs/adr/kernel-projection.md) covers two rational matrix identities. [Bounded-loop maintenance](../scope_fragments/bounded-loop-maintenance.json) accounts for two implementation changes under the same contracts. Solver, stream, formal replay and MCP checks are separate. The [protected qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52434098386/attempts/1) applies to the approved alpha.11 tree.
Independent E6 review remains pending.

[Reconstruct the proposal](#additive-production-epochs), compare the
[P24 rehearsal](#bounded-core-p24-rehearsal) and follow the
[protected qualification procedure](#hosted-production-qualification-v1).
The P16a.1 and P16a.2 records document the earlier transition to 2.0.

## Historical baseline

`legacy-1x.json` binds the import to commit
`4f7e077576c80a10bf4c953843782e8098afbf32` and tree
`2975d3eb160f1546cc1ef7a83371a2d639477ded`. The commit includes the P15
consumer documentation changes. The preceding qualification candidate
`4988a726410124a037d005a7b83b5af9e299c7a8` and the original frozen-file basis
`89d0620a5e47176509239c91b1a048cc924157da` retain their own identities.

Git supplies the original file bytes, path modes and history. The legacy
registries retain the exact selections of 63 contracts, 161 source API items,
279 reference cases, 65 negative controls and 18 recipes, with their original
ownership and dispositions. Preserve the source authority, expected compiler
shape, package allowlist and bounded arithmetic errors in replay. In
particular, the pinned historical manifest identified `riemann-encabulator`
`1.0.0-rc.1` with publication disabled, MSRV 1.85 and the original inspection
nightly and Rustdoc JSON format.

The successful original [integrated run][legacy-run] records technical
qualification for its own repository, commit, workflow and attempt.
That run records no independent release authorization for this successor.
Provider receipts from the original repository stay bound to the legacy epoch. The historical verifier
retains its original repository and scope expectations. The manually
dispatched [historical replay](../../.github/workflows/ci.yml) checks out the
original repository at the pinned commit, checks the tree, and replays its
local contract, reference, and Rust tests.

## Successor preview checks

The [preview workflow](../../.github/workflows/production-preview.yml) runs
on pull requests into `main` and pushes to `main`, the finite-core branch,
and the staging branch. Pull requests exercise GitHub's merge commit.
Push runs record the pushed commit. Each compiler preview binds the workflow
path, ref, and commit to the Git checkout it measured.

The core checks run against the successor tree on Linux and Windows.
The workflow tests the Rust companions in separate jobs. The arbitrary
precision profile fetches its locked dependencies before its offline tests.
The proof runtime runs independently with Node 22. A separate [staged
package workflow](../../.github/workflows/profile-packages.yml) builds the
twelve release crates and tests the packaged code on both hosts.

Preview results carry their technical evidence and candidate identities.
Production qualification follows the protected workflow and external review
procedure below.

## Review authority and scope transitions

`successor-initial.json` proposes inheriting the pinned 1.x scope with an
empty mathematical delta. The legacy source anchor and the manuscript
archive pin have distinct roles. Later research commits require their own
source reconciliation, and source-specific code requires E0 and E1 review.

For P16a.2, keep the reviewed selection on a protected base controlled by the
repository owner. An attributable owner or independent reviewer record must
identify that base and the exact SHA-256 digests of the approved selection,
each selected fragment, the schema, validator, generator, workflow and any
inputs they use to determine expected results. Treat the record as eligible
only when its authority can be checked outside the candidate. A candidate
change to any byte covered by the record invalidates its approval until
reviewed again. The initial successor proposal carries no such record.

Verification runs the approved validator from the trusted revision and
checks the candidate and provider evidence against the approved identities.
Candidate-controlled CI may produce technical evidence. Independent review
authenticates the evidence and remains a separate release requirement.

Write successor fragments as strict versioned UTF-8 JSON with LF line endings
and deterministic canonical encoding. Give each stable record ID one owner.
Check member identities and ownership against the approved selection in
addition to derived counts. Reject duplicate keys or IDs, undeclared deletes,
supersessions and protected-path changes, stale base digests, and mismatched
source or toolchain identities. Any later change to a protected legacy path
requires an explicit reviewed old/new identity and affected-contract list.

Keep authored expected artifacts and actual compiler, fixture and provider
observations independently derived. Reviewed fragments own the proposed
contracts and expected shapes. The pinned compiler supplies actual shapes,
the fixture oracles supply independent expected values, and GitHub supplies
the actual job and artifact identities. The P16a.2 checks compare exact sets
and digests. Production admission additionally requires the external expectation.

## Local validation and legacy replay

Run the bootstrap validator with the legacy commit and the preserved P16a.1
proposal, from the repository root. Validation checks preservation and
proposal structure. Any acceptance claim requires the separate approval and
qualification steps described above.

```sh
legacy=4f7e077576c80a10bf4c953843782e8098afbf32
p16a1=2abc4cb05ca82cec7621f644cd261b7247639b0f
python3 -B verification/check_epoch.py "$legacy" "$p16a1"
python3 -B -O verification/check_epoch.py "$legacy" "$p16a1"
```

Replay the original checks from a clean detached legacy worktree so the
validators, inputs and package identity all come from the original commit.

```sh
git worktree add --detach ../encabulator-legacy-replay "$legacy"
(
  cd ../encabulator-legacy-replay || exit 1
  set -e
  for mode in -B -BO; do
    python3 "$mode" verification/check_graph.py validate
    python3 "$mode" verification/check_api.py
    python3 "$mode" verification/check_docs.py
    python3 "$mode" verification/reference.py
  done
)
```

The Python replay exercises structure, authored API, documentation and the
exact reference cases. The original hosted workflow specifies the additional
pinned Rust, Rustdoc, platform, package and evidence checks. Keep the two
epochs' provider receipts distinct even when their mathematical selections
match.

## Successor technical replay (P16a.2)

`p16a2-selection.json` binds the only initial fragment, the exact 1.x
registries, and the proposed qualification-infrastructure transition. It
records exact memberships and ownership for the inherited source bindings,
contracts, API, compiler shapes, cases, controls, and recipes. The checker
reads the expected bytes from the pinned historical Git tree. Run these
historical commands in the inherited 2.0 worktree below. The current
candidate already contains expanded registries. Its reproduction command
is in [Additive production epochs](#additive-production-epochs).

```sh
inherited=f9c3d7afac9c94215509c7768f016b300a28c037
git worktree add --detach ../encabulator-inherited-replay "$inherited"
(
  cd ../encabulator-inherited-replay || exit 1
  set -e
  python3 -B verification/generate_scope.py check
  python3 -B -O verification/generate_scope.py check
  python3 -B verification/test_generate_scope.py
  python3 -B -O verification/test_generate_scope.py
  python3 -B verification/reconcile_evidence.py scope
)
```

The successor graph and its technical evidence bind the checked commit and
tree to the successor repository, scope epoch, and selection digest. The
transition declares the original and successor blob IDs of the migrated
graph checker. The historical scope file still records the original blob.
Git history must include both the original baseline and the P16a.1 proposal
for replay. The hosted workflow separately checks the original checkout and
the current successor checkout.

The initial selection is a proposal. A named external review of the exact
scope, transition, validator and workflow is required to admit successor
evidence for release.

## Additive production epochs

Use the [draft review worklist](draft-review.md) to inventory an exact
candidate and prepare editable review inputs for the selected fragments.

`production_scope.py` derives the expected production registries and scope
graph from the historical registries and selected successor fragments.
The historical registries, recipe ownership and compiler policy remain
pinned through the original Git objects. The production selection records
the exact predecessor commit, predecessor tree and inherited scope digest.
Each selected fragment names its epoch, package and predecessor scope
digest. It also declares its prerequisites and the exact records it adds.

Author the contracts, sources, API and compiler shapes, fixture ownership,
controls and recipes before comparing them with candidate execution. Use
the existing registry row schemas inside `registries`. Record the authority
for every new source separately from the contract’s relation to that source.
For local justifications, the source path and blob identify the proof in the
candidate tree. The commit field is the display or predecessor anchor.
List added Cargo payload paths and identify protected changes by old and new
Git blob, affected contracts and rationale. New protected files use `null`
for the old blob. A shared file has one ledger owner, with all affected
contracts on that owner's row. Schema 1 admits additive records. Changes to
an existing proposition or arithmetic range require a distinct contract ID.

### Production procedures for Alpha 15

The [procedure transition](../scope_fragments/production-procedures.json) replaces the inherited workflow references for this selection. The assembler checks both complete registry digests and verifies the named jobs, modules and functions in the selected tree. Production qualification uses the Linux and Windows host archives from a single attempt. The final job reconciles those archives and the reviewer verifies the delivery. Keep the two host archives and the final record together.

The historical graph stays pinned to its original procedures. The current [acceptance gates](../acceptance_gates.json) retain the human decisions, including independent mathematical review. A passing build cannot record those decisions.

### Contract summary corrections after Alpha 14

The [math review fragment](../scope_fragments/math-review-corrections.json)
aligns five summary fields with the original derivations for X05, X08 and
P23b. The [generator](../production_scope.py) pins the exact before and after
list and checks each previous value. The prior fragments and source documents
remain unchanged. The exception only applies to this named production-3
fragment. Contract IDs, source bindings, gate membership and arithmetic
ranges stay fixed. [Regression tests](../test_production_scope.py) reject
changed replacements, stale values and attempts to edit another field.
Rebuild the proposal and review its new digest independently. Existing
release evidence belongs to the revision that produced it.

To reproduce the committed proposal, run the following Bash commands in a
full checkout of the candidate. The assembler applies the fragments added
since the predecessor, reconstructs the selection and registries in a
temporary Git index and compares the resulting tree with the committed tree.

For production-3, use the alpha.10 snapshot below for the draft, proposal,
review and hosted qualification. Check its commit, tree and inherited scope
digest against the reviewed predecessor and the [selection](production-selection.json).
Production-1 used `f9c3d7afac9c94215509c7768f016b300a28c037`. The historical
replay above still uses that commit.

```sh
base=ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee
candidate=$(git rev-parse HEAD)
tree=$(git rev-parse "$candidate^{tree}")
generated=$(mktemp -d)
python3 -B -I verification/assemble_production_selection.py \
  --base-commit "$base" --candidate-commit "$candidate" --out "$generated/registries"
python3 -B -I verification/production_scope.py proposal \
  --base-commit "$base" --candidate-tree "$tree" > "$generated/proposal.json"
```

The proposal includes the complete memberships, exact registry digests,
derived graph and digest, package paths, candidate input digests and Git
path changes. Draft CI reproduces these records and compares actual compiler,
fixture, control, consumer and packaging results. The assembler records
`status: "PROPOSED"` in `registries/PROPOSAL.json`.

The repository owner or independent reviewer controls the approval channel.
They provide canonical UTF-8 JSON with `schema_version` 1, an attributable
`review_ref`, `trusted_verifier_sha256` for `verification/production_scope.py`
and `verification/generate_scope.py`, and the reviewed `expected` proposal
object. The invoking review process authenticates the channel and exact
approval SHA-256 separately from the candidate. Run the approved verifier
from the trusted revision and give it the external expectation and pin.
Below, `trusted_dir` is the path to the clean protected-verifier checkout,
`repo` is the candidate checkout, and `external_approval` is the approval
file held outside both checkouts. Set `authenticated_approval_digest` to the
reviewer's separately authenticated digest.

```sh
python3 -B -I "$trusted_dir/verification/production_scope.py" check --repo "$repo" --base-commit "$base" --candidate-tree "$tree" \
  --approval "$external_approval" --approval-sha256 "$authenticated_approval_digest"
```

Matching that expectation admits the scope to the qualification runner.
Independent reproduction, the hosted workflow evidence and release
authorization have their own acceptance gates.

## Independent review inputs and local report replay

Before a production selection exists, `production_review.py inventory`
lists added and missing predecessor declarations and every changed source
blob from exact Git objects. This helps authors complete the fragments. The
census does not supply contract ownership or expected compiler types.

From a clean trusted verifier checkout, `production_review.py inspect`
creates a review-input file outside both checkouts. It reads the exact
candidate commit and tree, reports the proposed membership and digests, and
checks external source paths and blobs against their pinned Git objects when
you provide local research checkouts. Missing research checkouts are recorded
as unresolved source inputs. A pinned source blob still requires human review
of its declaration, hypotheses, applicability and licensing.

The [historical v1.8 source audit](../source_audits/V18_ADMISSION.md) also
requires the restricted M53 manuscript, `RH_Full_Master_v0_9_4.pdf`.
Obtain a copy or read access from the owner. Before running that audit,
match the PDF's SHA-256 to
`edc7f6566c5478975c1d6e1cd7627a75112da012872bae5995bab59f02459142`.

```sh
review="$trusted_dir/verification/production_review.py"
trusted_commit=$(git -C "$trusted_dir" rev-parse HEAD)
python3 -B -I "$review" inspect --repo "$repo" --candidate-commit "$candidate" \
  --base-commit "$base" --trusted-commit "$trusted_commit" --output "$review_inputs" \
  --source-repo "HMarcusWH/zeta-23-lean=$research_checkout"
```

For production-3 the 237 source references comprise 91 local justifications
and 146 references to two Zeta-23 revisions. The research checkout must
contain both `24895bed922d8a24ed8937c1cac56547260d4ddf` and
`d649f57310bb05a306d3d488ba019e4ab45b0b20` with the referenced blobs.
Inspect `source_blobs` for unresolved `SOURCE_CLONE_REQUIRED` rows.

The review input contains the proposed `expected` object and trusted scope
validator digests. The reviewer supplies the approval and communicates its
authenticated SHA-256 through the independent review channel after review.

After running `production_qualification.py` on Linux and Windows, supply
both exact external reports and their independently obtained file
digests. The reconciler replays the original-coordinate Rust case ownership,
both Python modes, all staged recipes, the package member inventory and raw
Rustdoc. The legacy Rustdoc verifier keeps its 4 MiB limit. The bounded
production mode admits up to 8 MiB after the expanded source produced a
5.6 MB schema-42 file on the same inspection compiler.

```sh
python3 -B -I "$review" reconcile-local --repo "$repo" --candidate-commit "$candidate" \
  --base-commit "$base" --trusted-commit "$trusted_commit" --output "$review_result" \
  --approval-file "$external_approval" --approval-sha256 "$authenticated_approval_digest" \
  --receipt "linux=$linux_sha256=$linux_report" \
  --receipt "windows=$windows_sha256=$windows_report"
```

The reconciled file records local technical agreement.

## Bounded-core P24 rehearsal

The [rehearsal workflow](../../.github/workflows/production-rehearsal.yml)
runs on pull requests and on main. Each host reconstructs the committed
proposal from the selected fragments and executes the same package, compiler
and consumer checks as production qualification. Linux also replays the
pinned inherited release checks. The final job reads both raw host
reports, checks the candidate tree, proposal digest and run attempt, and
compares the staged package bytes across hosts.

The production host report has a 32 MiB decoded limit. The bounded-core
rehearsal on Linux produced 11,385,566 bytes of compact host evidence. The
production report also embeds the reviewed scope, whose membership and graph
alone occupy over 6.3 MB in the report encoding. The staged Cargo archive and
compressed provider download retain their separate 16 MiB limits.

The `p24-rehearsal-summary-<run-id>-<attempt>` artifact contains
`rehearsal-summary.json` with the package SHA-256, host report digests and
replay counts. It carries the proposed scope status. Independent
approval and the authenticated production run use the procedure below.

## Hosted production qualification v1

Dispatch the [production qualification workflow](../../.github/workflows/production-qualification.yml)
on the independently reviewed protected ref. The ref must point at
`trusted_commit` and the workflow file must execute from that commit. The
approval repository must be readable by the workflow and contain `approval.json`
at its root at `approval_commit`. Supply full 40-character lowercase Git
commit IDs and the externally authenticated 64-character lowercase SHA-256.

For a crate release, dispatch on protected `main`. Set `base` to the
[production-3 predecessor](#additive-production-epochs) and `candidate` to
the final main commit used for package staging. The owner or reviewer can keep
the approval in a separate release-control branch. Pin the commit containing
it and link `review_ref` to the exact review decision. Keep this evidence
outside the candidate tree. If the candidate changes, regenerate the evidence
for that revision.

```sh
export GITHUB_REPOSITORY=HMarcusWH/Riemann-Encabulator-2
gh workflow run production-qualification.yml --repo "$GITHUB_REPOSITORY" \
  --ref "$protected_ref" \
  -f candidate_commit="$candidate" -f predecessor_commit="$base" \
  -f trusted_commit="$trusted_commit" -f approval_repository="$approval_repo" \
  -f approval_commit="$approval_commit" -f approval_sha256="$authenticated_approval_digest"
```

GitHub Actions also accepts these six fields through **Run workflow**.
The two host jobs cover four Rust host and profile lanes, both Python
modes on Linux, the compiler and portability lanes, and the staged consumer
checks. The final job downloads and replays both exact host archives
from the current attempt and emits its own archive.

After the run completes, record its numeric run ID and attempt. Replay
it from the same verifier checkout with the repository exported above and
a read-only Actions token supplied through `REKG_READ_TOKEN`. Use a new
output file outside both checkouts. Its path must differ from the local
reconciliation report if you ran that step.

```sh
python3 -B -I "$trusted_dir/verification/production_hosted.py" verify \
  --repo "$repo" --candidate-commit "$candidate" --base-commit "$base" \
  --trusted-commit "$trusted_commit" --approval-file "$external_approval" \
  --approval-sha256 "$authenticated_approval_digest" --run-id "$run" \
  --run-attempt "$attempt" --repository-id 1481027583 --output "$hosted_review_result"
```

The verifier requires all three successful jobs and their three exact archives
from one attempt. It checks the provider archive digests and raw report
evidence, then compares the final archive against the independently
reconstructed report. The resulting evidence retains release status `BLOCKED`
until the independent E6 dispositions and the owner's decision are recorded.

## Compiler preview observations

The Linux compiler-preview job captures raw Rustdoc from the pinned
schema-42 nightly. It compares all actual public declarations with a separate
source census from the candidate's Git blobs and checks the inherited API and
types against the exact historical registries. It records new function,
field, constant and variant shapes for independent review. The JSON report
also carries the exact checkout, workflow, provider-run context, and raw
Rustdoc digest. Its publication state remains blocked.

Replay a downloaded, separately authenticated report from a trusted checkout:

```sh
python3 -B -I verification/run_production_compiler_preview.py verify \
  --repo "$repo" --candidate-commit "$candidate" --report "$compiler_report"
```

The replay checks the raw JSON and regenerates the source/compiler observations.
Provider artifact origin and the expected shapes for the selected production
scope require separate records.

[legacy-run]: https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/46586608279
