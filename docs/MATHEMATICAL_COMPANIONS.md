# Learn a recurrence and reuse it on another problem

**Rust 2.0.0-alpha.12** · [Release and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.12) · [Install from crates.io](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/GETTING_STARTED.md#install-from-cratesio)

Suppose you know that one component of a signal doubles at each step. Can you use that knowledge to explain the sequence **2, 5, 13, 35, 97, 275**?

The program saves the doubling law from one model, reloads it and applies it to the new observations. Subtracting twice each term from the next gives **1, 3, 9, 27, 81**. That sequence triples. The two laws combine to give $y_{k+2}=5y_{k+1}-6y_k$. The program checks this identity against the original model and proves that a lower-order law cannot describe this sequence.

The example uses [all three libraries at alpha.12](RELEASE_STATUS.md#rust-packages). [Run the checkout replay](#run-the-example) with Python or [build a Rust application](#build-your-own-rust-application) with crates.io or local dependencies.

| Library | Input | Result | Registry |
| --- | --- | --- | --- |
| [Discovery](../companions/discovery/rust/README.md) | One integer matrix and one output row | A minimal linear representation of that output for every initial state | [alpha.12](https://crates.io/crates/riemann-encabulator-2-discovery/2.0.0-alpha.12) |
| [Theorems](../companions/theorems/README.md) | Samples or a supplied linear model | A conjecture from a prefix, or an exact check of a law on one orbit | [alpha.12](https://crates.io/crates/riemann-encabulator-2-theorems/2.0.0-alpha.12) |
| [Accumulation](../companions/accumulation/README.md) | A source identifier, monic coefficients and a caller-supplied verifier | A reusable law, a filter, a set of powers or a versioned snapshot | [alpha.12](https://crates.io/crates/riemann-encabulator-2-accumulation/2.0.0-alpha.12) |

All three use the Rust standard library, checked `i128` arithmetic and no third-party dependencies. The finite core remains independently installable. The libraries implement bounded versions of the methods from [observable discovery](../research/autonomous/README.md), [conjecture generation](../research/theorems/README.md) and [mathematical reuse](../research/accumulation/README.md). The broader research programs, Python orchestration, Lean developments and data stay in the repository.

## Run the example

Use a [twelve-package checkout](GETTING_STARTED.md#install-from-a-local-checkout) with Rust 1.100.1, a host linker and Python 3.12. This command runs the example in a temporary directory, tests the libraries in debug and release and replays the [three research cases](#replay-the-research-result). After you have the source and toolchain, it works offline.

```sh
python3 -B verification/replay_mathematical_companions.py
```

The last line reports the transfer, 50 minimal laws, 50 rejected alterations and the snapshot checks. If the script is missing, check the selected Git revision. The harness lives in the repository and requires all three companion directories.

## Build your own Rust application

With Rust 1.100.1 and a host linker, create an application. For the optional checkout path, run `cargo new` from the parent directory of `Riemann-Encabulator-2` so the two projects sit side by side.

```sh
cargo +1.100.1 new law-demo --edition 2021 --bin
cd law-demo
```

Add the three packages at the same version and fetch them once. Continue with the [Rust program](#run-the-rust-program).

```sh
cargo +1.100.1 add "riemann-encabulator-2-discovery@=2.0.0-alpha.12" "riemann-encabulator-2-theorems@=2.0.0-alpha.12" "riemann-encabulator-2-accumulation@=2.0.0-alpha.12"
cargo +1.100.1 fetch --locked
```

**From source**, skip the registry commands and replace the empty `[dependencies]` section of `Cargo.toml` with this table. It uses sibling paths for all three packages. In both cases the Rust imports come from the [API reference](API.md#rust-packages-and-entry-points).

```toml
[dependencies]
riemann-encabulator-2-discovery = { path = "../Riemann-Encabulator-2/companions/discovery/rust", version = "=2.0.0-alpha.12" }
riemann-encabulator-2-theorems = { path = "../Riemann-Encabulator-2/companions/theorems", version = "=2.0.0-alpha.12" }
riemann-encabulator-2-accumulation = { path = "../Riemann-Encabulator-2/companions/accumulation", version = "=2.0.0-alpha.12" }
```

Generate the lockfile with `cargo +1.100.1 generate-lockfile --offline` for this local path setup.

### Run the Rust program

Save this program as `src/main.rs`. The application chooses the file and performs all writes. The library stores a source identifier and a vector of integer coefficients.

```rust
use riemann_encabulator_accumulation::{convolve, filter, Memory, MAX_SNAPSHOT_BYTES};
use riemann_encabulator_discovery::{discover, replay, samples, Error as DiscoveryError};
use riemann_encabulator_theorems::{conjecture, screened_conjecture, verify, verify_minimal, Route};
use std::fs::File;
use std::io::{ErrorKind, Read, Write};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let path = std::env::args_os().nth(1).ok_or("supply a snapshot path")?;
    let first = vec![vec![2]];
    let check = |id: &str, taps: &[i128]| {
        id == "powers-of-two" && verify_minimal(&first, &[1], &[1], taps).unwrap_or(false)
    };
    let memory = match File::open(&path) {
        Ok(file) => {
            let mut bytes = Vec::new();
            file.take(MAX_SNAPSHOT_BYTES as u64 + 1).read_to_end(&mut bytes)?;
            Memory::from_bytes(&bytes, check)?
        }
        Err(e) if e.kind() == ErrorKind::NotFound => {
            let mut memory = Memory::new();
            let law = discover(&first, &[1])?;
            memory.admit("powers-of-two", law.taps(), check)?;
            File::create_new(&path)?.write_all(&memory.to_bytes())?;
            memory
        }
        Err(e) => return Err(e.into()),
    };

    let known = memory.get("powers-of-two").ok_or("missing law")?;
    let second = vec![vec![2, 0], vec![0, 3]];
    let y = samples(&second, &[1, 1], &[1, 1], 6)?;
    assert_eq!(y, [2, 5, 13, 35, 97, 275]);
    // Doubling alone fails on this model. Extend a degree-one miss through degree two.
    let saved = memory.iter().map(|(_, taps)| taps);
    let screened = screened_conjecture(&y, saved, 1, 2)?.ok_or("no screened fit")?;
    assert_eq!(screened.route, Route::Fallback);
    assert!(verify_minimal(&second, &[1, 1], &[1, 1], &screened.taps)?);

    // Reconstruct independently by removing the saved factor.
    let remaining = filter(&y, known)?;
    assert_eq!(remaining, [1, 3, 9, 27, 81]);
    let other = conjecture(&remaining, 1)?.ok_or("no linear fit")?;
    let combined = convolve(known, &other)?;
    assert_eq!(combined, [6, -5, 1]);
    assert_eq!(combined, screened.taps);
    assert!(verify_minimal(&second, &[1, 1], &[1, 1], &combined)?);
    replay(&second, &[1, 1], &combined)?;

    // With only the doubling component active, the same law is valid but longer than needed.
    let one_active = [1, 0];
    assert!(verify(&second, &[1, 1], &one_active, &combined)?);
    assert!(!verify_minimal(&second, &[1, 1], &one_active, &combined)?);
    assert!(verify_minimal(&second, &[1, 1], &one_active, known)?);
    assert!(matches!(
        replay(&second, &[1, 1], known),
        Err(DiscoveryError::InvalidCertificate)
    ));
    println!("Verified {combined:?}");
    Ok(())
}
```

From `law-demo`, run the program twice with the same file name.

```sh
cargo +1.100.1 run --offline --locked -- laws.bin
cargo +1.100.1 run --offline --locked -- laws.bin
```

Both runs print `Verified [6, -5, 1]`. The first creates `laws.bin`. The second loads the file and checks the law against its model before reusing it. The replay harness also truncates its own temporary copy and checks that loading fails.

## Read the coefficients

The coefficient at position $i$ multiplies $y_{k+i}$. The final coefficient is one. For the model $y_k=2^k+3^k$ the three stages are as follows.

| Operation | Coefficients in ascending powers | Meaning |
| --- | --- | --- |
| Discover the first law | `[-2, 1]` | The first model doubles. Its filter sends $y_k$ to $y_{k+1}-2y_k$. |
| Fit the residual | `[-3, 1]` | The remaining sequence triples. |
| Multiply the two polynomials | `[6, -5, 1]` | The original sequence satisfies $6y_k-5y_{k+1}+y_{k+2}=0$. |

## What counts as evidence

For the model $y_k=cA^kx$, a finite prefix is enough to **propose** a law. The model makes it possible to **prove** one.

| Call | What success establishes |
| --- | --- |
| `conjecture` or `conjecture_on_support` | The proposed coefficients fit the supplied windows. New samples can still contradict them. |
| `verify` | The law holds for every nonnegative time on the specified orbit. A multiple of a shorter valid polynomial can pass. |
| `verify_minimal` | The law holds on that orbit and has the least possible degree over the rationals. |
| `discover` followed by `Reduction::verify` | The reduction preserves the chosen output for every initial state. Its order can exceed the order for just one state. |

For a polynomial $p$ and a matrix of dimension $n$, the checker evaluates $v=p(A)x$ and checks $cA^kv=0$ at the first $n$ shifts. Cayley–Hamilton extends those zeros to every later shift. Minimality additionally requires full rank of a Hankel matrix of observations. See the [numerical contract](NUMERICS.md#integer-recurrences) for the modular rank check.

### Choosing the right check

In the example above, both coordinates start at one. Keep the matrix and output row, but change the initial vector to `[1, 0]`. The orbit becomes `1, 2, 4, 8, …`. The two-component law `[6, -5, 1]` still works. Its minimality check now fails because `[-2, 1]` suffices. Passing that shorter law to `riemann_encabulator_discovery::replay` fails too, since another starting state can still expose the component that triples.

The [solver guide](RECURRENCE_SOLVERS.md) compares these two questions with fitting a short prefix and finding an index-dependent ratio. For a model with 32 training observations, you can separately try the [screened worker](RESEARCH_METHODS.md#screened-recurrence-search). Its Python driver and native executable require the source checkout. The Rust memory library leaves the search policy to your application.

### Reuse and recovery

The alpha.12 theorem crate can screen `Memory` directly. A verified fit to the original doubling model fails on the sum `2ᵏ + 3ᵏ`. Here the degree-one search also misses. Extending to degree two and independently removing the known factor both yield `[6, -5, 1]`. Use `Route::Stored(i)` to locate a hit in the submitted iterator. With equal bounds the search stops after the bounded pass.

- Keep the original models independently. Bind each source identifier to one model version and reject unknown identifiers. The example uses `verify_minimal` on admission and reload. Your callback determines which claims may enter memory.
- Keep a previous snapshot if you need recovery. A load fails as a whole if an entry fails validation. Snapshots contain no executable code, and checking the laws cannot detect missing records or a rollback to an older valid file. Applications coordinate concurrent writers.
- Verify every proposed law against the **new** model. If the fit returns `Ok(None)`, the selected search found no supported law. If arithmetic returns `Err(Overflow)`, the calculation remains unresolved. Neither outcome disproves a recurrence.

The common workflow supports up to 64 state coordinates, 4,096 observations and positive orders through 64. Discovery alone accepts dimensions through 128. A zero output may have order zero, which memory rejects as a reusable filter. [Operation limits and failure modes](API.md#working-with-recurrences)

## Reuse a method on a changed model

The MCP 0.10.0 source build includes [`native_plan_recurrence`](../companions/mcp/PLANNER.md). Its saved handoff carries the verified source, the filter and recent failures. Supply the target model again on every call. Try the [installed demonstration](../companions/mcp/tests/continuity_demo.py) with the native bridge and compare these two targets.

| Initial state for the diagonal model | What the doubling filter suggests | Verified minimal taps |
| --- | --- | --- |
| `[1, 1]` | From `2, 5, 13` obtain `1, 3`. Recombine the two factors. | `[6, -5, 1]` |
| `[0, 1]` | The product still annihilates the sequence, but the doubling component has vanished. | `[-3, 1]` by direct search |

Use `count=3` and `fit_budget=4` for the first row. Direct fitting alone leaves that question open. For the second row, use `count=8` and `fit_budget=5`. Save the second handoff and repeat the altered question. The planner tries direct search first. A recorded miss changes the order of the search. Every accepted law still needs a minimality check on the supplied initial state. Use `compare` to measure the direct control on the same target.

## Replay the research result

The [external Rust consumer](../verification/mathematical_consumer.rs) follows one documented chain in the [ten-generation study](../research/accumulation/README.md). Each row uses a different system. The replay compares the recovered law with the archived answer and checks minimality against the supplied matrix, output and initial state.

| Input | What carries over | Result |
| --- | --- | --- |
| [Generation 7](../research/accumulation/bank/data/07.json) · `9816f2782ce5ba026f3d4dcc` | An observable reduction from the first model | Discover a degree-12 law. Save it and revalidate it on reload. |
| [Generation 8](../research/accumulation/bank/data/08.json) · `9cdeeeb393ddcdd0a48b70b8` | The degree-12 law as a filter | Fit `[-1, 0, 1]` to the residual. Convolution gives a degree-14 law. |
| [Held-out system](../research/accumulation/bank/data/final.json) · `4439d495135cd7110e23d0fb` | Only the even powers from 0 to 14 | Fit new coefficients, prove the result and reject a changed constant term. |

The [replay script](../verification/replay_mathematical_companions.py) separately checks all 50 **supplied** final-bank laws and their minimality. It changes the constant term of each and requires all 50 altered laws to fail. For the original search scores, see [discovery versus replay](PERFORMANCE.md#discovery-versus-replay). The [package rehearsal](RUST_CRATE_PREPARATION.md) compiles the three-system consumer against the staged archives.
