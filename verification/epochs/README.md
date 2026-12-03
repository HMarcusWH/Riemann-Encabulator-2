# Qualification epochs

P16a.1 records the imported 1.x evidence and proposes the initial 2.0 scope.
The successor proposal keeps the same mathematics, public API, package policy,
fixtures, controls and recipes. Its scope awaits review and P16a.2 integration.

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
particular, the historical package remains `riemann-encabulator`
`1.0.0-rc.1` with publication disabled, MSRV 1.85 and the original inspection
nightly and Rustdoc JSON format.

The successful original [integrated run][legacy-run] records technical
qualification for its own repository, commit, workflow and attempt.
Independent review and release authorization remain open. Provider receipts
from that repository stay bound to the legacy epoch. The historical verifier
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

The core checks run against the successor tree on Linux, Windows, and macOS.
The workflow tests the Rust companions in separate jobs. The arbitrary
precision profile fetches its locked dependencies before its offline tests.
The proof runtime runs independently with Node 22. During staging, the
three new companion manifests may arrive later than the workflow. A missing
manifest fails a pull request or a push outside the staging branch.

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
the actual job and artifact identities. P16a.2 will exercise exact set and
digest checks across both streams before admitting a larger scope.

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
cd ../encabulator-legacy-replay
python3 -B verification/check_graph.py validate
python3 -B verification/check_api.py
python3 -B verification/check_docs.py
python3 -B verification/reference.py
python3 -B -O verification/check_graph.py validate
python3 -B -O verification/check_api.py
python3 -B -O verification/check_docs.py
python3 -B -O verification/reference.py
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
reads the expected bytes from the pinned historical Git tree. Candidate
compiler output and test markers come from the separate execution lanes.

```sh
python3 -B verification/generate_scope.py check
python3 -B -O verification/generate_scope.py check
python3 -B verification/test_generate_scope.py
python3 -B -O verification/test_generate_scope.py
python3 -B verification/reconcile_evidence.py scope
```

The successor graph and its technical evidence bind the checked commit and
tree to the successor repository, scope epoch, and selection digest. The
transition declares the original and successor blob IDs of the migrated
graph checker. The historical scope file still records the original blob.
Git history must include both the original baseline and the P16a.1 proposal
for replay. The hosted workflow separately checks the original checkout and
the current successor checkout.

The initial selection is a proposal. These checks do not read an approval
from candidate-controlled files. A named external review of the exact scope,
transition, validator and workflow remains required before widening the
scope or accepting successor evidence for release.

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

Set `base` to the intended predecessor commit and stage the candidate sources
and authored fragments. Pass one `--fragment` option for each selected
fragment.

```sh
tool=verification/production_scope.py
python3 -B -I "$tool" prepare --base-commit "$base" --candidate-tree "$(git write-tree)" \
  --fragment p19-finite-jets > verification/epochs/production-selection.json
git add verification/epochs/production-selection.json
generated=$(mktemp -d)
python3 -B -I "$tool" generate --base-commit "$base" --candidate-tree "$(git write-tree)" \
  --output-dir "$generated/registries"
cp "$generated"/registries/verification/*.json verification/
git add verification/{acceptance_gates,api_inventory,compiler_api_contract,counterexamples,module_contracts,receipt_schema,release_scope,theorem_map}.json
tree=$(git write-tree)
python3 -B -I "$tool" proposal --base-commit "$base" --candidate-tree "$tree" > "$generated/proposal.json"
```

The proposal includes the complete memberships, exact registry digests,
derived graph and digest, package paths, candidate input digests and Git
path changes. Draft CI can reproduce it and compare it with actual compiler,
fixture, control, consumer and packaging results. Its status is `PROPOSED`.

The repository owner or independent reviewer controls the approval channel.
They provide canonical UTF-8 JSON with `schema_version` 1, an attributable
`review_ref`, `trusted_verifier_sha256` for `verification/production_scope.py`
and `verification/generate_scope.py`, and the reviewed `expected` proposal
object. The invoking review process authenticates the channel and exact
approval SHA-256 separately from the candidate. Run the approved verifier
from the trusted revision and give it the external expectation and pin.

```sh
python3 -B -I "$trusted_tool" check --repo . --base-commit "$base" --candidate-tree "$tree" \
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

```sh
review=/trusted/path/verification/production_review.py
python3 -B -I "$review" inspect --repo "$repo" --candidate-commit "$candidate" \
  --base-commit "$base" --trusted-commit "$trusted" --output "$review_inputs" \
  --source-repo "HMarcusWH/zeta-23-lean=$research_checkout"
```

The review input contains the proposed `expected` object and trusted scope
validator digests. The reviewer supplies the approval and communicates its
authenticated SHA-256 through the independent review channel after review.

After running `production_qualification.py` on each supported host, supply
the three exact external reports and their independently obtained file
digests. The reconciler replays the original-coordinate Rust case ownership,
both Python modes, all staged recipes, the package member inventory and raw
Rustdoc. The legacy Rustdoc verifier keeps its 4 MiB limit. The bounded
production mode admits up to 8 MiB after the expanded source produced a
5.6 MB schema-42 file on the same inspection compiler.

```sh
python3 -B -I "$review" reconcile-local --repo "$repo" --candidate-commit "$candidate" \
  --base-commit "$base" --trusted-commit "$trusted" --output "$review_result" \
  --approval-file "$external_approval" --approval-sha256 "$authenticated_approval_digest" \
  --receipt "linux=$linux_sha256=$linux_report" \
  --receipt "macos=$macos_sha256=$macos_report" \
  --receipt "windows=$windows_sha256=$windows_report"
```

The reconciled file records local technical agreement.

## Bounded-core P24 rehearsal

The [rehearsal workflow](../../.github/workflows/production-rehearsal.yml)
runs on pull requests and on main. Each host reconstructs the committed
proposal from the selected fragments and executes the same package, compiler
and consumer checks as production qualification. Linux also replays the
pinned inherited release checks. The final job reads all three raw host
reports, checks the candidate tree, proposal digest and run attempt, and
compares the staged package bytes across hosts.

The production host report has a 32 MiB decoded limit. The bounded-core
rehearsal on Linux produced 11,385,566 bytes of compact host evidence. The
production report also embeds the reviewed scope, whose membership and graph
alone occupy over 6.3 MB in the report encoding. The staged Cargo archive and
compressed provider download retain their separate 16 MiB limits.

The `p24-rehearsal-summary` artifact records the package SHA-256, host report
digests and replay counts. It carries the proposed scope status. Independent
approval and the authenticated production run use the procedure below.

## Hosted production qualification v1

Dispatch the production qualification workflow on an independently reviewed,
protected verifier revision. Pin the candidate, predecessor, approval Git
commit, and externally authenticated approval digest as dispatch inputs.
The three host jobs retain all six Rust host and profile lanes, both Python
modes on Linux, the compiler and portability lanes, and the staged consumer
checks. The final job downloads and replays the three exact host archives
from the current attempt and emits its own archive.

After the run completes, replay it from the pinned verifier with read-only
Actions access. Export `GITHUB_REPOSITORY=HMarcusWH/Riemann-Encabulator-2`
and supply the read-only token through `REKG_READ_TOKEN`.

```sh
python3 -B -I "$trusted/verification/production_hosted.py" verify \
  --repo "$repo" --candidate-commit "$candidate" --base-commit "$base" \
  --trusted-commit "$trusted_commit" --approval-file "$external_approval" \
  --approval-sha256 "$authenticated_approval_digest" --run-id "$run" \
  --run-attempt "$attempt" --repository-id 1481027583 --output "$review_result"
```

The verifier requires all four successful jobs and their four exact archives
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
