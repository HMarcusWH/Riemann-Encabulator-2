# Getting started

> **Release candidate.** Use the [Alpha 13 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/ALPHA13.md#select-the-source) for testing. The registry and download commands apply after [publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha13-release-evidence). [Alpha 12](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#published-downloads) remains available.

**[Rust 2.0.0-alpha.13 and MCP 0.11.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13)** · [Downloads and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#published-downloads) · [Release checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha13-release-evidence)

[Install from crates.io](#install-from-cratesio) or [build from a local checkout](#install-from-a-local-checkout).

For the [Rust 2.0.0-alpha.10 release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.10) and MCP 0.8.0, use the [earlier installation guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/v2.0.0-alpha.10/docs/GETTING_STARTED.md) and [release record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha10-release-evidence).

| Goal | Start here | Expected result |
| --- | --- | --- |
| Inspect a case without building Rust | [Replay three claims](#replay-a-case-from-current-source) | One established and two conditional |
| Find one witness for several equations | [Check a composed answer](#check-a-composed-answer) | The same vector works in both panels |
| Compress a filtered complex over the integers | [Run the integral example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/INTEGRAL-COMPRESSION.md#run-and-replay) | One pair cancels and the order-two obstruction survives |
| Reduce interacting periods | [Compare a completion with a direct sum](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/SOLVER_COMPOSITION.md#compare-three-integral-questions) | The same inverse works on the completion and fails to preserve finite support |
| Transfer a method to another researcher | [Run the installed demo](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/AGENT_EXAMPLES.md#continue-a-research-campaign) | An independently replayed law and a shorter law on the changed model |
| Calculate with fractions using the alpha.13 core | [Build a local application](#install-from-a-local-checkout) | `5/6` |
| Run the rank solver or proof verifier | [Install a command](#install-a-command) | `999900` or the two filter rules |
| Check the alpha.13 package set | [Select the source revision](#install-from-a-local-checkout) | Twelve manifests and lockfiles validate |
| Learn, store and check a recurrence | [Replay the three Rust companions](#run-the-recurrence-demonstration) | `Debug and release passed` |
| Try a new sequence with a supplied model | [Run the screened worker](#try-a-new-model) | `verified` is true for the doubling law |
| Pin a Rust application to a tag | [Use a Git dependency](#install-from-a-pinned-git-dependency) | The application locks the exact commit |

## Replay a case from current source

Use Git, Python 3.12 and a POSIX shell in a fresh directory. This example runs with the Python standard library. The commands select the alpha.13 release. With an existing release checkout start at `git rev-parse HEAD`. Keep the revision with your results.

```sh
git clone --branch main https://github.com/HMarcusWH/Riemann-Encabulator-2.git
git -C Riemann-Encabulator-2 fetch origin 9f10857a158088fe0bf6ec92f1fdf58dbdb9749c
git -C Riemann-Encabulator-2 checkout --detach 9f10857a158088fe0bf6ec92f1fdf58dbdb9749c
cd Riemann-Encabulator-2
git rev-parse HEAD
d=qa/integration/tensor-transfer
case_dir=$(mktemp -d)/case
python3 -IB companions/discovery/research_case.py pack --plan "$d/plan.json" --out "$case_dir"
python3 -IB companions/discovery/research_case.py check --case "$case_dir" --expect "$d/expected.json"
```

Read the second report alongside the [three problems](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/tensor-transfer.md#run-the-three-cases). `lifts` establishes a common choice. `gain` depends on an upper bound and `flags` depends on the given geometric identifications. The report lists both under `conditional`.

The [expected file](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/qa/integration/tensor-transfer/expected.json) fixes the goals and allowed assumptions. It asks for replay only, so all three objectives are `unspecified`. To require a particular outcome, [write an objective](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/discovery/CASES.md#decide-what-the-calculation-must-establish) before searching and use `check --require-objectives`. Try the [signed reconstruction](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/b8f62b8da511d9404dcdd9f0f69584643a788719/docs/RESEARCH_METHODS.md#does-the-evidence-answer-the-question) to see the same evidence pass one request and leave another unmet. The [installed example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/AGENT_EXAMPLES.md#continue-a-research-campaign) checks minimality.

For a local client, choose a [server installation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#install-from-source) and use `encabulator-mcp --check-available` to test the tools on this machine. Its `profile` report separates advertised, Python base and available counts.

## Check a composed answer

The [alpha.13 solver](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SOLVER.md) can ask whether one vector satisfies two panels. Here the equations are $u+v=1$ and $v=1$. The first panel alone admits $(1,0)$. Only $(0,1)$ works for both.

Use the [full installation from the alpha.13 checkout](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/mcp/README.md#install-from-source) on Linux or WSL2. Run these commands from that same checkout. They keep the question from the repository, ask the installed server for a proof and replay it through a separate checker with no solver argument.

```sh
set -eu
mcp=./.mcp-local/venv/bin/encabulator-mcp
work=$(mktemp -d)
cp companions/solver/examples/composition.json "$work/request.json"
"$mcp" --profile solver-composition --check-available
"$mcp" --profile solver-composition --example composition_solve > "$work/run.json"
python3 -IB - "$work" <<'PY'
from pathlib import Path
import json, sys
work = Path(sys.argv[1])
run = json.loads((work / "run.json").read_text())
result = run["result"]
if run["arguments"]["request"] != json.loads((work / "request.json").read_text()):
    raise SystemExit("Installed example differs from the original question")
if result["status"] != "checked" or result["delivery"]["status"] != "inline":
    raise SystemExit("Inspect the run for missing obligations or offline delivery")
(work / "proof.json").write_text(json.dumps(result["proof"]))
PY
python3 -IB companions/discovery/composition.py check \
  --request "$work/request.json" --proof "$work/proof.json"
```

Expect `status="verified"`, `rule="same_coefficients_v1"` and `objective_met=true`. The [composition guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/SOLVER_COMPOSITION.md) explains how to require a specific inference and handle an open search. For an MCP client, choose the [solver profile and replay action](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/END_TO_END.md#check-a-solver-connection) for your task. Start the remaining Rust examples in a fresh parent directory.

## Prerequisites

- Install [rustup](https://rustup.rs/) and a host linker. For the Windows MSVC target, install the Visual Studio C++ build tools. On macOS, install the Xcode Command Line Tools. On Linux, install the distribution's C toolchain. The core supports Rust 1.85 and the examples use the pinned Rust 1.100.1 toolchain.
- Install Git for a source dependency. Use Bash or PowerShell. The initial toolchain and source downloads need network access.
- The Rust core has zero external Rust dependencies. To construct portable proofs or test an installed Python SDK, see the separate proof and packaging prerequisites in the [end-to-end guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/END_TO_END.md).

## Install from crates.io

Install [`2.0.0-alpha.13`](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.13). The [release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md) tracks package availability. Start with the [core quick start](../README.md#quick-start) to create a consumer application, generate its lockfile and fetch the dependency once online. Use this entry in the existing `[dependencies]` table in `Cargo.toml`.

```toml
riemann-encabulator-2 = "=2.0.0-alpha.13"
```

The Rust import uses `riemann_encabulator`. The [package map](API.md#rust-packages-and-entry-points) gives the other eleven package names, imports, environments and examples. A dependency on the core pulls in none of the other packages.

For an application on an earlier alpha, keep a copy of the old lockfile. Change direct pins together, resolve the new lockfile and check `cargo +1.100.1 tree --locked -d`. Rebuild any pinned verifier and compare its identity before accepting new receipts. [Upgrade notes](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#upgrading-a-rust-application)

## Install a command

To run these commands now, start in the checkout root and choose either example.

```sh
cargo +1.100.1 run --locked --manifest-path companions/analytic-core/Cargo.toml -- hidden-rank 1000000000 100 100 100 1/100
cargo +1.100.1 run --locked --manifest-path companions/proof-verifier/Cargo.toml -- optimum-policy
```

The [alpha.13 analytic core](https://crates.io/crates/riemann-encabulator-2-analytic-core/2.0.0-alpha.13) and [alpha.13 proof verifier](https://crates.io/crates/riemann-encabulator-2-proof-verifier/2.0.0-alpha.13) install separately. With Rust 1.100.1 installed and Cargo's binary directory on your path, choose the command you need. The first download needs network access.

```sh
cargo +1.100.1 install --locked --version "=2.0.0-alpha.13" riemann-encabulator-2-analytic-core
analytic-core hidden-rank 1000000000 100 100 100 1/100
```

Expect `999900`. The solver receives aggregate constraints. See the [rank example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/DISCOVERY_EXAMPLES.md#minimum-rank-in-a-billion-dimensions) for the assumptions.

```sh
cargo +1.100.1 install --locked --version "=2.0.0-alpha.13" riemann-encabulator-2-proof-verifier
encabulator-proof-verifier optimum-policy
```

This prints the rules `positiveRealFilterProblem` and `positiveRealFilterOptimum` as a policy. `encabulator-proof-verifier linear-policy` prints [policy version 2](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/RULES.md#linear-policy-version-2), which accepts closed linear certificates with up to 1,024 variables. To check a result, also supply a proof and an independently retained goal. [Walk through a proof and a rejection](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof)

## Your first program

The first calculation constructs `Rational::new(1, 2)?` and `Rational::new(1, 3)?`, then uses `checked_add` to obtain the reduced fraction `5/6`. Its `main` returns `Result<(), Error>` so the `?` operator propagates a domain or overflow error to the caller. [Complete program](../README.md#your-first-exact-calculation)

## Install from a local checkout

Start in an empty parent directory. Clone the release below or use an existing alpha.13 checkout. The example pins the release commit. Record the selected commit. Use Python 3.12 for the inventory check. On Windows, use `python` in place of `python3` if necessary.

```sh
rustup toolchain install 1.100.1 --profile minimal
git clone --branch main https://github.com/HMarcusWH/Riemann-Encabulator-2.git
git -C Riemann-Encabulator-2 fetch origin 9f10857a158088fe0bf6ec92f1fdf58dbdb9749c
git -C Riemann-Encabulator-2 checkout --detach 9f10857a158088fe0bf6ec92f1fdf58dbdb9749c
```

Select the alpha.13 tag if you want the exact release revision. Skip these two commands to use the current checkout.

```sh
git -C Riemann-Encabulator-2 fetch origin tag v2.0.0-alpha.13
git -C Riemann-Encabulator-2 checkout --detach v2.0.0-alpha.13
```

For either source, record the commit and tree, then check the package inventory.

```sh
git -C Riemann-Encabulator-2 rev-parse HEAD 'HEAD^{tree}'
python3 -B Riemann-Encabulator-2/verification/replay_profile_packages.py --check-manifest
```

Record both identifiers for the [release checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/ALPHA13_RELEASE_CHECKLIST.md). Expect `Validated 12 release manifests and locks at 2.0.0-alpha.13`. This checks package identity and order. The repository has separate Cargo manifests, so building at the root builds only the finite core.

To check out a commit without a tag, fetch it by its full SHA and check it out with `--detach`. Replace `tag v2.0.0-alpha.13` in the fetch command and `v2.0.0-alpha.13` in the checkout command with that SHA. The [historical comparisons](PERFORMANCE.md#recurrence-solvers-on-matched-inputs) give their own revision pins. To try the [four native additions](API.md#native-research-apis-in-alpha8), run these commands from the parent directory. The arbitrary-precision profile and verifier need a first download of their locked dependencies.

```sh
cargo +1.100.1 test --locked --manifest-path Riemann-Encabulator-2/profiles/finite-combinatorics/Cargo.toml
cargo +1.100.1 test --locked --manifest-path Riemann-Encabulator-2/profiles/arbitrary-precision/Cargo.toml
cargo +1.100.1 test --locked --manifest-path Riemann-Encabulator-2/companions/theorems/Cargo.toml
cargo +1.100.1 run --locked --quiet --manifest-path Riemann-Encabulator-2/companions/proof-verifier/Cargo.toml -- optimum-policy
```

The final command prints a policy with exactly the problem and optimum rules. Save it separately from the proof. [How to replay a filter certificate](API.md#checking-a-portable-proof-in-rust)

**For recurrence reuse**, continue directly to the [demonstration](#run-the-recurrence-demonstration). **For the core**, stay in the parent directory and create a sibling application.

```sh
cargo +1.100.1 new encabulator-path-demo --edition 2021 --bin
cd encabulator-path-demo
```

Keep the commit and tree printed by Git with your application's lockfile. Cargo reads a path dependency directly from disk, including uncommitted changes. To reproduce a result, use a clean checkout at the recorded commit. Add this line to the existing `[dependencies]` table in `encabulator-path-demo/Cargo.toml`.

```toml
riemann-encabulator-2 = { path = "../Riemann-Encabulator-2", version = "=2.0.0-alpha.13" }
```

Replace `src/main.rs` with the [first-calculation example](../README.md#your-first-exact-calculation). Run these commands from the application directory.

```sh
cargo +1.100.1 generate-lockfile --offline
cargo +1.100.1 run --offline --locked
```

Expect `5/6`. For an existing application, set the path relative to its manifest and cache its other dependencies before going offline. To continue with [proof construction and independent replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof), run `cd ../Riemann-Encabulator-2` from the demo directory.

## Run the recurrence demonstration

From the parent directory used above, enter the checkout. If you are in the path demo's directory, use `cd ../Riemann-Encabulator-2` for the first command. The replay script builds all three companion libraries, checks the saved law after reloading it and reruns the research examples with the original inputs. It uses only Python 3.12, Rust 1.100.1 and a host linker.

```sh
cd Riemann-Encabulator-2
python3 -B verification/replay_mathematical_companions.py
```

Look for `Debug and release passed` on the final line. To build the [standalone application](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/MATHEMATICAL_COMPANIONS.md#build-your-own-rust-application) yourself, return to the parent directory. That application writes `laws.bin` in your chosen directory and prints `Verified [6, -5, 1]`. The automatic replay uses a temporary directory instead.

## Try a new model

The [screened search example](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/RESEARCH_METHODS.md#run-a-checked-model) uses the source worker with Python, SymPy and Rust. It supplies 32 terms, an integer transition matrix, an initial state and an output row. The worker proposes a recurrence and the checker tests it against the model. For the powers of two, expect `[-2, 1]` and a successful verification.

The Rust accumulation crate stores laws under a verifier you supply. The search policy lives separately in the checkout. If your coefficients vary with the index or your claim must hold across every starting state, [compare solvers](PERFORMANCE.md#recurrence-solvers-on-matched-inputs) before choosing an API.

## Run the supplied examples

Run any of these commands from the **library repository root** with Rust 1.100.1 installed. Each example checks its result before printing it.

| Example | What to look for |
| --- | --- |
| [Exact fractions](../examples/rational_arithmetic.rs) | Reduce `2/4`, add `1/3` and obtain `5/6`. Division by zero returns `InvalidDomain`. |
| [Matrix product](../examples/matrix_algebra.rs) | Read the four entries `4, 6, 10, 12` in row order from the caller's output buffer. |
| [Positive definiteness](../examples/matrix_certification.rs) | The supplied factor and shift `3` give zero residual, so the checker prints `Certified`. |
| [Interpolation](../examples/polynomial_interpolation.rs) | Recover $1-2x+3x^2$ from three samples and verify the polynomial at each node. |
| [Finite tree](../examples/finite_tree.rs) | Evaluate a fork with leaf values `1` and `3` and obtain `2` at the root. |

```sh
cargo +1.100.1 run --offline --locked --example rational_arithmetic
cargo +1.100.1 run --offline --locked --example matrix_algebra
cargo +1.100.1 run --offline --locked --example matrix_certification
cargo +1.100.1 run --offline --locked --example polynomial_interpolation
cargo +1.100.1 run --offline --locked --example finite_tree
cargo +1.100.1 test --offline --locked
cargo +1.100.1 doc --offline --locked --no-deps
```

Open `target/doc/riemann_encabulator/index.html` for the generated Rust API. The [cookbook](COOKBOOK.md) includes complete programs for more operations. Copy a recipe's Rust block into the consumer's `src/main.rs` and run the consumer again. The text block following the recipe gives the expected stdout.

## Install from a pinned Git dependency

To pin the release tag, create the [quick start](../README.md#quick-start) application and replace the registry line with this dependency.

```toml
riemann-encabulator-2 = { git = "https://github.com/HMarcusWH/Riemann-Encabulator-2.git", tag = "v2.0.0-alpha.13", version = "=2.0.0-alpha.13" }
```

```sh
cargo +1.100.1 generate-lockfile
cargo +1.100.1 fetch --locked
cargo +1.100.1 run --offline --locked
```

Keep the consumer lockfile. A Git dependency selects the core library. For the research drivers, use the [full checkout](#install-from-a-local-checkout).

## Working with earlier releases

For the [alpha.8 release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.8), use `=2.0.0-alpha.8` and [its installation guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d15cdbbce5b474e285eb5f0fe380209eb1d5a9a4/docs/GETTING_STARTED.md). Its default verifier has 28 rules. The alpha.9 verifier adds `negativeGramCoordinate`.

To reproduce the [alpha.7 release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.7), pin the packages to `=2.0.0-alpha.7` and use the matching verifier from [its source revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994). It lacks the [alpha.8 additions](API.md#added-in-alpha8).

To reproduce the [alpha.5 release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.5), pin the packages to `=2.0.0-alpha.5` and use the matching verifier from [its source revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/0887421903128b3a03965522a1a6e8b303800f9d).

To reproduce the [alpha.4 release](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/b2b979a2404fc66a3c281906887bddf491bec16a), use `rev = "b2b979a2404fc66a3c281906887bddf491bec16a"` with `version = "=2.0.0-alpha.4"` instead of the alpha.13 tag and version.

To reproduce [alpha.3](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.3), pin the relevant packages to `=2.0.0-alpha.3` and use the matching lockfile. Its verifier predates both filter policies. Keep the executable and its source digest with historical receipts.

For the [alpha.1 release source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/488b503371d1d573824d6c4b9493afd468dec7fa), use `rev = "488b503371d1d573824d6c4b9493afd468dec7fa"` and `version = "=2.0.0-alpha.1"` together in the Git dependency. The [December 3 rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c365160c54b386d087f5acb4d24cabfd735ed352/docs/END_TO_END.md#appendix-reproduce-the-december-3-rehearsal) used an older package name.

Use separate dependency keys to import the predecessor and successor together. Cargo exposes those keys as Rust crate names.

```toml
[dependencies]
encabulator_v1 = { package = "riemann-encabulator", version = "=1.0.0-rc.1" }
encabulator_v2 = { package = "riemann-encabulator-2", version = "=2.0.0-alpha.13" }
```

For example, use `encabulator_v1::rational::Rational` and `encabulator_v2::rational::Rational` to distinguish the two types in the same source file.

## Troubleshooting

| Symptom or result | What to check |
| --- | --- |
| The manifest lists nine packages or the recurrence script is missing | Check `git rev-parse HEAD`. [Select the twelve-package revision](#install-from-a-local-checkout) in a fresh directory. |
| A recurrence fits the samples but fails verification | Check the supplied model, output row, initial state and coefficient order. A finite fit can predict the next term incorrectly. [Solver comparison](PERFORMANCE.md#recurrence-solvers-on-matched-inputs) |
| A stored law fails on reload | Keep the rejected file and check the source identifier, model and coefficients against the original. [Snapshot limits](API.md#working-with-recurrences) |
| Cargo cannot find the package | Check the package name and exact prerelease version on crates.io. For a checkout, use a [local path](#install-from-a-local-checkout). |
| Native linker or compiler missing | Install the host build tools appropriate to your Rust target. |
| Checkout or lockfile points to another revision | Compare the local Git commit or resolved Git source with the intended commit. |
| Offline acquisition fails | Fetch the Git source and any other dependencies online, and install the required Rust toolchain. |
| Lockfile missing or stale | Generate a lockfile for a new consumer. For an existing application, review the required manifest and lockfile updates before running with `--locked`. |
| Import fails | The successor package is `riemann-encabulator-2` and its library target is `riemann_encabulator`. A dependency alias overrides the Rust import name. |
| `Error::DimensionMismatch` | Check shapes, slice lengths and required output and scratch lengths. |
| `Error::InvalidDomain` | Check the operation's premises, such as a positive denominator, distinct nodes or a nonzero witness. |
| `Error::Overflow` | A required value, conversion or shape exceeded the representation. Discard output as directed by the operation's resource contract. |
| `Ok(Verdict::Inconclusive)` | The supplied witness leaves the stated claim unresolved. |
| `Ok(false)` | The checked predicate is false for the given data. Consult its documented semantics before drawing a wider conclusion. |
| Consumer allocation fails | The application owns the storage. Check the required element counts and available memory. |

Continue with [arithmetic and intervals](guide/01-arithmetic-and-intervals.md) or choose a problem from the [cookbook](COOKBOOK.md). For size calculations, partially written outputs and error interpretation, use [errors and resources](guide/08-errors-and-resources.md).
