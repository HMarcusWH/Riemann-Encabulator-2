# Learn a recurrence and reuse it on another problem

This example uses three optional Rust libraries from the 2.0.0-alpha.2 candidate. The first problem produces a law for powers of two. Saving that law lets the second problem isolate powers of three inside a sum. The last step checks the combined law against the second problem's original matrix.

| Library | Input | Result |
| --- | --- | --- |
| [Discovery](../companions/discovery/rust/README.md) | One integer matrix and one output row | A minimal linear representation of that output for every initial state |
| [Theorems](../companions/theorems/README.md) | Samples or a supplied linear model | A conjecture from a prefix, or an exact check of a law on one orbit |
| [Accumulation](../companions/accumulation/README.md) | A source identifier, monic coefficients and a caller-supplied verifier | A reusable law, a filter, a set of powers or a versioned snapshot |

All three use the Rust standard library, checked `i128` arithmetic and no third-party dependencies. The finite core remains independently installable. The candidate includes bounded versions of the methods from [observable discovery](../research/autonomous/README.md), [conjecture generation](../research/theorems/README.md) and [mathematical reuse](../research/accumulation/README.md). The broader research programs, Python orchestration, Lean developments and data stay in the repository.

## Run the example

From a checkout, run the following command with Python 3.12 and Rust 1.85.1 installed. It exercises the three libraries in debug and release mode, compiles the example below in a temporary directory, and replays the historical cases offline.

```sh
python3 -B verification/replay_mathematical_companions.py
```

To use a separate Rust 2021 application, place it next to the checkout and add these entries to its Cargo manifest. The hyphenated package names and the import names are different.

```toml
[dependencies]
riemann-encabulator-2-discovery = { path = "../Riemann-Encabulator-2/companions/discovery/rust", version = "=2.0.0-alpha.2" }
riemann-encabulator-2-theorems = { path = "../Riemann-Encabulator-2/companions/theorems", version = "=2.0.0-alpha.2" }
riemann-encabulator-2-accumulation = { path = "../Riemann-Encabulator-2/companions/accumulation", version = "=2.0.0-alpha.2" }
```

Save the following as `src/main.rs`. Run `cargo run -- laws.bin` twice from the same directory. The first run creates a snapshot. Later runs read the existing file and check every record against the source model before using it. The application chooses the file and performs all writes.

```rust
use riemann_encabulator_accumulation::{convolve, filter, Memory, MAX_SNAPSHOT_BYTES};
use riemann_encabulator_discovery::{discover, samples};
use riemann_encabulator_theorems::{conjecture, verify_minimal};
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
    let remaining = filter(&y, known)?;
    assert_eq!(remaining, [1, 3, 9, 27, 81]);
    let other = conjecture(&remaining, 1)?.ok_or("no linear fit")?;
    let combined = convolve(known, &other)?;
    assert_eq!(combined, [6, -5, 1]);
    assert!(verify_minimal(&second, &[1, 1], &[1, 1], &combined)?);
    println!("Verified {combined:?}");
    Ok(())
}
```

Both runs print `Verified [6, -5, 1]`. In ascending powers of the shift, this means
\(6y_k-5y_{k+1}+y_{k+2}=0\). For the supplied model \(y_k=2^k+3^k\), applying the first filter removes \(2^k\). Multiplying the two filter polynomials restores the recurrence for the original sequence.

## What counts as evidence

A prefix can fit a false law. For \(y_k=cA^kx\), the theorem checker computes \(v=p(A)x\) and checks \(cA^kv=0\) for the first \(n\) shifts in dimension \(n\). Cayley–Hamilton extends those zeros to every later shift. `verify_minimal` additionally checks the rank needed to exclude shorter recurrences on that orbit. The discovery crate checks a stronger condition for a fixed output and **all** initial states. These orders can differ.

The snapshot stores identifiers and coefficients. Keep the corresponding models independently and reject unknown identifiers. Check each restored law and every newly proposed law before admitting it. A snapshot can omit records and provides no authentication or rollback protection. The format does not store executable code. Multiple writers need application-level coordination.

A shared workflow supports matrices of dimension at most 64, at most 4,096 samples, and positive-order monic laws through order 64. Discovery alone accepts dimensions through 128. The zero observable can have order zero, which is not an admissible reusable filter. Overflow leaves the answer unresolved. See each library's limits before choosing a representation.

## Replay the research result

The [consumer](../verification/mathematical_consumer.rs) uses three frozen systems from [the ten-generation study](../research/accumulation/README.md). It checks generated samples against the recorded prefixes, derives a degree-12 filter at generation seven, reloads it and fits a degree-two law on the filtered generation-eight samples. Convolution reconstructs the degree-14 law. The consumer transfers its nonzero powers and fits new coefficients on the held-out system. It checks all three results against their original models and rejects a changed coefficient.

The [replay script](../verification/replay_mathematical_companions.py) also checks the 50 supplied final-bank reference laws and their minimality. This is certificate replay. It does not measure how many laws a solver discovers unaided. The historical ten-generation benchmarks describe the research implementation. The [package rehearsal](RUST_CRATE_PREPARATION.md) compiles the three-system example against the actual staged archives.
