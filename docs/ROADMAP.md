# Roadmap

The successor repository develops Riemann Encabulator 2.0. The finite core
preview uses `2.0.0-alpha.1` with Cargo publication disabled. The historical
`1.0.0-rc.1` candidate has its own immutable qualification epoch.

## Current release work

Complete the exact finite contract inventory and the separately selected
companion profiles. Bind the release candidate to its reviewed scope, run
hosted qualification on that exact tree, and record independent mathematical,
implementation, cold-start and provenance dispositions. A stable version
change requires fresh qualification. See [2.0 release status](RELEASE_STATUS.md)
and [qualification epochs](../verification/epochs/README.md).

## 1.x scope freeze and future research

The separate 1.x repository retains the original bounded scope and its
historical receipts. A correction to a preserved contract requires an
explicitly reviewed successor scope and fresh candidate evidence.

Any future additional operation needs a separately specified mathematical domain, error and resource contract, source correspondence or independent justification, exact references and adversarial controls. Prioritize actual consumer needs, not a larger API for its own sake.

The [explicit exclusions](DEFERRED_OPERATIONS.md) describe the core package
boundary. Opt-in companions have their own manifests, resource contracts,
qualification lanes and independent admission decisions.

## History

The original milestone roadmap and all dated evidence remain available in [development history](HISTORY.md). They are not current execution receipts.
