# Synthetic qualification for security reviewers

**Reversing the same equations preserved every answer and changed every work count.**
Across 24 fixed problems and two construction routes, 48 of 48 reordered runs
exceeded the original exact operation allowance. In 46 of 48 runs they also
exceeded the original peak width. Each limit was tested separately. With the
ordinary budget, all 48 reordered runs produced independently verifiable results.

[Measurements for all 48 runs](synthetic-width-baseline.csv) ·
[Problems, witnesses and certificates](../../qa/analysis/synthetic-width-v2.evidence.json) ·
[Offline replay](replay_synthetic_study.py)

This experiment measures exact rational arithmetic, the binding between a goal and
its evidence, and resource exhaustion. All inputs are fixed and public. The suite
uses no keys, ciphertext or live targets. A 512-bit coordinate says nothing about
the security strength of a cryptosystem.

## What changes at 512 bits

| Family | Dimension / rank | Word length | Input bits | Value bits | Peak bits before → after reversal | Direct operations | Quotient operations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Historical reference | 4 / 2 | 12 | 512 | 524 | 525 → 527 | 370 → 376 | 283 → 289 |
| Sparse short | 4 / 2 | 4 | 519 | 522 | 522 → 525 | 118 → 130 | 231 → 243 |
| Dense long | 4 / 2 | 48 | 520 | 599 | 599 → 603 | 1,580 → 1,592 | 531 → 543 |
| Dense mid | 6 / 3 | 18 | 521 | 549 | 549 → 552 | 1,354 → 1,386 | 988 → 1,020 |

Each family holds the operators and their ordered sequence (the word) fixed as
the coordinate width varies over 16, 32, 64, 128, 256 and 512 bits. The two
routes evaluate the full matrices directly or construct and use a lower-dimensional
representation. Both produced identical primary certificates in all 24 cases.
The quotient route also supplies a separate proof of its representation.

- The dense long quotient used 66.4% fewer rational operations than direct
  evaluation. On the sparse short fixture it used 95.8% more. These are counts
  of exact operations. Individual operations can cost more as integers grow.
- Reversing the observation rows and matching right-hand sides preserves every
  scalar and the solution set. It changes which pivots the current elimination
  picks first. Work rose by 6–32 operations and the peak rose by 0–4 bits.
  Only the two dense long runs at 128 bits stayed within the original width cap.
- The dense long 512-bit result needs 599 bits. The reordered calculation peaks
  at 603 bits. A budget selected from the result width alone would reject that
  calculation. Treat exhaustion as an unfinished computation, even when a
  mathematically equivalent formulation has already passed.

## What the public observations determine

For the [original reference](synthetic_width_benchmark.py), the first observation
equals the planted coordinate. The six historical cases preserve that behavior for
comparison. They are excluded from the following 18-case result.

The [new fixtures](synthetic_fixtures.py) use two distinct signed integer points
per case, with every coordinate at the declared magnitude width. For both points
the observation vector and derived value agree, while the first coordinate differs.
Only the public linear problem goes to the constructor. A separate calculation
applies the full matrices to each point in reverse word order. Independent tests
also check the rank, the row identities and the derived value with rational weights.

**All 18 derived values were forced, and all 18 first-coordinate queries were
ambiguous.** For the latter queries the rows and right-hand sides stay fixed,
the target becomes the first coordinate, and the word is empty. The verifier
checks a direction that changes that coordinate while preserving every observation.
This establishes non-uniqueness under the stated equations. The fixture seeds and
witnesses are public, so the experiment makes no secrecy claim.

## Verifier and resource controls

The constructor receives up to 100,000 rational operations and 4,096 bits per
normalized numerator or denominator. Every route must reproduce both the primary
and any quotient certificate exactly at its measured pair of limits. Reducing
one limit by one must yield the correct reason for stopping after arithmetic
has begun. The suite separately checks one bit below the input width and zero
work. All 192 stops must leave both evidence fields absent.

| Deliberate change | Expected verifier behavior | Checks |
| --- | --- | ---: |
| Alter the value or the estimator, substitute a goal, or rebind an old proof to a changed right-hand side | Reject each for the specific failed identity or goal digest | 192 |
| Change a quotient action or its output map | Reject the failed matrix identity | 48 |
| Rebind a proof to reversed rows without reversing the estimator | Reject the misaligned estimator | 48 |
| Zero an ambiguity direction or inconsistency witness | Reject the ineffective witness | 66 |

All **354** altered proofs were rejected for their expected reasons. A capacity
error, a crash or a different rejection fails the check. Reversing the estimator
along with the rows repaired the proof in every case. The first observation on
its own left the requested value ambiguous on all 24 problems. Adding one to the
last right-hand side made all 24 systems inconsistent.

## Reproduce the results

From the checkout root with Python 3.12, replay the archived evidence without
running the constructor, then regenerate the study and compare it to the CSV.

~~~sh
python -B companions/discovery/replay_synthetic_study.py qa/analysis/synthetic-width-v2.evidence.json
python -B companions/discovery/synthetic_width_benchmark.py --study target/synthetic-width --check-baseline
python -B check_build.py --tests
~~~

The offline replay checks the ordered goal and result hashes against the local
CSV and performs 306 positive certificate checks. These include the alternate
points, transported estimators and reconstructed control queries. It trusts the
checkout for expected measurements. Regeneration exercises all budget and
rejection controls. The full build also compares the evidence archive byte for
byte. The original six-case v1 JSON remains available with `--out FILE`.

Analytical integration saves three files for each host. The CSV and evidence
are reproducible. The timings are single-run observations.

- `results.csv` has one row per problem and route. The two stop columns count
  charged operations, including an arithmetic result that exceeded the bit cap.
  The original cap columns report outcomes on the **reordered** problem with one
  original limit applied at a time. Primary rejections exclude the separate
  reordering and witness checks. Byte counts use compact evidence JSON without
  a trailing newline.
- `evidence.json` contains the public problems, full positive evidence, controls
  and stop measurements. The result SHA-256 covers shared case fields excluding
  `routes`, plus one `route` record serialized with sorted keys, compact separators
  and ASCII escaping. The hashes identify the reviewed data. They provide no
  signature or external attestation.
- `timings.json` separates construction, primary verification and quotient subgoal
  verification. Construction includes reading and parsing the problem. Verification
  starts after JSON loading. Times exclude process startup and do not establish a speedup or constant-time behavior.

## Staged integer checks

The [optional package replay](../../docs/OPTIONAL_PROFILE_PACKAGES.md) runs
the fixed public integer fixtures at 16, 24, 32, 64, 128, 256 and 512 bits in
Rust 1.85.0 debug and 1.85.1 release. Each width checks both signs at the exact
limit and one bit over, signed division, cancellation of over-wide operands,
work exhaustion, charges on failed arithmetic, and invalid input byte costs.
The receipt stores the results under `syntheticIntegers.debug` and
`syntheticIntegers.release`. Cross-host comparison excludes clock readings.

The original intentionally shared-divisor fixtures retain their coprime and exact
product controls. The fixed independent toy baselines at 16, 24 and 32 bits
finish after 196, 3,592 and 53,188 calls within the 65,536-call allowance.
All four wider independent baselines remain **OPEN** after 4,096 calls each.
Exhaustion gives no hardness bound. These public numbers were prepared from
SHA-512-derived starts and SymPy prime candidates. Replay requires neither SymPy
nor a primality assumption to check the arithmetic identities. No result here
establishes cryptographic key recovery or changes a release claim.
