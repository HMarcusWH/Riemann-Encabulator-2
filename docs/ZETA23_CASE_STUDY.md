# How Zeta-23 checked a spectral estimate

Zeta-23 needed to bound the cost of translating a function by the logarithms of prime powers. The research code reduced that question to **2,048 rational inequalities**. The Encabulator supplied a portable certificate for each of 86 groups of inequalities and two more certificates for the finite Fourier estimates.

The largest row ratio was about **22.351105771735**. Rounding **up** to six decimals gives the bound **22.351106** used in the paper. Anyone can check the rational calculation without trusting the optimizer or installing Zeta-23.

For the later sixth route, [follow the comparison](#follow-the-sixth-route). The 88 certificates here belong to the earlier spectral estimate.

## Reproduce the result

Run the following command at the root of the alpha.2 checkout with Python 3.12 and Node.js 22. It needs no network access, third-party Python packages or npm install. Omit `--out` to use a temporary directory. If you keep the evidence, choose a new or empty directory for each run.

```sh
python3 -B verification/replay_zeta23.py --out target/zeta23
```

Open `target/zeta23/summary.json`. Expect 88 programs, 86 blocks and 2,048 rows. Each row of the following table counts one run per program.

| Replay configuration | Accepted original goal | Rejected changed goal |
| --- | ---: | ---: |
| Node.js admission | 88 | 88 |
| Independent Python checker | 88 | 88 |
| Same Python checker with `-O` | 88 | 88 |
| **Original study total** | **264** | **264** |
| Additional native Rust replay in this checkout | 88 | 88 |

The two Python runs exercise the same implementation with and without assertions. There is one planner. The additional Rust run uses the portable proof verifier, a separate executable from `analytic-core`.

### Inspect one certificate

The `wide` directory contains a linear program, its independently calculated goal, a proof, the admission record and a goal with a single changed field. Try both goals against the same proof.

```sh
d=target/zeta23/wide
node companions/proof-runtime/cli.mjs admit "$d/lp.proof.json" "$d/lp.goal.json"
node companions/proof-runtime/cli.mjs admit "$d/lp.proof.json" "$d/lp.changed.json"
```

The first command reports `established`. The second intentionally exits with status 1 and reports `TARGET_MISMATCH`. The altered claim improves the stated minimum by exactly $10^{-9}$, leaving the objective coefficients, constraints, proposed optimizer and certificate unchanged. The [runner](../verification/replay_zeta23.py) requires a rejection specifically for a mismatched goal. A crash or resource limit fails the test.

### Add native Rust verification

With Rust 1.100.1 installed, fetch the locked dependencies once. These commands use Bash. On Windows append `.exe` to the verifier path.

```sh
manifest=companions/proof-verifier/Cargo.toml
cargo +1.100.1 fetch --locked --manifest-path "$manifest"
cargo +1.100.1 build --release --locked --offline --manifest-path "$manifest" \
  --target-dir target/zeta23-build --bin encabulator-proof-verifier
python3 -B verification/replay_zeta23.py --out target/zeta23-native \
  --native target/zeta23-build/release/encabulator-proof-verifier
```

Each `rust.json` receipt binds the proof, goal and policy by SHA-256. The runner checks the statement and requires an empty assumption list for each rational program. The [analytical integration workflow](../.github/workflows/analytical-integration.yml) runs all four configurations on Linux, macOS and Windows and retains the records for 14 days.

### Compare WebAssembly receipts

With the native evidence above, install the WebAssembly target and build the same verifier with the workflow's 64 MiB ceiling. The [batch regression](../verification/check_zeta23_wasi.mjs) makes repeated calls from one Node.js application.

```sh
rustup target add wasm32-wasip1 --toolchain 1.100.1
CARGO_TARGET_WASM32_WASIP1_RUSTFLAGS='-C link-arg=--max-memory=67108864' \
  cargo +1.100.1 build --release --locked --offline --target wasm32-wasip1 \
  --manifest-path companions/proof-verifier/Cargo.toml --target-dir target/zeta23-build
node verification/check_zeta23_wasi.mjs \
  target/zeta23-build/wasm32-wasip1/release/encabulator-proof-verifier.wasm target/zeta23-native
```

Expect 88 byte-identical native and WebAssembly receipts, 88 changed-goal rejections and two file errors passed back to the caller. This checks portability of the same Rust implementation. For details on Node.js 22 process isolation, see [repeated WebAssembly checks](../companions/proof-verifier/README.md#repeated-webassembly-checks).

## How the goals were obtained

### Two budget programs

For each support interval the paper gives four affine upper constraints on a shared quantity. The [research calculation](https://github.com/HMarcusWH/zeta-23-lean/blob/fbd709b59a68254afde03470072449ed5ec35063/research/step4-local-20261212/encabulator/filter/Filter.md#6-two-exact-encabulator-programs) rounds endpoint costs upward, turns the inequalities into equalities with four slack variables and negates the objective for a minimizer. Each program has five equations and seven nonnegative variables.

The runner independently enumerates the endpoints and pairwise line intersections. It writes the resulting optimum and point into the goal. The Node planner receives only the problem and supplies primal and dual data. Matching feasible primal and dual values certify the optimum.

| Program | Exact positive cost, the negative of the stored minimum | Floor minus cost and a $10^{-4}$ reserve |
| --- | ---: | ---: |
| `wide` | $15065625432481063/3732796200000000$ | $>0.5038$ |
| `long` | $301880603/20000000$ | $>0.6758$ |

### All 2,048 Schur rows

1. **Construct the data.** The compact filter pads the support to length $b=5.98$. The Python calculation bounds logarithms with 32 terms and a rational remainder, checks prime powers through 512 and places 96 contributing shifts on a 2,048-cell grid. It rejects a shift whose interval crosses a grid boundary.
2. **Choose positive weights.** Start at $Z=10^{14}$ in every cell. Apply 24 simultaneous integer updates, allowing for both possible adjacent cells at each shift. Only the final ratios $r_i=y_i/(Z v_i)$ enter the proof problems.
3. **Certify each maximum.** On each block, minimize $-\sum_i r_i x_i$ over nonnegative weights summing to one. The independent goal puts all weight on a largest coordinate. The proof bounds every weighted average, including every individual row. The portable dimension limit gives 85 blocks of 24 and a final block of eight.
4. **Compare the results.** The largest ratio occurs at rows 0 and 2,047, counting from zero. The [paper's Schur argument](https://github.com/HMarcusWH/zeta-23-lean/blob/fbd709b59a68254afde03470072449ed5ec35063/research/step4-local-20261212/encabulator/filter/Filter.md#84-the-prime-translations-and-their-certificates) translates the finite bound into a statement about the continuous operator.

The exact maximum in `summary.json` is

$$
\frac{6049542362132638157585240188757956311}{270659645384653744271350000000000000}
\le \frac{11175553}{500000}=22.351106.
$$

## What the spectral argument adds

In [Zeta-23 PR #340](https://github.com/HMarcusWH/zeta-23-lean/pull/340), $L$ is the support length in the logarithmic variable and the centered Fourier indices run from $-K$ to $K$. The following ranges describe the **paper arguments**. They also use the explicit formula, analytic estimates and [Platt and Trudgian's verification of zeros through height $3\cdot10^{12}$](https://arxiv.org/abs/2004.09765).

| Target in the paper | Reported range | Contribution of this example |
| --- | --- | --- |
| Full compact Weil form, unrestricted Fourier cutoff | $0<L\le5.87$ | The 86 blocks supply the rational row bound for the compact filter. The paper extends the earlier length-four argument's range. |
| Up to 1,000,001 Fourier modes | $0<L\le16$ | The `wide` budget certifies the cost used for $K\le500\,000$. |
| Up to 33 Fourier modes | $0<L\le40$ | The `long` budget certifies the cost used for $K\le16$. |
| One nine-index direction per admissible stride | $12<L\le620$ | Separate stencil argument. The built-in source replay covers only $L=49/4$, $K=4$. |

The independent spectral route still requires $H(L,\lfloor L/4\rfloor)\succ0$ for arbitrarily large $L$. This family reaches $L=40$. A positive value in one direction through 620 cannot establish positivity in every direction. Controlling the growing prime contribution without raising the verified zero height remains open. The LP replays establish neither the analytic reduction nor RH. Lean formalization and end-to-end native verification of the spectral extensions remain outstanding.

## Audit the source and related experiments

The [original runner](https://github.com/HMarcusWH/zeta-23-lean/blob/fbd709b59a68254afde03470072449ed5ec35063/research/step4-local-20261212/encabulator/filter/run.py) pins [Encabulator e4eb516](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/e4eb516643ceeae2cd2cce9cced053bfd22baafe). The local replay reconstructs just the LP inputs and goals, then compares the goals and portable proofs with two SHA-256 digests from that run. Each digest covers the concatenated canonical files in the order `wide`, `long`, `schur/0000` through `schur/2040` in steps of 24. [Regression controls](../verification/test_replay_zeta23.py) check the tail block, row cap, altered goals and rejection behavior.

The [four research programs and their commands](https://github.com/HMarcusWH/zeta-23-lean/tree/fbd709b59a68254afde03470072449ed5ec35063/research/step4-local-20261212/encabulator) include three other experiments. Their counts are separate from the 88 filter programs.

- **Stencil.** The 19 source intervals at $L=49/4$ give a conditional Rayleigh quotient between $3.6394811353\cdot10^{-16}$ and $3.6394811418\cdot10^{-16}$. The check concerns one direction. The smallest eigenvalue remains a separate question.
- **Ramp.** The companion checks moments on two supported windows. The research script extends the calculation to mixed signs and reports the first negative integer sample of the raw ramp at 21,319.
- **Products.** The study compares 349 pairs and 297 perturbations. The runtime verifies 401 lifted certificates, rejects 401 damaged dual multipliers and solves 50 smaller programs directly.

The 54 earlier research programs belong to the [Zeta-23 research inventory](https://github.com/HMarcusWH/zeta-23-lean/tree/fbd709b59a68254afde03470072449ed5ec35063/research/step4-local-20261212). They are outside this regression test. See the [original evidence bundle](https://drive.google.com/file/d/1CR9p3MK0Vzo_i6cJ_5gjWZlnWppWmP2l/view) and [research folder](https://drive.google.com/drive/folders/1sF66eM15qDermQzDx2ShGodTjz24G0E5) for the associated records.

## Follow the sixth route

The [sixth terminal composition](PROVENANCE.md#sixth-terminal-composition-in-zeta-23) uses OpenAI tensor arithmetic. To understand what transfers, [trace the argument backwards](sixth-route-investigation.md#trace-the-comparison) from the exclusion of frequent excess. Fix the price and the admissibility budget, obtain a cap for every allowed witness, then ask for a witness with greater gain. Both estimates must apply on the same scale. Even and odd scales can each occur arbitrarily late without ever meeting.

[Run the local examples](RESEARCH_METHODS.md#check-a-transfer-in-the-current-checkout) to test a common choice of lifts and an explicit gain bound. The [Lean proofs and controls](../companions/discovery/gain-lean/README.md) isolate the comparison and triangular substitution. The arithmetic estimates needed for the original endpoint remain upstream.
