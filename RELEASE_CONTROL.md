# Riemann Encabulator 2.0.0-alpha.6 release control

This branch holds review evidence for [main at 61e94ffd](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/61e94ffd0626c1974032a2c32d9204a851f1d602). Keep it separate from main. A new candidate requires fresh evidence.

## Technical review

The [scope inputs](release-control/alpha6-pins.json) identify the exact candidate, verifier, predecessor, two research revisions and reviewed files. The proposed scope has SHA-256 `bb2e176515c1616be8c78d4c71f70ef1887e0f7b152a1eb1441c8c97d8e82deb`. All 86 candidate references and 146 pinned source references matched. The core covers 202 contracts. The nine optional profile contracts remain proposed.

Run [prepare_alpha6.py](release-control/prepare_alpha6.py) with a clean candidate checkout and both pinned research commits available. The [review workflow](.github/workflows/prepare-alpha6-review.yml) also reconstructs both JSON inputs on GitHub.

## Packaging and remaining decisions

The [Linux package audit](release-control/local-linux-audit.json) reproduced the 12 archives from [staging attempt 1](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50126361465/attempts/1). [P24](https://github.com/HMarcusWH/Riemann-Encabulator-2/actions/runs/50126361282/attempts/1) is a rehearsal. The release requires a separate integration replay against the staged archives.

Owner or reviewer authorization of the exact scope and verifier is pending. Production qualification requires that decision. Independent E6 review and explicit permission to publish remain separate. This branch does not publish or tag releases.
