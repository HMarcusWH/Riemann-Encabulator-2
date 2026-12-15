# Riemann Encabulator 2.0

**Extract mathematics. Discover structure. Construct proofs. Accumulate knowledge.**

Riemann Encabulator is a **research-derived mathematical reasoning and discovery engine**. It transforms spectral, algebraic and analytical mathematics into executable proof-producing machinery, with mechanisms for accumulating and reusing verified mathematical knowledge.

It grew out of the [Zeta23 / RHRC research programme](https://github.com/HMarcusWH/zeta-23-lean). Research on spectral positivity, rank, kernels and analytical estimates supplied reusable constructions; the engine turns selected constructions into bounded algorithms, exact decisions and checkable certificates. That lineage includes credited upstream mathematics. The [extraction map](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_EXTRACTION_MAP.md) records **202 core contract bindings: 23 direct specializations, 105 adaptations and 74 supporting operations**. These are source correspondences, not counts of original theorems.

## Mathematics that eliminates computation

**What if the matrix never needs to exist?** Suppose a positive-semidefinite signal $A$ has trace at most 100. A Hermitian nuisance term $B$ has at most 100 positive eigenvalues. Their sum has trace at least 100 and squared Frobenius norm at most $1/100$, in dimension **one billion**. What is the smallest feasible rank of $A$?

The answer is **999,900**. Here the signal trace cap is inactive, and the exact reduction gives

$$
 r_{\min}=\left\lceil\frac{100^2}{1/100}\right\rceil-100=999\,900.
$$

The general solver also handles an active trace cap and infeasible inputs. Its certificate supplies a diagonal construction attaining the rank and a separating inequality excluding every smaller rank. The archived large example uses **266 bytes of proof data**, alongside its separate goal and checker. No matrix with $10^{18}$ entries is constructed, read or compressed: the mathematical question is answered from aggregate constraints.

Run the native decision from a source checkout with Git, rustup and a host linker:

```sh
rustup toolchain install 1.85.1 --profile minimal
git clone --branch main https://github.com/HMarcusWH/Riemann-Encabulator-2.git
cd Riemann-Encabulator-2
git rev-parse HEAD 'HEAD^{tree}'
cargo +1.85.1 run --quiet --manifest-path companions/analytic-core/Cargo.toml \
  --target-dir target/analytic-core --release --locked --offline -- \
  hidden-rank 1000000000 100 100 100 1/100
```

Expected output:

```text
999900
```

This Rust command returns the exact rank decision. The separate Python constructor and checker produce and replay the certificate. The [spectral lineage case study](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/SPECTRAL_LINEAGE_CASE_STUDY.md) follows the source inequality, relative-weight generalization, scalar optimization, Rust implementation, a small synthetic signal-decomposition example and certificate rejection after alteration. It identifies exactly which steps have written proofs, scalar Lean checks and executable verification.

<a id="from-discovery-to-reusable-mathematics"></a>

## Two research cycles

**Research expands the machinery.** Mathematical investigation produces constructions, inequalities and representations. Generalization and computational extraction turn them into new operators and proof methods, which become tools for subsequent research. This outer cycle currently includes human and AI-assisted analysis and implementation; sustained autonomous expansion of the engine remains a research objective.

**Discovery accumulates usable knowledge.** Within supported problem families, the engine searches for structure, proposes a law or reduction, checks it against its mathematical model and retains reusable results or methods. A later problem requires a fresh check. The [architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ARCHITECTURE.md) distinguishes mathematical proof dependencies from records explaining how a search found its answer.

<a id="mathematical-research-results"></a>

## Selected contributions

| Contribution | What the repository establishes |
| --- | --- |
| **Constructive spectral and analytical machinery** | Exact rank feasibility, negative-direction witnesses, polynomial-matrix spectral classification, singular-kernel reasoning and analytical proof graphs. Domains and unresolved assumptions are explicit in [Capabilities](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CAPABILITIES.md). |
| **Rule 14 stability and sharp sampling** | Lean checks the quantitative bound $(985/17)r\delta$ and a lower-bound family requiring linear growth with observable width. A separate written theorem gives a sharp single-period sampling threshold. [Statements and evidence](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#rule-14-stability). |
| **Countable spectral separation** | A written analytical theorem gives an exponential relative error bound for each specified divisor and fixed exterior rank, uniformly in the stated index ranges. Constants depend on the divisor. Local Lean identities and finite Python checks support parts of the argument; this is not a fully formalized theorem or an integrated Rust operation. [Spectral research](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#spectral-research). |
| **Observable reductions and generated laws** | Structure can replace a large state model with a smaller representation preserving a chosen output. In the separate 71-task theorem study, 50 model proofs were accepted: 31 sequence laws and 19 differential-equation results. The 24 Lean trajectory declarations are a subset; two accepted laws repeated supplied claims. [Theorem registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md). |

For a concrete Rule 14 consequence, take a real observable of four consecutive bits. If one update changes its average by at most $10^{-6}$ on every critical ring of length **20 or 52**, the theorem predicts its average on **any** ring from the frequency of `10` and two reference averages with error below **0.000232**. A critical ring has differing adjacent bits at half its positions. [Full hypotheses](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/THEOREMS.md#rule-14-stability).

[**Novelty and contributions**](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) separates established mathematics, research extraction, algorithmic additions, architectural contributions and candidates for mathematical originality. Each account identifies its origin, precise addition, executable method, computational significance and verification. Historical priority remains open where stated.

## Scientific evaluation

Evaluate the engine by the mathematical question it resolves, the structure it uses and the evidence it returns. A dimension reduction, a proof-size measurement and a runtime improvement measure different things. Hidden-rank decisions should be compared with other methods using the same scalar information, including structure-aware spectral bounds. [Evaluation guide and measured results](docs/PERFORMANCE.md).

The observable-search campaign illustrates the tradeoff. At 600 construction work units, `quotient-auto` verified **1,554/3,456** held-out ordered goals against **1,233/3,456** for `qualified`, gaining 321 with no lost successes. Across all attempts it verified **10.7% fewer goals per CPU hour**. The gain includes both a cheaper residual check and quotient routing. [Campaign and ablation](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#decision).

<a id="reuse-a-result-on-an-unseen-system"></a>

The accumulation study demonstrated a [specific transfer chain](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/MATHEMATICAL_COMPANIONS.md#replay-the-research-result): a degree-12 filter helps construct a degree-14 law, whose pattern of powers then helps solve an unseen system. At generation ten, method reuse found **34/50** laws, conventional reuse **47/50**, and full Hankel and rational Berlekamp–Massey each **50/50**. The study does not demonstrate sustained improvement. Replaying all 50 archived laws in Rust checks supplied answers and their minimality; it is a separate result from discovering them. [Complete comparison](docs/PERFORMANCE.md#discovery-versus-replay).

For new integer-orbit problems, use [screened recurrence search](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/dc1c65393cf2e6f25d27aaace2162cd1d4782001/docs/RESEARCH_METHODS.md#screened-recurrence-search). It skips matching laws of excessive degree and can retry a miss with the full native Hankel solver. This source-only worker verifies a fresh certificate against each supplied model. The recorded experiments above retain their original search policies.

<a id="try-the-engine"></a>
<a id="choose-a-task"></a>
<a id="documentation"></a>

## Explore the engine

| Question | Read next |
| --- | --- |
| What mathematics was added, adapted or extracted? | [Novelty and contributions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/NOVELTY.md) |
| What can I execute, and what does a successful check establish? | [Capabilities](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CAPABILITIES.md) |
| How do research, discovery, checking and memory connect? | [Architecture](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ARCHITECTURE.md) |
| Which source supports each implementation contract? | [Research extraction map](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_EXTRACTION_MAP.md) |
| How do I use it? | [Documentation home](docs/README.md), [Rust cookbook](docs/COOKBOOK.md), [API reference](docs/API.md), [mathematical foundations](docs/MATHEMATICAL_FOUNDATIONS.md) |

<a id="here-is-what-you-can-do-with-it"></a>
<a id="find-an-exact-answer-with-incomplete-inputs"></a>
<a id="check-a-calculation-from-a-research-paper"></a>

Try [a forced answer of 5,952 from incomplete inputs](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXACT_UPGRADES.md#one-answer-from-many-possible-inputs), [a portable proof of a constrained minimum](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md#2-construct-and-independently-replay-a-proof), or [88 exact certificates from the spectral research](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md). Their guides include reproduction commands and negative controls.

<a id="try-the-twelve-crate-candidate"></a>

The **2.0.0-alpha.4 source candidate** contains twelve Rust packages. From the checkout above, with Python 3.12, validate the package inventory and replay recurrence discovery, checking, storage and reuse:

```sh
python3 -B verification/replay_profile_packages.py --check-manifest
python3 -B verification/replay_mathematical_companions.py
```

Look for `Validated 12 release manifests and locks` and `Debug and release passed`. For application code, use the [mathematical companion guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/MATHEMATICAL_COMPANIONS.md).

<a id="use-the-right-mathematical-object"></a>

The bounded core has no dependencies, supports `no_std`, forbids unsafe Rust and uses caller-owned buffers. Recurrence companions use the standard library and checked `i128` arithmetic. Capacity limits, conditional premises and supported finite domains are part of each contract. [Numerics](docs/NUMERICS.md) · [Limitations](docs/LIMITATIONS.md).

## Quick start

This example uses the **published alpha.3 core**. Start in an empty directory with rustup and a host linker. To use alpha.4, follow the [local checkout instructions](docs/GETTING_STARTED.md#install-from-a-local-checkout).

```sh
rustup toolchain install 1.85.1 --profile minimal
cargo +1.85.1 new encabulator-demo --edition 2021 --bin
cd encabulator-demo
```

Add the following entry to the existing `[dependencies]` table of the application's `Cargo.toml`, then save the example below as `src/main.rs`. The package exports the Rust library `riemann_encabulator`.

```toml
riemann-encabulator-2 = "=2.0.0-alpha.3"
```

### Your first exact calculation

Add two rational numbers without floating-point rounding.

<!-- recipe: first-calculation -->
```rust
use riemann_encabulator::{rational::Rational, Error};

fn main() -> Result<(), Error> {
    let a = Rational::new(1, 2)?;
    let b = Rational::new(1, 3)?;
    let sum = a.checked_add(b)?;
    assert_eq!(sum, Rational::new(5, 6)?);
    println!("{sum}");
    Ok(())
}
```

Expected output:

```text
5/6
```

Generate the consumer lockfile, fetch the exact release, then run the program.

```sh
cargo +1.85.1 generate-lockfile
cargo +1.85.1 fetch --locked
cargo +1.85.1 run --offline --locked
```

The initial registry lookup, fetch and toolchain installation require network access. Keep the consumer lockfile for subsequent offline runs. [Source installation and using both generations](docs/GETTING_STARTED.md)

## Release status and evidence

[**2.0.0-alpha.3**](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.3) is the published twelve-crate release. The **2.0.0-alpha.4** source candidate adds [research methods](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_METHODS.md) and requires a complete replay against staged packages. The [release checklist](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ALPHA4_RELEASE_CHECKLIST.md) covers staging, independent qualification, integration, review and publication. See [release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md) for the revisions behind earlier results.

The candidate checks finite filter optima and rational intervals under separate opt-in policies. Its [worked examples](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RESEARCH_METHODS.md#replay-a-million-ordered-words) also cover a million ordered operator products with independent weights, finite memory or an external signed weight table. The default verifier keeps its 28 rules.

<a id="development-and-research"></a>

### Five earlier proof compositions in Zeta-23

The [research provenance record](docs/PROVENANCE.md#five-earlier-proof-compositions-in-zeta-23) preserves the five pinned terminal compositions, hosted kernel checks, external F2/F3 reproduction and its limitations. The [independent spectral route](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/ZETA23_CASE_STUDY.md) has a separate open unbounded estimate. These research records have distinct scopes from finite Encabulator certificates and software qualification.

<a id="license-and-citation"></a>

Apache-2.0. See [LICENSE](LICENSE), [NOTICE](NOTICE), [citation](CITATION.cff), [provenance](docs/PROVENANCE.md) and [changelog](CHANGELOG.md). Cite the exact source revision.
