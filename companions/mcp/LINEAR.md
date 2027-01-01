# Certified linear and polynomial algebra

[MCP overview](README.md#tool-reference) · [Proof policy version 2](../proof-verifier/RULES.md#linear-policy-version-2) · [Lean checks](../../docs/LEAN_CHECKS.md)

These tools use exact algebra for sparse matrices, large rationals and polynomials. A checked conclusion applies to the supplied operands. Request `detail: true` for evidence when it fits inline. Preserve the input documents and inspect delivery and proof admission separately.

## Linear algebra over Q and F<sub>p</sub>

| Tool | Result | What is checked |
| --- | --- | --- |
| `linear_rank` | Rank over Q, or over F<sub>p</sub> for a prime p < 2<sup>63</sup> | A nonzero minor modulo a prime gives rank ≥ r. Below full rank, an exact kernel basis with an identity block gives rank ≤ r. |
| `linear_kernel` | Kernel basis | Each basis vector has an identity block on the free columns, and AZ = 0 holds exactly. |
| `linear_solve` | x with Ax = b, or y with yA = 0 and y·b ≠ 0 | Both outcomes are replayed against the original system. |
| `linear_gap` | gap = dim ker J − rank S when JS = 0, optionally split into inherited and new parts | Representatives and dual functionals. The two parts are exact and sum to the gap. |
| `linear_smith` | Smith normal form of an integer matrix | Unimodular U and V with their inverses, UAV = D, and each invariant factor dividing the next. |
| `linear_lll` | LLL-reduced basis, δ in (1/4, 1) | A unimodular U with B′ = UB, size reduction \|μ\| ≤ 1/2 and the Lovász condition. |
| `linear_reduce` | Which combinations of the target columns T follow from the relation columns S over Q: g = rank [S T] − rank S, the representatives, the individually reducible targets | Coefficients X, coordinates C and dual rows Y with YS = 0, YU = I and T = SX + UC, checked on every row of S and T, exterior rows included. A combination a reduces exactly when Ca = 0, with witness Xa. |
| `linear_affine_support` | Minimum charged support in Ax = b | Original-row solution or obstruction, free-column reduction, complete kernel and offset multiplicities or exact intersection bound. |
| `linear_block_quotient` | Block totals of cycles of J modulo moves S over Q: gap = blocks − rank W for the compressed boundary W = JE, the minimum slot support of a supplied class and, when gap = 1, of every nonzero class | J = WB on every column, BS = 0, JS = 0 and rank S = slots − blocks; an exact rank and complete kernel of W; representatives and dual functionals in original slots; each minimum attains its lower bound, one nonzero slot per active block. |
| `linear_support` | Minimum support of v with Dv = 0 and z·v ≠ 0 | Each smaller subset that meets z, in enumeration order, carries either the row met by only one of its columns, named by its index, or y with yD<sub>S</sub> = z<sub>S</sub>. The found subset carries v. If v checks but an exclusion record fails, the replay rejects the minimum and reports the size of v only as a feasible upper bound. |
| `linear_exclude` | No v with Dv = 0 and z·v ≠ 0 has support of size at most k; or a minimum hit; or the last completed size | The checker regenerates every eligible subset of each size in order. A subset with a row met once takes no record. Every other subset needs a span exception [ordinal, y] with yD<sub>T</sub> = z<sub>T</sub>. Levels are contiguous from size one, and counts must equal C(live, k) − C(live without z, k). |
| `linear_program` | Optimum, infeasibility or unboundedness of min c·x subject to Ax = b, x ≥ 0, up to 1,024 columns | SciPy HiGHS only proposes. Exact solves on the original rationals then confirm Ax = b, x ≥ 0, Aᵀy ≤ c and c·x = b·y; or a Farkas vector; or a feasible point x and a ray d ≥ 0 with Ad = 0 and c·d < 0. Without such a certificate the status stays open and the call is refused. The reply also includes a proof-v1 packet, replayed under policy version 2. |
| `linear_exactness` | Equality of im S and ker M over Q | Check every entry of MS and show the two ranks sum to the middle dimension. An inconclusive minor bound routes to `linear_gap`. |
| `verify_sparse_linear` | Sparse receipt | Require the separate goal and policy, then check the sparse proof independently in Python. |
| `linear_check` | Replay of a stored certificate | The input digests in the certificate must match the supplied inputs. |

Matrices use the `encabulator/sparse-matrix-v1` layout `{"rows": m, "columns": n, "entries": [[i, j, value], ...]}`, with at most 40,000 entries in an MCP call. A zero matrix still needs an array of entries. Use `[]`. Both native and independent Python replay reject `{}` and `""` before computing the matrix digest. Values are integers or reduced rational strings. The first six tools, `linear_exactness`, `linear_reduce`, `linear_affine_support` and `linear_block_quotient` run in the native Rust executable. `linear_support` and `linear_exclude` need only Python. `linear_program` uses NumPy and SciPy when available. `linear_check` supports independent Python replay when the native checker is unavailable. Rejection, timeout and work exhaustion are terminal. Python bounds dense transform and kernel replays to 2,048 rows and columns per matrix.

For larger inputs, use the `encabulator-linear` command from the full installation. It reads `sparse-matrix-v1` files of up to 1 GiB and prints one JSON summary line, so no matrix passes through a client's context:

```sh
encabulator-linear rank J.json --out rank.json
encabulator-linear gap J.json S.json --old-columns old.json --out gap.json
encabulator-linear check gap.json J.json S.json --old-columns old.json
encabulator-linear reduce S.json T.json --out reduction.json
encabulator-linear check reduction.json S.json T.json
python3 -IB verification/check_linear.py reduction.json S.json T.json
encabulator-linear block-quotient J.json S.json blocks.json --representative v.json --out proof.json
encabulator-linear check proof.json J.json S.json blocks.json --representative v.json
python3 -IB verification/check_linear.py proof.json J.json S.json blocks.json --representative v.json
```

The commands are `rank`, `kernel`, `solve`, `gap`, `smith`, `lll`, `reduce`, `exactness`, `affine-support`, `block-quotient` and `check`. For `reduce`, `--route shared` (the default) eliminates [S T] once and solves for all dual rows together; `--route repeated` is the reference that solves once per target. Both write the same certificate format. `--budget WORK` limits the work. [`verification/check_linear.py`](../../verification/check_linear.py) checks the same certificates with Python integers and fractions alone.

### Batch reductions

`linear_reduce` answers which combinations of targets follow from relations, in one ordered row space. The `reduce` certificate binds `S_sha256` and `T_sha256`; its body holds `I` (the g representatives `U = T[:, I]`), `X` (s × t), `C` (g × t) and `Y` (g × m) as sparse matrices with explicit shapes. The replay needs no search and no rank computation:

- **Y S = 0 on every relation and Y U = I**, so at least g target directions survive;
- **T = S X + U C with an empty remainder on every row**, so at most g survive.

So g = rank [S T] − rank S, and C = Y T. A target reduces exactly when its column of C is zero. The reply reports `residual_dimension` separately from `individually_obstructed`, the count of targets that do not reduce alone. Two targets can each be obstructed while their difference reduces.

A certificate proves a statement about the matrices it names. Which problem those matrices encode — the field, row labels, column origins, window and declared lower terms — is a separate claim. [The reduction fixtures](../../qa/integration/beilinson-soule/reduction) bind it with a case manifest and an independent regeneration. Cropping the rows outside the targets of the C₂ × ℤ split window gives a valid certificate that every target reduces, a different problem from the one asked; the case check rejects it.

### Compact exactness over the rationals

Call `linear_exactness(M, S, detail=True)` or use the file interface below. On MCP, pass the certificate and the named `replay_operands` to `linear_check`. For compact evidence these are `M` and `S`. If the minor bounds fall short, the native gap calculation uses `J=M` and the same `S`. A nonzero composite is invalid and stops the calculation. Both inputs use the same sparse format and ordered middle space. See [the one-pair controls](../../docs/ISSUE-52.md) for a generator.

```sh
encabulator-linear exactness M.json S.json --out proof.json
encabulator-linear check proof.json M.json S.json
python3 -IB verification/check_linear.py proof.json M.json S.json
```

Every column must compose to zero over the rationals, including the tail after the last pivot. The certificate binds both canonical digests and gives original row and column selections for two square minors. A nonsingular reduction at a good prime proves a rational rank lower bound. If their sizes add to the middle dimension, the zero composite gives equality. Empty minors have determinant one. Changed operands, singular selections and undefined modular fractions fail. The Rust proposer tries three primes. An unmet bound is inconclusive. Use `gap` for explicit missing directions when its kernel fits.

The Rust profile caps each dimension, nonzeros and retained minor fill at 4,000,000 and input components at 16,384 bits. The independent Python replay caps minor fill at 4,000,000 and elimination work at 100,000,000 per minor. Input JSON is still loaded in memory. The independent checker eliminates rows and the proposer eliminates short columns first.

### Block quotients and minimum slot supports

`linear_block_quotient(J, S, blocks, representative=None, charged_columns=None, detail=False)` asks which block totals of cycles of J survive modulo the moves S, and how sparse a representative can be. The block file `{"format": "encabulator/block-partition-v1", "count": b, "block_of": [...], "weights": [...]}` gives every slot (column of J) a block id in [0, b), with no empty block, and a nonzero reduced weight string. B has B<sub>b(i),i</sub> = a<sub>i</sub>; the section E uses the first slot of each block, and W = JE.

| Condition | Replay | Consequence |
| --- | --- | --- |
| J = WB on every column, BS = 0 on every move, JS = 0 | Direct products | Moves preserve block totals |
| rank S = slots − blocks | A nonzero minor of S, or explicit move coefficients for every difference inside a block | im S = ker B |
| rank W with a complete kernel basis | Minor and kernel replay | ker J / im S ≅ ker W, so gap = blocks − rank W |

- **One class.** For a representative v with Jv = 0, the class is the set of x with Bx = Bv. Its minimum support is the number of nonzero block totals. With `charged_columns` (default every slot; `[]` charges none, as in AF1) the charged minimum counts the active blocks whose slots are all charged. The certificate gives an attaining x and move coefficients z with Sz = v − x.
- **Every nonzero class.** With gap 0 there is none (`no_nonzero_class`). With gap 1 every nonzero class is a multiple of one kernel vector of W, so one minimum holds for all (`optimal`). Above 1 the reply is `open`: one basis vector does not bound every class.
- **Declined.** If a structural condition fails, for example a dependent move list, the reply is `not_applicable` with the first failed condition and, when JS = 0, an ordinary gap certificate replayed on its own. No slot minimum is claimed then.

The certificate binds `J_sha256`, `S_sha256`, `blocks_sha256`, `charged_columns_sha256` (of `{"field": "Q", "length": n, "charged_columns": [...]}` with omitted charges expanded) and `representative_sha256` (null without a representative). `linear_check` and both checkers need the same blocks, representative and charges again. The scope is `original_slots_mod_supplied_moves`: a minimum is over the stated slots modulo the stated moves, not over a larger dictionary. [The odd-sums fixtures](../../qa/integration/beilinson-soule/odd-sums) certify gap 1 with minimum 20 of 87 slots (odd sector) and 35 of 144 (full).

### Bounded exclusion records

`linear_exclude(matrix, target, through_size, detail=False)` searches supports level by level, for sizes 1 to `through_size` ≤ 6 (issue #52, U5). It returns one of three statuses:

| Status | Meaning |
| --- | --- |
| `excluded_through` | No support of size at most `through_size`. Larger supports are not addressed. |
| `hit` | A checked vector of minimum size. Every smaller size is excluded. |
| `open` | A budget stopped a level. `excluded_through` is the last completed size. The `stopped` record names the budget: work, time or bytes. |

A finished level that has no hit is an `encabulator/support-exclusion-v1` record, kind `exclusion`, with the matrix and target digests outside it. For D = [[1, 1, 1]] and z = (1, 1, 1):

```json
{"format": "encabulator/support-exclusion-v1", "through_size": 2,
 "levels": [{"size": 1, "eligible": 3, "span_exceptions": []},
            {"size": 2, "eligible": 3, "span_exceptions": [[0, [[0, "1"]]], [1, [[0, "1"]]], [2, [[0, "1"]]]]}]}
```

How the record stays small and complete:

- **Recomputed singles.** A subset with a row met once is excluded by recomputation. That row forces its coefficient to vanish, which leaves a smaller case. It takes no record.
- **Span exceptions by ordinal.** Every other subset needs the next exception, which names its ordinal among the eligible subsets of its size and gives y with yD<sub>T</sub> = z<sub>T</sub>.
- **Preflight.** Before each level, the producer counts C(live, k) − C(live without z, k) and stops if the count exceeds the remaining work. A level is recorded only when it is complete. A time limit of 60 s, inside the 90 s worker deadline, and a 16 MiB size limit stop a level cooperatively. A killed worker gives only the usual timeout.
- **Replay limit.** The checker refuses before enumerating more than 2,000,000 subsets: `RESOURCE_LIMIT` in MCP, exit code 3 offline. A refusal is neither acceptance nor rejection. The producer stops at the same bound.

On the 27 × 28 case from U3, the legacy `linear_support` record lists 24,157 exclusions in 318 KB. Here every subset has a row met once, so the exclusion through size 4 has no exceptions and fits in under 1 KB. `linear_support` and its no-hit refusal are unchanged. [`test_support_exclusion.py`](../../verification/test_support_exclusion.py) rejects a deleted, moved, repeated or fabricated exception, a null record, an interrupted final level and an omitted size-one hit.

### One certificate grammar

The Python checker and the Rust checker read `rank`, `kernel` and `solve` bodies by one grammar (issue #52, U4). A modular residue is a canonical decimal string for a value in (0, p). Residue indices strictly increase. A solve body has exactly `solution` and `witness`, one of them null. The [shared cases](../../qa/integration/linear-grammar/README.md) fix the verdict of 42 positive and malformed input and certificate combinations for both checkers.

### Exact LP conclusions and transport limits

For up to eight equations and twelve variables the worker tries the rational simplex first. A pivot limit permits a numerical proposal if available. The worker never repeats the exhausted exact search. To amortize worker startup, `linear_program_batch` accepts one to eight `items`, each with `objective`, `constraints` and `rhs`. Supply `detail` once for the whole call. Check each element of `results` against its own problem, including the separate proof admission. Use individual calls to export sparse packets.

A floating status is a proposal, never a conclusion (issue #52, U2). The proposer runs on the original problem and then once more with each row divided by its largest absolute entry or right side; a zero row keeps scale 1. Every certificate is replayed on the original rationals. So 10⁻¹⁰x = 0 with cost −x is optimal with value 0, at either scale, although HiGHS calls it unbounded. An empty shape or a feasible zero primal and zero dual can settle the problem immediately. When SciPy is missing or both proposals are inconclusive, a two-phase rational simplex handles up to 16 equations and 24 variables with a 512-pivot budget. Larger unsolved requests and exhausted searches have no established conclusion.

Set `sparse=True, detail=True` to request sparse evidence separately. Without an independently retained `sparse_goal` and `sparse_policy`, the result is only `prepared` when a document can be generated. Supply both inputs for replay, or call `verify_sparse_linear(proof=document, goal=sparse_goal, policy=sparse_policy)` with the returned document. Inspect `sparse_proof.status`, its receipt and `proof.admission` separately. Dense policy rejection can coexist with successful sparse verification. Neither changes the original LP conclusion. Use the same options with the offline exporter for large requests.

| Status | Certificate | Replay |
| --- | --- | --- |
| `optimal` | `{"kind": "optimal", "primal", "dual", "value"}` | Ax = b, x ≥ 0, Aᵀy ≤ c, c·x = b·y |
| `infeasible` | `{"kind": "infeasible", "farkas"}` | yA ≥ 0 and y·b < 0 |
| `unbounded` | `{"kind": "unbounded", "primal", "ray"}` | Ax = b, x ≥ 0, d ≥ 0, Ad = 0, c·d < 0 |

The exact result does not depend on the proof packet. If the dense proof-v1 export is too large, or admission under policy version 2 refuses it, `proof.established` is false and `proof.admission` gives the reason; the status, value and certificate digest stay. The identity system I<sub>180</sub>x = 0 with unit costs shows this: its optimum 0 is certified while the 1.49 MB proof exceeds the wire limit.

Transport limits are computed on the actual next message (U3). A certificate is inline only when it is at most 384 KiB and the `linear_check` call that would replay it, with the caller's documents, fits the 256 KiB request limit. Otherwise the reply keeps `certificate_sha256` and `certificate_bytes` and adds `delivery` with `status: "offline"`, the reason, the byte count, the limit and the offline route. A whole response stays within 512 KiB by dropping optional artifacts in a fixed order, each with its own delivery record. Equality with a limit fits.

The offline route recomputes the full result and publishes it as a checked bundle:

```sh
python -m encabulator_mcp.linear_export --request request.json --out NEW_DIR
python -m encabulator_mcp.linear_export --verify NEW_DIR
```

`request.json` is `{"tool": "linear_support" | "linear_exclude" | "linear_program", "arguments": {...}}` with the same arguments as the MCP call. The bundle holds the request, the problem files, `certificate.json`, `replay.json`, for an LP the proof-v1 `proof.json`, `goal.json` and `policy.json`, and `manifest.json` with the size and SHA-256 of every file, the revision and the regeneration command. `--verify` checks every digest and replays the certificate with [`verification/check_linear.py`](../../verification/check_linear.py), so a moved bundle still checks. A changed coefficient fails the manifest; a refreshed manifest with a changed goal fails the certificate's own digest. The 27 × 28 support case from the U0 reproduction, with 24,157 exclusions and a 318 KB certificate, takes this route.

### Checked exports

Certificates written to disk go through two routes. Both reopen what they wrote before anything counts as published.

- **Single files.** `encabulator-linear … --out FILE` writes a new file beside FILE, created exclusively. It syncs the file, reads it back and renames it over FILE. A failed write or check leaves the old FILE untouched. A directory or symlink as FILE is refused.
- **Bundles.** [`encabulator_mcp.linear_export`](src/encabulator_mcp/linear_export.py) is standard library only, and no MCP tool exposes it. It publishes a fresh directory:
  1. it stages beside the destination;
  2. it creates every file exclusively;
  3. it runs subprocesses with checked status and timeouts;
  4. it reopens every file against the exact inventory and digests;
  5. it replays the certificate with `encabulator-linear check` and, optionally, `check_linear.py`;
  6. it writes `manifest.json` last;
  7. it publishes with one no-replace rename: `renameat2` on Linux, `renamex_np` on macOS and `MoveFileEx` on Windows.

  An existing destination, even a dangling symlink, is refused. Of two concurrent publishers exactly one wins. A failure before the rename removes only this bundle's stage. A sync failure after the rename is reported separately, as a committed bundle that may not be durable.

Every check in both routes is an explicit test, never an `assert`, so `python -O` runs it too. [BS PR 10](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/10) fixed a research script whose essential call sat inside `assert`. [`test_linear_export.py`](tests/test_linear_export.py) covers:

- the race between two publishers;
- staged files that are changed, missing, extra or truncated;
- malformed JSON and duplicate keys;
- a full disk and an interrupted manifest;
- a nonzero exit, a timeout, and a zero exit that writes nothing;
- the native single-file overwrite;
- every optimization mode.

### Elliptic pencil fillings

[`verification/check_pencils.py`](../../verification/check_pencils.py) is standard library only and independent of the proposer [`companions/discovery/pencil_search.py`](../discovery/pencil_search.py). It rebuilds from labels the corrected nine-sum cycle of [BS PR 11](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/11): 324 terms, 140 T and 184 F. It then rebuilds the signed face table of issue 52 B7, every column and the row order, and replays each solve with `check_linear.py`. [The fixtures](../../verification/fixtures/bs10_11/README.md) give three explicit fillings:

| Filling | Terms | Rows |
| --- | ---: | ---: |
| Archived five pencils | 557 | 1,796 |
| Four pencils, marks (2, −1, 3, 0) | 398 | 1,342 |
| Four pencils, marks (2, −1, −3, 0) | 398 | 1,339 |

- **Projected minimum.** No three of the 38 projected pencil columns reach the target, so the minimum is four.
- **Scan.** All 625 auxiliary-mark assignments of the fixed four-pencil solution give a minimum of 398 terms, with three ties.

The scope is the formal cube model. General cross-pencil cancellation, the remaining odd primitive image and elliptic vanishing stay open.

### Charged affine support

`linear_affine_support(matrix, rhs, charged_columns=None, detail=False, through_cost=None)` asks for the fewest nonzero coefficients among selected original columns in an exact rational solution. Omitting the list charges every column. An explicit empty list charges none. Pass the original matrix, RHS and same charges to `linear_check`. The output separates `objective` from `support_size`, which also counts auxiliary coefficients.

For a feasible incumbent, `through_cost` from 0 to 5 continues the search by reducing away uncharged columns and excluding lower costs. Keep the original operands. With details enabled pass the incumbent certificate and `continuation=reply["continuation"]["evidence"]` to `linear_check` when evidence is delivered. A partial search preserves its attained upper bound and the last completed exclusion level.

For example, replay the pinned cube over its complete 24-column dictionary from the repository root with the installed CLI on PATH.

```sh
set -eu
d=qa/integration/beilinson-soule/w3-cube
out=$(mktemp -d)
encabulator-linear affine-support "$d/matrix.json" "$d/target.json" --out "$out/minimum.json"
encabulator-linear check "$out/minimum.json" "$d/matrix.json" "$d/target.json"
python3 -IB verification/check_linear.py "$out/minimum.json" "$d/matrix.json" "$d/target.json"
```

All three report an optimum of 12. For a restricted objective, add `--charged-columns charges.json` to each command with the same strictly increasing JSON array of column indices. An `inconsistent` result supplies an original-row functional. A `feasible` point certifies an upper bound only. A refusal leaves the question open.

The producer eliminates uncharged columns by batch reduction. It solves the residual system and reconstructs every zero-cost coefficient before replay. A connected bipartite panel graph can supply the initial point by propagation. Optimality uses the full certified kernel of the residual system. In dimensions one and two, vanishing coefficients define affine points or lines with multiplicity. A histogram of parallel offsets gives a lower bound. If a simultaneous choice of the modal offsets is impossible, the plane method checks intersections and a representative of every line. The bounded scan permits up to 5,000,000 line-class evaluations, subject to the work budget. Large or higher-dimensional cases can return a checked feasible point. The optimum applies to this finite list and this cost unit only.

The offline continuation `encabulator_mcp.linear.bounded_affine_support` accepts the matrix, RHS, a feasible incumbent certificate and a charged cutoff of 0 through 5. For free columns supply `charged_columns` and the checked `reduction` body for those free columns against the charged columns followed by the RHS. It applies the bounded exclusion engine to the system augmented by the negative RHS. The returned evidence replays via `verification/check_linear.py` function `check_affine_window`. The last coordinate counts in the exclusion size. Its nonzero value normalizes a hit back to an ordinary solution. The returned lower and upper bounds are exact for the stated finite window.

The [alpha.9 affine replay comparison](../../verification/measurements/alpha9/samples/workflow.json) used the same certificates at ranks three through six as the [earlier run](../../verification/measurements/2026-12-27-followup/affine.json) and [repeat](../../verification/measurements/2026-12-27-followup/affine-repeat.json). On the 1,800 × 720 matrix, both checkers certified the minimum 719. In the first alpha.9 pass, median replay fell from 683.89 to 79.91 ms over 16 in-process pairs and from 1,372.59 to 320.90 ms over eight fresh-process pairs. The [paired speedups](../../verification/measurements/alpha9/RESULTS.md#workflow-comparisons) use the median of the individual ratios. These timings exclude certificate generation.

### Projective support examples

With the matching installation and the linear or full profile, call `engine_status` with `guide="projective:81:w1"`. Forward its `arguments` unchanged to `linear_affine_support`. These examples set `through_cost=5` and `detail=true`. The top-level certificate preserves the original feasible point. Read the improved bounds and exact solution in `continuation.replay`. Send the original `matrix`, `rhs`, top-level `certificate` and `continuation.evidence` as `continuation` to `linear_check`. A separate installed reviewer can check the same evidence without a native producer.

| Guide | Dictionary | Minimum |
|---|---|---:|
| `projective:81:w1`, `projective:81:w2` | Two proposed witnesses over the base field | 5 each |
| `projective:81:z` | Eight-coordinate witness over the base field | 5 |
| `projective:81:projection` | Base boundaries plus every coordinate vector | 5 |
| `projective:64:z` | Signed length eight | 4 |
| `projective:64:crossing` | Signed length ten | 5 |

The [projective proof](../../docs/ISSUE-84.md) explains how the projected minimum gives a lower bound over every extension. The six calls solve finite dictionaries. The full census is a separate offline check.

For large bounded searches the continuation can carry an `affine_exclusion` record. Its `encabulator/affine-exclusion-v1` body records completed levels, visit counts and leaf counts. The final homogenizing column is mandatory and contributes one to each level size. Each singleton row must occur again. Branch on the singleton with the fewest available columns, breaking ties by row, and try candidates in increasing order. Removing earlier siblings partitions completions. A final column must cover every remaining singleton. If there are no singletons, allow any unused live column. The independent checker reconstructs the tree and tests exact span membership at every surviving leaf. It rejects a claimed lower bound if it finds a solution.

The new route applies if exhaustive subset counts exceed 2,000,000 and the homogenized matrix fits 1,024 rows, 4,097 columns, 40,000 entries, 32 nonzeros per nonfinal column and 256 bits per numerator or denominator. It allows up to 2,000,000 visited nodes, 4,000,000 candidate attempts and 4,096 leaves across completed levels. Interrupted levels supply no lower bound. Smaller requests and other shapes retain the original exclusion route.

### Check a flag filling

For a chamber dictionary, call `case_adapters` with `{"adapter":"flag_descent"}`. Send the [joint goal](../../qa/integration/beilinson-soule/flag-descent/joint.goal.json) as the `goal` object to `case_propose` with that adapter. Keep the exterior rows so that a filling must also cancel outside the target. [Replay the evidence](../discovery/CASES.md#replay-through-mcp) against the original goal. If you accept `flag-decompositions-and-orbit-labels-as-supplied`, list it in `allowed_assumptions`. Expect a conditional filling of support 2. The [offline example](../discovery/README.md#portable-research-cases) shows how to inspect that premise.

### Finite research controls

Run these commands from the repository root. Set `ENCABULATOR_LINEAR` to the absolute installed executable for the native comparison tests.

```sh
python3 -IB -m unittest discover -s verification -p test_affine_support.py -v
python3 -IB qa/integration/beilinson-soule/relations/cube12.py --full
python3 -IB qa/integration/beilinson-soule/relations/af5_controls.py
python3 -IB qa/integration/beilinson-soule/relations/affine_bench.py  # POSIX
```

- The [fixture manifest](../../qa/integration/beilinson-soule/affine_sources.json) pins both input families. The apartment through the chosen vertex has 720 chambers and gives minimum 719 for the constructed boundary. Global transfer would require separate evidence on the original rows. The finite retraction helper checks the commuting square and support contraction. In [check_affine_cases.py](../../verification/check_affine_cases.py), `check_relative` checks free-column subcomplex membership and any supplied next differential. The benchmarks separate graph proposal and histogram reference times from CLI generation and independent replay.
- The cube correction keeps the diagonal terms. Its compiled template stores 148 directed integer coefficients in quarter units on six free labels. It checks each specialized tensor after all collisions. The five-field sweep compares the direct16 and cube corrections, then re-expands the full divisors including infinity. To run the optional elliptic comparison with python-flint and a trusted local BS Git repository containing commit `70ad208`, use `python3 -B qa/integration/beilinson-soule/relations/elliptic_compare.py /path/to/BS --full`. This extra cross-replay reads pinned sources and refuses optimized Python because the upstream oracle uses assertions.
- The oriented cut and quartic tests check signs, repeated parts, eight distinguished encoder slots and all remaining degrees. The `signed_primitive_image` case checks involutions, descent, the even section and the rank on the odd quotient. The `good_place_ledger` case binds one fixed cycle and a finite list of places. It specializes the target, combines signed collisions, checks rational incidence equations and verifies any supplied affine optimum against the same window. Field and reduction receipts remain assumptions. The [quadratic reduction](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/70ad208b24cc9705f9b3b37f71b89f5e28d5c7dc/roadmap/SWAP.md) remains a research dependency for each characteristic, field, positive weight and involution. The `check_quadratic_dependency` helper binds one such choice to the pinned draft. Generalization would require coverage of every characteristic and every positive weight. No finite table proves an infinite-family estimate, primitive vanishing or elliptic vanishing.

## Polynomials over Q

| Tool | Result | What is checked |
| --- | --- | --- |
| `polynomial_factor` | Content and factors, each integral and primitive with a positive lex-leading coefficient; or squarefree parts | content · ∏ factor<sup>exponent</sup> is expanded exactly. Each factor is marked irreducible `certified` (Rabin's test modulo p, a degree-one criterion, or an irreducible specialization with a content certificate) or `unchecked`. Square-free mode reports the status of each part and a separate coprimality result. |
| `polynomial_gcd` | gcd of 2–16 polynomials with exact cofactors | gcd · cofactor is expanded exactly for each input. Maximality is `certified` when nonzero specialized resultants show the cofactors coprime. |
| `polynomial_resultant` | Res<sub>x</sub>(f, g), or the discriminant of f when g is omitted | The value is recomputed from the Sylvester matrix by fraction-free elimination. |
| `parametric_solve` | Ax = b over Q(parameters): generic rank, x = N/d, a kernel basis and the pivots whose zero sets are the exceptional strata | AN = d·b and Ak = 0 are expanded, and the rank is certified by a nonzero minor. A generically inconsistent system returns y with yA = 0 and y·b ≠ 0. |

Write polynomials with `+ - * / ^`, integers and variable names, for example `"(y+5)^2-(y^3+17)"`. Division is only by constants. A call accepts up to 12 variables and, for `parametric_solve`, a 24 × 24 matrix. python-flint 0.9.0 proposes when it is installed (the `full` extra). pip installs it from PyPI under its own licence, LGPL-3.0-or-later; the repository does not redistribute it. SymPy proposes otherwise. Set `ENCABULATOR_POLYNOMIAL_PROPOSER` to `flint` or `sympy` to choose. The server validates the value and forwards it to the polynomial workers only, apart from the path settings. Readiness and execution use the same resolution. A forced proposer that is not installed is refused with `RUNTIME_UNAVAILABLE` and is never replaced by the other one; any other value is `INVALID_INPUT`. [`verification/check_polynomial.py`](../../verification/check_polynomial.py) imports neither library: it replays any reply, or every reply in [the stored python-flint replies](../../qa/integration/polynomial/replies.json).

For `polynomial_factor`, try `{"polynomial":"(x-1)^2*(x+3)^3","mode":"squarefree"}`. The response has `operation: "squarefree"`, exponents 2 and 3, and one pair to check. A certified coprimality claim for `n` parts requires all `n(n−1)/2` distinct unordered pairs. The reviewer accepts reordering and rejects duplicate or missing pairs. With `mode: "irreducible"` the response has `operation: "factor"` and per-factor irreducibility claims. Both modes check the product.

An `unchecked` factor may still be irreducible. For example, x⁴ + 1 is irreducible over Q but reducible modulo every prime, so neither certificate applies. If `complete: false`, use the checked product and keep any unchecked claim open.

## Fixtures

[`qa/integration/beilinson-soule`](../../qa/integration/beilinson-soule) holds the pilot matrices and expected numbers from the Beilinson–Soulé research programme:

- the J and S matrices for each arm and degree;
- all 234 encoder-2 arguments with their research factorizations;
- the Campaign 22 matrix with minimum support [54, 56, 78, 86];
- [batch-reduction cases](../../qa/integration/beilinson-soule/reduction/manifest.json): exterior-row and false-zero controls, graph cycles, three whole-kernel cases and the C₂ × ℤ split window 244 × 912 with joint residual 5, reconstructed in original symbols;
- the 165 × 160 degree-5 obstruction as a proof-v1 packet. All three verifiers accept it under policy version 2, and the [Lean kernel](../../docs/LEAN_CHECKS.md) checks it with `--trust=0`.

[`qa/integration/linear-program/transport-360.json`](../../qa/integration/linear-program/transport-360.json) is a 360-column transportation problem with exact optimum 2005.
