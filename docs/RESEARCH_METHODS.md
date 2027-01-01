# Research methods in alpha.15

<a id="research-methods-in-alpha13"></a>

<a id="research-methods-in-alpha12"></a>

<a id="research-methods-in-alpha11"></a>

<a id="research-methods-in-alpha10"></a>

<a id="research-methods-in-alpha9"></a>

For finite windows and joined proofs, start with the [Alpha 13 examples](ALPHA13.md). The [comparison panel](../research/alpha13-comparisons/DESIGN.md) aligns the original questions with the competing software and distinguishes an open result from a failed computation.

Use the [Rust packages](API.md#native-research-apis-in-alpha8) for signed Möbius sums, ratio forecasts, stored-law screening and filter verification. The [source checkout](GETTING_STARTED.md#install-from-a-local-checkout) adds search, independent checks, failed constructions and reproducible experiments.

For the [Zeta-23 and Beilinson–Soulé transfers](#check-a-transfer-in-the-current-checkout) and the [recurrence planner](MATHEMATICAL_COMPANIONS.md#reuse-a-method-on-a-changed-model), use the alpha.15 checkout. For an example with a specific review criterion, [check the signed reconstruction](#does-the-evidence-answer-the-question).

| Task | Required setup | Expected evidence |
| --- | --- | --- |
| [Extend an older experiment](../research/kits/README.md) | Alpha.7 or later, Python 3.12, Linux with NumPy and SciPy for all six | [Witnesses and a replay receipt](END_TO_END.md#replay-the-research-kits) |
| [Solve a filter problem](#first-result-in-three-commands) | Python 3.12 | An optimum of 1, an independent acceptance and a rejected change |
| [Check the portable proof](#use-the-rust-verifier) | Python 3.12 and the matching alpha.15 verifier | The proof establishes 1 and fails for a target of 2 |
| [Use the Rust API](#generate-and-check-a-filter-in-rust) | Rust 1.100.1, the goal and a rule policy | An exact value or a separately certified interval |
| [Run a model through search](#run-a-checked-model) | Python 3.12, SymPy and Rust | A proposed law and a check against the supplied model |
| [Replay an ordered product](#replay-a-million-ordered-words) | Python and the specified weight representation | An exact vector, work counts and a digest |
| [Review an experiment](PERFORMANCE.md#research-benchmarks) | Saved results or the linked reproduction environment | Inputs, controls, resource limits and a result with its scope |

[Choose a method](#choose-a-method) · [Filter source](#recreate-an-optimum) · [Factorial example](#try-a-factorial-prefix) · [Lean theorems](#what-lean-establishes) · [Build and test](#run-the-build)

## First result in three commands

From the repository root with Python 3.12, start with unused filenames. If you already generated `tie.proof.json` from the same problem and policy, start at the second command.

```sh
python3 -B companions/discovery/strategy_cli.py qa/integration/filter/tie.json --policy research --write-evidence tie.proof.json
python3 -B companions/discovery/strategy_check.py qa/integration/filter/tie.json tie.proof.json --export-filter tie.portable.json
python3 -B verification/replay_integration.py --obstructions --method filter
```

Look for `verified` in the first output and `accepted` in the second, both with value 1. The third command lists known gaps. In `F07`, a low-height certificate leaves the uniform tail estimate open. A search that exhausts a limit reports `open`.

### Check the wrong problem

Keep the same proof and deliberately supply a different original problem. Run this control separately because it exits with status 2.

```sh
python3 -B companions/discovery/strategy_check.py qa/integration/filter/positive.json tie.proof.json
```

Expect `rejected`. The checker reads the original problem independently of the proof. A successful replay for the first matrix gives no guarantee for the second.

<a id="use-the-published-verifier"></a>

### Use the Rust verifier

The [export command](#first-result-in-three-commands) saves the portable proof in `tie.portable.json`. The Rust verifier reads this packet. Keep `tie.proof.json` for the Python strategy checker. The exporter refuses to overwrite an existing file.

In Bash, [install the verifier from this checkout](../companions/proof-verifier/README.md#install-the-verifier) and run `export PATH="$PWD/target/verifier/bin:$PATH"` from the repository root. You can also [install the same version from crates.io](GETTING_STARTED.md#install-a-command). Save the following as `check_tie.py` in the repository root and run `python3 -IB check_tie.py`. It uses the SDK from this checkout. The matrix and allowed signs come from the [original problem](../qa/integration/filter/tie.json). Only the claimed optimum changes between checks.

```python
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path("companions/python-sdk/src").resolve()))
from encabulator_proof import ProofVerifier, VerificationStatus, canonical_bytes, filter_goal

binary = shutil.which("encabulator-proof-verifier")
if binary is None:
    raise SystemExit("Install the alpha.15 verifier and add it to PATH")
verifier = ProofVerifier(Path(binary).resolve(), timeout_seconds=30)
policy = verifier.filter_policy()
problem = canonical_bytes({
    "kind": "positiveRealHingeV1", "rows": 2, "columns": 2,
    "rowMajor": ["2", "1", "-2", "1"], "signs": ["-1", "1"],
})
goals = [
    (filter_goal(problem, value=1), VerificationStatus.ESTABLISHED),
    (filter_goal(problem, value=2), VerificationStatus.REJECTED),
]
proof = Path("tie.portable.json").read_bytes()
for goal, expected in goals:
    result = verifier.verify(proof, goal=goal, policy=policy)
    print(result.status.value)
    if result.status is not expected:
        raise RuntimeError(result.message)
```

Expect `established` followed by `rejected`. The first check establishes the exact optimum of 1 for this matrix. The second shows that the same proof cannot certify a target of 2. See the [SDK examples](../companions/python-sdk/README.md#replay-a-positive-real-filter-certificate) to build the packet by hand or the [filter format](../companions/proof-runtime/domains/positive-real.md) to implement another producer.

## Check a transfer in the current checkout

Can a verified calculation settle a new problem? Start with [three independent goals](../qa/integration/tensor-transfer/plan.json). The [expected statement](../qa/integration/tensor-transfer/expected.json) records which goals you asked for and the premises you agreed to accept. Keep it separate from the proposed answers.

From the repository root, use Python 3.12 and a fresh output directory.

```sh
tool=companions/discovery/research_case.py
study=qa/integration/tensor-transfer
out=$(mktemp -d)/case
python3 -IB "$tool" pack --plan "$study/plan.json" --out "$out"
python3 -IB "$tool" check --case "$out" --expect "$study/expected.json"
python3 -IB "$tool" next --case "$out" --expect "$study/expected.json"
```

All three checks pass. Only `lifts` is established unconditionally. The last command identifies the missing cap implication for `gain` and the supplied face decompositions and orbit labels for `flags`. This example leaves the desired outcomes unspecified. For a decision such as “find a filling”, [set objectives before search](../companions/discovery/CASES.md#decide-what-the-calculation-must-establish) and check with `--require-objectives`. A valid separator can answer a feasibility question while leaving a request for a filling unmet.

To see why the cap matters, work through the [gain model](../companions/discovery/examples/gain-exclusion.json). On odd scales $s$ the gain per lane is $(s^2-s/2-s/2)/s=s-1$. At $s=5$ this is only 4. At $s=7+2k$ it is $6+2k$, above the cap of 5 for every integer $k \ge 0$. The checker uses exact Newton coefficients to verify the whole tail. To exclude excess, you still need to show that excess in this family would force gain at most 5.

The `gain_tail` rule can reuse this bound on a later tail with the same model and no larger required margin. A different price changes the model. The [extraction map](RESEARCH_EXTRACTION_MAP.md#post-alpha8-transfers) lists the controls for each transfer.

### Does the evidence answer the question?

A researcher wants to check **how** a full solution follows from a smaller one. In the [Beilinson–Soulé example](beilinson-soule-investigation.md), a projection discards coordinates. The reviewer asks for the reconstruction of a particular signed chain. Finding some solution to the larger system would answer a different question.

Use Python 3.12 and a POSIX shell from the current repository root. Start from the [reviewer's expectations](../qa/integration/research-capabilities/cases/expected/bs10-11.json). Select just `lift` for the report. Leave the parent relationship and the expected chain digest intact. Prepare a second request for a direct witness as a control.

```sh
d=qa/integration/research-capabilities/cases
t=companions/discovery/research_case.py
out=$(mktemp -d)
python3 -IB - "$d/expected/bs10-11.json" "$out" <<'PY'
import json
from pathlib import Path
import sys

source, dest = map(Path, sys.argv[1:])
request = json.loads(source.read_bytes())
request["requested"] = ["lift"]
(dest / "expected.json").write_text(json.dumps(request), encoding="utf-8")
request["nodes"]["lift"]["objective"]["conclusion"]["claim"] = "direct_witness"
(dest / "wrong.json").write_text(json.dumps(request), encoding="utf-8")
PY
python3 -IB "$t" pack --plan "$d/plans/bs10-11-quick.json" --out "$out/case"
python3 -IB "$t" check --case "$out/case" --expect "$out/expected.json" --require-objectives
```

The checker reconstructs 557 terms and checks 1,796 rows. It reports `established: ["lift"]` and `objectives.complete` is true. Now keep the case unchanged and run the control separately.

```sh
python3 -IB "$t" check --case "$out/case" --expect "$out/wrong.json" --require-objectives
```

Expect exit code 1. The finite lift remains established. The new objective is unmet, so `objectives.complete` is false. Use the objective result when deciding whether to stop a campaign. Use the evidence and its premises when deciding which facts can support another claim. This check covers the supplied finite system. A general vanishing theorem would need further arguments.

## Choose a method

| Question | Entry point | What the answer covers |
|---|---|---|
| Which recurrence can the observations support? | [Choose a recurrence solver](RECURRENCE_SOLVERS.md) and [compare the measured costs](PERFORMANCE.md#recurrence-solvers-on-matched-inputs) | A fit from terms, a checked law for one starting state, or a minimum law across all starting states. Each requires different evidence. |
| Can an exact solver find a shorter route or reuse evidence? | [Research policy and budgets](../companions/discovery/strategy/RESEARCH-METHODS.md) | Explicit research routing, warm replay against the original and a reserved fallback. Existing defaults stay in place. |
| Can a signed arithmetic family be filtered? | [Native source](../companions/discovery/native/README.md), [prefix transform and filter](../companions/proof-runtime/domains/positive-real.md) | Signed Möbius cells, dyadic aggregation and a finite positive-real hinge optimum with a dual for every allowed sign. |
| Can a proposed bound survive signed regrouping, rounding and local checks? | [Arithmetic examples](RESEARCH_ARITHMETIC.md) | High-LCM totals, covariance schedules, common laws, coupled rounding, height and radical ledgers, Gaussian sums and separated pairs. External tail assumptions remain explicit. |
| Are the order, labels and coefficients correct? | [Ordered transformations](../companions/proof-runtime/domains/ordered-transform.md) and [minor errors](../qa/integration/minors/README.md) | Placement, catalysts, carries, bit substitutions, ordered words, swaps, shared labels, restrictions and denominator accounting on supported finite inputs. |
| Can a tiny construction be compared independently? | [Domain exports](../companions/proof-runtime/domains/research.md) and [comparisons](../qa/integration/comparisons/reference.py) | Inequality lifts, sunflower triples, graph contractions, cycles, finite Fourier circuits, matrix multiplication tensors and polytope distances. Comparison fixtures carry no new proof authority. |
| What failed, and what would reopen it? | [Obstruction index](../qa/integration/obstructions/index.json) and [spectral runs](../qa/integration/spectral/reference.py) | Twenty-two scoped records, including review-only gaps. A counterexample rejects the specific implication under test. |

## How the parts fit

The core arithmetic library keeps its existing API, dependency boundaries and embedded profile. The optional native host calls its Möbius sieve. The research policy proposes bounded candidates. Python rechecks the original independently. The runtime can construct canonical proof-v1 bytes and an independently supplied goal binds the rows, their order, rational values and allowed signs. A consumer must obtain its expected goal from a trusted source separate from the proposer.

The [closed filter rules](../companions/proof-verifier/RULES.md) use two explicit policies. Each allows the problem rule and one conclusion, either an optimum or a rational interval. The default policy in the checkout has 29 rules. Conditional admission excludes the filter rules. Neither the strategy cache, numerical search nor a generic domain check grants an additional theorem. Four fresh inputs exercise both winning signs, a tied objective and simultaneous active constraints through the installed consumers. For the last case, the exported proof bytes must also match the input to the Lean checker. The nine public arithmetic fixtures can be regenerated without a Drive account, Zeta checkout or optional numerical solver.

## Generate and check a filter in Rust

The discovery helper uses the public [signed Möbius plan](../profiles/finite-combinatorics/README.md#generate-signed-cells-in-alpha8) for its `9/8` source. A plan builds the signed cells. Filter selection and witness recovery still require a separate solver. Preserve the matrix and goal independently of that solver.

For a proposed optimum, save the output of `encabulator-proof-verifier optimum-policy` or use `optimum_policy()` in Rust. For an enclosure use `bounds-policy` or `bounds_policy()`. Both commands also work through WASI. The default policy continues to reject either kind of filter conclusion. [Verification procedure](../companions/proof-verifier/README.md)

### Recreate an optimum

From the repository root, choose an unused output directory such as `packets`. Generate the packets and run the independent exact checker.

```sh
python -B qa/integration/filter/regenerate.py --out packets
python -B verification/check_proof_v1.py --allow-filter packets/4096.proof.json packets/4096.goal.json
```

For 4,096 rows the finite optimum is 2935248219581625221/14725086468807, approximately 199336.57. The regenerated packet has 901,269 bytes and charges 193,818 verifier work units. Other optimal witnesses can have different encodings and costs. Source generation has its own payload and work limits. A finite improvement leaves the unbounded tail question open.

To search again from scratch, install NumPy and SciPy in an isolated environment and use `python -B qa/integration/filter/discover.py proposals.json`. This optional LP proposer first tries scalar Toeplitz moments and can recover nonconstant moments at rational contacts. The exact checker determines whether each recovered rational certificate works. A general optimizer need not find a scalar dual. Different solver versions can select different optima or fail recovery.

### Try both signs

The optional [LP proposer](../companions/discovery/analysis/positive_real_lp.py) tries both orientations. A feasible vector for one sign gives an upper bound. A lower bound must cover every allowed sign on the original matrix. Nonnegative masses at rational points can represent the residual cosine moments of a signed box. This lets discovery prove lower bounds even when higher moments remain. If an initial search fails at an extreme scale, the proposer retries with one common power of two. Exact verification always uses the original coefficients and requires no numerical libraries.

In a Python 3.12 virtual environment, run the following from the repository root. The first example solves an arithmetic problem with the right endpoint ratio 17/16. The second runs the deterministic regression panels.

~~~sh
python -m pip install numpy==2.5.5 scipy==1.18.1
python -B qa/integration/filter/discover.py one-run.json --height 4096 --ratio 17/16
python -B qa/integration/filter/discover.py endpoint.json --height 128 --ratio 6/5 --bounds
python -B verification/research/filter_panels.py --out-dir panels > panels.json
python -B verification/check_proof_v1.py panels/6-5-128/proof.json panels/6-5-128/goal.json --allow-bounds
~~~

Heights are powers of two from 4 to 4,096. A ratio $p/q$ selects strict cells $k^2 < n < (p/q)k^2$ with $1 < p/q \le 5/4$. The 17/16 example gives $2798522/6367$. It changes the matrix relative to the 9/8 example above. Compare each result with its own baseline.

The [panels](../verification/research/filter_panels.py) compare 1,000 seeded two-column problems with exact enumeration and check 63 arithmetic matrices across seven ratios and nine heights. Matrix digests are independent of which solution the proposer finds. The pinned run gave the following results.

| Cases | What replay established |
|---|---|
| 39 | Exact optimum in the original format. Nonflat recovery added `33/32` at height 1,024 with value 24 and `6/5` at height 512 with value `16985119367/1233414` to the previous 37. |
| 1 | Equal rational endpoints at `6/5` and height 128 establish the exact value `1505746/12959`. The packet retains its interval type. |
| 23 | Strict intervals with positive lower bound and relative gap `(upper - lower) / lower < 1e-7`. The exact minima remain open. |

The [optional refinement and denominator audit](../companions/discovery/strategy/RESEARCH-METHODS.md#tighten-a-strict-filter-interval) tightened both endpoints on all 23. The [largest relative gap](../verification/measurements/2026-12-27-followup/filter.json) fell from `9.97e-8` to `1.09e-15`. Total work rose from 2,333,581 to 2,364,067 units. An independent rational enclosure for each case excludes every fraction with a denominator of at most 256 digits. Exact values remain open. A narrower interval alone cannot establish irrationality.

For the seven ratios, the generator builds a single Möbius table. Each open interval uses the difference of two prefix sums. The generator stores those sums only at distinct endpoints. Empty intervals contribute zero. The independent Python checker retains at most 4,096 parsed rational literals within one proof. A cache hit still incurs the full input charge.

### Replay intervals independently

Use `--filter-lp --filter-bounds` on [analysis discovery](../companions/discovery/strategy/RESEARCH-METHODS.md) and `--filter-bounds` on verification when accepting interval evidence. The checker verifies a normalized upper witness by multiplying out its endpoint factors, square and residual polynomial. Every leaf of the binary subdivision must have nonnegative Bernstein coefficients. For the lower endpoint it checks all signed boxes and rational contact moments. A narrow interval alone never establishes equality.

Keep a separate expected goal. Use `positiveRealBoundsPolicy()` in [Node](../companions/proof-runtime/domains/positive-real.md), `bounds-policy` in the [native or WASI verifier](../companions/proof-verifier/README.md), or `bounds_policy()` in the [Python SDK](../companions/python-sdk/README.md). Rebuild the verifier and refresh the expected source and registry digests when migrating. The new coordinate rule is independent of the two filter policies.

To exercise the freshly generated packets in the installed consumers, set `ENCABULATOR_FILTER_PANELS` to the absolute path of the new `panels` directory before running `--full` below. The delivery job checks them against the independent oracle, packaged Node runtime, native executable, WASI and isolated SDK. Delivery matches `panels/filter-consumers.json` to `panels/filter-panels.json` case by case. A staged integration receipt requires both report digests and complete coverage of the 63 matrices. Regenerate older panel directories before using this check. Without that variable the delivery job still checks the strict interval and equal-endpoint fixtures.

## Replay a million ordered words

~~~sh
python -B companions/discovery/strategy_cli.py qa/integration/strategies/million.json --policy research --write-evidence million.proof.json
python -B companions/discovery/strategy_check.py qa/integration/strategies/million.json million.proof.json
~~~

The supplied input has four choices in each of ten slots. One strategy proof contains nine intermediate vectors and a final sum. Discovery applies a weighted sum of operators at each slot. Admission independently applies each allowed operator and adds its contributions. Both paths preserve the order of the slots. The [Node runtime](../companions/proof-runtime/domains/ordered-transform.md) checks the same prefix vectors. This certificate belongs to the research strategy format.

### Use correlated or dense weights

Choose a single representation. Use `weightTrain` for finite memory, such as a restriction on consecutive letters. Each transition depends on its slot and position in the mask. Initial and terminal widths are one and internal widths are at most eight. Replay checks every state after each slot. For an arbitrary signed table, use `weightStream` and supply a local file on both calls. The goal binds encoding, lexicographic order, count, byte length and SHA-256. Every canonical rational line is read, including zero weights. See the [weight formats and limits](../companions/proof-runtime/domains/ordered-transform.md).

~~~sh
python -B companions/discovery/strategy/examples/weighted_words.py weighted
python -B companions/discovery/strategy_cli.py weighted/train.json --policy research --write-evidence train.proof.json
python -B companions/discovery/strategy_check.py weighted/train.json train.proof.json
python -B companions/discovery/strategy_cli.py weighted/stream.json --policy research --max-work 10000000 --weights-file weighted/weights.txt --write-evidence dense.proof.json
python -B companions/discovery/strategy_check.py weighted/stream.json dense.proof.json --max-work 10000000 --weights-file weighted/weights.txt
~~~

Both examples use 1,048,576 ordered products of noncommuting operators. The four-state filter excludes consecutive repeats, retaining 78,732 words and returning `[1080874, 731879]`. The signed stream gives `[117973, 33861]`. Its 270-byte certificate requires the original weight file. Python charges separate construction and replay budgets. Node can reach its limit on an unreduced intermediate even when Python accepts the reduced value. A resource refusal leaves the claim undecided.

## Screened recurrence search

For a **Rust application**, use [`screened_conjecture`](../companions/theorems/README.md#screen-stored-laws-in-alpha11) with stored integer laws and two order limits. This API rechecks the supplied taps and extends an ordinary Hankel search on a miss. It uses checked `i128` and accepts up to 4,096 samples. Pass the candidate to `verify_minimal` on your model. The [three-crate example](MATHEMATICAL_COMPANIONS.md) compares fallback with an independently reconstructed law.

For a new observable integer orbit, run the source checkout's [screened worker](../research/accumulation/screened.py). It asks for the least positive degree of a monic integer recurrence. It supports 32 observations of one scalar output from a model of dimension 1 through 16. The published Rust memory API still accepts laws according to its caller's verifier. The original accumulation study and its snapshots remain frozen.

For a clean sequence with enough terms, [direct Hankel](RECURRENCE_SOLVERS.md#clean-sequences) is a good starting point. Use the screened worker to test reuse of stored laws and coefficient patterns. For an output that must obey one law across **every** starting state, use [direct discovery and replay](RECURRENCE_SOLVERS.md#every-starting-state) on the matrix and output row. That stronger claim cannot in general be settled from a single trace.

### Run a checked model

Use Python 3.12 with SymPy 1.14.0 and Rust 1.100.1. From the repository root, build the locked worker and use a temporary file for the example.

~~~sh
python -m pip install sympy==1.14.0
cargo +1.100.1 build --release --locked --manifest-path research/accumulation/engine/Cargo.toml
python -IB qa/integration/test_screened.py -v
example=$(mktemp)
python -c 'import json; print(json.dumps(dict(id="powers", A=[[2]], x=[1], c=[1], train=[2**i for i in range(32)])))' > "$example"
python -IB research/accumulation/screened.py --model "$example"
~~~

The example sets `verified` to true and returns the law `[-2, 1]`. Its coefficients are in ascending order, so the next observation is twice the current one. The independent verifier reconstructs the observations from the matrix and checks the law, its residuals and its minimality witness. An unverified model returns exit code 2 with no certificate. For a proposal from samples alone, supply `--samples` and a JSON array of 32 integers. Such a result always has `verified` set to false.

By default the worker loads generation 10 of the original methods history. Use `--generation 0` to start empty or select any generation through 10. Set `ACC_BIN` to the absolute path of a separately built worker if needed. The CLI reads its snapshot without changing it. The original `capability.py` CLI continues to reproduce the recorded study decisions.

### How the search works

1. A stored law must match every available window. For degree r the worker checks the exact determinant of the leading r by r Hankel block. A shorter recurrence would make this matrix singular. The worker skips singular matches and continues through the remaining laws. Each degree needs at most one determinant per input.
2. If no law qualifies, bounded search runs with the existing program priorities and no whole-law lookup. Direct search covers degrees through 12. Learned programs can reach higher degrees.
3. On a miss, an unrelated ratio result or an inadmissible recurrence, one native 16 by 17 Hankel pass runs without memory. Use `--bounded-only` to disable this step. Both paths check proposals against the samples. A zero sequence has no supported positive-degree minimum.
4. Only a source model can earn a certificate. An inconsistent model fails independently of any fit to the supplied prefix. The search never receives the reference answer.

The two native calls have separate limits of 16 kernel attempts, 75 million tracked operations and 16,384-bit arithmetic. A native resource error ends the search. Python's decimal conversion limit also applies. The report sums native work across calls, records peak bit width and distinguishes the fallback. Host-side determinant counts are separate.

For an in-process experiment, put the study directory first on the import path of a dedicated interpreter and import `screened` there, as in the [regression test](../qa/integration/test_screened.py). Pass the admitted state to `screened.predict(samples, state, worker)` or `screened.solve(model, state, worker)`. For a learning experiment, freeze every prediction in the batch, judge against the models, then use the existing `learn.evolve` with arm C. Keep only verified laws. The archived training paths remain available for comparisons.

### Coverage on the archived models

The finite research job reconstructs all 50 final models from generation 10's recorded methods state. The original method found 34. Screening and bounded search find 37, and full Hankel fallback recovers the remaining 13. The full native solver alone also solves all 50. This is a reproducibility check on published examples. It does not show that the extra search stages improve speed.

The [larger comparison](PERFORMANCE.md#reusing-verified-laws) also used a separately trained history of 20 batches. That experimental history is distinct from the ten generations available through the CLI.

## Try a factorial prefix

To fit just the ratio in Rust, the [arbitrary-precision profile](../profiles/arbitrary-precision/README.md#find-a-changing-ratio-in-alpha8) uses `Q(n) a[n+1] = P(n) a[n]`. The zero-sum worker below represents those coefficients as `[-P, Q]`. Only the worker experiment checks against a separate generating rule. [Native forecast results](PERFORMANCE.md#native-ratio-replay)

The screened worker targets fixed coefficients. To try coefficients that depend on the index, call the [research worker](../research/accumulation/engine/src/main.rs) directly. Run this from the repository root in Bash with Python 3.12 and Rust 1.100.1. The input uses decimal strings so even $31!$ reaches the worker exactly.

~~~sh
python -B - <<'PY' | cargo +1.100.1 run --quiet --locked --release --manifest-path research/accumulation/engine/Cargo.toml
import json
from math import factorial

terms = [str(factorial(k)) for k in range(32)]
for task in ({"kind": "seq"}, {"kind": "machine", "wide": True}):
    task["train"] = terms
    print(json.dumps({"arm": "single", "input": task}))
PY
~~~

Both replies should have `error` set to `null`. Read `answer.form` and `answer.v` in order.

1. The `seq` search returns `ratio` with `["-1", "-1", "1", "0"]`. The two halves give the ascending coefficients of $P(n)=-1-n$ and $Q(n)=1$. Thus $P(n)a_n+Q(n)a_{n+1}=0$ predicts $a_{32}=32!$.
2. The `wide` search returns `rec` with 17 coefficients. This order-16 law also fits all 32 terms. Its prediction for the next term is too small by $(16!)^2$.

The first request tries fixed orders 1 through 8 and then ratios of polynomials through degree three. Its denominator must have positive constant term and nonnegative coefficients. Both replies are proposals. The [factorial comparison](../research/recurrence-benchmarks/poly/README.md) shows how to forecast without feedback and replay the successful identities against independently supplied rules. See [why no fixed order suffices](RECURRENCE_SOLVERS.md#when-the-ratio-changes) for the mathematical argument.

## What Lean establishes

The [word theorems](../companions/discovery/strategy/slot-sum-lean/README.md) relate slot recurrence, weighted state propagation and dense prefix/suffix splitting to the ordered sum. The [filter theorems](../verification/formal/README.md#contact-toeplitz-and-interval-filter-certificates) separate flat cancellation, rational contacts, semidefinite Toeplitz factors and Bernstein positivity. Flat cancellation covers every normalized competitor. The nonflat lower bounds require the competing polynomial to be nonnegative on the entire circle. These theorems concern mathematical inputs. Wire decoding, program equivalence and estimates uniform in the arithmetic height remain separate obligations.

## Run the build

Use Python 3.12, Node 22 or later with npm, Rust 1.100.1 and the wasm32-wasip1 target. The fresh verifier, isolated wheel and their build dependencies require a first download. For offline replay prefetch locked Cargo dependencies and set `ENCABULATOR_WHEELHOUSE` to the prepared [wheel dependencies](../verification/replay_python_wheel.py). Use a Git checkout containing the v2.0.0-alpha.3 tag and its history. Commit local changes before comparing versions. Choose new output paths for evidence files.

```sh
rustup toolchain install 1.100.1 --profile minimal --target wasm32-wasip1
python -B check_build.py --tests
python -B verification/replay_integration.py --quick
python -B verification/replay_integration.py --full --out local-results.json --samples paired-samples.json
```

The [case inventory](../qa/integration/README.md) explains the four shards. The six paired benchmarks alternate direct and selected order after warm-up over sixteen pairs. The same host runs 19 paired core workloads from clean checkouts of alpha.3 and the current commit. The sample file keeps both panels and raw order. Compare only matching outcomes, including the native width refusal. No timing result silently changes a default policy.

The [alpha.4 archive](../verification/measurements/alpha4/README.md) records the release comparisons. The [27 December rerun](../verification/measurements/2026-12-27/README.md) records the PR 57 audit and benchmark-driver correction. For the changes after PR 58, use the [current performance guide](PERFORMANCE.md#current-checkout) and [raw follow-up records](../verification/measurements/2026-12-27-followup/README.md).

For the original 88 LPs, the canonical goal and proof digests remain fixed. The expanded run counts those once, plus 342 and 683 additional compact programs. Ten more LPs cover 240 raw windows. A separate width test still records 164 passes and 76 strict failures. An alternative statistic cannot reverse those failures.

## Release boundary

The finite and delivery jobs each install Rust 1.100.1 into a fresh temporary `RUSTUP_HOME`. Delivery also installs `wasm32-wasip1`. Both jobs preserve the selected toolchain for subsequent steps, so a partially installed runner toolchain cannot supply conflicting components. A failed installation still blocks the integration receipt.

The [integration workflow](../.github/workflows/research-integration.yml) exercises six host and shard combinations and rejects absent, repeated, stale or unsuccessful records. Pull requests record both the proposed head and the tested merge commit. Hosted preview and local runs cannot authorize publication. A manual main run must bind the successful staging attempt, match all twelve archive hashes and install the verifier from that archive. The [release checklist](ALPHA15_RELEASE_CHECKLIST.md) also requires independent production qualification. No part of this update closes an asymptotic conjecture or changes a downstream Lean proof.

[Documentation](README.md) · [Study protocols](../research/PROTOCOLS.md) · [Benchmark results](PERFORMANCE.md#research-benchmarks) · [Verification guide](../verification/README.md)
