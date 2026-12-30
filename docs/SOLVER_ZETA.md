# Finite Zeta workflows and coverage

The [six examples](../companions/solver/examples/zeta) are solver goals. Each fixes one mathematical scope. The [Rust provider](../companions/solver/src/zeta.rs) constructs a result and replays it against the original goal. The [Python checker](../verification/check_solver_zeta.py) independently verifies the same data. The proofs concern declared dependencies, conditional inequalities and finite arithmetic. The experiments leave Step 4's analytic estimates open.

## Reproduce the checks

Run these commands from the RE2 root. The full campaign checks all seven published windows and every prefix level supported by this provider. Omit `--full` for the smaller regression set.

```sh
export CARGO_TARGET_DIR="$PWD/target"
cargo test --locked --manifest-path companions/solver/Cargo.toml --test zeta
cargo test --locked --manifest-path companions/solver/Cargo.toml --lib zeta
cargo build --locked --release --manifest-path companions/mcp/native/Cargo.toml --bin encabulator-solver
python3 -IB companions/solver/tests/zeta_campaign.py "$CARGO_TARGET_DIR/release/encabulator-solver" --full
```

The [campaign](../companions/solver/tests/zeta_campaign.py) runs `solve` with 300,000,000 work units for construction and the same for replay, 65,536 bits and one attempt. Time columns below are wall seconds from one run on a shared Linux x86-64 host with Rust 1.100.1 and Python 3.12.16. CLI includes startup, construction and Rust replay. Python includes independent checking in the campaign process. These are observations, with no speed or regression threshold attached.

## Supplier graph and quantifiers

In [the main snapshot](https://github.com/HMarcusWH/zeta-23-lean/blob/c60de92bdcee566dcf9436fc26fecb2dc8ed09ad/PROOFS.md), five endpoints share the Alpöge–Claude arithmetic source and a sixth uses the OpenAI tensor argument. [The staged port](https://github.com/HMarcusWH/zeta-23-lean/blob/0edfc51d70ac5873c35b46bb1721d469bc357e93/research/NativeTensorStep4/README.md) adds `Finish`. The result is **seven endpoints and two declared arithmetic origins**. The C1 and S5 consumers use the same comparison. The port schedules S5 first, so `schedule` records that ordering without adding a proof edge to C1.

The [fixture](../companions/solver/examples/zeta/supplier_audit.json) is a hand-curated, compressed account of the arithmetic dependencies. To check the 16 file hashes against the two Git trees, append `--sources PATH_TO_MAIN PATH_TO_PORT` to the campaign and check out the respective revisions linked above. The [manifest](../companions/solver/tests/zeta_sources.json) maps each identifier to a tree and file. Matching these bytes does not inspect Lean declarations or reproduce the [upstream kernel audit](https://github.com/HMarcusWH/zeta-23-lean/blob/0edfc51d70ac5873c35b46bb1721d469bc357e93/research/NativeTensorStep4/audit/Audit.lean). An omitted proof dependency remains outside this model.

The same option verifies the pinned compatibility edits and [archive index](https://github.com/HMarcusWH/zeta-23-lean/blob/0edfc51d70ac5873c35b46bb1721d469bc357e93/verification/native-tensor-step4/archive/index.json), then checks both original ZIP digests before reading their inventories. It compares all 1,391 S5 object records against the ordered build, checks source tree and export digests, the separate judge and compiler, axiom lists and negative-control receipts, and reads all three declaration traces. Their intersection contains 21,497 OAI declarations. All three include the inherited `Zeta23.Poisson.PaperFT` and `Zeta23.ZetaReflect` modules. Only the S5 trace reaches `NativeTensor.S5`. These checks validate archived records without running code from either external checkout.

* `proof.lineage` compares up to 64 roots for one statement over at most 256 declared nodes. Use one statement identifier for exactly the same claim, including field, grading, sign convention and quantifier order. Body, type and structural edges enter the transitive closure. The checker rejects cycles, unknown premises, reuse of the desired statement, forbidden premises and conflicting source aliases. The proof lists unresolved ancestors and shared origins for each root. Ranking minimizes open inputs, supplied work or origin overlap in separate comparisons. Work counts each source hash and statement pair once per root. The fixture uses unit weights.
* `witness.joint` intersects **one** progression `origin + k * stride`, $k\ge0$, with up to 128 tails on the same family. It rounds the largest onset or threshold up to the first progression hit. Two arbitrary cofinal sets need not intersect, as even and odd integers illustrate. The input schema cannot substitute a second progression for a tail.
* `witness.compare` checks one failed branch. It requires a strict positive selector crossing, a prime $10^6\le q\le10^9$ and fixed context labels throughout. Fix prices $H,J$, match the admissibility class $C$, take the upper cap $B(C)$, then request exactly $B(C)+1$ from the lower input. The first common excess scale must meet both onsets. The contradiction is conditional on the named field data, excess progression and upper and lower suppliers. Arithmetic primality is checked. The labels alone establish no field or automorphism theorem.

### Optional receivers on a common hit

The campaign exercises each receiver by adding `receiver` to the [joint goal](../companions/solver/examples/zeta/frequent_eventual.json). Rational strings are in reduced form, such as `"1/12"` or `"2"`.

| Kind | Inputs | What replay checks |
| --- | --- | --- |
| `S5` | `horizon` $X$, integer `growth` $y$, `epsilon_num` $a$, `epsilon_den` $b$ | At the same $X\ge81$, check $y^b\le X^a$ and $(1+y)^b\le X^a$ separately. For $X=101$, $a/b=1/2$ and $y=10$, only the first holds. |
| `C1` | `delta`, `n` and both `even` and `odd` observations, each with `aperture`, `cutoff`, `error` | Both use the same integer aperture $n+2\le L\le8192$ and cutoff $L^4$. Compute $t=\min(\delta/12,1/8)$, require $\delta-3t>0$ and compare each nonnegative supplied error with $1/n$. |
| `shared_window` | `level` $L$, `epsilon`, `delta`, `n`, `full` and `positive` with tails named `S5` and `C1` | With $Y=L^2$, $X=L^3$, check $X/\log^2 X\ge Y$, $\log Y\ge n+2$ and $0\le E_+\le E\le Y^{\min(t,\varepsilon)}$ for the supplied numbers. The reduced exponent denominator is at most 64. |

For the first receiver, $X\ge81$ implies $\log X\ge4$ and $X/\log^2X\ge2$ by monotonicity. The third uses sufficient tests from $2/3<\log 2<7/10$ and integer bit lengths. The atanh series below gives these bounds by retaining the first term and bounding the rest geometrically. A failed sufficient test yields no inference. The returned obligations include identification of the supplied energies with the literal ramp, a cofinal one-sided cross bound, S5 transport and the both-parity C1 comparison. The single C1 aperture is an input observation. No conversion from a continuous energy to those error observations is asserted.

## Signed windows

`energy.signed_window` accepts $2\le L\le10$. The [finite kernel and comparison table](https://github.com/HMarcusWH/zeta-23-lean/blob/0edfc51d70ac5873c35b46bb1721d469bc357e93/docs/PROJECT_GUIDE.md) specify $L^2\le x<T=L^3$, $u=\operatorname{bitlength}(T)$, $K=8u$ and $A=2^K$. For prime $p=2^e v$, $1\le v<2$, floor $eA_K(2)+A_K(v)$ to a multiple of $1/A$, where

$$
 A_K(v)=2\sum_{j=0}^{K-1}\frac{((v-1)/(v+1))^{2j+1}}{2j+1}.
$$

Extend the resulting logarithm $\ell$ additively to integers. At prime powers use $\widehat\Lambda(p^j)=\ell(p)$. For every sample, the direct prime-power sum must match the convolution with the centered kernel. Group all squarefree pairs $a<c\le\lfloor\sqrt{x}\rfloor$ by $s=ac/\gcd(a,c)^2$ and sum their kernel entries to $C_s(x)$. Replay checks the ungrouped signed sum against $W(x)=\sum_s\mu(s) C_s(x)$. The reported energy sums $W(x)^2/x^2$, the diagonal sums $C_s(x)^2/x^2$ over classes, and the cross term is the signed difference. The positive-sign control replaces every nonzero Möbius sign by $+1$ before squaring.

With $N=\mathrm{lcm}(1,\ldots,T)$ and $D=N^3 A^2(T-1)(2T-1)$, the [integer implementation](../companions/solver/src/zeta/energy.rs) scales kernel entries by $D x^2$. The common energy denominator is $(DN^3)^2$. The proof hashes the four exact numerators in table order followed by the denominator as signed lowercase hexadecimal integers, each followed by LF. Display values round to six decimals, breaking ties away from zero.

| L | Samples | Pairs | Energy | Diagonal | Cross | Positive signs | Literal bounds in millionths | CLI s | Python s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 4 | 4 | 0.003604 | 0.003604 | 0.000000 | 0.003604 | 52674–1118555 | 0.00254 | 0.01134 |
| 3 | 18 | 60 | 0.016897 | 0.024852 | -0.007955 | 0.074077 | 30038–684987 | 0.00583 | 0.01617 |
| 4 | 48 | 448 | 0.018307 | 0.053593 | -0.035286 | 0.301490 | 19474–429647 | 0.02365 | 0.03393 |
| 5 | 100 | 1514 | 0.019095 | 0.074369 | -0.055274 | 0.545455 | 14165–290848 | 0.06375 | 0.06066 |
| 6 | 180 | 4552 | 0.017271 | 0.082166 | -0.064895 | 0.799826 | 10789–208507 | 0.18350 | 0.14132 |
| 8 | 448 | 25967 | 0.013594 | 0.079003 | -0.065409 | 1.221226 | 6833–121182 | 2.09360 | 0.85765 |
| 10 | 900 | 94160 | 0.010658 | 0.067999 | -0.057341 | 1.452291 | 4703–78658 | 13.46067 | 3.30863 |

All 28 published rounded entries matched across 1,698 samples and 126,705 pairs, counting overlaps. Every one of these seven small windows fails $T/\log^2 T\ge L^2$. Neither the negative cross terms nor the sample count imply a cofinal upper bound.

### Enclosing the literal real energy

The provider separately encloses the literal **full** and **positive-part** integrals. These two intervals happened to coincide at the displayed precision in the table. They concern the prime ramp, a different quantity from the signed-pair energy.

In the series, the argument is at most $1/3$. Its tail is bounded by $2\cdot3^{-(2K+1)}/((2K+1)(1-1/9))$. The checker verifies that $u$ copies of this bound are at most $1/A$. Rounding adds at most $1/A$ per prime. Thus $\epsilon=2u/A$ bounds each additive log error up to $T$, and also each prime-power weight error. All approximations are from below.

Let $\widehat P(t)=\sum_{d\le t}\widehat\Lambda(d)(1/d-1/t)$ and $\widehat\alpha=1+H_T-\ell(T)$ with harmonic sum $H_T$. The exact ramp divided by $t$ is $P(t)+1+\gamma-\log t$ with the true prime-power weights. On $[x,x+1]$ monotonicity of the prime sum and the integral comparison $0\le H_T-\log T-\gamma\le 1/T$ bound this expression between

$$
\widehat P(x)+\widehat\alpha-\ell(x+1)-2\epsilon-1/T
\quad\text{and}\quad
\widehat P(x+1)+\epsilon H_T+\widehat\alpha-\ell(x).
$$

Square the interval, taking zero as the minimum if it contains zero. Repeat after clipping below at zero. Sum both bounds over unit cells and round outwards to millionths. This direct enclosure avoids using the dyadic convolution identity as a real approximation theorem.

## Repaired prefix

`energy.prefix` accepts $2\le n\le7$. Use $J=4^n$, $m=2n$, the Möbius coefficients through $J$ and [two constant repair blocks](https://github.com/HMarcusWH/zeta-23-lean/blob/0edfc51d70ac5873c35b46bb1721d469bc357e93/Zeta23/Step4Compression/Native/ExactPrefixEnergy/Source.lean) of length $J/2$ through $2J$. The repairs enforce total mass $-2$ and reciprocal moment zero. Prefixing divisor events computes the [residual](https://github.com/HMarcusWH/zeta-23-lean/blob/0edfc51d70ac5873c35b46bb1721d469bc357e93/Zeta23/Step4Compression/Native/ExactPrefixEnergy/Residual.lean) $P_J(k)=1-\sum_d a_d\lfloor k/d\rfloor$. Its first $J$ values vanish, hence it vanishes on $[1,J+1)$.

For $w=4J$, repeated cumulative sums of the coefficients of $(1-z^w)^m$ give the fraction $q(k)$ of tuples in $\{0,\dots,w-1\}^m$ whose sum is at most $k-mw$ after division by $w^m$. Rust tests enumerate tiny tuples. The independent checker tests inclusion–exclusion throughout small examples and at the ends of the larger cutoff pieces. For all $0\le b<\lceil\log_2(8m)\rceil$, $0\le r<m$ and $A=2^b J$ evaluate at the same level

$$
 V_{b,r}=\frac1A\sum_{k=A}^{2A-1}(1-q(k))
 \left(\frac{2k+1-3A}{A}\right)^r P_J(k).
$$

The digest covers both repair numerators, the shared repair denominator, every scaled moment in increasing $(b,r)$ order and the common moment denominator. It uses the same hexadecimal convention as the window check. If $B,C$ are the harmonic sums of the two repair blocks multiplied by $\mathrm{lcm}(1,\ldots,2J)$, the denominators are $J(B-C)$ and $J(B-C)(4J)^m(J\,2^{\lceil\log_2(8m)\rceil})^m$. The maximum reports the first attaining index.

| n | J | Tests | Maximum absolute value | (b, r) | CLI s | Python s |
| ---: | ---: | ---: | ---: | --- | ---: | ---: |
| 2 | 16 | 20 | 0.183574 | (1, 2) | 0.01369 | 0.01010 |
| 3 | 64 | 36 | 0.189240 | (0, 2) | 0.03519 | 0.04404 |
| 4 | 256 | 48 | 0.695496 | (0, 2) | 0.13015 | 0.05942 |
| 5 | 1024 | 70 | 0.666558 | (0, 3) | 0.78065 | 0.47190 |
| 6 | 4096 | 84 | 2.862137 | (0, 0) | 10.78608 | 29.54723 |
| 7 | 16384 | 98 | 6.889741 | (0, 2) | 38.18053 | 63.10175 |

The largest two levels exceed the default work budget. Use the offline campaign. The Mellin identity at a selected zero, the tail estimates and uniform simultaneous cancellation remain separate mathematical obligations.

## Auditing coverage

`audit.coverage` takes a finite requirements list and up to 128 fixtures with declared coverage. For a complete instance with at most 17 requirements, dynamic programming over all masks certifies minimum cardinality. Larger instances up to 1,024 requirements and incomplete instances use a deterministic greedy choice. The result includes a witness per covered requirement, explicit missing requirements and a `minimum_certified` flag.

The campaign reads the [live route catalogue](../companions/solver/data/catalogue.json), loads each example and checks its provider selection. It asks for phase and family coverage, then drops every P10 example and requires the missing P10 result. Covering this inventory checks routing coverage only. Certifying each fixture still requires its own replay.

### Installed workflow audit

The [end-to-end test](../companions/solver/tests/end_to_end.py) also runs a [dependency audit](../companions/solver/tests/solver_coverage.py) against both installed MCP manifests and the checkout catalogue. With the matching wheel installed and both executables built, run

```sh
export ENCABULATOR_NATIVE="$CARGO_TARGET_DIR/release/encabulator-mcp-native"
python3 -IB companions/solver/tests/end_to_end.py "$CARGO_TARGET_DIR/release/encabulator-solver"
```

The full inventory requires all 70 methods and 57 solver adapters. Each method needs its own worked input, expected result, producer source, scope, declared adverse control and reachable replay adapter. Each adapter must list the independently expected checker files. The reviewer has no native producer configured. A verifier shared between adapters creates a common dependency even if the methods differ.

| Mutation to a copy of the live inventory | Expected loss |
| --- | --- |
| Remove the relation membership adapter | Four methods and one adapter |
| Remove the Zeta verifier | Six methods and six adapters |
| Add that verifier to relation membership, then remove it | Ten methods and seven adapters |
| Remove the Zeta producer source | Six construction methods. All 57 replay adapters remain available. |
| Remove the calculus checker | All 16 calculus methods and their corresponding adapters |
| Remove only the projected-cell reviewer | Green quotient and witness synchronization lose their checkers. |
| Remove only the calculus producer | All 16 construction methods disappear. Archived replay remains available. |
| Remove the common solver checker, linear checker or catalogue | All 70 paths become unavailable under the declared dependencies. |

The inherited smoke selection retains 17 requirements over the original 54 methods. The exact selector certifies a five-example minimum. With calculus the [audit](../companions/solver/tests/solver_coverage.py) has six families, three execution environments, five trust checks and four outcomes. The 18-requirement selector reports complete coverage with `minimum_certified=false`. Every recorded example belongs to exactly one family, so any cover needs at least six examples. A separate search checks an actual six-example cover against all observations. The full campaign still checks every method and adapter.

Two further controls remove the native MCP observations and the independent replay observations separately. Each must report exactly its own missing requirement. For proof mutation, the test preserves the question and its digest, then changes the relation row binding or deletes a proof component.
