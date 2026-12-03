# Riemann Encabulator 2.0 development

This page preserves the initial v1.8 extraction plan and its baseline. For implemented v1.9 work and the current release decision, see [expansion status](EXPANSION_BUILD_STATUS.md) and [release status](RELEASE_STATUS.md).

This repository starts from the complete 1.x Git history. The imported `main`
baseline is `4f7e077576c80a10bf4c953843782e8098afbf32`. It includes P15's final
consumer documentation changes and the `1.0.0-rc.1` package. The 1.x
documentation, qualification scripts, Rust package and historical source
pins are available at that commit.

The execution specification is *Riemann Encabulator 2.0, Next Extraction —
Integrated Master Build and Qualification Specification*, v1.8, dated
2026-12-01. The supplied Markdown has SHA-256
`205393939c74a3c75bad5eeb479f1299a17460d7ef3426f58562823954dd7d93`.

| Work package | Deliverable |
| --- | --- |
| P16a.1 | Check the exact import and propose the historical and successor qualification epochs with an independent review mechanism. |
| P16a.2 | Integrate the reviewed successor scope, strict registry generation, compiler inspection and hosted artifact checks at the inherited mathematical scope. |
| P16b.1 | Replay the [Rust and Python capacity comparison](adr/exact-arithmetic-backend.md), then complete performance trials and review the backend decision. |
| P16b.2 | Implement and qualify the selected arithmetic and accumulation strategy. |
| P17–P24, X01–X20, S01–S09 | Admit and implement the selected finite contracts in dependency order, then qualify the integrated candidate. |

P16a.1 proposes an empty scope delta. Every inherited path retains its blob
and mode. The successor trust mechanism and scope proposal await independent
review. The pinned evidence can be replayed as described in the
[qualification epoch guide](../verification/epochs/README.md).

The [source map](RESEARCH_EXTRACTION_MAP.md) records the historical and
archive research pins. Review source authority and proof correspondence for
the individual contracts before consuming them in Rust. Review optional
arithmetic and analysis profiles individually before adding them to the
selected scope. Proposed specifications record the current source, exact
proofs and controls for [P16b.2 arithmetic](adr/p16b2-arithmetic-contract.md),
[P17a Gram witnesses](adr/p17a-gram-contract.md),
[P17b codimension-one completion](adr/p17b-completion-contract.md) and
[P20a rank and determinant](adr/p20a-contract.md). The [P18a selector replay](../verification/p18a/source.md) records its source audit and experimental checks.

The [1.x build plan](BUILD_PLAN.md) and [1.x qualification workflow](COMPLETE_QUALIFICATION.md)
describe the historical implementation and evidence. The successor repository
has replayed the inherited scope with an exact hosted receipt at `e8da6fb`.
Independent release review remains open.
[Inherited scope qualification](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/46945396819)
