# Where the mathematical results came from

[Project](../README.md) · [Guides by task](README.md) · [Complete document index](DOCUMENT_INDEX.md)

<a id="mathematical-research-results"></a>
<a id="selected-contributions"></a>
<a id="mathematical-results"></a>
<a id="what-the-research-shows"></a>

## Research applications

### Research within this repository

| Study | Finding | Evidence and scope |
| --- | --- | --- |
| [Structure discovery](../research/autonomous/README.md) | The search certified minimal linear representations for all 72 original inputs. | It achieved 46 of 61 possible reductions under the original scoring rule. A disagreement about operator order affected 17 controls. |
| [Conjecture generation](../research/theorems/README.md) | The search produced recurrence laws, polynomial first integrals and Lyapunov functions. | [Independent checks](../research/theorems/verify.py) test the proposed identities. [Lean proofs](../THEOREMS.md#integer-trajectories) cover 24 of the sequence laws. |
| [Method transfer](../THEOREMS.md#reusing-a-learned-method) | A learned filter and a pattern of powers both contributed to a later solution. | [Intervention runs](../research/accumulation/analysis/controls.csv) test how the search found it. The target model supplies the evidence for the final law. |
| [Cellular automata](../THEOREMS.md#single-period-sampling) | For a translation-invariant binary rule of radius one and a width-four observable, testing all 1,848 labelled rings of length 12 with six changes between adjacent bits can establish conservation at every length. | The general sampling argument is a written proof. Separate [Rule 14 stability bounds](../THEOREMS.md#rule-14-stability) have Lean proofs. |

[Proof registry](../THEOREMS.md) · [Prior work and attribution](../NOVELTY.md) · [Lean checks](LEAN_CHECKS.md) · [Limitations](LIMITATIONS.md)

<a id="julien-menets-independent-audit"></a>

### Research in external repositories

These projects combine the Encabulator with mathematical reasoning and project-specific code. The [prior-work review](../NOVELTY.md) treats historical priority separately from verification.

| Project | Result | What was checked |
| --- | --- | --- |
| [Norrell stabilizer rank](https://github.com/HMarcusWH/norrell-stabilizer-rank#what-changed-in-each-round) | For 12 copies of the qutrit Norrell state, the best construction in the catalogue went from **252 to 231 to 230 terms**. | [Exact witnesses](https://github.com/HMarcusWH/norrell-stabilizer-rank#try-the-benchmark) establish finite upper bounds. The bound on the asymptotic exponent did not change. |
| [Sealed graph Lie algebra challenge](https://github.com/HMarcusWH/encabulator-menet-round-1#unsealed-results-and-independent-audit) | The submission matched all four targets, H1–H4. The H3 and H4 proofs extend beyond the supplied graphs. | Julien Menet rebuilt the H1 decomposition in Lean and accepted the H3 and H4 arguments as audited prose proofs. The formal audit remains incomplete. |
| [Graph Lie algebras and Ramsey theory](https://github.com/HMarcusWH/encabulator-menet-benchmark) | The earlier public study reproduced and extended results from two papers. | Its 4,922 tool calls and 686 compiled Lean exports belong to that reproduction study, separate from the sealed challenge. |
| [Zeta-23](https://github.com/HMarcusWH/zeta-23-lean) | The research reduced a spectral estimate to 2,048 rational inequalities and two finite Fourier estimates. | [Replay of 88 portable certificates](ZETA23_CASE_STUDY.md) checks those finite claims and rejects altered goals. The unbounded estimate for this spectral route remains open. |
| [Zeta-23, sixth route](sixth-route-investigation.md) | A comparison works when the bounds apply to the same witness, prices and scales. | RE2 checks the abstract argument and polynomial examples. Applying it to exclude excess still requires the upper bound for that model. |
| [Beilinson–Soulé](beilinson-soule-investigation.md) | Two ranks of flags can be checked in one rational system. | A filling or a separating witness answers the question for the supplied dictionary. The geometric identifications remain assumptions. |

[Replay three examples](tensor-transfer.md#run-the-three-cases) to see a single choice that works across several scenarios and two results that depend on explicit assumptions.

<a id="two-research-cycles"></a>
<a id="how-one-saved-term-becomes-four"></a>

<details>
<summary>How one saved term becomes four</summary>

Chris Hunt’s formula gives 256 terms at 12 copies. Combining known blocks gives 252. The two campaigns reduced the count to 231 and then 230.

The [14-copy result](https://github.com/HMarcusWH/norrell-stabilizer-rank/blob/d57f1269714f03c1fa3c5a92d1127ddb7dac2e89/round%202/block_search/tensor_envelope_final.csv) shows how reuse works. Round 2 cut the 11-copy construction from 139 terms to 138. Taking its tensor product with a four-term construction for three copies lowered the bound from **139 × 4 = 556** to **138 × 4 = 552**.

Across the [full catalogue](https://github.com/HMarcusWH/norrell-stabilizer-rank/tree/d57f1269714f03c1fa3c5a92d1127ddb7dac2e89/results), Round 2 lowered the Round 1 upper bound for **59 of the first 100** copy counts and **659 of the first 1,000**. Many improvements follow from the same few constructions. The constructions leave optimality open.

[Check the published witnesses](https://github.com/HMarcusWH/norrell-stabilizer-rank#try-the-benchmark) · [See which identities Lean checks](https://github.com/HMarcusWH/norrell-stabilizer-rank#software-roles-and-proof-scope) · [Replay the campaigns](https://github.com/HMarcusWH/norrell-stabilizer-rank#replay-the-original-campaigns)

</details>

<details>
<summary>What the sealed challenge established and what remains unchecked</summary>

On 20 December 2026, the [audit summary](https://github.com/HMarcusWH/encabulator-menet-round-1#unsealed-results-and-independent-audit) reported agreement with the [five-round submission](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-5/SUBMISSION.md) on the H1 decomposition, seven H2 dimensions and four Smith forms, 25 H3 dimensions and four H4 classifications. The released key matched the [prior SHA-256 commitment](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-5/audit/manifest_check.txt).

- **[H3 Block Theorem](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-5/H3/README.md).** The block decomposition leads to Theorem J. For every finite simple graph $G$, the dimension of $H^2(\mathfrak{n}_G,\mathfrak{n}_G)_{-2}$ can jump only in characteristics 2 and 3.
- **[H4 Theorem C](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-4/H4/README.md).** For a finite simple graph without isolated vertices, the associated integral Lie algebra is flattening-SNF rigid exactly when the whole graph is a threshold graph. Two disjoint edges [refuted](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-3/H4/README.md#the-witnesses) the [original conjecture](https://github.com/HMarcusWH/encabulator-menet-round-1/blob/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-2/H4/README.md), which tested components separately.

The review covered the Git commit and accepted both arguments at level L3 under MESHUGAH-1.2. A fresh Mathlib build for rounds 4–5 and verification of the separate tarball remain outstanding. The [campaign](https://github.com/HMarcusWH/encabulator-menet-round-1#re-running) used [Encabulator MCP 0.2.1](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/2892cf71cf63761d4708c6916f24db4555e79e42), custom Python, mathematical reasoning and Lean.

In [Track 1 of the exchange](https://github.com/HMarcusWH/encabulator-menet-round-1/tree/f48320035b9a010460fe9bd77fe7e7cb783cfeaa/round-1/Track1), the Linux replay checked all ten headline claims. The reviewer accepted four findings about the mutation records. The project corrected the [Stern argument](../research/kits/overlap/stern.md) at zero weight. A Windows replay failure also led to the removal of a Unix statistics dependency from [Rule 35 replay](../research/kits/finite/README.md).

</details>

## Limits and open questions

Search is bounded by the supported input types, arithmetic limits and work budget. The learning experiment generates instructions from an existing set of operations. Adding a new operation still requires research and engineering. [Proof scope](ARCHITECTURE.md#which-checks-are-independent) varies by method.

**How much does live tool access help an AI research agent?** The eight-task study supplied fixed proposals. A controlled comparison would give the same agent equal budgets on unseen tasks, vary only live access to the Encabulator and have independent reviewers score the work blind.

Other [open questions](ROADMAP.md) include how to choose a solver efficiently, prove that a recurrence has the fewest nonzero terms and locate a bad observation under a stated error model.

[Known limitations](LIMITATIONS.md) · [Recorded obstructions](../qa/integration/obstructions/index.json) · [Prior work and attribution](../NOVELTY.md)
