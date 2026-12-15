# Research methods in the alpha.4 candidate

Use this source build to try a finite construction, check its answer against the original problem and keep evidence of failures. The twelve published alpha.3 crates remain available. The new methods live in the source checkout until a release is qualified.

## First result in three commands

From the repository root with Python 3.12, choose a fresh output filename.

```sh
python -B companions/discovery/strategy_cli.py qa/integration/filter/tie.json --policy research --write-evidence tie.proof.json
python -B companions/discovery/strategy_check.py qa/integration/filter/tie.json tie.proof.json --export-filter tie.portable.json
python -B verification/replay_integration.py --obstructions --method filter
```

Look for `verified` in the first output and `accepted` in the second, both with value 1. The independent checker reads the original from a separate file. Replacing the first argument of the second command with `qa/integration/filter/positive.json` must produce `rejected` and exit 2. A search that exhausts a limit reports `open`. This is an unresolved request.

The second command also converts the accepted strategy evidence to a portable proof in `tie.portable.json`. Export never replaces an existing file. Pass that packet to a verifier with your independently retained goal. The [SDK example](../companions/python-sdk/README.md) builds the same tie target from the original matrix and value 1. Substitute the exported bytes for the example's hand-built packet. For the wire contract see the [Node filter guide](../companions/proof-runtime/domains/positive-real.md) or the [SDK examples](../companions/python-sdk/README.md). A strategy envelope cannot be substituted for a portable proof.

## Choose a method

| Question | Entry point | What the answer covers |
|---|---|---|
| Can an exact solver find a shorter route or reuse evidence? | [Research policy and budgets](../companions/discovery/strategy/RESEARCH-METHODS.md) | Explicit research routing, warm replay against the original and a reserved fallback. Existing defaults stay in place. |
| Can a signed arithmetic family be filtered? | [Native source](../companions/discovery/native/README.md), [prefix transform and filter](../companions/proof-runtime/domains/positive-real.md) | Signed Möbius cells, dyadic aggregation and a finite positive-real hinge optimum with a dual for every allowed sign. |
| Can a proposed bound survive signed regrouping, rounding and local checks? | [Arithmetic examples](RESEARCH_ARITHMETIC.md) | High-LCM totals, covariance schedules, common laws, coupled rounding, height and radical ledgers, Gaussian sums and separated pairs. External tail assumptions remain explicit. |
| Are the order, labels and coefficients correct? | [Ordered transformations](../companions/proof-runtime/domains/ordered-transform.md) and [minor errors](../qa/integration/minors/README.md) | Placement, catalysts, carries, bit substitutions, ordered words, swaps, shared labels, restrictions and denominator accounting on supported finite inputs. |
| Can a tiny construction be compared independently? | [Domain exports](../companions/proof-runtime/domains/research.md) and [comparisons](../qa/integration/comparisons/reference.py) | Inequality lifts, sunflower triples, graph contractions, cycles, finite Fourier circuits, matrix multiplication tensors and polytope distances. Comparison fixtures carry no new proof authority. |
| What failed, and what would reopen it? | [Obstruction index](../qa/integration/obstructions/index.json) and [spectral runs](../qa/integration/spectral/reference.py) | Twenty-two scoped records, including review-only gaps. A counterexample rejects the specific implication under test. |

## How the parts fit

The core arithmetic library keeps its existing API, dependency boundaries and embedded profile. The optional native host calls its Möbius sieve. The research policy proposes bounded candidates. Python rechecks the original independently. The runtime can construct canonical proof-v1 bytes and an independently supplied goal binds the rows, their order, rational values and allowed signs. A consumer must obtain its expected goal from a trusted source separate from the proposer.

The two new [closed rules](../companions/proof-verifier/RULES.md) require opt-in. The normal policy retains 28 rules. Conditional admission excludes the filter rules. Neither the strategy cache, numerical search nor a generic domain check grants an additional theorem. Four fresh inputs exercise both winning signs, a tied objective and simultaneous active constraints through the installed consumers. For the last case, the exported proof bytes must also match the input to the Lean checker. The nine public arithmetic fixtures can be regenerated without a Drive account, Zeta checkout or optional numerical solver.

### Recreate an optimum

Generate the packets in an empty directory, then run the independent exact oracle.

```sh
python -B qa/integration/filter/regenerate.py --out packets
python -B verification/check_proof_v1.py --allow-filter packets/4096.proof.json packets/4096.goal.json
```

For 4,096 rows the finite optimum is 2935248219581625221/14725086468807, approximately 199336.57. The regenerated packet has 901,269 bytes and charges 193,818 verifier work units. Other optimal witnesses can have different encodings and costs. Source generation has its own payload and work limits. A finite improvement leaves the unbounded tail question open.

To search again from scratch, install NumPy and SciPy in an isolated environment and use `python -B qa/integration/filter/discover.py proposals.json`. This optional LP proposer exploits scalar Toeplitz moments on these examples. The exact checker determines whether each recovered rational certificate works. A general optimizer need not find a scalar dual. Different solver versions can select different optima or fail recovery.

### Try both signs

The optional [LP proposer](../companions/discovery/analysis/positive_real_lp.py) constructs both dual bounds once. It first attempts a feasible filter for the negative sign. If exact replay fails, it tries the positive sign on the original input. The winner must match the target digest and its cost must have a certified lower bound for **each** allowed sign. The normal verifier uses no numerical libraries.

In a Python 3.12 virtual environment, run the following from the repository root. The first example solves an arithmetic problem with the right endpoint ratio 17/16. The second runs the deterministic regression panels.

~~~sh
python -m pip install numpy==2.3.5 scipy==1.17.0
python -B qa/integration/filter/discover.py one-run.json --height 4096 --ratio 17/16
python -B verification/research/filter_panels.py > panels.json
~~~

Heights are powers of two from 4 to 4,096. A ratio $p/q$ selects strict cells $k^2 < n < (p/q)k^2$ with $1 < p/q \le 5/4$. The 17/16 example gives $2798522/6367$. It changes the matrix relative to the 9/8 example above. Compare each result with its own baseline.

The [panels](../verification/research/filter_panels.py) check 1,000 seeded two-column problems against exact minima over endpoints and breakpoints. They also run seven ratios at nine heights. At the pinned solver versions, 23 cases succeeded on the first orientation and 14 on the second. The other 26 stayed open. CI requires every known optimum and independently verifies any additional successes. The size of an arithmetic search space is separate from the cost of checking a candidate.

### Replay a million ordered words

~~~sh
python -B companions/discovery/strategy_cli.py qa/integration/strategies/million.json --policy research --write-evidence million.proof.json
python -B companions/discovery/strategy_check.py qa/integration/strategies/million.json million.proof.json
~~~

The supplied input has four choices in each of ten slots. One strategy proof contains nine intermediate vectors and a final sum. Discovery applies a weighted sum of operators at each slot. Admission independently applies each allowed operator and adds its contributions. Both paths preserve the order of the slots. The [Node runtime](../companions/proof-runtime/domains/ordered-transform.md) checks the same prefix vectors. This certificate belongs to the research strategy format.

### What Lean establishes

The [slot theorem](../companions/discovery/strategy/slot-sum-lean/README.md) equates that recurrence with explicit enumeration for arbitrarily many finite slots of additive actions. The [filter theorem](../verification/formal/README.md#flat-filter-certificates) proves an optimum for every accepted matrix whose dual weights cancel all nonconstant moments. It covers both the absolute-sum and Chebyshev boundary checks. A general Toeplitz certificate can be valid while lying outside this theorem. The Lean results concern mathematical inputs. Wire decoding, program equivalence and estimates uniform in the arithmetic height remain separate obligations.

## Run the build

Use Python 3.12, Node 22 or later with npm, Rust 1.85.1 and the wasm32-wasip1 target. The fresh verifier, isolated wheel and their build dependencies require a first download. For offline replay prefetch locked Cargo dependencies and set `ENCABULATOR_WHEELHOUSE` to the prepared [wheel dependencies](../verification/replay_python_wheel.py). Use a Git checkout containing the v2.0.0-alpha.3 tag and its history. Commit local changes before comparing versions. Choose new output paths for evidence files.

```sh
rustup toolchain install 1.85.1 --profile minimal --target wasm32-wasip1
python -B check_build.py --tests
python -B verification/replay_integration.py --quick
python -B verification/replay_integration.py --full --out local-results.json --samples paired-samples.json
```

The [case inventory](../qa/integration/README.md) explains the four shards. The six paired benchmarks alternate direct and selected order after warm-up over sixteen pairs. The same host runs 19 paired core workloads from clean checkouts of alpha.3 and the current commit. The sample file keeps both panels and raw order. Compare only matching outcomes, including the native width refusal. No timing result silently changes a default policy.

For the original 88 LPs, the canonical goal and proof digests remain fixed. The expanded run counts those once, plus 342 and 683 additional compact programs. Ten more LPs cover 240 raw windows. A separate width test still records 164 passes and 76 strict failures. An alternative statistic cannot reverse those failures.

## Release boundary

The [integration workflow](../.github/workflows/research-integration.yml) exercises six host and shard combinations and rejects absent, repeated, stale or unsuccessful records. Pull requests record both the proposed head and the tested merge commit. Hosted preview and local runs cannot authorize publication. A manual main run must bind the successful staging attempt, match all twelve archive hashes and install the verifier from that archive. The [release checklist](ALPHA4_RELEASE_CHECKLIST.md) also requires independent production qualification. No part of this update closes an asymptotic conjecture or changes a downstream Lean proof.
