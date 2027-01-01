# Riemann Encabulator 2.0 release status

**Candidate · [Rust 2.0.0-alpha.15 and MCP 0.13.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.15)** · [Source walkthrough](ALPHA15.md) · [Test a local build](GETTING_STARTED.md#install-from-a-local-checkout) · [Upgrade](#moving-to-alpha15)

## Current source checkout

[Corrections after Alpha 14](ALPHA15.md#post-release-corrections) apply to the current source. The published tag, packages and their evidence retain their original contents. The independent human E6 review remains pending.

Alpha 15 pairs twelve Rust packages with MCP 0.13.0, private worker 0.6.1, solver 0.3.1 and Python proof SDK 2.0.0a5. The seven profiles expose 160 distinct tools, including 157 in the default profile. See [compatible components](ALPHA15.md#compatible-components), [projective filling proofs](ISSUE-84.md) and [input limits](ALPHA15.md#check-the-input-limits).

## Alpha.15 release evidence

Build from a [reviewed source commit](ALPHA15.md#select-the-source) while qualification is pending. The [checklist](ALPHA15_RELEASE_CHECKLIST.md) covers the pull request, the protected branch, the full MCP run, package staging, production qualification and research integration. A registry link or a version pin alone does not establish publication.

<a id="latest-published-release"></a>

## Alpha.14 release evidence

[Alpha 14 and MCP 0.12.0](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.14) were built from [0d59ed87](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/0d59ed87895fb329713e264f4d50cfa929e2a611). Use the [published checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.14/SHA256SUMS), [matching components](ALPHA14.md#compatible-components) and [original checklist](ALPHA14_RELEASE_CHECKLIST.md) for historical replay. The [subsequent corrections](ALPHA15.md#post-release-corrections) require a new build.

## Alpha.13 release evidence

The [Alpha 13 tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.13) points to [`d24974c1`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d24974c1dbf8c2d926fb1fb29f3c1a84b1feef5b), tree `ee4290f79f59a9c42b6a29756f5546d49fe996c3`. Keep the [matching components](ALPHA13.md#compatible-components) together for historical replay. The [benchmark records](../verification/measurements/alpha13/RESULTS.md) identify their own inputs and hosts.

### Alpha 13 qualification

The [Alpha 13 decision](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/0ca7172f6b15ba3aa01c638354d9f361a949b595/release-control/owner-release.json) records [package staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52837597030/attempts/1), [protected qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52840108575/attempts/1) and [research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52840216914/attempts/1). This technical prerelease covered Linux and Windows. The [release notes](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/0ca7172f6b15ba3aa01c638354d9f361a949b595/release-control/RELEASE_NOTES.md) record macOS as untested and independent E6 review as pending.

[Full MCP campaign](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52838848759) · [Solver SDK](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52837596883) · [Publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52857948288) · [Public installation](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52858657268)

### Published downloads

| Install | Download | Verify |
| --- | --- | --- |
| Rust libraries and commands | [Twelve crates](../verification/release-packages-alpha13.json) | [Registry checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/0ca7172f6b15ba3aa01c638354d9f361a949b595/release-control/published-downloads.json) |
| Full MCP on Linux x86-64 | [Bundle](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.13/encabulator-full-linux-x86_64-0.11.0.zip) | [Installation and self-tests](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d24974c1dbf8c2d926fb1fb29f3c1a84b1feef5b/companions/mcp/README.md#use-the-tested-linux-bundle) |
| MCP Python package | [Installer ZIP](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.13/encabulator-mcp-0.11.0.zip) · [Wheel](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.13/riemann_encabulator_mcp-0.11.0-py3-none-any.whl) · [Source](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.13/riemann_encabulator_mcp-0.11.0.tar.gz) | [Wheel instructions](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d24974c1dbf8c2d926fb1fb29f3c1a84b1feef5b/companions/mcp/README.md#install-the-wheel) |
| Rust solver SDK | [Standalone client](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.13/solver-sdk.zip) · [Checksum](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.13/solver-sdk.zip.sha256) | [External Rust client](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/d24974c1dbf8c2d926fb1fb29f3c1a84b1feef5b/docs/ALPHA13_RELEASE_CHECKLIST.md#verify-historical-coverage-and-the-sdk) |

Compare the Alpha 13 downloads with [SHA256SUMS](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.13/SHA256SUMS) and the [public download record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/0ca7172f6b15ba3aa01c638354d9f361a949b595/release-control/published-downloads.json) before installation. The SDK includes the solver as a local Rust dependency. The registry packages have their own [upgrade instructions](#upgrading-a-rust-application).

## Alpha.12 release evidence

The [alpha.12 tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.12) points to [`9f10857a`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/9f10857a158088fe0bf6ec92f1fdf58dbdb9749c), tree `607fd89a741feb6d2c576e540e3da3b396fd8574`. The [release manifest](../verification/release-packages-alpha12.json) gives the package order.

| Check | Evidence |
| --- | --- |
| Package staging | [Staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52642437061/attempts/1) matched twelve crate archives across Linux, Windows and Intel macOS. A separate [Linux build](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/4abcf7dccbb5934e561f913cc01a0852f4239437/release-control/local-linux-audit.json) reproduced the archives byte for byte. |
| Protected qualification | [Three-host qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52644061176/attempts/1) and [independent report replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52646112623/attempts/1) covered 207 bounded-core contracts, 5,276 reference cases, 269 controls and 65 recipes. |
| Research integration | [Six lanes](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52643713141/attempts/1) checked 63 case records against the staged archives. |
| Solver | [Construction and independent replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52642437142/attempts/1) exercised the installed solver, proof checks and external Rust application. The SDK contains 343 hashed files and a manifest. |
| MCP | [Installed packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52642436998/attempts/1) · [Intel macOS installation and Linux lift, resume and coverage tests](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52644255707/attempts/1) · [Distribution checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/4abcf7dccbb5934e561f913cc01a0852f4239437/release-control/mcp-distribution.json) |
| Analytical integration | [Three platforms](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52642437028/attempts/1) |
| Publication | [Protected publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52646914099/attempts/1) · [Public download checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52647451087/attempts/1) · [Machine-readable results](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/4abcf7dccbb5934e561f913cc01a0852f4239437/release-control/published-downloads.json) |

The public checks fetched all twelve crates and seven release files without credentials. A fresh Rust consumer used the registry packages. The wheel rebuilt from the source distribution matched the published wheel's contents. All seven installed MCP profiles passed their examples. The external Rust application replayed F2 with Lean 4.37.1.

This technical prerelease leaves independent E6 review pending. The [finite research operations](INTEGRATED-48.md#proof-boundary) carry their own evidence and limits.

## Alpha.11 release evidence

The [alpha.11 tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.11) points to [`33286cb3`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/33286cb36dc2f90e27dacb76e0f907ab80747d94), tree `c62c3a30247f20aa191a14a5df2fab054f6a47f9`. The [release manifest](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/33286cb36dc2f90e27dacb76e0f907ab80747d94/verification/release-packages-alpha11.json) gives the package order.

| Check | Evidence |
| --- | --- |
| Package staging | [Attempt 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254859/attempts/1) matched all twelve archives and the consumer lockfile across Linux, Windows and Intel macOS. |
| Protected qualification | [Attempt 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52434098386/attempts/1) checked 207 bounded-core contracts, 5,276 reference cases, 269 negative controls and 65 recipes. |
| Research integration | [Attempt 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52434377424/attempts/1) checked six lanes against the twelve staged archives. |
| Solver and SDK | [Attempt 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254838/attempts/1) replayed both proof archives without a producer and verified F2 in Lean from an external Rust application. |
| MCP installations | [Linux artifacts](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254772/job/162197865986) and [Windows](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254772/job/162197866109) passed on the first attempt. The [first macOS job](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254772/job/162197865658) was cancelled before testing. The [macOS retry](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254772/job/162211533142) passed. The manual lift, resume and coverage checks passed [28 tests locally](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5b395afe94c6356f6fbfa1a6938a18b4670c3475/release-control/mcp-distribution.json). |
| Installed replay | [Separate producer and reviewer](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52437763521/attempts/1) checked 240 requests using the wheel rebuilt from the source distribution. The reviewer reproduced 192 formal receipts and rejected all 768 alterations. |
| Analytical integration | After two cancellations before runner assignment, [attempt 3](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52433254876/attempts/3) passed on macOS 15, Linux and Windows. [Two additional Mac runs](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52439397190/attempts/1) passed on Apple silicon and Intel. |
| Publication and downloads | [Owner decision](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5b395afe94c6356f6fbfa1a6938a18b4670c3475/release-control/PUBLICATION_AUTHORIZATION.md) · [Rust publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52441174545/attempts/1) · [Asset delivery and public checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52441740537/attempts/1) · [Download record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/5b395afe94c6356f6fbfa1a6938a18b4670c3475/release-control/published-downloads.json) |

The [two 120-question panels](../verification/measurements/alpha11/README.md) produced 144 positive proofs, 48 refutations and 48 expected stops. Independent replay checked all 192 decisive results. The solver and MCP checks have separate scope from the bounded core. [Independent E6 review](END_TO_END.md#4-determine-what-qualifies-for-release) remains pending. See the [release checklist](ALPHA11_RELEASE_CHECKLIST.md).

For alpha.10 and MCP 0.8.0, use the [archived installation guide](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/docs/GETTING_STARTED.md) and [earlier release evidence](#alpha10-release-evidence).

## Alpha.10 release evidence

Published on 28 December 2026. The [public download check](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52365736825/attempts/1) fetched all 12 crates and four MCP files without credentials. Each SHA-256 digest matched its reviewed archive. The [download record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/e49f1d47b0b610bb4ca2331b361956672ba505bd/release-control/published-downloads.json) lists file sizes, checksums and public links.

The [alpha.10 tag](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.10) identifies commit [`ad6b7a45`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee), tree `be9af6146a78922eb96568423131875a162bf10e`. The [release manifest](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/verification/release-packages-alpha10.json) pins all [twelve published Rust packages](#rust-packages). Compare the registry and MCP downloads with the [release checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/e2eee2a98db88e06daefd14d4851b72798a31a95/release-control/RELEASE_NOTES.md#reviewed-files). Pair the private solver and native worker with MCP 0.8.0 from this same commit.

| Check | Evidence |
| --- | --- |
| Package staging | [Compare archives and lockfiles on Linux, Windows and Intel macOS](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52353815553) |
| Production qualification | [Review the bounded core on three hosts](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52355276915) · [Selected scope](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/ad6b7a45c85e1c9db1aa1e51b7caf12da0b6ffee/verification/epochs/production-selection.json) |
| Research integration | [Review integration against the staged packages](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52356550633) |
| Rust publication | [Compare the published archives with staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52365185722) |
| MCP distribution | [Linux build and downloads](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52353815371/job/161927994537) · [macOS installation](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52353815371/job/161949561547) · [Release assets](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.10) · [SHA-256 values](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/e2eee2a98db88e06daefd14d4851b72798a31a95/release-control/mcp-distribution.json) |

Production qualification covers 206 bounded-core contracts, 5,275 reference cases and 65 recipes. The other packages and research workflows have separate checks. [Independent E6 review](END_TO_END.md#4-determine-what-qualifies-for-release) remains pending. The [release checklist](ALPHA10_RELEASE_CHECKLIST.md) distinguishes technical qualification from publication approval.

Download the [full Linux x86-64 bundle](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.10/encabulator-full-linux-x86_64-0.8.0.zip) for all 156 default tools, or the [wheel and installer](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.10/encabulator-mcp-0.8.0.zip) for the Python base. Verify the ZIP’s SHA-256 against the [release record](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/e2eee2a98db88e06daefd14d4851b72798a31a95/release-control/RELEASE_NOTES.md#reviewed-files) before extracting it. Follow the [MCP guide](../companions/mcp/README.md) to check which tools run in your environment.

[Build alpha.10 from source](GETTING_STARTED.md#install-from-a-local-checkout) · [Package names](#rust-packages) · [Upgrade](#upgrading-a-rust-application) · [Run the checkout](END_TO_END.md) · [Earlier releases](HISTORY.md)

## Alpha.9 release evidence

The [publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52132798950/attempts/1) uploaded all twelve Rust packages from [`d6bd63f7`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d6bd63f748196c6728807f4a00d954a2ed86b5ff). Compare the [registry checksums](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.9) with the [local rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/df326fbdfa7c08cd69c0b0d218846bb9b1c69b72/release-control/local-linux-audit.json). The [published downloads](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/df326fbdfa7c08cd69c0b0d218846bb9b1c69b72/release-control/published-downloads.json) match all twelve index checksums. The bounded-core qualification covers 202 contracts, 5,271 reference cases, 264 negative controls and 65 recipes. The other packages have separate checks. Independent E6 review remains pending.

| Check | Reproduce or inspect |
| --- | --- |
| Linux, Windows and Intel macOS | [Compare package archives](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52129472476/attempts/1) |
| Production qualification | [Review the three hosts](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52129957282/attempts/1) · [Scope authorization](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/df326fbdfa7c08cd69c0b0d218846bb9b1c69b72/release-control/SCOPE_AUTHORIZATION.md) |
| Research integration | [Replay the staged archives](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52131586014/attempts/1) |
| MCP installation | [Wheel, source archive and Linux bundle](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52129472381/attempts/1) · [SHA-256 values](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/df326fbdfa7c08cd69c0b0d218846bb9b1c69b72/release-control/mcp-distribution.json) |

Download [the wheel and installer](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.9/encabulator-mcp-0.7.0.zip) or [the full Linux x86-64 bundle](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/download/v2.0.0-alpha.9/encabulator-full-linux-x86_64-0.7.0.zip) directly from the prerelease. The [tagged source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/v2.0.0-alpha.9) includes the matching native helpers. Run `python -IB -m encabulator_mcp --check-full` in the full installation to check all 154 tools.

<a id="alpha8-release-checks"></a>

## Alpha.8 release evidence

**[2.0.0-alpha.8](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.8) shipped on 26 December 2026.** The [publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52016555629/attempts/1) uploaded the twelve Rust packages from [`d15cdbb`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d15cdbbce5b474e285eb5f0fe380209eb1d5a9a4). Three packages gained library code.

| Package | Library change since [alpha.7](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.7) |
| --- | --- |
| Arbitrary precision | [New `linear` certificates](API.md#added-in-alpha8) for batch reductions, block quotients, affine support, exactness and growing windows. |
| Theorems | [`classify`](API.md#recurrence-laws-and-sparse-proofs) decides validity and minimality separately. `verify_minimal` tries a second witness prime, so it returns `Ok(true)` for some inputs where alpha.7 returned `Err(Overflow)`. |
| Proof verifier | An opt-in [sparse linear route](../companions/proof-verifier/SPARSE.md) with its own policy. |
| Multivariate | A new `laurent_check` example. The library is unchanged. |

The other eight packages change only their version. Each Cargo manifest selects a dedicated `CRATE.md` for crates.io. The [alpha.8 core page](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/v2.0.0-alpha.8/CRATE.md) shows what went in that archive.

Use the [alpha.8 checklist](ALPHA8_RELEASE_CHECKLIST.md) and [release manifest](../verification/release-packages-alpha8.json) to reproduce this release. The [release record](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.8) lists all twelve SHA-256 values. Independent E6 review remains pending.

[Package staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52010524272/attempts/1) · [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52014630131/attempts/1) · [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52013983987/attempts/1) · [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52016555629/attempts/1)

<a id="alpha7-release-checks"></a>

## Alpha.7 release evidence

**[2.0.0-alpha.7](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.7) shipped on 22 December 2026.** The [publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51111413996/attempts/1) uploaded all twelve Rust packages from [`d82dd20`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/d82dd20609d5e47e27e48c5f14e6cf6b3fd72994). This release adds the certified [`linear` module](API.md#certified-linear-algebra-in-alpha8) of the arbitrary-precision profile and [proof policy version 2](API.md#linear-certificates-in-alpha8) to the alpha.6 Rust APIs; nothing earlier is removed or changed. The other ten packages change only their version.

To reproduce this release, use its [checklist](ALPHA7_RELEASE_CHECKLIST.md), [release manifest](../verification/release-packages-alpha7.json) and the original workflow records. The [release record](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.7) lists all twelve SHA-256 values.

[Package staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51105512598/attempts/1) · [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51108832976/attempts/1) · [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51107332223/attempts/1) · [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51111413996/attempts/1)

<a id="alpha6-release-checks"></a>

## Alpha.6 release evidence

[Alpha.6](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.6) shipped twelve packages from [`61e94ff`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/61e94ffd0626c1974032a2c32d9204a851f1d602). It added the factor-free modular algebra of the integer-lattice profile. To reproduce this release, use its [checklist](ALPHA6_RELEASE_CHECKLIST.md), [release manifest](../verification/release-packages-alpha6.json) and the original workflow records. The [research kits](../research/kits/README.md) were added in subsequent source work and fall outside these checks.

[Package staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50126361465) · [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50135121216) · [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50132892315) · [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50154865640)

## Alpha.5 release evidence

[Alpha.5](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.5) shipped twelve packages from [`0887421`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/0887421903128b3a03965522a1a6e8b303800f9d). Each registry page carries its own version, API links and a tested example. To reproduce this release, use its [checklist](ALPHA5_RELEASE_CHECKLIST.md) and the original workflow records.

[Package staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49705685893) · [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49706543583) · [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49706683129) · [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49708157785)

## Alpha.4 release evidence

**[2.0.0-alpha.4](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.4) shipped on 16 December 2026.** The [publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49690945892/attempts/1) uploaded all twelve Rust packages from [`b2b979a`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/b2b979a2404fc66a3c281906887bddf491bec16a). The Python SDK, Node runtime, research workers and Lean projects have separate build instructions.

| Check | What the run established |
| --- | --- |
| [Package staging](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49686030901/attempts/1) | Linux, Windows and Intel macOS agreed on the twelve package archives. |
| [Production qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49688084225/attempts/1) | The bounded core passed 5,271 reference cases, 264 negative controls and 65 recipes. The report covers the selected core contracts. |
| [Research integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49688090013/attempts/1) | Six runs covered [41 groups](../qa/integration/README.md). The final report matched the selected staging attempt and all twelve package hashes. |
| [Publication](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49690945892/attempts/1) | A registry consumer checked the packages. Both installed commands and the twelve versioned docs.rs pages passed. The [tag and release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.4) identify the source and all twelve SHA-256 values. |

To reproduce alpha.4, use the [archived source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/b2b979a2404fc66a3c281906887bddf491bec16a) and its [release checklist](ALPHA4_RELEASE_CHECKLIST.md). The README in the original core archive still shows the earlier alpha.3 dependency. Use `=2.0.0-alpha.4` to reproduce that Rust release.

<a id="trying-alpha4-alongside-alpha3"></a>

<a id="moving-to-alpha9"></a>

<a id="moving-to-alpha10"></a>

<a id="moving-to-alpha11"></a>

<a id="moving-to-alpha12"></a>

<a id="moving-to-alpha13"></a>

<a id="moving-to-alpha14"></a>

## Moving to alpha.15

Use a separate consumer application to test [the registry packages](#rust-packages) before updating your production lockfile.

| Your application uses | What to keep or change |
| --- | --- |
| Rust libraries | Test with a separate lockfile. Pin each direct Encabulator dependency to `=2.0.0-alpha.15` in your application, resolve the new lockfile and review the diff. Run `cargo +1.100.1 tree --locked -d` to spot duplicate dependencies, especially distinct copies of the core. |
| MCP and solver cases | Rebuild [the worker and solver](ALPHA15.md#compatible-components) alongside MCP 0.13.0. Replay old cases with their original reviewer. Restart from the original question after a registry or version change. |
| Saved recurrence laws | Preserve the models used to check them. Use the three [Rust recurrence libraries](MATHEMATICAL_COMPANIONS.md) from the same revision. The [screened search worker](RESEARCH_METHODS.md#screened-recurrence-search) runs from the research checkout. |
| Portable proofs | Rebuild the [verifier](../companions/proof-verifier/README.md) and compare the rule registry and verifier source digests with your own pins before updating them. Replay a known goal and an altered goal. Retain the expected goal independently of the proposer. |
| Positive-real filters | Select the [optimum or interval policy](../companions/proof-verifier/RULES.md) explicitly. The default policy rejects both. |
| Linear certificates above 24 variables | Select [policy version 2](../companions/proof-verifier/RULES.md#linear-policy-version-2) with `linear_policy()` or the `linear-policy` command. The default policy still refuses them. |
| Python or Node | Pair the alpha.15 verifier with the [Python wheel](../companions/python-sdk/README.md#use-the-delivered-wheel) at `2.0.0a5` and the [private Node runtime](../companions/proof-runtime/package.json) at `0.2.0` from the same commit. Record the file digests. The Node version alone cannot identify the checkout. |

### Upgrading a Rust application

Set every direct Encabulator requirement to `=2.0.0-alpha.15` and regenerate the application lockfile. Check `cargo tree --locked -d` for duplicate versions. Reinstall CLI tools separately. Keep the executable used for historical receipts.

The [four native research APIs](API.md#native-research-apis-in-alpha8) use the existing arbitrary-precision, finite-combinatorics, theorem and verifier packages. The core remains dependency-free. The [kernel projection check](adr/kernel-projection.md) adds one contract to the 206 in alpha.10. Callers opt into the new functions. Existing memory snapshots retain their format. Reverify any saved law against the relevant model.

For applications coming from alpha.7, alpha.8 extended the [`linear` module](API.md#added-in-alpha8), added `theorems::classify` and added an [opt-in sparse route](../companions/proof-verifier/SPARSE.md) to the verifier. No alpha.7 signature changes. Check any code that treats `Err(Overflow)` from `verify_minimal` as final, because some of those inputs now return `Ok(true)`. From alpha.6 or earlier, also expect `num-integer` 0.1.47 in your lockfile diff.

When upgrading the verifier or WASI launcher, compare the new source identities with your saved pins. All nine archived filter cases retain their original goals, proof bytes and work counts. Check the [alpha.15 receipts](../qa/integration/filter/alpha15-receipts.json) against the [alpha.13 receipts](../qa/integration/filter/alpha13-receipts.json) alongside the [original experiment](../qa/integration/filter/receipts.json) before changing any pins. The alpha.11 default policy retains 29 rules, including `negativeGramCoordinate`. The alpha.8 policy had 28. The two filter policies are separate opt-ins.

## Rust packages

The [alpha.15 manifest](../verification/release-packages-alpha15.json) retains all [twelve alpha.13 names and imports](../verification/release-packages-alpha13.json).

| Cargo package | Purpose | Rust library | Registry |
| --- | --- | --- | --- |
| `riemann-encabulator-2` | Finite exact arithmetic | `riemann_encabulator` | [crates.io](https://crates.io/crates/riemann-encabulator-2/2.0.0-alpha.15) |
| `riemann-encabulator-2-integer-lattice` | Integer lattice | `riemann_encabulator_integer_lattice` | [crates.io](https://crates.io/crates/riemann-encabulator-2-integer-lattice/2.0.0-alpha.15) |
| `riemann-encabulator-2-arbitrary-precision` | Arbitrary precision | `riemann_encabulator_arbitrary_precision` | [crates.io](https://crates.io/crates/riemann-encabulator-2-arbitrary-precision/2.0.0-alpha.15) |
| `riemann-encabulator-2-exact-complex` | Exact complex | `riemann_encabulator_exact_complex` | [crates.io](https://crates.io/crates/riemann-encabulator-2-exact-complex/2.0.0-alpha.15) |
| `riemann-encabulator-2-finite-combinatorics` | Finite combinatorics | `riemann_encabulator_finite_combinatorics` | [crates.io](https://crates.io/crates/riemann-encabulator-2-finite-combinatorics/2.0.0-alpha.15) |
| `riemann-encabulator-2-multivariate` | Multivariate | `riemann_encabulator_multivariate` | [crates.io](https://crates.io/crates/riemann-encabulator-2-multivariate/2.0.0-alpha.15) |
| `riemann-encabulator-2-validated-real` | Validated real | `riemann_encabulator_validated_real` | [crates.io](https://crates.io/crates/riemann-encabulator-2-validated-real/2.0.0-alpha.15) |
| `riemann-encabulator-2-proof-verifier` | Offline proof replay | `encabulator_proof_verifier` | [crates.io](https://crates.io/crates/riemann-encabulator-2-proof-verifier/2.0.0-alpha.15) |
| `riemann-encabulator-2-analytic-core` | Finite Fourier, rank and scalar checks | `analytic_core` | [crates.io](https://crates.io/crates/riemann-encabulator-2-analytic-core/2.0.0-alpha.15) |
| `riemann-encabulator-2-discovery` | Observable reduction and exact samples | `riemann_encabulator_discovery` | [crates.io](https://crates.io/crates/riemann-encabulator-2-discovery/2.0.0-alpha.15) |
| `riemann-encabulator-2-theorems` | Recurrence search and model verification | `riemann_encabulator_theorems` | [crates.io](https://crates.io/crates/riemann-encabulator-2-theorems/2.0.0-alpha.15) |
| `riemann-encabulator-2-accumulation` | Storage and reuse of checked laws | `riemann_encabulator_accumulation` | [crates.io](https://crates.io/crates/riemann-encabulator-2-accumulation/2.0.0-alpha.15) |

The proof verifier and analytical checker also install `encabulator-proof-verifier` and `analytic-core`, respectively. The [getting-started guide](GETTING_STARTED.md) shows how to select the successor and use both generations from one program.

## How to verify a release

| Question | Evidence to inspect |
| --- | --- |
| Which code produced this result? | Record the commit and tree from the [source walkthrough](END_TO_END.md). The [twelve-package checkpoint](#before-alpha2) and [earlier analytical integration](#analytical-integration-checkpoint) cover different revisions. |
| Which bytes did Cargo package? | Match the commit and SHA-256 of each archive in the [Linux and Windows staging report](RUST_CRATE_PREPARATION.md#review-a-hosted-candidate). A local audit covers one host. |
| What did the production review cover? | The [bounded-core selection](../verification/epochs/production-selection.json) names the inherited scope and its extensions. Check the [independently approved scope and protected qualification](../verification/epochs/README.md#hosted-production-qualification-v1) for the exact candidate. The companion tools have separate tests. |
| Is the release on crates.io? | Check [all twelve registry pages](#rust-packages) and verify each download against the staged archive for this exact revision. Earlier checksums apply only to their own release. |

## What has been tested

### Alpha.11 measurements and checks

Use the [workflow panels](../verification/measurements/workflows/README.md) to replay solver, planner, delivery and client experiments. The [performance guide](PERFORMANCE.md) distinguishes these tests from the [release checks](#alpha11-release-evidence) and the historical timings below.

### Alpha.9 measurements and checks

The [replay guide](../verification/measurements/alpha9/README.md) pairs every benchmark family with its original instructions. See the [complete tables](../verification/measurements/alpha9/RESULTS.md) for all 48 Rust calls, the two native passes, discovery budgets, proof outcomes and MCP costs. The [release integration run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/52131586014/attempts/1) checked 41 distinct groups across six lanes. The [local verification suite](../verification/README.md) ran 775 tests including the four opt-in Beilinson–Soulé cases.

### Alpha.4 research measurements

The [recurrence comparison](RECURRENCE_SOLVERS.md) covers [dc1c653](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/dc1c65393cf2e6f25d27aaace2162cd1d4782001). It separates recovering a scalar law, forecasting hidden terms and verifying a law across initial states. [Performance records](PERFORMANCE.md) identify their own inputs, revisions and timing methods. These measurements describe the source under test. Release review uses the exact staged archives.

<a id="twelve-package-candidate"></a>

### Before alpha.2

**Historical checkpoint before alpha.2.** The twelve-package source and research were merged to `main` at [`179cf00`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/179cf0019691cd28bd111de88c24a6ceb5d64694). The following local Linux x86-64 checks cover the earlier [PR #25](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/25) checkpoint [`78742b2`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/78742b2311392f5046ca0cc94400d14b13d30992), tree `ff5a955cbd3bb0e1571eb7efaa8458ba08ab01f0`. Use that revision to reproduce the figures. New commits require fresh evidence; the [December 2026 rerun](../INTEGRATED-BUILD.md#what-passed-in-the-december-2026-rerun) records the current counts.

| Check | Result | Reproduce |
| --- | --- | --- |
| Source packages | Rust 1.85.1 passed 597 unit and integration tests plus 17 documentation tests in each mode. The three recurrence libraries account for 28 of those 614 passes. | [Run all twelve manifests](../INTEGRATED-BUILD.md#test-all-twelve-rust-packages) |
| Recurrence reuse | A saved filter helped recover a second law. Its support transferred to a third problem. The verifier established minimality for all 50 supplied laws and refused all 50 altered versions. | [Run the replay](../INTEGRATED-BUILD.md#run-the-mathematical-companions) |
| Finite core | The Linux preview replayed 5,271 exact cases and 65 packaged recipes per mode on this tree. | [Preview runner](../verification/run_production_preview.py) |
| Cargo archives | All 12 archives passed inspection. Both installed commands ran. The external consumer ran with Rust 1.85.0 in debug and 1.85.1 in release. Six crates also compiled for the embedded target. | [Audit the archives](RUST_CRATE_PREPARATION.md#reproduce-the-local-archive-audit) |

The 50 supplied laws test verification. The [research study](../research/accumulation/README.md) measures discovery separately. Its results describe the original experimental implementation.

**Historical Python discovery result at this checkpoint.** Broad discovery reproduced the same failures on this tree and on [the base revision](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/7203ed0854b973b7bfe84da8b6a1031a8e55c7c3). Nine errors involved missing fixture arguments. All 16 [proof tests](../verification/test_check_proof_v1.py) passed when given the fixtures generated by the [preview procedure](../.github/workflows/production-preview.yml). The remaining 21 entries included 19 [graph checks](../verification/test_graph.py) blocked by the `P16B2-LOCAL-ACCUMULATOR` source pin, one [evidence path check](../verification/test_evidence.py) and one [qualification test locator](../verification/test_qualification_support.py).

**Post-merge verification follow-up.** The current harness resolves those setup failures by keeping legacy tests on the [exact inherited commit and tree](../verification/legacy_test_fixture.py) and generating temporary proof fixtures during ordinary unittest discovery. Explicit receipt bundles remain a separate supported input. The [preview workflow](../.github/workflows/production-preview.yml) runs both paths, while the production-scope tests continue to exercise the current additive selection. [Run the regression suites](../CONTRIBUTING.md#check-verification-regressions) for the selected checkout. These changes preserve the runtime validators, historical source pins and publication gates; independent qualification of the final candidate remains separate.

### Earlier evidence

The [PR #20 replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/ee1450ea037b81877cc7270d4801ae649e3966fa) covered nine Cargo archives at tree `e6f940d6fcc29b93eaa1dc05d18d71d5308c89a9`. It predates the discovery, theorems and accumulation crates.

The [historical performance comparison](PERFORMANCE.md#alpha1-and-alpha2-on-the-same-inputs) identifies the revisions timed on identical inputs. In the [Zeta-23 case study](ZETA23_CASE_STUDY.md), Node and two Python modes replayed certificates for 88 rational linear programs. All 264 comparisons with the intended goals passed and all 264 altered goals were rejected. The additional native Rust run accepted all 88 certificates and rejected all 88 changed goals. The spectral estimates depend on separate mathematical arguments.

### Release decision

The [alpha.7 publisher](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/51111413996/attempts/1) completed these checks. Use the following procedure for any subsequent release.

Before any upload, review the [twelve-package publisher](../verification/publish_crates.py), stage the final protected `main` commit on Linux and Windows, qualify its bounded core independently, replay the [integration tests](../.github/workflows/research-integration.yml) against the reviewed staging attempt and obtain the owner's release decision. [Review the evidence](RUST_CRATE_PREPARATION.md#before-changing-the-registry-instructions) for that exact commit, including after documentation changes.

## Moving from alpha.1 to alpha.2

This historical migration introduced four additional crates. Keep the 1.x predecessor and the two 2.0 prereleases distinct.

1. Preserve the application's lockfile and proof inputs. The [alpha.1 release](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.1) identifies the original eight packages.
2. In a separate application, pin the packages you use to `=2.0.0-alpha.2` from the [published set](https://github.com/HMarcusWH/Riemann-Encabulator-2/releases/tag/v2.0.0-alpha.2). The eight original imports are unchanged. Check for duplicate dependencies with `cargo +1.85.1 tree --locked -d`.
3. Keep `encabulator-proof-verifier` for portable proofs. Add `analytic-core` for finite Fourier, rank and scalar checks. For recurrences, use `discovery` across initial states, `theorems` to fit or check one orbit and `accumulation` to retain laws for reuse. Keep the original model for replay.
4. Use the [alpha.2 source](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/f8169b150b069919f16097961994059162c61d1e) for the corresponding Python SDK, Node runtime and proof examples. The [historical checklist](ALPHA2_RELEASE_CHECKLIST.md) points to the original archive procedure.

## Analytical integration checkpoint

On 12 December 2026, [PR #19](https://github.com/HMarcusWH/Riemann-Encabulator-2/pull/19) passed 36 jobs in ten workflows at [`a3ec329`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a3ec329a0bf5b91e9cbf9d98625a6e6f0a864262), including [analytical integration](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49013254306), [proof verification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49013254294) and [three-host package reconciliation](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/49013254332).

The [merge commit](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/7203ed0854b973b7bfe84da8b6a1031a8e55c7c3) and that PR head share tree `8e59b4ebfbe2f8ce512e3dfe2ee0dfb6795b8cd6`. Cargo also records the commit inside each archive. Use fresh staging for the commit being released, including after a documentation change. See [crate preparation](RUST_CRATE_PREPARATION.md).

## Historical build checkpoint

On 3 December 2026, all 28 jobs in nine push workflows passed on merged
commit [`cce95268`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/cce9526816dc9e84fabfca98d345925a9939372e),
tree `48066b67a929c4d65e5eb6e30c0682e1dd90f8a7`. The rehearsal reproduced
5,271 exact cases, 264 controls and 65 recipes per Rust build profile. Linux,
Windows and macOS produced matching core package bytes. Use each later
candidate's own commit and workflow attempt when reviewing it.
[Scope inventory](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005642) ·
[Three-host rehearsal](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/47134005199)

The original selection recorded 202 contracts and 3,278 public API entries. The external Rust consumer probed 524 function and method signatures and 1,366 trait entries. Use each later candidate's own [scope report](../.github/workflows/production-scope-draft.yml) for its API inventory. Stable release also requires independent review of the evidence (E6) and the owner's decision.

The [expansion build status](EXPANSION_BUILD_STATUS.md) lists the optional
proof, mathematics and consumer packages. The [end-to-end guide](END_TO_END.md)
shows how to build, use, test and review the candidate.

## Mathematical and engineering scope

These tables map the finite scope of build specification v1.8 to its implementations
and review obligations. The [authored selection](../verification/epochs/production-selection.json)
identifies each proposed fragment. Independent admission is open for the entire selection.

| Cards | Preview implementation and remaining work |
|---|---|
| P16a.1, P16a.2 | The imported epoch preserves the original 1.x contracts, API, compiler policy, fixtures, controls and recipes. The additive verifier reconstructs the committed selection from its named fragments. External approval and reconciliation of the resulting production receipts remain open. |
| P16b.1, P16b.2 | D1 measurements and the native i128 profile support the bounded rational backend. The authored wide-arithmetic fragment covers checked rational arithmetic, fixed-width integer storage, denominator-aware sums and scaled shifted-factor checks. The independent review covers the selected domains and capacity measurements. |
| P17a, P17b | The proposed Gram and completion fragment binds constructive witnesses, independent exact cases and pinned formal and local sources. The proposed scope also covers X01 real two-translate blocks. Integrated admission is pending. |
| P18a, P18b | The proposed selector and transfer fragment binds conservation, survivor energy and calibration to independently regenerated exact cases. Source and arithmetic review and selected-range capacity evidence remain open. |
| P19a–P19c | The centered-moment, jet and grouped Hermite fragment records six contract families, 113 independently regenerated cases, eight controls, two recipes and 11 exact function signatures. Local Rust tests, both Python oracle modes and external typed probes passed. Review the selected contracts and rerun them as part of the approved integrated candidate. |
| P20a | The elimination fragment proposes five contracts for bounded determinants, square nonsingularity, independent rank certificates and the fixed-width integer representation. Both Python modes regenerated 1,979 paired cases. Pinned compiler comparison matched 116 API entries, and the standalone Rust probe checked 1,625 matrices and the full Hilbert-32 determinant in both build profiles. Review the selected contracts and measured resource envelope for integrated qualification. |
| P20b | The exact-system fragment records the original-coordinate system contract family, 432 independent cases, two controls, one recipe and seven function signatures. Local Rust tests, both Python oracle modes and external typed probes passed. Review the selected contract and rerun it in the approved integrated candidate. |
| P21a–P21c | Three proposed scope fragments bind canonical response, Schur witnesses, exact inertia and the shell ledger to typed external probes and independent exact fixtures. The finite strict-negative and zero-boundary cases have distinct coverage. Integrated admission is pending. |
| P22a–P22c | Three proposed scope fragments bind physical metrics and moment charts, verified Sylvester separation, Schur coefficient jets and whole-complement leakage to 61 exact cases. The native P22a declarations have a pinned replay. Independent specialization and resource review remain open. |
| P23a | The proposed stopping-tree fragment owns three contracts, 35 independently regenerated cases, three controls and one recipe. The formal source replay covers the stopping cover, high path and signed charge branch principles. Capacity review and integrated admission remain open. |
| P23b | The proposed signed spectral and Abel fragment adds 59 exact cases and covers poles, cancellation, strict gaps and terminal endpoints. The pinned Lean source replays under both trust settings. Integrated admission is pending. |
| P23c | The [finite-arithmetic fragment](../verification/scope_fragments/p23c-finite-arithmetic.json) identifies the contracts, sources and recipes for finite Dirichlet arithmetic, Möbius/hyperbola identities and supplied-polynomial moment compression. Independent source review includes the distinction between kernel approximation, rank-one and corner terms. |
| P24 | The bounded-core production proposal commits the exact additive selection and generated registries. The collector reports 202 authored contracts and 5,271 exact replay cases. Independent admission and the release decision follow the separately authenticated review track. |

P16v is parallel research. P20m.1 and P20m.2 are conditional acceleration
cards. Keep any selected modular method or Dixon acceleration tied to an
exact verified fallback, matched measurements and its own review. Log any
heavier arithmetic that a selected operation needs when a cheaper alternative
cannot deliver the same operation.

## Extended finite scope

| Card | Completion required |
|---|---|
| X01 | Implemented robust witnesses and real equal-diagonal blocks with independent shipped checks and an exact Lean source replay. Complete admission. |
| X02 | The proposed finite fragment covers moment filtration, centered embedding and cubic charts with 136 exact cases. The native source audit leaves normalized predecessor collapse and full native filtration correspondence open. |
| X03 | The proposed moment-jet fragment binds scaled ordinary coefficients, the finite Riesz step and seam checks to seven exact fixtures, three controls and pinned mathematical sources. Integrated admission is pending. |
| X04 | Monic Laguerre, exact factorial moments and rational shifted monic norm factors have code, exact fixtures and a recipe. Complete admission. |
| X05 | The proposed Laurent fragment owns signed-precision arithmetic, paired affine corrections, leading coefficients and conditional Cauchy budgets. It binds 230 exact fixtures, seven controls, one recipe and pinned Lean declarations with explicit analytic premises. Integrated admission is pending. |
| X06 | Implemented verified metric projection, exact least squares and complete Gram innovation. Complete admission. |
| X07 | Implemented exact primal, dual and three-channel residual certificate checks. Complete admission. |
| X08 | The proposed recovery and observability fragment binds minimum-norm recovery, observation Grams and complete blind-kernel checks to 14 exact cases. The S08 fragment owns the shared observation module path. Integrated admission is pending. |
| X09 | The proposed grouped Laplace fragment owns 50 exact Gram cases, nine bordered-innovation cases, two controls and one recipe. The Lean diagonal norm anchors the diagonal formula, with paper and local arguments for the grouped and innovation contracts. Integrated admission is pending. |
| X10 | Implemented ground, first-birth and shifted inertia brackets on the actual Schur and physical-metric primitives. Complete admission. |
| X11 | Implemented finite rank-one spectral transport, verified whole eigenspaces and tie-safe determinant identities. Complete admission. |
| X12 | The proposed fragments register exact regular shifts, characteristic and Bézout certificates, and checked sparse frequencies with 106 exact cases and six negative controls. Integrated admission is pending. |
| X13 | The proposed contact fragment registers stationary curvature, full-kernel first-jet compression and mixed polarization with 11 exact cases. Integrated admission is pending. |
| X14 | Implemented filtered exact half-aperture forms, structured signed minors and finite Poincaré checks. Complete native source and admission review. |
| X15 | The real finite Stieltjes, resolvent and signed Pick implementation checks complete sampled entries and exact signed inertia. Complete admission. |
| X16 | The bounded implementation `1bbd471c888a934ca9e8d1d82dfbe021ad24baad` supplies finite Möbius divisor defects and squarefree omission checks, with an independent fixture generator. Qualify its exact selected contract, API, cases, controls and recipe. |
| X17 | The proposed periodic fragment binds exact Abel-tail certificates, fractional parts, Bernoulli cells and scaled Fejér observables to 35 independent cases, three controls and one recipe. Its finite Lean anchors and local infinite-tail argument have distinct source roles. Integrated admission is pending. |
| X18 | The proposed product-kernel fragment binds the signed alias ledger and the complete alias polynomial certificate to 14 dense exact cases, two controls and one recipe. The finite identity and error bound have local arguments with paper context. Integrated admission is pending. |
| X19 | The proposed signed-atom fragment maps 72 exact cases to canonical Jordan tables, weighted variation and endpoint handling. Integrated admission is pending. |
| X20 | Implemented guarded exact moments, selected-part Young, disk and same-horizon comparison, and bipolar survivor budgets. The S02 operator specialization has its own composition. |

| Card | Completion required |
|---|---|
| S01 | The proposed metric residual iteration contract binds the actual adjoint, finite step and trace checks, and kernel obstruction to 72 exact adaptive cases, three controls, and one recipe. Integrated admission is pending. |
| S02 | The proposed signed-window fragment binds metric exchange, whole-operator bounds and matched windows to 33 exact cases. Seven native declarations have a pinned Lean replay. Independent specialization and admission remain open. |
| S03 | The proposed piecewise-cell fragment binds exact refined integrals, one-sided jets, sufficient Bernstein and Lipschitz bounds, and finite tent and Gram formulas. It owns 48 exact integral cases, four controls and one recipe. X17 owns the periodic operations. Integrated admission is pending. |
| S04 | Implemented finite Dirichlet inverse and symbolic prime-power weights. Source eligibility retains its conditional premise. Complete admission. |
| S05 | Implemented norm-first ratios, exact rational tradeoffs and terminal checks. Complete admission. |
| S06 | The proposed spectral source fragment adds exact cases for one-level certification, the opposite floor, centered parity transport and the sharp Gram radius. Integrated admission is pending. |
| S07 | Implemented real higher-pole coefficients and supplied rational-coordinate isolation with checked cap and margins. Complete admission. |
| S08 | The proposed Krylov fragment binds complete spans, explicit starts, Gram identities and closure checks to 288 exact cases, six controls and one recipe. Integrated admission is pending. |
| S09 | Implemented the complete supplied population, fingerprint and removal ledger with the bipolar shared budget and exact fixtures. Complete admission. |

## Optional scope

| Card | Selection and review |
|---|---|
| S10 | The validated profile implements checked range integration and factorial kernel mass, tail and finite window enclosures. The [source-specific checkers](../companions/proof-runtime/domains/source-analytic.md) bind independently pinned bytes to polynomial cells, grouped higher poles, and shifted monic Laguerre tails. The S03/S07/X04 fragments are in the proposed bounded-core selection and await independent admission. |
| S11 | The [integer-lattice companion](../profiles/integer-lattice/README.md) constructs and replays both compact elementary-operation logs and dense Smith and row Hermite transformations. It also checks integral solutions, kernels, modular lifts and obstructions. The [factor-free modular contracts](../profiles/integer-lattice/README.md#factor-free-modular-algebra) add composite-modulus elimination, unit-ideal extraction, rank-one pinning, the structured lift of a geometric evaluation matrix, the two-sided rank floor and the uniform-order certificate behind the deterministic ratio search, without factoring any working modulus; their evidence is recorded as `PROPOSED` and is not part of a published release, and the lift and the ratio search have no Lean anchor at all. Independent profile admission is open. |
| S12 | The [multivariate companion](../profiles/multivariate/README.md) implements sparse exact polynomial arithmetic, substitution, normalized pairings and checked prime-power residue-ring operations. The proposed profile evidence supplies 24 exact substitution cases and 354 independently enumerated residue weights. Independent profile admission remains open. |
| S13 | The opt-in finite-combinatorics companion implements the interlacing determinant, checked sphere counts, independent table verification and lexicographic enumeration. The proposed profile evidence supplies 1,476 exact determinant cases and 32 complete sphere tables with exhaustive rank checks. Separate profile admission is pending. |
| G22 | The [exact-complex companion](../profiles/exact-complex/README.md) adds complex solves, Gram geometry, bilinear and Hermitian transformations, pole jets, Krylov and selected spectral certificates. The [validated-real companion](../profiles/validated-real/README.md) adds interval solves, elementary enclosures, complex rectangles, uniform positive-definiteness and native finite literal-ramp and right-continuous Euler–Maclaurin adapters. They check their source pin and domain, the complete finite arithmetic support or sum, and the specified endpoint and tail conventions. Independent profile admission is open. |
| D1-ALLOC | The [arbitrary-precision companion](../profiles/arbitrary-precision/README.md) provides allocation-backed signed integer and rational operations with a caller-selected bit budget. It is an opt-in heavy profile. |

## Portable proof runtime

The optional [Node proof runtime](../companions/proof-runtime/README.md) requires
Node.js 22 or later. Its deterministic planner constructs witnesses. The native
Rust verifier and WASI module check proof bytes against a separately supplied
goal and policy. The original 11 closed conclusion rules have 13 terminal cases, including
the three linear-programming outcomes. The independent Python `Fraction` checker
replays all 13 reference instances. The conditional spectral verifier additionally
records which caller-authorized hypotheses a conclusion uses.
[Closed rules](../companions/proof-verifier/RULES.md) ·
[Conditional rules](../companions/proof-verifier/CONDITIONAL.md)

In alpha.8, the [opt-in filter policies](../companions/proof-verifier/RULES.md) cover an exact optimum or a certified interval on a supplied matrix. They have separate evidence from the original 13 examples.

Lean checks all 13 original closed reference instances, the general typed checker
theorems, the conditional calculus, and the normalized signed-Gram terminal
comparison in the shipped Rust verifier. The full wire parser and Rust verifier
still have open implementation-refinement obligations. [Lean evidence registry](LEAN_CHECKS.md)

The [finite domain modules](../companions/proof-runtime/domains/README.md)
supply exact algebraic roots, bounded polynomial factorization, triangular
rational systems, rational LP and polynomial bound witnesses, and finite
geometry, topology, probability, graph, tensor and dynamics operations.
These modules run from the private Node runtime and have their own hosted checks. The core Cargo archive excludes them.

## Historical finite-core checkpoints

The first hosted preview used commit `4b7ee779ef69e93f182330b00c7c5839cfacf8a2`,
tree `63a250aee060c6bc02e8689c32d7e04d40292da0`. The historical 1.x baseline
and its receipts have their own [qualification epoch](../verification/epochs/README.md).

Recovery checkpoint [`a76809a`](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a76809a7fb892ea11ec065aaf7d66a7c2f195de8),
tree `4974fbab0d2e4630d3401bf4ad6f13231347999c`, passed all four jobs in
[preview run 46992435554](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/46992435554).
The downloaded ZIP digests matched provider metadata. Linux, macOS and
Windows agreed on 4,756 exact cases, 47 recipes in each Rust profile and
staged Cargo archive SHA-256
`3137c3d01d32c2c233f8fc5c0a3274ebb1f7c051b570641036e2dc81a2bcb3f1`.
The pinned schema-42 compiler archive also replayed successfully. Those
receipts apply to this checkpoint. The [production qualification workflow](../verification/epochs/README.md#hosted-production-qualification-v1)
requires a complete proposal and an external exact-tree approval before use.

The local P19 and P20b replay of the reference preview used Linux
`x86_64-unknown-linux-gnu`, Rust `1.85.1` commit
`4eb161250e340c8f48f66e2b929ef4a5bed7c181`, Cargo package
`2.0.0-alpha.1`, and Python `3.12.16` in normal and optimized modes.
The selected P20b signatures and enum payloads also matched Rustdoc JSON
schema 42 on inspection nightly commit
`1aeb99d248e1b0069110cb03c6f1dcc7b36fd7f3`.
The [first hosted preview run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/46982322285)
passed all three host jobs. The three downloaded report archives matched their
provider digests and recorded the same 894 exact case IDs, 24 recipes per
debug/release profile, and identical staged Cargo archive SHA-256
`1ef6ffee6745bfbcf609a10afb7b1b0e3e568fdf665de8df5db9f3a8962a09b9`.
These observations apply to the first preview commit above.

The [second hosted preview run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/46984434798)
checked commit `b2986f1b8ef89ad9daf234851df1b8dc07487221`, tree
`f13e488dd52ad5945bcabfafd00762e1fe8b4cff`. Its three downloaded reports
matched provider digests and each recorded 1,094 exact cases and 30 recipes
per Rust profile, with identical staged package SHA-256
`a746aa469f4d6579549d449166a4adcfdfe0a9ea452b6c68f2bf87bdd007feaf`.

The [third hosted preview run](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/46989112556)
checked commit `d2818dac2863567d5b214a95419db682e0531aed`, tree
`ee45a3257cb174e426c070a592e7627c7da70154`. Linux, Windows and macOS all passed.
Their independently downloaded reports matched the provider ZIP digests and
recorded 2,762 exact cases, 65 inherited controls in both checkout and
external consumer, and 45 recipes in each Rust profile. The staged Cargo
archive matched across all hosts at SHA-256
`0fe400dfd5996977f1a8291af46f20f0b645ee7ee6af94f0af02c3abb214bdf6`.
Both fresh Linux installation routes, local path and exact pinned Git
dependency, produced `5/6` from the published preview commit.

The independent Linux compiler diagnostic at local commit
`fe9ddf4c391ae79bc470cdefdf5f33f3a8e191fe` used the same tree. Schema-42
Rustdoc agreed with all 3,278 observed source declarations and preserved
all 161 inherited declarations and their checked shapes. Its raw SHA-256
was `9fe4d917a89877e47c752b825b806f10ddf60ba3bc92a2e44ca737d905e2147c`.
Later snapshots have their own compiler receipt and GitHub run.

Scope admission requires
an expectation controlled by the owner or an independent reviewer and bound
to the exact candidate tree and validator. Independent review then records
the disposition of the mathematical arguments, implementation, portability,
consumer package and provenance for that same tree. E6 and the owner's release
decision are open for the preview. See the [production epoch procedure](../verification/epochs/README.md#additive-production-epochs).

## Heavy arithmetic used in the preview

The [capacity probe](adr/p24-production-capacity.md) independently verifies
the three heavier production paths on fixed workloads and records their
caller scratch. Its host timings are informational.

| Operation | Baseline and resource disposition |
|---|---|
| H32-class exact determinant | The checked native i128 result cannot contain the reduced 1,966-bit denominator. Explicit fixed 2,048-bit caller scratch covers the measured case. Native widths remain the ordinary determinant path. |
| Complete dense Sylvester separation certificate | Matrix-free application uses one output grid. The bounded proof path materializes a square operator of order `n_left*n_right` with an explicit caller cap. A separately reviewed cheaper deterministic structured certificate is still pending. |
| Exact characteristic-polynomial coefficient proof | The baseline independently evaluates enough exact determinants to bind every coefficient. Sampling uses caller-bounded degree and checked workspace. Modular or structured speedups require their own equivalence evidence. |
| Signed Cauchy–Binet expansion | Subset verification is explicitly capped. The ordinary dense Gram path provides the independent determinant. The complete submitted minor comparison visits every selected subset. |
