# Lean evidence registry

The generated Lean registry connects Encabulator contracts to
pinned Lean declarations and committed source-audit receipts. The inherited theorem
map and the successor scope fragments retain contract relations, anchor roles, and
bridge obligations. The registry follows the actual source IDs across these files.

An audit entry links to the Lean wrapper, its raw receipt, and the replay guide.
The raw receipt contains the elaborated types and axiom lists that were recorded.
Registry validation checks those artifact bytes against the declared hashes and
checks the declared names and axioms against the receipt. Each matching source row
records `exact-pin` or `same-file-blob`. A same-blob match uses the older receipt's
recorded compiler, dependency lock, source commit, and trust modes.

| Evidence | What it establishes |
| --- | --- |
| Declaration anchor | A contract cites a pinned Lean declaration with its stated relation and role. |
| Source audit receipt | A recorded build checked and audited specified declarations at the recorded source and toolchain pins. |
| Portable instance replay | A generated Lean proof checks the exact independent target using the submitted finite data and witnesses. Track this at the instance level. |
| Executable checker refinement | A soundness result connects an accepted executable result to its formal proposition. The first entry covers the Lean signed Gram Boolean predicate on typed rational premises. |

The source registry indexes the first two evidence types. A source receipt can be
used for review of a contract's bridge under the existing qualification process.
Release admission requires its own records.

## Maintain the registry

For a new contract, add any relevant declaration anchors through the existing
theorem map or additive scope fragment. Preserve each contract's actual source
role. For a new source replay, check in its audit wrapper, raw textual receipt,
replay guide, and a row in [the receipt manifest](../verification/lean_source_receipts.json).
The row records exact file hashes, source records, compiler and Mathlib pins, trust
modes, and the audited declaration names and axioms.

From the repository root, run these commands with Python 3.11 or later.

```sh
python3 -B verification/lean_registry.py
python3 -B verification/lean_registry.py --output target/lean-registry.json
```

The source records remain in Git. CI generates the canonical view from those inputs and publishes it as a workflow artifact. The summary
counts contracts, declaration links, and available source audit receipts. Registry
checks also run in CI with both normal and optimized Python. Use the associated
replay guides to reproduce a source audit with the pinned Lean environment.

## Check an exact proof instance

The [proof-v1 Lean adapter](adr/proof-v1-lean-adapter.md) supports signed Gram
negativity and shifted-factor positive definiteness. Its replay runner checks the
generated consumer against an independently supplied, exact finite target.

| Reference instance | Checked conclusion | Kernel report |
| --- | --- | --- |
| Signed Gram | The exact block has a witness with strictly negative quadratic energy. | [Signed Gram replay](../verification/lean_instance_reports/signed-gram-receipt.txt) |
| Shifted factor | The exact matrix is positive definite under the verified residual bound. | [Shifted-factor replay](../verification/lean_instance_reports/shifted-factor-receipt.txt) |

The [instance receipt manifest](../verification/lean_instance_receipts.json)
records both local `--trust=0` replays with their proof, goal, generated source,
and compiler identities. CI regenerates the proof data and Lean source and
checks the hashes and axiom lists against the archived outputs. To reproduce a
kernel check, use the pinned environment and replay command in the adapter guide.
The CI instance bundle includes the exact proof and goal bytes, generated Lean
modules, replay guides, receipts and kernel reports for the two reference
instances and the signed Gram checker variant.

The [signed Gram checker receipt](../verification/lean_checker_refinement_receipt.json)
records the [generic soundness theorem](../verification/lean_instance_reports/signed-gram-checker-soundness-receipt.txt)
and the [kernel reduction and typed conclusion](../verification/lean_instance_reports/signed-gram-checker-kernel-receipt.txt)
for the signed Gram fixture. The [checker guide](adr/proof-v1-lean-signed-gram-checker.md)
describes the exact Boolean predicate, its rational input boundary and the replay command.
The parser, planner and JavaScript and Rust implementations have their own refinement obligations.

```sh
node verification/check_lean_instance_receipts.mjs
```
