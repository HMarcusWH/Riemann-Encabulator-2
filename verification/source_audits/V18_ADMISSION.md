# v1.8 source identity and independent admission inputs

The exact Rust candidate examined here is commit
`fe9ddf4c391ae79bc470cdefdf5f33f3a8e191fe`, tree
`ee45a3257cb174e426c070a592e7627c7da70154`. The source archive is
`HMarcusWH/zeta-23-lean` commit `24895bed922d8a24ed8937c1cac56547260d4ddf`,
tree `8ede84c302a7e312f4dc4d6f4de965b57c5ed7e2`. The candidate retains the
actual `4f7e077576c80a10bf4c953843782e8098afbf32` original as a Git ancestor.

## Reconciled source bytes

The [source record](v18_source_identity.json) inventories all 52 current PDFs
and all four historical files identified in master v1.8 §§3.2–3.3. All raw
Git blobs and sizes were recomputed, with SHA-256 recorded separately. All
55 PDF versions agree with the three archival manuscripts manifests, and
40 current PDFs also match independently mounted copies. The archived
Markdown predecessor is retained in the historical set.

The exact 53rd current source was retrieved from its [recorded Drive file][m53].
The stored file is `RH_Full_Master_v0_9_4.pdf`, 2,850,245 bytes and 278 pages.
The raw PDF SHA-256 was independently computed and matched Drive metadata
`edc7f6566c5478975c1d6e1cd7627a75112da012872bae5995bab59f02459142`.
The title page and the separately attributed Alpöge, Claude and Anthropic
material were confirmed. The raw-byte pin is available for reviewer
confirmation of the intended corpus and source permissions.

With the original attached build spec, exact archive checkout and raw M53
version on disk, run both Python modes.

```sh
python3 -B verification/source_audits/check_v18_source_identity.py \
  --archive "$archive" --m53 "$master_pdf" --build-spec "$build_spec"
python3 -BO verification/source_audits/check_v18_source_identity.py \
  --archive "$archive" --m53 "$master_pdf" --build-spec "$build_spec"
```

## Native proof replay for P22a, X02 and X14

The eight relevant import roots share 567 pinned native modules. The
preflight verifies the exact Lean compiler, archive tree and every external
package checkout against the archive Lake lock. It lists missing compiled
Mathlib roots for the locked cache. A preflight succeeded with zero missing
Mathlib roots. The complete proof build is a separate step, with its own
per-module logs and fresh-leaf checks.

```sh
python3 -B verification/source_audits/replay_native_admission.py \
  --archive "$archive" --mathlib "$mathlib" --preflight
python3 -B verification/source_audits/replay_native_admission.py \
  --archive "$archive" --mathlib "$mathlib" --output "$new_replay_dir" --jobs 4
```

The [Lean wrapper](NativeAdmissionAudit.lean) prints the elaborated types and
transitive axioms of 28 selected roots. Read the resulting default and
trust-zero receipts before admitting any native source correspondence.
The [early X02 receipt](x02-partial-native-receipt.txt) was produced after
fresh compilation of the boundary-flat and cubic-shell incidence import
closures. Default and trust-zero receipts matched at SHA-256
`f115bd9e737d7ea8142986f472d8f901c6fcb04f7361625646f7de5fb87e88ed`.
The five declarations each report `propext`, `Classical.choice` and
`Quot.sound`. Add `--subset x02-geometry` to replay just those roots.
This covers boundary-flat repair, cubic exterior nonzero, index transport
through centered zero extension, and cubic shell incidence. The complete
moment filtration and normalized predecessor collapse have separate roots.

The local [P22a formula replay](../p22a/README.md), [X02 rational controls](../x02/README.md),
and [X14 rational controls](../x14/README.md) remain applicable to their
finite arithmetic contracts. The P22a anchor interpolation and chart
algebra, the X02 explicit original-matrix kernel check, and X14 signed
discrete Cauchy–Binet each have their own finite proofs. The native parity
sequence, normalized cubic shell, filtered source half-aperture and index
Poincaré specializations still require statement-by-statement source review.
Continuous Andréief and interior-aperture results are source context for
the rational finite card.

## Exact remaining admission work

1. **Finish the authored exact selection.** At `fe9ddf4`, the first-party
   census finds 3,278 public source declarations, 3,117 additions, zero
   missing predecessor declarations and 68 changed source blobs. The four
   additive draft fragments cover P19, P20b, P23c and X16 with 12 contracts
   and 22 source rows. `production_review.py inspect` with predecessor
   `f9c3d7afac9c94215509c7768f016b300a28c037` fails on the missing production
   selection. For the complete candidate author each selected operation's
   source and exact domain, output, resource and mutation rules, expected
   API and compiler shapes, fixture/control ownership and runnable recipe.
   Record dispositions for every remaining G/S suboperation and source.
2. **Independently decide E0/E1 and freeze the exact expectation.** Check
   each source-linked statement's original pin, blob, full type, transitive
   axioms and valid finite specialization. Check each local proof and its
   separation from the native statement, the actual code and capacity
   envelope, and exact inherited attribution. Select or defer optional
   G22/S10–S13 and acceleration profiles explicitly. Derive registries from
   authored fragments and compare with independent compiler output. An
   attributable reviewer or owner controls the external scope approval and
   communicates its authenticated digest, with the trusted verifier and
   exact candidate locked to it.
3. **Run E2–E5 for the exact approved candidate and merged tree.** Use the
   existing [production epoch procedure](../epochs/README.md#additive-production-epochs).
   Keep the inherited lanes and explicit successor scope. Check current
   Linux, macOS and Windows debug and release, both Python modes, Rustdoc,
   MSRV and bare-metal checks, extracted consumers, package membership,
   clean regeneration and source/graph verification. GitHub returned no
   push or PR workflow run for exact `fe9ddf4` at this audit. Preserve
   provider run, attempt, job, and download/digest receipts for the exact
   prospective and integrated commits. Prior preview receipts stay bound
   to their own commits.
4. **Record E6 and the owner's decision separately.** An attributable
   independent reviewer reproduces the exact candidate and its retrieved
   artifacts, reviews source permissions, name and attribution, checks the
   cold-start package and records the reviewed exceptions or failures. The
   owner approves the corpus, selected scope and capacity, release version,
   compatibility/eligibility and final release. Tagging and publication
   each require their own explicit decision. This byte and technical audit
   carries no release authorization.

[m53]: https://drive.google.com/file/d/1MFM8gMGF0y6FKUoGjBnpMv-mAl1fG1QT/view
