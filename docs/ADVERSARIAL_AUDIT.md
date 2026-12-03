# RC adversarial assurance and independent-review handoff

This handoff records the 1.x candidate at the time of its audit. The [2.0 release record](RELEASE_STATUS.md) and [Lean registry](LEAN_CHECKS.md) describe the successor.

Status: author-side technical review only. No independent reviewer sign-off, formal Rust correctness proof, stable API admission, release tag or publication authorization. The 1.0.0-rc.1 scope remains frozen.

## Historical integrated evidence

- Tested repository: HMarcusWH/Riemann-Encabulator
- Integrated commit: `c00c259767e90c6446abe97f616d48b440006667`
- Tree: `5667a48614b2a3797787f081face5d195fe9ffc4`
- Workflow: [46403458870](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/46403458870), attempt 1, all six jobs successful.
- Graph SHA-256: `8933a7b4435dfcacbffd5a09806e3e34cb494480c09af2e9b67c89e309bc54c1`

Actual downloaded ZIP bytes matched GitHub artifact digests. A separate normal and optimized Python structural cross-check checked all eight lanes, command arguments, host strings, per-case owning test and target, complete libtest totals, reference and control identifiers, log hashes, run/attempt, graph and source identities. All six Rust lanes recorded 42 successful integration-target tests, 279 case identifiers and 65 control records (35 distinct named control tests). Both Python lanes recorded 279 cases. Thirty benchmark batches matched the ten fixed exact workload answers and iteration/acceptance counts. Graph and summary byte hashes match the published manifest; per-contract case and control rows match the archived graph.

| Artifact | ID | SHA-256 |
| --- | --- | --- |
| Structural | 15370582530 | dae1a2db64fe3aecb7b21ceeab055bcd5a8edb4dbe919c0db534222f23b721bc |
| Reference replay | 15370677532 | 78c311264ba37d4c3a46cf240a9aa3141c1d0edc41bfb6da5ccf193a44a44790 |
| Windows replay | 15370697553 | 16010098324e08ebcc2d268d8e7999994c0b91afc1cf73b61f8d3ad5dbf987b3 |
| Outcomes | 15370807489 | 31c505d9f6266ae968bafb7858ebc6d334d7193c19d09d79296dccada6368f5e |
| Benchmark | 15370857385 | 875b722cc00224688ca4b4c89d66b1d252a1b53a0868790ab39c66a07567e8f4 |
| macOS replay | 15371316965 | c4eef0c868f14cd03592915c61b3a085e1ca40e830667516e8ce36a615370650 |
| Linux replay | 15371995970 | 8d58da1de37c9dd4ec630484227be5fcd52930af138533f737f4e7fa7414e955 |

This is a historical observation, not a receipt for this assurance PR or any future commit. The original qualification inventory remains BLOCKED / NOT_AUTHENTICATED.

## Technical review of the frozen implementation

The 14 core modules were read against the selected contract inventory. No justified mathematical source change was identified in this inspection. Review observations are not proof of every behavior for every input.

| Area | Review focus and observations |
| --- | --- |
| Error, numeric and rational | Checked i128 intermediates, positive reduced denominator, canonical zero, unsigned absolute value at signed extrema, checked narrowing, exact cross-product order; representable final values can still fail on intermediate overflow. |
| Interval | Closed endpoints, four-product enclosure, reciprocal endpoints in correct order, division rejects either endpoint zero or an interval containing zero. No floating-point outward rounding claim. |
| Matrix and block | Checked shape products and block endpoint sums; logical transpose uses original stride; empty outputs short-circuit; indexing follows validated shape; shape validation precedes mutation. Arithmetic errors may invalidate outputs as documented. |
| Gram and energy | Signed weights are not silently made nonnegative; ordered off-diagonal pairs retain both orientations; the nonnegative determinant entry point validates weights; positive part applied before squaring. |
| Certificates | Positive shift and strict Frobenius-square comparison retained; nonzero witnesses refute strict PD at nonpositive energy, not PSD at zero; unsuccessful factor inequality is inconclusive; errors return no verdict. |
| Polynomial and basis | Effective degree ignores trailing zeros; checked Horner and derivative factors, descending divided differences and Newton-to-monomial conversion; distinct nodes validated before writes; induced coefficient norm uses Bc rather than the unweighted coordinate norm. |
| Schur | Checks AX=B and S=D-B^T X directly; singular blocks and nonunique responses are not identified with inverses; no early false return skipping later checked arithmetic. |
| Tree | Parent-before-child validation, unique incoming edge and reachability; reverse evaluation keeps constant auxiliary stack; delay equals root depth threshold; equality admitted in cover and excluded in strict high path. |
| Public interface | Source-authored census bound to exact source bytes; compiler-generated traits and complete compiler-derived export enumeration still require independent review. |

The pinned primary Lean definitions and theorem statements for finite certificate soundness, weighted Gram algebra, and stopping algebra were reread. The exact rational/integer to real specialization and finite-tree depth induction must remain explicit. The contract graph classifies 20 DIRECT, 12 ADAPTED and 31 SUPPORT bindings. Context-only sources do not prove Rust implementations; no independent replay of the complete Lean dependency graph or exhaustive contextual PDF reread was performed. The prior 31-source identity audit is historical; a fresh full tree traversal was limited by connector call capacity.

## Qualification tooling repairs

1. Validate Rust host and release metadata, not merely the version prefix; Python reference records require Python 3.12 or newer. Synthetic controls reject missing, mismatched or duplicated host metadata.
2. Verify all seven raw ZIP digests and exact member inventories against separately obtained provider metadata. Reject stale attempts, missing or duplicate archives, unexpected ZIP paths and nonfinite/duplicate-key JSON. Compare graph, summary, inventory and benchmark context before delegating replay validation to the exact historical checker.
3. Keep archive intake separate from independent authentication: user-supplied metadata is not an attestation. Do not run code from ZIP members.

## Repeat the archive check

Obtain the original complete GitHub Actions artifacts API JSON for a successful run and preserve it as an external file. The seven artifact names must all refer to the chosen run/attempt. Download the original ZIPs separately without re-zipping; name each `github-actions-artifact-<id>.zip`. Use an exact, clean, trusted checkout of the actual tested commit (for PR runs this can be the synthetic merge commit). Run the assurance tool from its own reviewed checkout and pass the tested checkout as a separate directory:

```sh
python3 -B verification/review_bundle.py --metadata /path/to/artifacts.json --archives /path/to/zips --checkout /path/to/exact-tested-checkout --run-id 46403458870 --attempt 1
```

Repeat with `python3 -B -O`. Use the actual run and attempt numbers for later candidates. For this RC historical run, use the exact integrated commit listed above. The utility requires local Git and a Python version supporting the tested checkout's verifier. The tool invokes that checkout's own reconciliation code, with graph reconstruction and exact source bindings. Do not point it at an untrusted checkout. If a run contains archives from multiple attempts, obtain a full fresh run or separately establish the exact seven-record set; the strict intake deliberately rejects mixed metadata.

The historical structural cross-check and archive intake component checks succeeded in this review environment. The original full-checkout CLI and a local Rust/Lean build could not be executed here because repository clone/network and toolchains were unavailable; hosted qualification and independent reproduction remain required.

## Independent handoff

Start with [the independent-review procedure](INDEPENDENT_REVIEW.md), [release checklist](RELEASE_CHECKLIST.md), the exact qualification inventory and the [operation contracts](../verification/module_contracts.json). Use one disposition per contract and gate, not a blanket approval. The archive check cannot establish a reviewer's independence, ownership, adequacy of notice, crate-name availability, or publication authorization. The pinned CI actions' Node.js deprecation warnings are nonblocking maintenance items, not repaired by this assurance change. No release version, mathematical implementation, reference result, negative control or frozen source identity is changed.
