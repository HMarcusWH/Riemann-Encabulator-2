# RE2 solver

Use the [solver guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SOLVER.md) for a worked example, limits,
failure semantics, source references and the qualification checklist. The Rust
library is a private path dependency of the [native bridge](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/mcp/native).
The four lower-level modules remain in the dependency-free root package.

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
