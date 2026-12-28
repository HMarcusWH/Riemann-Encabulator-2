# Frozen compatibility fixtures

The [COMP00 test](../test_composition_baselines.py) validates both inventories, the installed adapter records and the same legacy mathematical expectations. Run from the repository root with Python 3.12, an installed matching wheel and an absolute path to the MCP native executable.

```sh
export ENCABULATOR_NATIVE=/absolute/path/to/encabulator-mcp-native
python3 -IB companions/solver/tests/test_composition_baselines.py --require-history
```

| Source | Solver methods | Goal kinds | Adapters | Case rules |
|---|---:|---:|---:|---:|
| [44533be](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/44533be79585ba3bffae23d3e767a6ac1b4ba25b) | 37 | 27 | 68 | 7 |
| [4d2b484](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/4d2b484016c0b91f51779bf3d3c8978fce12ab06) | 52 | 39 | 80 | 12 |

Each revision directory stores its Git tree, route identifiers, adapter mappings, proposals and inference signatures in `inventory.json`. `native.json` and `reviewer.json` are the installed `case_adapters` responses with and without the matching native executable. The 37-method provider was rebuilt offline from its pinned source. The 52-method responses matched the original installed review. Missing optional numerical packages and the command spelling for a source checkout are checked against the local environment.

[replay.json](replay.json) freezes the hand-built goals, proofs and independent expectations from the supplied baseline script with SHA-256 `01dad09aefb2f451b225cd898e8b978646fab8918c678f60b5b36096c738c9a8`. The two revisions produced identical records. In each run the harness tests both packed cases and inline replay with the native provider disabled.

| Case | Root status | Objective complete |
|---|---|---|
| Shared coefficients | `replayed` | Yes |
| Valid local witness with different coefficients | `own_claim_only` | No |
| Missing expected parent | `own_claim_only` | No |
| Translated tower | `replayed` | Yes |
| Theorem 8.2 requested from the same translated proof | `replayed` | No |
| Missing W obligation | `rejected` | No |

The additional 28 page transitions and seven bounded targets are finite regression checks at indices $-8,-2,-1,0,1,2,7$. They authorize no universal inference. The test hashes the canonical JSON corpus, extracts each available pinned commit in a temporary directory, verifies its tree identity, and runs its Python checks in a fresh interpreter. It also checks the current source and installed wheel. It never fetches history or switches branches. On a shallow clone omit `--require-history` to allow archived data checks for absent historical commits. The harness reports that distinction. Historical manifests and examples stay separate from the planner’s admissible inference rules.
