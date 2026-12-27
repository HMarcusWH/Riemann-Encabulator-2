# Issue 52 · Certified reductions and finite research checks

This guide covers the branch for [issue 52](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/52), including the work through [the original build](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/0f9aa2f863692bcd31affe42d87ab1c04b630ed1). A successful replay applies to the supplied problem and its explicit assumptions. **General cross-pencil cancellation, the remaining odd primitive image, elliptic vanishing and the full Beilinson–Soulé conjecture remain open.**

## A reduction and a genuine obstruction

From the repository root, replay these two archived answers with just Python 3.11 or later.

```bash
set -eu
d=qa/integration/beilinson-soule/reduction
for case in exterior-row exterior-row-closed; do
  python3 -IB verification/check_linear.py "$d/$case-reduce.json" "$d/$case-S.json" "$d/$case-T.json"
done
```

The first allowed column is (1,1) and the target is (1,0). The row (1,−1) kills the column but pairs to 1 with the target. Removing the second coordinate would erase this obstruction. The second fixture adds a column that cancels the exterior coordinate. Its residual dimension is zero. The first separator is invalid for this larger family.

To construct fresh answers and compare a real split window, use the native file tool. The example uses its default target directory unless Cargo has an explicit override.

```bash
cargo build --locked --release --manifest-path companions/mcp/native/Cargo.toml
export ENCABULATOR_LINEAR="${CARGO_TARGET_DIR:-$PWD/companions/mcp/native/target}/release/encabulator-linear"
export ENCABULATOR_NATIVE="$(dirname "$ENCABULATOR_LINEAR")/encabulator-mcp-native"
w=$(mktemp -d)
for case in exterior-row exterior-row-closed split-r12; do
  "$ENCABULATOR_LINEAR" reduce "$d/$case-S.json" "$d/$case-T.json" --out "$w/$case.json"
  "$ENCABULATOR_LINEAR" check "$w/$case.json" "$d/$case-S.json" "$d/$case-T.json"
  python3 -IB verification/check_linear.py "$w/$case.json" "$d/$case-S.json" "$d/$case-T.json"
done
python3 -IB -m unittest discover -s "$d" -p test_fixtures.py
```

The split window has residual dimension 5. The [fixture guide](../qa/integration/beilinson-soule/reduction/README.md) includes the upstream export, original tuple reconstruction, input hashes and measured comparisons. Reordering or enlarging an operand requires a new binding. A failed search or budget refusal gives no lower bound.

## M0–M5 and R1–R10

The linear operations use exact rational coefficients, including when a finite field labels the source. Proof primes only certify lower bounds. The [linear guide](../companions/mcp/LINEAR.md) gives the API, wire format, resource limits and CLI. The [finite trace guide](../qa/integration/beilinson-soule/trace/README.md) gives the explicit stage and trace formats, six width runs and independent checks.

| Milestone | Operation and evidence | Adverse control and scope |
|---|---|---|
| M0 | [Reference fixtures](../qa/integration/beilinson-soule/reduction/manifest.json) bind row order, targets, ranks and expected results. | Replay refuses a truncated exterior row, modular false zero and stale separator. |
| M1 · R1 | [Shared batch reduction](../profiles/arbitrary-precision/src/linear/reduce.rs) emits I, X, C and Y. [Independent replay](../verification/check_linear.py) verifies T = SX + T[:,I]C, YS = 0 and YT[:,I] = I. | Duplicate representatives and missing terms fail. The split result applies to this window only. |
| M2 · R2 | [Bounded profile](../profiles/arbitrary-precision/src/linear/support_trace.rs) and [cold file runner](../companions/discovery/enlargement.py) replay each inclusion on every new row. [Campaign 22](../verification/test_support_trace.py) with the added xy+1 factor takes the residual dimension from 1 to 0 with all 54 exterior rows zero. | [Checker](../verification/check_enlargement.py) rejects broken injections and lists new columns hitting old duals. Only a fresh reduction certifies closure. Aborted attempts retain their completed prefix. |
| M2 · R3 | [Grouped trace](../verification/check_pivot_trace.py) and [W3 reconstruction](../verification/check_w3_trace.py) check descent, child lifts and flattened original columns. Widths 2, 3, 4, 6, 8, 10 replay 9, 29, 73, 257, 625, 1,241 targets. | Removing the zero-span tail fails. Rust checks grouped numerical descent. Python checks recursive embeddings, labels and the domain-specific rules. |
| M3 · R4 | [Compact exactness](../profiles/arbitrary-precision/src/linear/exactness.rs) checks MS = 0 and complementary original minors. [One-pair generator](../qa/integration/beilinson-soule/relations/one_pair.py) runs both checkers. At field size 13 the 6,118 symbols and 390,915 columns have ranks 6 and 6,112. | [Mutations](../verification/test_relation_maps.py) include a corrupted nonpivot tail, repeated indices and bad primes. No claim for irreducible cubic fibres. |
| M3 · R5 | [Pullback](../verification/check_relation_maps.py) checks images, optional factorization and original pairings. [Actual finite controls](../verification/test_finite_controls.py) cover 64 normalized and all 256 formal C4 tuples with pairing 8. | Filtering projected tuples fails. The obstruction for 9/t² is for the fixed-centre family. The unrestricted reduction succeeds. |
| M3 · R6 | [Signed involutions](../verification/check_relation_maps.py) check both section identities and full lifts. [Moment correction](../qa/integration/beilinson-soule/relations/correction.py) solves once in odd coordinates and sends an ordinary R1 proof to both checkers. | The valid relation with moments (0,0,0,0,48) refutes the proposed vanishing invariant. A wrong sign or omitted fixed label fails. The supported projector is an involution. |
| M3 · direct16 | [Free-label identity and field lift](../qa/integration/beilinson-soule/relations/direct16.py) check 9,274 local identities and 9,257 kernel vectors through field size 13. The F5 example has successive supports 50, 77, 0. | The first phase must eliminate the quadratic components. Total support can grow. Changed roots, signs and missing corrections fail. A J correction does not decide the residue endomorphism. |
| M4 · R7 | [Substitution ledger](../verification/check_relation_maps.py) regenerates each signed argument, common factor, difference, degree, infinity order and constant correction over Q or a prime field. [Pinned controls](../qa/integration/beilinson-soule/relations/replay_sources.py) also exercise extension fields, cubic branches, pairs and quartics. | A pole or dropped constant fails. The generic ledger checks one guarded instance. Extension-field and composed cubic coverage still use the pinned research oracle. |
| M4 · R8 | [Integer congruences and orbits](../verification/check_relation_maps.py) cross-check [direct ranks](../qa/integration/beilinson-soule/relations/finite_controls.py) on ten groups. C3 has gap 1 while C3² has rank 112 and gap zero. | A map that fails to descend and a mutated orbit count fail. Enumeration is bounded. |
| M5 · R9 | [Archive importer](../qa/integration/beilinson-soule/relations/import_track.py) and [exact chart replay](../qa/integration/beilinson-soule/relations/check_track.py) check 217 IDs, 119 direct cancellations and 98 solutions. | Duplicate IDs, swapped charts, altered zero patterns and swapped solve records fail. Fan coverage, saturation and geometric comparison remain external. |
| M5 · R10 | [Rule controls](../verification/test_support_trace.py) replay the unit interval, six-column span, rank, wedge and C3 rescue cases. The correction tests include noncyclic and free/torsion holdouts. The Horner oracle gives walk lengths 9, 12, 4. | Reject a missing auxiliary slice or corrupted lift. Universal termination, all-input coverage and the motivic dimension bound remain separate obligations. |

## U0–U9

| Item | Implementation, positive and negative checks |
|---|---|
| U0 | The issue's ten regression methods run with SciPy and SymPy in the no-FLINT environment. [Support tests](../verification/test_check_linear_support.py) retain the forged minimum. |
| U1 | Strict support replay checks every exclusion and witness index. Trailing records and Boolean row indices fail. |
| U2 | [Exact LP replay](../verification/check_linear.py) checks all statuses. A ray alone cannot certify unboundedness. A tiny equality constraint cannot be rounded away. |
| U3 | [Offline exports](../companions/mcp/src/encabulator_mcp/linear_export.py) size the actual next request. Oversized evidence stays offline. A successful solve and successful portable admission have separate results. |
| U4 | [Shared linear grammar](../verification/test_linear_grammar.py) checks native and Python verdicts. Orbit validity and minimality remain separate. The verifier exposes linear policy under WASI. |
| U5 | Indexed zero products retain the logical budget. Compact support exclusions regenerate candidates during replay. The charged affine fallback counts the homogenizing variable. An exhausted bound remains incomplete. |
| U6a | [Law and route guide](../companions/discovery/LAWS-AND-OBSERVATIONS.md) covers integer feasibility, modular obstructions, fixed initial states, all states and the seven-strategy comparison. Sample fits stay sample fits. |
| U6b | [Operator words](../verification/test_operator_words.py) extend the finite query menu. Order, cost and surviving predictions are replayed. A tied menu cannot prove general model equivalence. |
| U7 | [Research cases](../companions/discovery/CASES.md) preserve independent goals, allowed premises and typed parents. Shared analytic preparation retains independent checks. [MCP profiles](../companions/mcp/README.md#protocol-and-limits) list the tools available by family. The installed client checks the capabilities resource against actual listings. |
| U8 | [Sparse wire pilot](../companions/proof-verifier/SPARSE.md) checks independent goals and policy in Python, Node, Rust, WASI and both SDK modes. All 34 cases agree. The degree-five proof uses 70,730 bytes versus 860,228 dense. A 1,024-variable contradiction uses 101,529 proof bytes. The pilot has separate formats and limits. |
| U9a | [Equality conflicts](../verification/test_linear_conflict.py), [inequality conflicts](../verification/check_relation_maps.py) and R2 pairing reports separate inclusion-minimality, possible repairs and actual closure. Deletion points must satisfy the retained rows. |
| U9b | [Affine matrix bounds](../verification/test_affine_matrix_bound.py) preserve parameter sharing and replay each vertex and remainder. Incomplete coverage cannot establish a box claim. |
| U9c | [Induction extractor](../companions/discovery/induction.py) checks finite seeds before emitting source. The [pinned Lean test](../verification/replay_induction_kernel.py) proves the stated telescoping identity for all natural widths with Init, propext and Quot.sound, no hypotheses. A wrong goal and placeholder proof fail. Only that identity has a general kernel result. |

## AF1–AF6

See [charged affine support](../companions/mcp/LINEAR.md#charged-affine-support), the [source manifest](../qa/integration/beilinson-soule/affine_sources.json) and [adversarial tests](../verification/test_affine_support.py).

| Item | Result and boundary |
|---|---|
| AF1 | [Native optimizer](../profiles/arbitrary-precision/src/linear/affine_support.rs), CLI, MCP and independent Python replay check the full solution and charged support. Nullity one and two use exact offset counts and intersections. Higher-dimensional searches may return only a feasible point or bounded exclusion. |
| AF2 | In the stated dictionaries the cube has minimum 12 of 24 and the rank-six apartment has minimum 719 for the constructed boundary. A change to the cost or domain requires fresh evidence. |
| AF3 | Free columns are eliminated by R1 and lifted back. [Relative checks](../verification/check_affine_cases.py) verify costs and retraction on the supplied rows. Charging only a subset gives no total minimum. |
| AF4 | [Compiled cube](../qa/integration/beilinson-soule/relations/cube12.py) keeps diagonal terms and rechecks collisions and divisors. [Elliptic comparison](../qa/integration/beilinson-soule/relations/elliptic_compare.py) tested 156 omissions across 28 subsets on all three routes. |
| AF5 | [Cuts and quartics](../qa/integration/beilinson-soule/relations/af5_controls.py) and signed-image, circle and quadratic-dependency cases check finite identities. A vanishing induced map need not have zero target. |
| AF6 | The [place ledger](../verification/check_affine_cases.py) binds one cycle, orientation, collisions, costs and per-place evidence. Good reduction and specialization remain assumptions. No finite list proves a uniform bound or infinitely many good places. |

## B0–B12

| Item | Replay and limits |
|---|---|
| B0 | [Nine-sum fixtures](../verification/test_bs9.py) preserve the full and odd systems and their exact ordering. |
| B1 | [Block quotient](../profiles/arbitrary-precision/src/linear/block_quotient.rs) has gap 1 in the two supplied sectors. Minimum supports are 20 of 87 and 35 of 144. Changing a block identification requires rechecking the quotient. |
| B2 | [Laurent checker](../verification/check_laurent.py) and [Rust comparison](../verification/cross_check_laurent.py) check four-variable products on the original exponent labels. Reflection remains independently checked in Python. |
| B3 | [Mixed-sum continuation](../verification/check_cubical_lift.py) expands additional five-cell boundaries before R2 and R3. The mixed test gives a 13-cell filling under its listed premises. The nine-sum residual with 35 nonzero blocks stays open. |
| B4 | [Graph periods](../verification/test_graph_periods.py) check cycle bases, sign actions and descent on the common quotient. A missing kernel premise stays visible. |
| B5 | [Integer windows](../verification/test_integer_window.py) compare exact formulas and materialized gaps. Incomplete windows must use the matrix route. |
| B6 | [Pencil discovery](../verification/fixtures/bs10_11/README.md) finds a four-column solution among 38, with projected minimality only. |
| B7 | [Signed full lifts](../verification/check_pencils.py) replay the archived 557-term chain and both 398-term lifts, including all zero-target faces. |
| B8 | The full 625-assignment scan gives minimum 398 for the fixed solution and lift domain. **398 remains an upper bound for unrestricted support.** Interrupted scans report partial coverage. |
| B9 | [Relative image](../verification/test_bs10_11_coverage.py) retains every exterior row. For n = 5, 6, 7, 8 the covered dimensions are 3, 16, 50, 120 with zero missing in each window. Equal ranks without inclusion fail. |
| B10 | [Joint cancellation](../verification/check_relative_image.py) and [descent witnesses](../verification/check_descent.py) distinguish joint and separate cancellation. No general cross-pencil conclusion follows. |
| B11 | [Translate rank](../verification/check_translate_rank.py) requires residual rank below the number of translates even for batches. [Graph products](../verification/check_graph_chain.py) and [single-prime transfer](../verification/check_prime_transfer.py) cover two translates at weights 3 and 4 over Q. Linear and quadratic transfer tests give rank 0 with the planted columns and 2 when withheld. The latter is inconclusive. Arbitrary charts, positive-characteristic transfer, localization and comparison remain outside these pilots. |
| B12 | [Export tests](../companions/mcp/tests/test_linear_export.py) check staged publication, failure cleanup, moved bundles and independent operands. The reviewed research scripts require assertions enabled. RE2 replay is exercised under optimized Python. |

## Run the controls

Use the native environment above. The standard-library replayers run offline. The polynomial and chart controls below use python-flint 0.9.0. The optional upstream comparison adds SymPy 1.14. For a trusted local BS Git repository set `BS` to its absolute path. These comparisons read the [e639d12 inputs](https://github.com/HMarcusWH/beilinson-soule-encabulator/tree/e639d12716cb8626b615a9c94b430b1246593dbd), [six-term exchange](https://github.com/HMarcusWH/beilinson-soule-encabulator/tree/e0cca2bf8e2d964a9b51d17b89c60e6c12268f7f) and [affine source revisions](../qa/integration/beilinson-soule/affine_sources.json). Keep assertions enabled in upstream code.

```bash
r=qa/integration/beilinson-soule/relations
python3 -IB "$r/finite_controls.py"
python3 -IB "$r/one_pair.py" --full
python3 -IB "$r/correction.py" --full
python3 -IB "$r/direct16.py" --full
python3 -IB "$r/cube12.py" --full
python3 -IB "$r/af5_controls.py"
python3 -B "$r/check_track.py"
python3 -IB companions/discovery/graph_chain.py
python3 -IB companions/discovery/prime_transfer.py
RE2_BS_FULL=1 python3 -IB verification/test_research_case.py BeilinsonSoule
RE2_BS_FULL=1 python3 -IB verification/test_bs10_11_coverage.py -v
RE2_BS_FULL=1 python3 -IB verification/test_bs10_11_pencils.py -v Scan Resume
python3 -IB verification/replay_induction_kernel.py --lean "$(command -v lean)"
```

```bash
python3 -B "$r/import_track.py" "$BS" "$w/track-s.json"
cmp "$r/track-s.json" "$w/track-s.json"
python3 -B "$r/replay_sources.py" "$BS"
python3 -B "$r/elliptic_compare.py" "$BS" --full
```

The [sparse pilot](../companions/proof-verifier/SPARSE.md) includes the cross-runtime command and per-case byte, work and memory measurements. The [trace guide](../qa/integration/beilinson-soule/trace/README.md) includes pinned export and Rust Laurent commands. The [case guide](../companions/discovery/CASES.md) covers the quick and complete scan, assumptions, regeneration and replay without search.

### Build checks

```bash
for crate in profiles/arbitrary-precision companions/mcp/native; do
  cargo fmt --manifest-path "$crate/Cargo.toml" -- --check
  cargo test --locked --manifest-path "$crate/Cargo.toml"
  cargo clippy --locked --manifest-path "$crate/Cargo.toml" --all-targets --no-deps -- -D warnings
done
python3 -IB -m unittest discover -s verification -p 'test_*.py'
RE2_BS_FULL=1 python3 -IB -m unittest discover -s verification -p 'test_*.py' -v
python3 -B verification/replay_profile_packages.py --check-manifest
python3 -B verification/check_markdown_links.py
ENCABULATOR_SOURCE="$PWD" PYTHONPATH="$PWD/companions/mcp/src" python3 -B -m unittest discover -s companions/mcp/tests
python3 -B companions/mcp/tests/listing_benchmark.py typed
```

The [MCP workflow](../.github/workflows/mcp.yml) exercises both wheel configurations. The [installed test](../companions/mcp/tests/installed_linear.py) requires the linear, affine, inline replay and proposal tests to run, checks the installed adapter dependencies and replays both B11 pilots. Its Python 3.11 environment uses the stability extra without FLINT. Python 3.12 uses the full extra. Run these checks on Linux after setting the two native paths above.

```bash
set -eu
python -m build
root=$PWD
wheel=(dist/*.whl)
test "${#wheel[@]}" = 1
for version in 3.11 3.12; do
  extras=stability
  if [[ "$version" == 3.12 ]]; then extras=full; fi
  uv venv --python "$version" "$w/linear-$version"
  py="$w/linear-$version/bin/python"
  uv pip install --python "$py" --only-binary=:all: "${wheel[0]}[$extras,test]"
  (unset PYTHONPATH ENCABULATOR_SOURCE
   cd "$w"
   "$py" -IB -m encabulator_mcp --check
   "$py" -IB "$root/companions/mcp/tests/installed_linear.py")
done
```

The separate `python -IB companions/mcp/tests/installed_client.py -v` checks installation, stdio and the resource inventory. Manual runs of the MCP workflow include the bounded B8 and B9 checks, including the interruption after 624 of 625 assignments.

### Local evidence and limits

- Linux x86-64 on AMD EPYC 9V74, Rust 1.100.1, Node 24.24.0, MCP client 2.4.0. The extended verification run started at [33d98cc](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/33d98ccba2a5f49669673bfaf02884383e1922c3) and passed 692 of 695 tests with three optional FLINT skips. All three passed separately with python-flint 0.9.0. In the 3.12 environment above run `python -IB -m unittest discover -s verification -p test_finite_controls.py -v` and repeat for `test_relation_maps.py`. Focused runs after hardening covered the changed cases and the workflow paths. Optimized Python checks used `-IBOO`. The MCP run discovered 298 tests with nine skips. These runs overlap.
- With the native reference harness, proof verifier and accumulation worker enabled, seven of the nine skipped MCP cases passed in focused runs. The remaining skips were `test_formal.Formal.test_real_kernel` and `test_studies.AllReplays.test_every_suite_in_isolated_workers`. For the focused checks, use the [installer's binary paths](../companions/mcp/full_setup.py) as `ENCABULATOR_REFERENCE`, `ENCABULATOR_VERIFIER` and `ENCABULATOR_ACCUMULATE`. Set `ENCABULATOR_SOURCE` to the checkout. Run `python -IB -m unittest discover -s companions/mcp/tests -p test_contracts.py -v` in the installed environment, then repeat with `test_proofs.py`, `test_laws.py -k HistoricalPolicyTests` and `test_studies.py -k screened_prediction` in place of `test_contracts.py`.
- Both Python 3.11 / SciPy 1.17.0 and Python 3.12 / SciPy 1.18.1 passed all 51 installed tests, comprising 49 linear and two affine cases. Each wheel supplied 38 case adapters with the referenced checker files. The base self-test exercises four examples. The native, WASI and SDK filter delivery replay regenerated nine receipts. The only changes to the earlier receipt were verifier, launcher and dependent receipt hashes. The archive input digest was updated accordingly.
- [The Rust build at 33d98cc](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/33d98ccba2a5f49669673bfaf02884383e1922c3) passed all 12 extracted package replays with the debug consumer on Rust 1.85.0 and release consumer on Rust 1.100.1. From a clean checkout with both toolchains, the thumbv7em-none-eabi target and locked dependencies available, run `python3 -B verification/replay_profile_packages.py --out "$w/packages"`. The [Node proof runtime](../companions/proof-runtime/package.json) passed all 294 tests via `npm test --prefix companions/proof-runtime`.
- Additional rejection tests exercise unrecognized field labels even when they cancel, exactness limits before row allocation, malformed assumption lists and Boolean or missing expected fields. An inconclusive chart rank retains every comparison obligation.
- The separate toy theorem used Lean 4.33.0-rc2 at d8b18978322d. It confers no kernel status on other cases. The large Mathlib consumer and the full multi-platform installer remain separate release checks. No new release or production qualification is claimed. Stage-by-stage memory and repeated timing measurements are available only for the documented benchmark workloads.
- The documentation and source checks now use the current 2.x inventory. They still exercise the legacy rules for 1.x inputs. Run `python3 -B verification/check_docs.py`, `python3 -B verification/check_policy.py source` and `python3 -B verification/check_policy.py links`.

## Integration checks for PR #53

The [MCP catalogue](../companions/mcp/README.md#tool-reference) lists the tools by family. Every profile includes [inline replay](../companions/discovery/CASES.md#replay-through-mcp). The installed test enumerates every generator, checks the original goals and exercises both native stage generators. The [fallback tests](../companions/mcp/tests/test_linear_fallbacks.py) include a missing proposer, native disagreement, a forged continuation and sparse proof rejection. The [exactness tests](../companions/mcp/tests/test_linear_research.py) distinguish a failed composite from an inconclusive minor search.

In B9, processing exterior coordinates first avoids repeating elimination over the enlarged span. The [coverage tests](../verification/test_bs10_11_coverage.py) compare exact ranks on 160 generated cases and check all four windows. One CPU-time sample for n = 8 fell from 278.376 s at [5fa0b6c](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/5fa0b6c51a0940bbd19ee6980bb2adae0b660e7d) to 1.133 s on the same host, excluding input generation. Reproduce in each checkout with

```sh
python3 -IB -m timeit -p -n 1 -r 1 \
  -s 'import sys; sys.path.insert(0,"verification"); import check_relative_image as c; I,A,E,_=c.window_inputs(8)' \
  'c.coverage(I,A,E)'
```
