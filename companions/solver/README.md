# RE2 solver

Start with [alpha.14 construction and review](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/ALPHA14.md). The earlier [alpha.11 source proof](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA11.md) and [composition coverage](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA11-COVERAGE.md) describe construction and independent replay in this checkout.

Use `encabulator-solver capabilities` to check all four registry digests before exchanging cases. The [calculus reference](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/SOLVER_CALCULUS.md) gives examples for 62 operations and the [composition catalogue](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/SOLVER_COMPOSITION.md#calculus-compositions) joins them to existing methods. Run the independent reviewer with the original goal on a fresh machine.

Use the [solver guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SOLVER.md) for a worked example, limits,
failure semantics, source references and the qualification checklist. The Rust
library is a private path dependency of the [native bridge](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/mcp/native).
The [four graded and filtered modules](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/API.md#graded-complexes-in-the-current-checkout) live in the dependency-free root package.

A downstream application can add `riemann-encabulator-2-solver` as a path
dependency at this directory and `serde_json` as its own dependency. For an
untrusted JSON file, check the raw bytes before parsing. Store the request
before asking for an answer.

```rust
use riemann_encabulator_solver::{wire, Checker, Request, Solver};

fn check_question(bytes: &[u8]) -> Result<(), String> {
    wire::validate_bytes(bytes)?;
    let value = serde_json::from_slice(bytes).map_err(|e| e.to_string())?;
    let request = Request::parse(value)?;
    let plan = Solver::plan(&request)?;
    println!("{plan}");
    let answer = Solver::solve_checked(&request)?;
    if answer["status"] == "checked" {
        Checker::check(&request, &answer)?;
        println!("{}", answer["objective_met"]);
    } else {
        println!("{}", answer["missing"]);
    }
    Ok(())
}
```

Run the [request](examples/request.json) through the CLI or use the
[52 examples](examples) with their [expected conclusions](data/expected.json).
The [catalogue](data/catalogue.json) limits each provider to one goal kind and
scope. Read the domain guides for the precise implemented subset of each
method. The schemas in [fixtures/draft](fixtures/draft) document the original
rational pilot. The [compatibility tests](tests/solver.rs) retain those seven
requests unchanged. The live validator also accepts integral and batch goals
and the other domain types.

The library does not use a network, run commands, write files or load plugins.
Callers choose the output location in the CLI. The independent Python case
checker can verify an exported case without a compiler or solver executable.

## Compose checked premises

Use the [composition guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/SOLVER_COMPOSITION.md) and [rule registry](data/composition.json) for questions that depend on several compatible results. The original `Request` and `Solver` interface continues to serve individual goals. Save the [composition request](examples/composition.json) independently and apply `wire::validate_bytes` before parsing untrusted input.

- `Composer::plan(&request)` lists permitted alternatives, estimated costs and missing premises.
- `Composer::solve(&request)` searches the native subset. `Composer::check(&request, &candidate)` replays a selected native candidate. A native candidate can still require a formal check.
- The [offline coordinator](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/composition.py) also supports Python providers. It returns checked evidence only after [independent verification](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/check_composition.py) against the original request. Check `objective_met` separately. Use offline Lean for the supported rational convergence and integral compression instances.

To inspect the common-vector example from the repository root, run

```sh
encabulator-solver compose-plan --request companions/solver/examples/composition.json
```

Use [integral compression](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRAL-COMPRESSION.md) for `integral_schur`, including automatic pivot selection, torsion, finite and indexed filtrations and proof replay. The native Rust entry points are `schur::solve` and `schur::check` for finite inputs without the `index` field. Use `Composer` for indexed input and the complete derivation.

For [maps modulo relations, interacting periods and cyclic towers](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/993d324b3b6b04233c67c389d9a39c536d85af46/docs/SOLVER_COMPOSITION.md#compare-three-integral-questions), `ic::solve` accepts the inner subject. The corresponding CLI is `encabulator-solver integral-solve --request SUBJECT.json`. The mathematical status is in `conclusion.status`. Retain the difference between `obstructed` and `unknown`. Use the complete request with `Composer` for planning and the independent review workflow.

For [causal compression](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/CAUSAL-COMPRESSION.md), `ic::truncation` takes the causal subject and a length from 1 to 64. It expands the inverse, the two corrections and the reduced map in the selected coordinates, before any residual shears. With every pivot count zero, `selected` reports a scalar pair or a block of row and column indices. A one-way `projected_target` can disprove completeness after pivot failure. It supplies no prefix contraction. Finite prefixes help inspect a reduction. The complete proof also checks the polynomial identities and the support requirement of the requested assembly.

For MCP, start the [`solver-composition` profile](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#compose-several-checked-steps) and read `encabulator://composition/v1`. Its two additional calls are `composition_plan` and `composition_solve`. The latter accepts `action="check"` and the complete proof for review without a native producer.
