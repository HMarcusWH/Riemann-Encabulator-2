# Seven research kits for exact discovery

Start with two questions. If every pair of rows in Rule 90 shares a live site, do they all share one? **Yes**, for the same single seed on the infinite line. If every pair of permitted connections between cycles gives the required signed count at every height, can we mix three? **No**, already at circumference 11. The two examples show exactly when a local test can certify a global claim.

[Original experiments](../README.md) · [Study design](../PROTOCOLS.md) · [Proof registry](../../THEOREMS.md#research-kits) · [Novelty and attribution](../../NOVELTY.md#research-kits) · [Runner](replay.py)

## Start with a witness

From the repository root in a checkout containing this directory, use Python 3.12. These queries need only the standard library.

```sh
python3 -IB research/kits/overlap/replay.py --rows 15 23 27
python3 -IB research/kits/graphs/replay.py --alphabet 11 5 199 341
```

The first lists four sites, −11, −9, 9 and 11. The second reports a word with signed count 23 instead of 1. Remove any one mask from that command and the remaining two pass for every height. Download [explorer.html](overlap/explorer.html) and open it locally to compare the binary rule with direct XOR evolution.

## Choose a study

| Kit | Starting evidence | Follow-up and a way to challenge it |
| --- | --- | --- |
| [Absolute shtuka](shtuka/README.md) | Weighted flags, trace probes, elliptic frames and spectral pages | Replay signed dictionary membership and test whether a page schedule survives compression. |
| [Archive and recurrence](archive/README.md) | 16 inputs from five areas including 384 method judgments | Classify every possible next integer for 250 short prefixes. Try the exceptional missing point in order three. |
| [Row intersections](overlap/README.md) | 88 supplied two-clock models and four extensions | Check the joint row theorem, attainable fractions and weighted Stern identities. Search for a missing exponent after the first positive one. |
| [Graph stacks](graphs/README.md) | The seven-cycle calculation | Rebuild the classification at widths 5, 7 and 11. Inspect 51 minimal triples of transfer classes at width 11. |
| [Hidden rank](spectral/README.md) | A trace and power bound with a disturbance of bounded positive index | Add a positive tail and other disturbances. Check both sides of the threshold for rank one. |
| [Finite stability](finite/README.md) | 14 sharp constants at the original length cutoff | Re-solve all 14, trigger a deterministic cache control and certify Rule 35 at width four. |
| [All-length stability](stability/README.md) | The same finite records and run-preserving rules | Compare the all-length constants, inspect the dual identities and test Rule 43 at each finite cutoff. |

## Run the suite

The original six kits use the shared runner below. To reproduce the separate [absolute shtuka checks](shtuka/README.md), run `python3 -IB research/kits/shtuka/run.py` and `python3 -IB research/kits/shtuka/run.py --re2 .` from the checkout root. The first run compares six records. The second runs eleven checks, including independent RE2 replay.

With a clean checkout, four kits run without third-party packages. For all six use Linux, Python 3.12 and the [pinned numerical dependencies](requirements.txt). The numerical proposal step uses SciPy. The proof checks use exact arithmetic. Only installation needs network access.

```sh
python3 -IB research/kits/replay.py --stdlib
tmp=$(mktemp -d)
python3 -m venv "$tmp/env"
"$tmp/env/bin/python" -m pip install --only-binary=:all: -r research/kits/requirements.txt
"$tmp/env/bin/python" -IB research/kits/replay.py --full --out "$tmp/receipt.json"
git rev-parse HEAD
```

Expect `4 kits passed` then `6 kits passed`. Omitting `--full` still checks all six kits but skips the additional law search and exhaustive length-16 ring probes. The separate [proof generator](stability/search.py) and [C++ multiplier sweep](overlap/README.md#an-open-question) are optional and excluded from both modes. Keep the revision with the JSON receipt. The runner records arguments, versions, file digests and output, refuses an existing receipt path and stops at the first failing process. A receipt records what ran. Reviewers should rerun it against a trusted checkout.

## Interpret the results

The baseline is [61e94ff](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/61e94ffd0626c1974032a2c32d9204a851f1d602). Keep that release tag for reproducing the earlier work. Use the source revision containing these kits for the follow-ups. The Rust packages omit these experiments. No historical fixture, benchmark score or release qualification has been changed.

The Encabulator supplies discovery, verification, stability and rank routines. The follow-ups also use newly written combinatorial arguments, model builders, independent reference computations and certificate checks. The inputs were visible during analysis. This work does not measure success on hidden problems. See each study for the split between analytical proofs, exhaustive computations and open conjectures. None of the follow-up arguments carries a Lean or historical priority claim.

For a new experiment, record the family, parameters and falsifying outcome before running the search. Keep the first failure, test a different representation where possible, and report which bounds were exhausted. If the check changes the question, preserve the old answer beside the new one.
