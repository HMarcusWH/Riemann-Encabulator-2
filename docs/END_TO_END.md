# Build the core and replay an exact proof

> **Release candidate.** Use the [Alpha 13 checkout](ALPHA13.md#select-the-source) for testing. The registry and download commands apply after [publication](RELEASE_STATUS.md#alpha13-release-evidence). [Alpha 12](RELEASE_STATUS.md#published-downloads) remains available.

**[Rust 2.0.0-alpha.13 and MCP 0.11.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13)** · [Downloads and checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#published-downloads) · [Release checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md#alpha13-release-evidence)

Start from an empty directory for the walkthrough. The first example checks a fraction. The next one changes the goal under an otherwise identical proof so you can see exactly what the verifier accepts. Keep the same shell open for steps 2 and 3.

For a Rust application, start with the [local alpha.13 examples](GETTING_STARTED.md#install-from-a-local-checkout). The numbered walkthrough builds the [matching source](#select-the-twelve-package-revision) for the proof tools and SDK. Use a separate current checkout for the [recurrence planner and case handoff](#move-and-replay-a-recurrence-case). The [recurrence example](#reuse-a-recurrence-in-another-problem) needs neither Node nor the Python SDK.

| What you want to check | Expected result |
| --- | --- |
| [Connect to the MCP server](#check-the-mcp-installation) | Run the installed self-test, call a solver over stdio or HTTP and reject an altered goal. |
| [Check a solver connection](#check-a-solver-connection) | Detect available actions, solve a joint problem and replay with the native producer disabled. |
| [Move and replay a recurrence case](#move-and-replay-a-recurrence-case) | Recover a shorter law after the starting state changes. |
| [Replay the research kits](#replay-the-research-kits) | In a current source checkout, check four studies with standard Python or six with numerical dependencies. |
| [1. Build the Rust core](#1-check-out-the-release-and-build-the-core) | The exact sum of `1/2` and `1/3` is `5/6`. |
| [2. Prove a constrained minimum](#2-construct-and-independently-replay-a-proof) | The same proof passes for `-9/2` and fails for `-4`. |
| [3. Test the delivered packages](#3-test-the-checkout-and-extracted-packages) | The installed Python SDK invokes the verifier built from the Cargo archive and reproduces both decisions. |
| [Reuse a recurrence in another problem](#reuse-a-recurrence-in-another-problem) | The application checks each proposed recurrence against its own linear model. |
| [Compare recurrence solvers](#compare-recurrence-solvers) | Test the next unseen term and see how a change of initial state can reveal a hidden mode. |
| [Apply the method to research](#check-a-research-calculation) | Zeta-23 uses separately supplied goals to check 88 exact linear programs. |
| [4. Review the release evidence](#4-determine-what-qualifies-for-release) | The reviewer can identify the exact source, scope and archives covered by a run. |

The [December 3 rehearsal](#appendix-reproduce-the-december-3-rehearsal) used an older package name and has its own checkout instructions.

## Check the MCP installation

Build the MCP server and native helpers from the same commit. For the workflows below, use [MCP 0.11.0](ALPHA13.md) from this checkout. Archived MCP 0.9.0 runs require the [alpha.11 tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.11). The [alpha.9 tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.9) reproduces the older MCP 0.7.0 inventory. [Install for your operating system](../companions/mcp/README.md#install-from-source), then [load one generated configuration](../companions/mcp/README.md#connect-a-client). The base installation needs Python 3.11+ and downloads its dependencies on first use.

1. Run `python3 -I companions/mcp/install.py --full` on Linux or WSL2. If you already installed it, run `./.mcp-local/venv/bin/encabulator-mcp --check-full`. Expect all listed examples to pass, including native replay, Lean and research. The optional base install checks four examples. Use `--check-available` to test every locally available tool.
2. Run `first_calculation` through the client with the default `full` profile. Other profiles use different starter examples. Check the tool calls for `5/6` and sites `[-11,-9,9,11]`.
3. [Discover and check the recurrence](../companions/mcp/README.md#try-a-mathematical-workflow). Expect rejection after changing a coefficient.
4. Keep the proof fixed and change its goal from matrix `[["1"]]` to `[["2"]]`. Expect `rejected`. The two matrices are both positive definite. The checker detects that the supplied proof belongs to the first one.
5. Follow the [full engine checks](../companions/mcp/README.md#exercise-the-full-installation) to test contract coverage, a proof domain, a fresh Lean proof and the six-kit replay.

The [base client test](../companions/mcp/tests/installed_client.py) replays the first calculations and changed goal. For the full installation, run `python3 -IB companions/mcp/tests/full_client.py --dest .mcp-local` from the checkout root. It checks the generated configurations, compares the order-3 and order-4 laws for two observations of the same matrix, verifies them in Rust and Lean, and checks rejection of an invalid transfer. [Reproduce the installation tests](../companions/mcp/README.md#reproduce-the-installation-tests) to check both transports and optional runtimes. Continue in a separate directory for the Rust walkthrough.

## Check a solver connection

For the [complete profile and solver replay](ALPHA13_RELEASE_CHECKLIST.md#review-the-installed-clients), test the full and base wheels separately. The base install can check an existing computational proof even if `composition_solve` appears under `unavailable`. Inspect `engine_status` with `{"guide":"composition_solve"}` in the `solver-composition` profile. Use `actions.check` for the installed checker and `request_actions` for the guide's specific example.

For a single-goal retry, request `{"guide":"solver:auto_chain_exact"}`. Send the returned arguments unchanged to `goal_plan` and `goal_solve`. The example uses two attempts. Repeat with `limits.max_attempts=1` to observe the open result. Keep the original goal and objective for independent replay.

Run the [joint-vector example](GETTING_STARTED.md#check-a-composed-answer) first to test the installation independently of client configuration. For stdio append `--profile solver-composition` to the server arguments. For local Streamable HTTP add the same option to the [listener command](../companions/mcp/README.md#streamable-http-on-the-same-machine). Restart the connection and inspect `engine_status` in that session. The active profile determines which tools, resources and examples a client can see.

Read `encabulator://guide` or call `engine_status` with `{"guide":"start"}` for a list of workflows. Clients that only support tools can pass `{"guide":"composition:integral_schur"}` to `engine_status`. Use the returned `arguments` as the template for `composition_plan`. Clients that support prompts can run `compress_integral`. The example uses its own success criterion. Set the objective for a new question before calling a constructor.

| Question | Profile and arguments | Independent review |
| --- | --- | --- |
| Can the same variable be both 1 and 0? | In `solver`, `solver-composition` or `full`, pass the top-level fields of `encabulator://examples/goal_plan` to `goal_plan` and `goal_solve`. | [Case replay](../companions/discovery/CASES.md#replay-through-mcp) checks the finite obstruction. A decision succeeds even when the answer is negative. |
| Can two panels use the same coefficient vector? | In `solver-composition`, pass the complete arguments from `encabulator://examples/composition_plan` to `composition_plan` and `composition_solve`. | Keep the nested `request` independently. The [joint proof](SOLVER_COMPOSITION.md#one-witness-for-two-panels) must use the same coordinates on both panels. |
| Does compression change the stable page? | [Replay the compressed tower](ALPHA12.md#check-a-compressed-tower) in `full`, `solver` or `solver-composition`. Both schedules stabilize on page 4. |
| Does cancelling an integral pair lose torsion? | In `solver-composition`, read `examples.integral_schur` from `encabulator://composition/v1`. Supply it as the `request` argument to both composition calls. | Inspect `verification.conclusion`. The [example](INTEGRAL-COMPRESSION.md) cancels one pair and preserves a negative image-membership result. |

For a composition, read `tools.composition_solve.actions` from `encabulator://capabilities`. An installation with `check=true` can review a computational proof even if `solve=false`. Submit the retained `request`, `action="check"` and the entire `proof` returned by the producer. The checker returns the verification object directly. Compare its request digest, rule, scope, assumptions and conclusion to the original question. A report of `status="verified"` can have `objective_met=false`.

To compare a completion with a direct sum use the `compare_assemblies` prompt or call `engine_status` with `{"guide":"composition:causal_complex"}`. Plan, solve and check the returned example. Then change `objects.subject.assembly` to `"direct_sum"` in a new request and repeat. The selected inverse no longer preserves finite support. The projection onto twice the shift still proves incompleteness. Inspect `projected_target` and leave the original `convergence` null. To see the remaining `unknown` case, set `objects.subject.bands[1][1][0]` to `"0"` on that sum and repeat. The [integral examples](SOLVER_COMPOSITION.md#compare-three-integral-questions) include two further controls available through `composition:presented_map` and `composition:integral_tower`.

If the profile advertises the tool but construction is unavailable, check the installed native backend and registry versions. A missing backend or an exhausted budget leaves the mathematics undecided. For `delivery.status="offline"` use the [file workflow](SOLVER_COMPOSITION.md#run-it-offline) with the full proof. If the original objective requires formal evidence, retain that requirement and use the [offline Lean commands](LEAN_CHECKS.md#filtered-complexes-and-convergence).

## Move and replay a recurrence case

From the same current checkout with the full installation, run the [handoff demonstration](../companions/mcp/tests/continuity_demo.py). To replay in a separate base installation, append `--reviewer /path/to/venv/bin/python`.

```sh
./.mcp-local/venv/bin/python -IB companions/mcp/tests/continuity_demo.py
```

The script fixes the goal before searching. A saved doubling rule helps where the direct fit stays open (`planner_only`). The reviewer checks the moved case after the original response is removed. Look for `moved_case.complete` equal to `true`. With the new starting state the old product law is `nonminimal`. The direct fit recovers `["-3","1"]` and a repeat reports `prior_miss_on_same_input`. To try your own model, follow the [planner example](../companions/mcp/PLANNER.md) and [case handoff](../companions/discovery/CASES.md#hand-off-a-case-and-the-next-experiment).

## Replay the research kits

Alpha.7 and later include these studies. Alpha.6 and earlier do not. Start in the root of the checkout containing [these studies](../research/kits/README.md). Keep this checkout separate from the release clone in step 1. Use Bash on Linux with Python 3.12 and venv. The first three commands also work without the numerical packages.

```sh
python3 -IB research/kits/overlap/replay.py --rows 15 23 27
python3 -IB research/kits/graphs/replay.py --alphabet 11 5 199 341
python3 -IB research/kits/replay.py --stdlib
tmp=$(mktemp -d)
python3 -m venv "$tmp/env"
"$tmp/env/bin/python" -m pip install --only-binary=:all: -r research/kits/requirements.txt
"$tmp/env/bin/python" -IB research/kits/replay.py --full --out "$tmp/receipt.json"
git rev-parse HEAD
```

Look for four common sites and a failing stack with signed count 23. Remove 199 and rerun the graph query. The two remaining masks work at **every height**. The aggregate runs finish with `4 kits passed` and `6 kits passed`. Dependencies can be installed once, then all six experiments run offline. Preserve the receipt and commit together. For new input, keep the original witnesses and the new counterexample or certificate separately.

The [study protocols](../research/PROTOCOLS.md#follow-up-research-kits) explain what these checks measure. The [registry](../THEOREMS.md#research-kits) separates general arguments from finite evidence. Continue from an empty directory for the release walkthrough.

<a id="1-check-out-the-candidate-and-build-the-core"></a>

## 1. Check out the release and build the core

Use Bash (Git Bash on Windows), Git, rustup and a [host linker](GETTING_STARTED.md#prerequisites). For steps 2 and 3, add Node.js 22 with npm and Python 3.12 with pip and venv. Substitute `python` for `python3` if needed. Cloning, installing toolchains and fetching build dependencies require network access.

```sh
set -e
git clone --branch main https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
git rev-parse HEAD 'HEAD^{tree}'
rustup toolchain install 1.100.1 --profile minimal
```

This first build checks the finite core on `main`. Record the commit and tree printed by Git so the result identifies the source you actually built.

```sh
cargo +1.100.1 build --lib --offline --locked
cargo +1.100.1 run --offline --locked --example rational_arithmetic
```

Expect `1/2 + 1/3 = 5/6`. The [example](../examples/rational_arithmetic.rs) also checks that division by zero returns `Error::InvalidDomain`. The allocation-free `no_std` core has no external dependencies.

### Select the twelve-package revision

For the [alpha.13 release](ALPHA13.md), select this exact revision in the clone above. If you already have this commit checked out, skip both selection blocks.

~~~sh
git fetch origin 9f10857a158088fe0bf6ec92f1fdf58dbdb9749c
git checkout --detach 9f10857a158088fe0bf6ec92f1fdf58dbdb9749c
~~~

You can also select the same commit by tag.

```sh
git fetch origin tag v2.0.0-alpha.13
git checkout --detach v2.0.0-alpha.13
```

Record the commit and tree for the [release checks](ALPHA13_RELEASE_CHECKLIST.md), validate all twelve manifests and repeat the example at that revision.

```sh
git rev-parse HEAD 'HEAD^{tree}'
python3 -B verification/replay_profile_packages.py --check-manifest
cargo +1.100.1 run --offline --locked --example rational_arithmetic
```

Expect `Validated 12 release manifests and locks at 2.0.0-alpha.13` and the same fraction. Keep this checkout for the remaining steps.

**Historical measurements.** The [recurrence comparisons](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/dc1c65393cf2e6f25d27aaace2162cd1d4782001) used `dc1c653`. The [earlier package measurements](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/78742b2311392f5046ca0cc94400d14b13d30992) used `78742b2`. Use each report's full commit in a separate checkout for reproduction.

### Current source checkout

For a separate Rust application in a sibling directory, add this line to its existing `[dependencies]` table. The Rust import is `riemann_encabulator`. [Build the application and generate its lockfile](GETTING_STARTED.md#install-from-a-local-checkout)

```toml
riemann-encabulator-2 = { path = "../Riemann-Encabulator-2", version = "=2.0.0-alpha.13" }
```

## 2. Construct and independently replay a proof

Run these commands from the repository root. Keep the temporary directory and shell variables for [package replay](#3-test-the-checkout-and-extracted-packages), [WASI](#replay-the-same-proof-through-wasi) and the [analytical example](#check-an-analytical-result).

```sh
set -e
work=$(mktemp -d)
printf 'Replay files in %s\n' "$work"
runtime=companions/proof-runtime
manifest=companions/proof-verifier/Cargo.toml
cargo +1.100.1 fetch --locked --manifest-path "$manifest"
cargo +1.100.1 build --release --locked --offline --manifest-path "$manifest" --target-dir "$work/verifier-target"
bin="$work/verifier-target/release/encabulator-proof-verifier"
if [ -f "$bin.exe" ]; then bin="$bin.exe"; fi
```

**Set the goal before planning.** The [input](../companions/proof-runtime/examples/affine-quadratic.input.json) asks for the minimum of `-x²/2 + y² - 4y` subject to `x = 1` and `2x = 2`. Substitution gives `(y - 2)² - 9/2`. This is why the [separate goal](../companions/proof-runtime/examples/affine-quadratic.goal.json) specifies the unique point `(1, 2)` with value `-9/2`. An application should obtain its expected proposition and permitted rules from the caller or reviewer. Copying a statement from a submitted proof would let the producer choose the question.

Save the default policy for this example and review its allowed rules and budgets. Encode both the correct goal and a control that changes only the objective value. The strings preserve exact rational values.

```sh
"$bin" policy > "$work/policy.json"
node --input-type=module - "$work" <<'JS'
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { encodeCanonicalGoal } from './companions/proof-runtime/admission.mjs';
const expected = JSON.parse(readFileSync(
  'companions/proof-runtime/examples/affine-quadratic.goal.json', 'utf8'));
writeFileSync(join(process.argv[2], 'goal.json'), encodeCanonicalGoal(expected));
writeFileSync(join(process.argv[2], 'wrong-goal.json'),
  encodeCanonicalGoal({ ...expected, value: '-4' }));
JS
```

**Construct and verify.** Give the planner just the problem. Inspect the rule graph, then replay the witnesses with the Rust verifier. The independent Python checker recomputes the conclusion with `Fraction` in normal and optimized modes.

```sh
node "$runtime/cli.mjs" plan affine-quadratic \
  "$runtime/examples/affine-quadratic.input.json" > "$work/proof.json"
"$bin" inspect "$work/proof.json" "$work/policy.json" > "$work/inspection.json"
"$bin" verify "$work/proof.json" "$work/goal.json" "$work/policy.json" > "$work/receipt.json"
python3 -B verification/check_proof_v1.py "$work/proof.json" "$work/goal.json" > "$work/python-goal.json"
python3 -B -O verification/check_proof_v1.py "$work/proof.json" "$work/goal.json" > "$work/python-optimized-goal.json"
cmp "$work/goal.json" "$work/python-goal.json"
cmp "$work/goal.json" "$work/python-optimized-goal.json"
```

Both comparisons should succeed silently. Inspection describes the graph in `inspection.json` and can pass even for a false witness. Look for `established` in `receipt.json` alongside the checked statement and identities for the proof, goal, policy, registry and verifier sources. Keep the original three inputs with the receipt. Python checks the mathematics separately. Rust enforces the supplied policy.

**Try the false goal.** Reuse the same proof and policy. Capture each failure so Bash can check that it was the expected rejection.

```sh
rust_status=0
"$bin" verify "$work/proof.json" "$work/wrong-goal.json" "$work/policy.json" \
  > "$work/rejection.json" || rust_status=$?
test "$rust_status" -eq 1
cat "$work/rejection.json"
python_status=0
python3 -B verification/check_proof_v1.py "$work/proof.json" "$work/wrong-goal.json" \
  2> "$work/python-rejection.txt" || python_status=$?
test "$python_status" -eq 1
grep -F 'independently supplied goal differs' "$work/python-rejection.txt"
```

Rust should report `rejected`. Exit 1 alone also covers `invalid_input`, `unsupported` and `resource_limit`. An invocation or file error returns exit 2. A planner that leaves an open obligation has yet to produce a proof. [Rule contracts](../companions/proof-verifier/RULES.md) · [Typed machine interface](../companions/proof-runtime/MACHINE.md)

**Save a complete example for the SDK.** The following command repeats the example in a fresh directory, checks the Rust status and requires both Python modes to reject `-4`. Compare its results with the files you just produced. The package tests also run this example against the verifier built from the extracted archive.

```sh
python3 -B verification/replay_rust_proof_verifier.py --guide-smoke "$bin" --out "$work/example"
cmp "$work/receipt.json" "$work/example/receipt.json"
cmp "$work/rejection.json" "$work/example/rejection.json"
```

For your own proposition, use the [typed expression and target builder](../companions/proof-runtime/domains/typed-target.md). For an implication, follow the [conditional spectral example](../companions/proof-verifier/CONDITIONAL.md). Its receipt records the two lower bounds the proof used. Establish both premises separately before using the positivity claim unconditionally.

## 3. Test the checkout and extracted packages

Start with [step 2](#2-construct-and-independently-replay-a-proof) in this same shell. It creates `$work/example` and fetches the verifier's locked Rust dependencies. Run the tests from a clean checkout. The Python preparation command downloads three hash-pinned build tools. The final replay runs offline.

```sh
: "${work:?Run step 2 in this shell first}"
test -f "$work/example/receipt.json"
cargo +1.100.1 test --offline --locked --all-targets
cargo +1.100.1 test --release --offline --locked --all-targets
cargo +1.100.1 test --offline --locked --doc
(cd companions/proof-runtime && node --test)
python3 -B verification/replay_python_wheel.py prepare --wheelhouse "$work/sdk-build-tools"
ENCABULATOR_VERIFIER_EVIDENCE="$work/native" python3 -B verification/replay_rust_proof_verifier.py \
  --wheelhouse "$work/sdk-build-tools"
```

Look under `$work/native` for the tested artifacts.

| Directory | What the replay checks |
| --- | --- |
| `checkout/` | The verifier built in debug mode from the checkout. |
| `staged/` | The release executable built from the extracted Cargo package, with the original lockfile. |
| `python-sdk/` | The source distribution, wheel built from that archive and `replay.json`. A fresh consumer imports the installed SDK, runs its unit tests and checks closed and conditional results against the staged verifier. |

The [package workflow](../.github/workflows/proof-verifier.yml) exercises Python 3.12 on Linux and Windows and Python 3.10 on Linux. Each successful host report lists its interpreters in `consumerPythons`. Linux also compares [four proof construction routes](../verification/PROOF_CONSTRUCTION_COMPARISON.md).

### Replay the current documentation on Linux

You can run the first check with Node.js 22, npm and Python 3.12 before compiling Rust. The second uses the delivery from step 3 to exercise the verifier README, packed runtime, proof, installed SDK and signed-comb example. Both run offline once the locked dependencies and repository toolchain are available.

```sh
python3 -B verification/replay_documentation_examples.py --runtime
: "${work:?Run steps 2 and 3 first}"
CARGO_NET_OFFLINE=true python3 -B verification/replay_documentation_examples.py --native-delivery "$work/native"
```

### Install and verify the delivered wheel

Use the proof files from [step 2](#2-construct-and-independently-replay-a-proof) and the delivery from step 3. The package check compares the original `LICENSE`, `NOTICE` and four SDK modules with their copies in both archives. The installed SDK supports Python 3.10 and later and invokes the staged Rust executable.

The commands default to the local delivery. For a hosted delivery, set `delivery` to the absolute path of the extracted artifact for the chosen host. Obtain `python-sdk/replay.json` and `staged/artifact.json` from that trusted run. Compare `candidateCommit` with the commit recorded in step 1 before installing.

```sh
: "${work:?Run step 2 in this shell first}"
delivery=${delivery:-"$work/native"}
staged="$delivery/staged/encabulator-proof-verifier"
if [ -f "$staged.exe" ]; then staged="$staged.exe"; fi
node companions/proof-verifier/artifact.mjs "$delivery/staged/artifact.json" "$staged"
if [ ! -x "$staged" ]; then chmod u+x "$staged"; fi
python3 -m venv "$work/consumer"
consumer="$work/consumer/bin/python"
if [ -f "$work/consumer/Scripts/python.exe" ]; then consumer="$work/consumer/Scripts/python.exe"; fi
(
  cd "$work"
  "$consumer" -I - "$delivery/python-sdk" "$staged" <<'PY'
import hashlib, json, subprocess, sys
from pathlib import Path

directory, binary = map(Path, sys.argv[1:])
report = json.loads((directory / 'replay.json').read_bytes())
wheel = directory / report['wheel']
for path, field in ((wheel, 'wheelSha256'), (binary, 'nativeVerifierSha256')):
    if hashlib.sha256(path.read_bytes()).hexdigest() != report[field]:
        raise SystemExit(f'SHA-256 mismatch for {path.name}')
subprocess.run([sys.executable, "-I", "-m", "pip", "install",
                "--no-index", "--no-deps", str(wheel)], check=True)
PY
  "$consumer" -I - "$staged" <<'PY'
import sys
from pathlib import Path
from encabulator_proof import ProofVerifier, VerificationStatus

example = Path('example')
verifier = ProofVerifier(Path(sys.argv[1]))
proof = (example / 'proof.json').read_bytes()
policy = (example / 'policy.json').read_bytes()
for name, expected in [('goal', VerificationStatus.ESTABLISHED),
                       ('wrong-goal', VerificationStatus.REJECTED)]:
    result = verifier.verify(proof, goal=(example / f'{name}.json').read_bytes(), policy=policy)
    if result.status is not expected:
        raise SystemExit(f'{name} returned {result.status.value}')
    print(f'{name}: {result.status.value}')
PY
)
```

The installed SDK prints `goal: established` and `wrong-goal: rejected` after pip completes. The subshell returns to the checkout for the remaining commands. [SDK verification example](../companions/python-sdk/README.md)

### Replay the same proof through WASI

This optional route uses the [step 2](#2-construct-and-independently-replay-a-proof) files directly. Install the WebAssembly target once with network access. The build caps linear memory at 64 MiB. Node's WASI Preview 1 launcher runs the same Rust verifier with the same three inputs.

```sh
rustup target add wasm32-wasip1 --toolchain 1.100.1
CARGO_TARGET_WASM32_WASIP1_RUSTFLAGS='-C link-arg=--max-memory=67108864' \
  cargo +1.100.1 build --release --offline --locked --target wasm32-wasip1 \
  --manifest-path "$manifest" --target-dir "$work/verifier-target"
module="$work/verifier-target/wasm32-wasip1/release/encabulator-proof-verifier.wasm"
node companions/proof-verifier/wasm.mjs "$module" verify \
  "$work/proof.json" "$work/goal.json" "$work/policy.json" > "$work/wasi-receipt.json"
cmp "$work/receipt.json" "$work/wasi-receipt.json"
```

The comparison should succeed silently. It checks that both builds of the verifier produced identical receipt bytes. Keep the module and launcher identities with the receipt. [Artifact checks](../companions/proof-verifier/README.md#identify-the-executable-used-for-replay) · [Conditional WASI replay](../companions/proof-verifier/README.md#replay-through-webassembly)

### Check an analytical result

The Python analytical companion uses a separate proof format. Can signed weights on a 64-point grid with spacing `1/8` satisfy the Fourier constraints with a gap of radius 17 steps? Run this from the checkout with Python 3.12. The commands create a temporary directory if you skipped step 2. The proof writer requires a fresh filename.

```sh
work=${work:-$(mktemp -d)}
analysis=companions/discovery/analysis/analysis_cli.py
printf '%s\n' '{"kind":"signed-comb","spacing_inverse":8,"gap_steps":17,"query":"feasibility/1"}' > "$work/comb.json"
python3 -B "$analysis" prove "$work/comb.json" "$work/comb.proof.json"
python3 -B "$analysis" verify "$work/comb.json" "$work/comb.proof.json" > "$work/comb-result.json"
cat "$work/comb-result.json"
```

Expect `status` to be `established` and `results[0].feasible` to be `false`. A nonzero polynomial of degree at most 30 would need 33 distinct roots. The proof establishes impossibility for this finite problem. Without `"query":"feasibility/1"`, the planner searches only for a witness and leaves this case open. See [both sides of the gap cutoff](../companions/discovery/analysis/COMB.md) and [the integrated build](../INTEGRATED-BUILD.md) for the corresponding Rust decisions and additional examples.

### Reuse a recurrence in another problem

From the [twelve-package checkout](#select-the-twelve-package-revision), run the [Rust consumer](../verification/mathematical_consumer.rs) in both debug and release mode. The script builds a temporary application and tests a law saved to disk across two separate invocations.

```sh
python3 -B verification/replay_mathematical_companions.py
```

The historical replay uses three systems.

1. Recover a degree-12 recurrence from a linear model. Serialize it and check it again on loading.
2. Apply it as a filter to a second sequence. The residual repeats after two steps. Multiplying the original polynomial by $x^2-1$ gives a degree-14 law for the second model.
3. Keep the even powers from 0 to 14 and fit new coefficients on a held-out sequence. Verify the result against the third model and reject a changed constant term.

The script also verifies the 50 supplied reference laws and rejects 50 altered versions. [The companion guide](MATHEMATICAL_COMPANIONS.md#replay-the-research-result) explains which results came from search and which came from checking a supplied answer.

### Compare recurrence solvers

The [solver guide](RECURRENCE_SOLVERS.md) separates three questions. Can the proposed rule reproduce the observed terms? Can it predict the next term? Does the model imply it for every starting state?

1. [Run the screened search](RESEARCH_METHODS.md#run-a-checked-model) with an integer model for the powers of two. Expect `[-2, 1]` and a successful model check.
2. [Try a factorial prefix](RESEARCH_METHODS.md#try-a-factorial-prefix). A fixed-coefficient fit can match every observed term and miss the next. The ratio law explains the varying multiplier.
3. [Compare two systems](RECURRENCE_SOLVERS.md#every-starting-state) that produce the same trace from one start. With the full model, both direct discovery and a suitably chosen Hankel probe can recover the minimum law for every start.

The [reproduction drivers](../research/recurrence-benchmarks/README.md) live in a newer revision than the measured checkout. Keep those drivers in a separate directory and point them at the measured checkout. Use [matched timings](PERFORMANCE.md#recurrence-solvers-on-matched-inputs) to choose between methods that establish the same claim. Record whether the caller supplied the model, observations or coefficient positions.

### Check a research calculation

The [Zeta-23 case study](ZETA23_CASE_STUDY.md) applies the changed-goal test from step 2 to two rational budget problems and 86 blocks of a Schur bound. The research scripts send each problem to the Node planner and construct its expected goal separately. They test each of the 88 certificates in three configurations — Node, Python and Python with `-O`. Each configuration accepted the original goal and rejected the altered goal, yielding **264 successful replays and 264 expected rejections**.

Run `python3 -B verification/replay_zeta23.py` to reproduce them. The [additional Rust run](ZETA23_CASE_STUDY.md#add-native-rust-verification) verifies the same 88 finite programs and rejects all 88 changed goals.

These checks cover finite arithmetic used in the filter argument. The paper draws on published finite-height zero verification to extend positivity to support lengths $0<L\le 5.87$ with unrestricted Fourier cutoff. For the growing cutoff $K=\lfloor L/4\rfloor$, the paper reaches $L=40$. Positivity for arbitrarily large $L$ remains open.

### Other checks

| Optional route | How to run it | What to keep |
| --- | --- | --- |
| Rust package replay | Install 1.85.0, add `thumbv7em-none-eabi` to 1.100.1, fetch the arbitrary-precision and proof-verifier manifests' locked dependencies, then run `python3 -B verification/replay_profile_packages.py --out "$work/profiles"`. [Exact setup](OPTIONAL_PROFILE_PACKAGES.md) · [Archive audit](RUST_CRATE_PREPARATION.md) | Twelve candidate archives, the external consumer lockfile and `replay.json`. |
| Lean | Follow the source and compiler pins from the candidate's kernel workflow. It retrieves the required source closure, rebuilds the generated instances and checks their expected types and recorded receipts. [Kernel workflow](../.github/workflows/lean-kernel.yml) · [Evidence registry](LEAN_CHECKS.md) | The exact source identities, independent targets and kernel receipts. The registry distinguishes source audit, instance replay and soundness of a named executable checker. |

## 4. Determine what qualifies for release

The [alpha.13 release checklist](ALPHA13_RELEASE_CHECKLIST.md) covers a bounded-core selection that names its inherited scope and each selected additive fragment. Optional packages, proof tools and additional v1.9 mathematical operations have their own acceptance boundaries. For example, a test of a finite rational matrix establishes the stated property of that matrix. A claim that it represents a named analytic source also needs the source identity and mathematical specialization. Use the scope and evidence recorded for the precise operation and revision. [Production selection](../verification/epochs/production-selection.json) · [Expansion status](EXPANSION_BUILD_STATUS.md) · [Research extraction map](RESEARCH_EXTRACTION_MAP.md)

For a reviewer working in a separate repository or clean checkout, assemble the following packet.

1. **Fix the identities.** Supply the repository URL, candidate commit and tree, pinned predecessor, selected fragments, package identities, protected verifier revision and proposed scope digest. List each optional profile included in the decision and the deferred ones. Keep approved goals, policy, scope expectations and their digests under reviewer control.
2. **Inspect the scope and source.** Run `production_review.py inspect` from the trusted verifier checkout against the candidate and predecessor. Supply the pinned research checkout(s) for source blob comparison. Record the disposition of each statement, its premises and specialization, resource limits, positive and negative controls, and package/licensing evidence. Resolve unidentified sources and missing or mismatched evidence before admission. [Review command and input format](../verification/epochs/README.md#independent-review-inputs-and-local-report-replay)
3. **Authenticate the expectation and qualify the exact tree.** The reviewer supplies the approval through a separately controlled channel. Dispatch the production qualification workflow on the independently reviewed protected `main` ref for this release with the candidate, predecessor, approval repository and commit, and authenticated digest. Capture the workflow run ID and attempt. The Linux and Windows jobs produce their reports and the final job reconciles them. [Workflow and required inputs](../.github/workflows/production-qualification.yml)
4. **Reproduce the evidence.** Use the trusted `production_hosted.py verify` command with read-only Actions access. It checks both host archives and final archive from that attempt against provider digests and independently reconstructs the report. Record the commit and tree, exact membership, package hashes, and any unresolved discrepancy. A P24 rehearsal supplies technical evidence for the proposed scope. [Rehearsal and production replay](../verification/epochs/README.md#hosted-production-qualification-v1)
5. **Record the decision.** E6 covers independent reproduction and the reviewer's findings for the exact proposed tree. The owner records the release decision and scope. After publication check the [GitHub prerelease](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13) for the public package checks and the source commit to which they apply. [Release status](RELEASE_STATUS.md)

The [manual publisher](../.github/workflows/publish-crates.yml) targets all twelve alpha.13 crates. It requires the protected `main` commit, the successful [Linux and Windows package reconciliation](../.github/workflows/profile-packages.yml) for that commit, production qualification and a [complete integration replay](ALPHA13_RELEASE_CHECKLIST.md) for the same staging attempt. See the [earlier alpha.11 runs](RELEASE_STATUS.md#alpha11-release-evidence) for a historical example. The [earlier alpha.7 publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51111413996/attempts/1) recorded these checks.

## Appendix. Reproduce the December 3 rehearsal

Use a **separate directory** to check the core from the [December 3, 2026 three-host rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005199). This revision predates the package rename and the current documentation tests. Run steps 1–3 above on the current checkout.

```sh
set -e
CANDIDATE_COMMIT=cce9526816dc9e84fabfca98d345925a9939372e
git clone https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
git checkout --detach "$CANDIDATE_COMMIT"
test "$(git rev-parse HEAD)" = "$CANDIDATE_COMMIT"
git rev-parse HEAD 'HEAD^{tree}'
rustup toolchain install 1.100.1 --profile minimal
cargo +1.100.1 build --lib --offline --locked
cargo +1.100.1 run --offline --locked --example rational_arithmetic
```

The historical commit `cce95268` has tree `48066b67a929c4d65e5eb6e30c0682e1dd90f8a7`. For a sibling application at that revision, use this entry under `[dependencies]` and the same Rust import `riemann_encabulator`.

```toml
riemann-encabulator = { path = "../Riemann-Encabulator-2", version = "=2.0.0-alpha.1" }
```

From the application directory, generate the lockfile with `cargo +1.100.1 generate-lockfile --offline`, then build with `cargo +1.100.1 build --offline --locked`. The alpha.1 and alpha.13 packages both use the [successor name](GETTING_STARTED.md).
