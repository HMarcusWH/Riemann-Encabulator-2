# Sparse linear replay pilot

This opt-in route ships with the verifier from alpha.8. The walkthrough below also needs the source checkout for its converter and fixtures. Keep the goal and policy independently before inspecting the candidate proof. The goal contains the complete claim, including the point and value for an optimum. Matching a problem digest alone cannot establish that claim.

## Try a retained goal

This converts the degree-five example after checking the original proof against its dense goal. The converter separately transforms the goal and publishes only after reopening and replaying the new files.

```sh
out=$(mktemp -d)
fixture=qa/integration/beilinson-soule/obstruction-d5
policy=companions/proof-verifier/examples/sparse-linear/policy.json
python3 -IB verification/check_sparse_linear.py "$fixture/proof.json" "$fixture/goal.json" "$policy" --from-dense "$out/example"
p="$out/example/proof.json"
g="$out/example/goal.json"
python3 -IB verification/check_sparse_linear.py "$p" "$g" "$policy"
cargo build --locked --manifest-path companions/proof-verifier/Cargo.toml --target-dir "$out"
"$out/debug/encabulator-proof-verifier" verify-sparse "$p" "$g" "$policy"
```

For LPs that already have a caller-retained sparse goal, the offline exporter takes `python -m encabulator_mcp.linear_export --request REQUEST.json --out NEW_DIR --sparse-goal GOAL.json --sparse-policy POLICY.json`. This route runs the solver, checks its sparse result, skips dense allocation and independently replays the generated proof before publication. The default LP route counts bytes before dense allocation and retains the checked result when its dense packet would exceed the limit.

## Wire contract

Each document uses the canonical proof JSON convention, UTF-8, sorted keys, two-space indentation and one final LF. Unknown fields, duplicate keys and mixed formats are rejected.

| Format | Other required fields |
| --- | --- |
| `encabulator/sparse-linear-proof-v1` | `statement`, `witness` |
| `encabulator/sparse-linear-goal-v1` | `statement` |
| `encabulator/sparse-linear-policy-v1` | `allowedTypes`, a sorted unique subset of the [example allowlist](examples/sparse-linear/policy.json) |

The statement uses the closed linear conclusion and witness conventions from [the rule guide](RULES.md#linear-policy-version-2). Replace only `system.matrix` or `problem.constraints` with an object containing `rows`, `columns` and `entries`. Each entry is `[row,column,"value"]`, zero-based, in bounds, strictly increasing in row-major order and nonzero. Empty rows count toward the dimensions. All scalars, including dense objectives, right-hand sides and witnesses, are reduced rational strings. Signed zero is invalid.

The checker streams sparse products into vectors. It checks a contradiction for inconsistent systems, a Farkas multiplier for infeasibility, primal feasibility plus a decreasing nonnegative kernel ray for unboundedness, or primal and dual feasibility plus complementary slackness for optimality. It then compares the full conclusion with the independent goal. Each input has a 1 MiB ceiling, maximum depth 12 and 131,072 nodes. Matrices allow up to 1,024 rows and columns, 10,000 entries and 256 digits per rational component. Replay allows 1,000,000 work units with a 16,384-bit component cap before reduction.

The `encabulator/sparse-linear-receipt-v1` binds proof, goal, policy and canonical problem bytes by SHA-256 and reports work. Native and WASI receipts also bind the registry and verifier source. The SDK validates these bindings. The original closed protocol and policies keep their original wire formats.

## Clients and reproduction

- Rust CLI accepts `sparse-policy` and `verify-sparse PROOF GOAL POLICY`. The WASI launcher accepts the same commands after the module path.
- Node exports `sparsePolicy()` and `verifySparse(proof, goal, policy)` from `@riemann-encabulator/proof-runtime/sparse-linear`. Supply canonical strings.
- Python SDK clients and batch workers accept `verify_sparse(proof_bytes, goal=goal_bytes, policy=policy_bytes)`. Retrieve the complete allowlist with `sparse_policy()` or supply a narrower one.

To run all 34 cross-runtime cases, continue with the same build directory and a Rust installation with the WASI target.

```sh
cargo build --locked --manifest-path companions/proof-verifier/Cargo.toml --target wasm32-wasip1 --target-dir "$out"
python3 -IB verification/test_sparse_linear.py --measure --cross "$out/debug/encabulator-proof-verifier" "$out/wasm32-wasip1/debug/encabulator-proof-verifier.wasm"
```

The degree-five proof shrank from 860,228 to 70,730 bytes. The original six examples below use the 199-byte policy. The [27 December source measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/4ced5b3e8b5ed950219c603c49264be64124bd7c/verification/measurements/2026-12-27/proof/README.md) include all eight positive cases, adding unbounded and infeasible LPs. Run `python3 -IB verification/test_sparse_linear.py --measure` to repeat the size measurements with Python alone.

Request bytes include all three strings inside a simulated compact JSON worker request. Peak bytes are local Python allocations measured with tracemalloc during decode and replay. The offline pilot makes no guarantee of inline MCP delivery.

| Case | Proof bytes | Goal bytes | Request bytes | Peak bytes | Work |
| --- | ---: | ---: | ---: | ---: | ---: |
| Contradiction 179 | 17,824 | 15,814 | 38,119 | 138,202 | 1,790 |
| Contradiction 180 | 17,923 | 15,902 | 38,329 | 138,409 | 1,800 |
| Contradiction 1,024 | 101,529 | 90,224 | 215,669 | 840,619 | 10,240 |
| Identity LP 180 | 24,315 | 20,270 | 51,818 | 186,552 | 2,701 |
| Transport 360 | 67,163 | 62,623 | 146,010 | 550,245 | 6,598 |
| Degree five | 70,730 | 68,874 | 154,095 | 572,333 | 4,597 |
