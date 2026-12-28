# Release documentation and consumer usability plan

This design record covers the original 1.x repository. For 2.0, use the [consumer walkthrough](END_TO_END.md), [documentation checks](../CONTRIBUTING.md#check-the-proof-tools-and-documentation) and [alpha.10 checklist](ALPHA10_RELEASE_CHECKLIST.md). Historical counts and package policies below apply to the original project.

**Implementation candidate:** PR #14, synchronized with the merged technical qualification branch. The plan below records the design; the new guide, package and verification implementation requires hosted qualification and independent usability review. No release decision or fresh passing receipt is asserted.

**Inspected baseline:** PR #13 head `5715232642c58e092aec90460bb92dbabf36b60d`, tree `4f9aea1c43a04907f253b5c46674c0dc809521b5`. The current documentation branch also contains the [mathematical foundations index](MATHEMATICAL_FOUNDATIONS.md) introduced by commit `f26cd7802b57a187f8a288c2a2bbb25b918aff98`. Integrate this documentation work only against the actual merged and qualified PR #13 tree. If PR #13 is repaired, reconcile the branch against its final merge; do not carry stale verification scripts forward.

## Objective

A Rust developer, scientific programmer, mathematician, or embedded developer should be able to understand the library's purpose, determine whether it fits the problem, install it, and obtain an exact checked result without reading the RH research or the development history. A maintainer or reviewer must still be able to inspect every mathematical proposition, source pin, test and qualification requirement.

The library is a bounded exact finite mathematics crate, not an executable solver, floating-point package, arbitrary-precision system, or complete port of the RH research. The public entry points are 12 modules and the crate-root Error re-export. The 14 core files include lib.rs and the private error definition. There are 63 selected contracts, 73 public functions/methods, 161 source-authored entries (including 47 trait entries, 9 types, 9 fields, 8 variants, 2 constants, 12 modules and the Error re-export), 279 mapped reference cases and 65 negative-control records. These counts describe the selected candidate, not an independently admitted stable release. Rust 1.85 is the declared minimum; 1.85.1 is the pinned development toolchain. Core is no_std, forbids unsafe, has no external Rust dependencies, and uses no required heap storage. Python and GitHub Actions belong to verification, not runtime.

## Reader journeys

| Reader | First destination | Successful exit |
| --- | --- | --- |
| New Rust consumer | README and Getting started | Install by local path or pinned Git revision, run the exact fraction example, identify the appropriate next guide |
| Scientific programmer | Task chooser and cookbook | Represent inputs correctly, perform a computation or validate a supplied result, interpret output and errors |
| Embedded/no_std developer | Resource and workspace guide | Use borrowed slices and fixed-size caller arrays; distinguish hosted test evidence from compile-only bare-metal support |
| Mathematician | Mathematical foundations index | Locate the exact operation, domain, proof/definition, adapted argument, pinned manuscript and test IDs |
| Library integrator | API reference and error guide | Identify every public signature, type, trait and buffer obligation without private API access |
| Contributor/reviewer | Developer and qualification guides | Reproduce checks, inspect exact release evidence, preserve the mathematical freeze and review boundaries |

No mandatory website generator or new Rust dependency is needed. GitHub Markdown and local rustdoc are the initial reading surfaces; docs.rs and registry installation instructions become appropriate only after actual publication.

## Navigation and proposed documentation layout

- README.md: concise consumer landing page (target about 100–150 lines). One-sentence purpose, release status, capability chooser, prerequisites, installation, complete first example, expected result, limitations, and links to guide, API, foundations and license. Put internal CI and historical proof-stack narrative below a separate developer/research navigation link.
- docs/README.md: documentation landing page with routes by goal, recommended reading order and glossary entry points.
- docs/GETTING_STARTED.md: setup from zero, cargo new, dependency syntax, pinned checkout/local path, first program, exact outputs, ordinary cargo run/test/doc commands and troubleshooting. Explicitly label the crate unpublished and do not instruct users to use crates.io until it is available.
- docs/guide/01-arithmetic-and-intervals.md: numeric, Rational and Interval.
- docs/guide/02-matrices.md: Matrix and RationalMatrix, indexing, transpose, quadratic forms and product buffers.
- docs/guide/03-gram-and-energy.md: signed/nonnegative weights, Gram entries and determinant, ordered minors, finite energy sums and expansions.
- docs/guide/04-certificates.md: integer/rational factor and nonpositive-witness checkers; exact proposition and all result states.
- docs/guide/05-polynomials-and-basis.md: representation, evaluation, differentiation, coefficient arithmetic, interpolation, supplied constraints and induced metric.
- docs/guide/06-blocks-and-schur.md: block copying, supplied response and complement checks; singular example.
- docs/guide/07-finite-trees.md: flat topology, delay, caller workspaces and threshold predicates.
- docs/guide/08-errors-and-resources.md: Result, Option, Boolean and Verdict, integer bounds, validation order, memory, no_std, offline and target constraints.
- docs/COOKBOOK.md: short task-oriented index of runnable recipes, including composed workflows across modules; link to a single canonical example rather than duplicate code.
- docs/API.md: current public API navigation, type and method index, signatures from actual source/compiler, domain, resource/mutation/error requirements and links to contract entries. No historical 0.x-candidate framing. Do not infer exported functions from old roadmap names.
- docs/SPEC.md, NUMERICS.md, LIMITATIONS.md: current mathematical/representation specifications, with historical stages removed from consumer prose but their actual limitations retained.
- docs/MATHEMATICAL_FOUNDATIONS.md and PROVENANCE.md: searchable theorem/contract and manuscript bibliography, with exact Lean lines, immutable source pins, DIRECT/ADAPTED/SUPPORT roles and bridge obligations. Preserve the 21/26/29 November manuscript snapshots and newer bibliography separately from the extraction pin.
- docs/PERFORMANCE.md: benchmark commands, workloads, exact checks, host setup and measurement limitations, not a marketing performance claim.
- docs/ARCHITECTURE.md: update to the actual 14 core files, runtime/host distinction, module/data flow, and review infrastructure.
- CONTRIBUTING.md and developer navigation: current CI/graph/review commands, contribution gates and examples policy.
- docs/COMPLETE_QUALIFICATION.md, RELEASE_QUALIFICATION.md, RELEASE_CHECKLIST.md, INDEPENDENT_REVIEW.md: one current technical qualification route, one admission checklist, one independent review record; link rather than copy obsolete counts and procedures.
- docs/FOUNDATION_QUALIFICATION.md: retain exact path and live E0/E1/E2/E6 and release-review headings/locators used by seven review checks; identify superseded milestone narrative as history.
- docs/BUILD_PLAN.md and verification/soundness/: preserve all frozen bytes and paths. Do not move or rewrite these mathematical/qualification authorities.
- docs/ROADMAP.md: future scope only, with existing exclusions explicit. CHANGELOG.md: consolidate historical development milestones without falsely marking unpublished versions as releases.
- Research/historical navigation: preserve the complete original README demonstration and older roadmap via immutable Git links; optionally provide a readable historical copy with repaired relative navigation, clearly distinguished from the exact original blob. Keep ADVERSARIAL_AUDIT.md as dated historical evidence. Do not delete attribution, scientific limitations, or old evidence to make the repository look cleaner.

## Concrete module coverage and cookbook

The following walkthroughs are grounded in the actual 12 public modules. The existing five ordinary examples and one benchmark example are retained unchanged. Seven public modules lack a dedicated ordinary example today; add documentation recipes rather than alter the frozen examples or tests directory during this milestone.

| Module | Contracts / functions and methods | Demonstration and exact expected result | Critical user boundary |
| --- | --- | --- | --- |
| numeric | 6 / 6 | Checked add, sub, mul, square; dot([1,2],[3,4]) = 11; rational dot; i128 overflow | Integer dot inputs i64, accumulator i128; no implicit floating conversion |
| rational | 6 / 9 | 2/4 + 1/3 = 5/6; ordering; zero divisor and signed-extreme negation | Reduced i64 numerator, positive i64 denominator; checked intermediates and narrowing |
| interval | 5 / 9 | [-1,2] × [3,4] = [-4,8]; reject division by [-1,1] | Closed rational endpoints; containment rather than correlation-aware tightness; no float rounding or interval matrix certificates |
| matrix | 7 / 15 | [[1,2],[3,4]] × [[2,0],[1,3]] = [[4,6],[10,12]]; transpose and quadratic form | Matrix is integer borrowed view, RationalMatrix supplies logical transpose and mul_into; row-major buffers and exact lengths |
| gram | 10 / 8 | Basis vectors with weights [1,1] give determinant 1 and ordered-minors sum 2; signed weights [1,-1] give determinant -1 | Signed weights accepted in ordinary sums; nonnegative-weight determinant API checks its premise; public Gram fields alone assert no provenance |
| energy | 5 / 5 | weights [2,3], x=[-2,1]: square sum 11, positive-part square sum 3; unit weights and a=[1,0], b=[0,1], c=2 give expanded energy 5 | These are finite signed sums, not integrals, sampling guarantees or unconditional positivity |
| certificate | 5 / 4 | Existing A=[[5,2],[2,5]], R all ones, shift 3 gives Certified; rational A=[1/2], zero-column factor, shift 1/2; singular witness gives Refuted; strict equality boundary gives Inconclusive | Exact nonempty symmetric matrix; positive shift; supplied factor/witness; no solve, factor generation or universal PSD inference |
| polynomial | 7 / 7 | p=1-2x+3x², p(2)=9, p'(2)=10; derivative coefficients [-2,6]; interpolate (-1,6),(0,1),(2,9) to [1,-2,3] | Ascending coefficients; effective length ignores trailing zeros; zero has no degree; distinct nodes; exact caller output/scratch |
| basis | 2 / 2 | p(0)=1 and p'(0)=-2; B=[[1,1],[0,1]], c=[1,1] gives coefficient-image squared norm 5 (not coordinate norm squared 2) | Supplied constraint verification, not constraint solving; rank-deficient B may induce a seminorm |
| block | 2 / 2 | Assemble four scalar blocks 1,2,3,4; extract second column [2,4] | Compatible logical shapes; checked endpoints and exact row-major output; zero-size boundary allowed |
| schur | 2 / 2 | A=[2],B=[4],X=[2],D=[9],S=[1] verifies; A=B=[0], X=[7], D=S=[3] demonstrates nonunique response | Checks AX=B and S=D-B^T X, not inversion, uniqueness, positivity or kernel-orthogonal selection |
| tree | 5 / 4 | Root cost 2, leaves 1 and 3: delay 0 value 2, delay 1 value 3; at limit 2 cover is true and strict high path false for delay 0 | Parent-before-child indexing, unique parent and reachability; leaves eligible at any delay; exact workspace sizes, no returned path/cover object |

Error (one additional contract) is a crate-root re-export, not a public error module. Document all three variants, Display and relevant trait obligations. The counts in the table cover 62 mathematical/type contracts plus Error and all 73 functions/methods. Historical IDs beginning PLANNED- remain implemented identifiers, not unfinished features.

Every chapter should follow the same contract: problem in plain English; choose the right API; actual imports and signatures; input representation with a small worked mathematical example; standalone compiling Rust program and expected exact outputs; error/empty/boundary examples; output and scratch requirements; complexity and assumptions; links to API and mathematical foundations. Add a brief "when not to use this" paragraph where applicable.

## Mandatory error and workspace guide

Teach these distinctions early: Err(DimensionMismatch), Err(InvalidDomain), Err(Overflow), None, Ok(false), and Ok(Verdict::Inconclusive) are different outcomes. A factor that fails the strict residual bound does not refute positivity. A supplied nonzero vector with zero quadratic energy refutes strict PD but does not refute PSD. Arithmetic failure is never a certificate. A successful bounded computation is exact, but an alternate evaluation order may be representable when the implemented order overflows.

| Operation | Exact output / workspace lengths |
| --- | --- |
| RationalMatrix::mul_into | m*n output entries for m-by-k and k-by-n inputs; no scratch |
| polynomial::derivative_into | max(L-1,0), L effective coefficient length |
| polynomial::add_into | max(L(a),L(b)) |
| polynomial::multiply_into | 0 if either effective length is zero, otherwise L(a)+L(b)-1 |
| polynomial::interpolate_into | n output and n scratch entries for n nodes and n values |
| block::assemble | (a.rows+c.rows)*(a.cols+b.cols) compatible output entries |
| block::extract_into | rows*cols output entries, checked bounds |
| tree::validate | n usize depth entries |
| tree::value/can_cover/has_high_path | n usize depths and n Rational values |

Dimension and shape calculations in examples must themselves be checked; demonstrate fixed arrays first, then caller-managed dynamic storage where the consuming application uses std or alloc. No hidden allocations in core. Shape/length/domain validation precedes writes as specified per operation; arithmetic errors may invalidate partially written output. For tree topology errors, depths can be modified and values are not accepted. Describe the retained MIN interval reciprocal overflow case. Distinguish algorithmic operation bounds from measured stack consumption and time.

## Installation and first-use policy

The current candidate has publish=false. Start with a local clone at a reviewed revision and a separate Cargo project; the manifest dependency can be a local path with exact candidate version. A pinned Git dependency is an alternative, with first acquisition requiring network access and subsequent offline builds requiring the source to have been fetched. Do not promise cargo add from crates.io before registry publication. Once separately authorized, replace candidate installation examples with verified stable version and immutable source links.

Quick start must contain a complete program returning Result<(), Error>, not a fragment requiring the reader to infer imports or unwrap invalid data. Use the existing rational_arithmetic example and its 5/6 expected result. Distinguish running the library's examples from running the consumer's binary. Provide cargo doc --offline --locked --no-deps and cargo test --offline --locked for a repository checkout; Python 3.12+ is needed only for repository verification. Explicitly label bare-metal checks compile-only, not demonstrated execution on hardware.

## Package strategy and link integrity

Consumer package includes Cargo metadata, Rust core, the six existing examples, all eight existing integration test targets and their fixtures (external consumer staging currently requires them), current guide/API/spec/numerics/limitations/performance/provenance/foundations documents, LICENSE, NOTICE, citation and changelog. Keep internal workflow/assurance scripts, registries, build plans, review procedures and dated reports in the repository. Prefer an explicit Cargo include allowlist and an independently checked exact package manifest over an informal exclude list.

A link-dependency issue must be handled deliberately: frozen soundness Markdown links to BUILD_PLAN.md, theorem_map.json, module_contracts.json, counterexamples.json and fixtures. Simply packaging the soundness pages or the current foundations document but omitting their local dependencies creates broken links. For a smaller consumer package, retain the readable foundations index and replace consumer-document links to omitted authorities with immutable repository URLs at verified frozen revisions; preserve the untouched frozen pages in Git. Link closure must be verified for every included local page, including source, examples, test files and anchors. Alternatively explicitly retain the complete link closure if offline full proof reading is desired, and report the resulting package size. Do not relocate frozen pages or silently re-pin their contents.

Separate the current repository qualification policy (which needs all host scripts) from consumer distribution policy (which does not). Preserve all 52 frozen files on disk and all registered mathematical tests. Adjust check_policy.py and consumer staging intentionally; do not bypass their checks. Validate exact Cargo package list including Cargo-generated entries, actual staged bytes, no external resolved dependencies, and local docs links. Where Cargo permits generating a local .crate while publish=false, inspect and unpack the actual archive without uploading. Otherwise distinguish staged-package verification from actual archive admission and perform the latter before separately authorized publication. Do not enable publication just to run a package test.

## Documentation implementation and automated verification

1. Reconcile this branch with the exact successfully integrated PR #13, record the base, and re-check all 52 frozen hashes. Preserve the original demonstration, history and source pins.
2. Build the landing page and task chooser first. Rewrite current architecture, status, changelog, guide and API navigation without introducing speculative features.
3. Produce the eight guide chapters, cookbook, workspace/error table and all exact recipes in Markdown. Keep a single authoritative runnable code block per recipe with stable IDs. Do not add files under the frozen src/, examples/ or tests/ prefixes without a separately reviewed freeze change.
4. Add a standard-library host documentation checker under verification/ to extract explicitly marked complete Rust recipes into a separate temporary consumer crate against the staged package, compile and execute them with offline locked Cargo in debug/release, and require checked expected outputs/errors. Reuse the existing consumer matrix or existing reference job so the 13-job exact report inventory stays consistent; update required step/recipe coverage checks and negative controls as needed. Don't count prose/pseudocode fragments as executable examples.
5. Check every public API item against its documented location and contract; compile typed examples with actual public signatures. The existing API census and compiler-derived audit are distinct checks; do not relabel 161 entries as 161 functions. Check all 63 selected contracts and registered source roles in the foundations index, and preserve the 21 verified Lean declaration locations. Documentation index is derived, not a second source of mathematical truth.
6. Validate repository-local and package-local links, exact code outputs, required files, current version/citation/status and absence of obsolete active-development promises. Link to exact source revisions for evidence. Avoid relying on mutable main links as proof identity.
7. Run all existing and new documentation checks and the complete 13-job qualification on the final documentation/package candidate. Confirm all required artifact and job identities, exact consumer package inventory and 52 frozen file identities. A package/doc change still changes candidate identity and must have fresh qualification.
8. Conduct a human cold-start usability review: a reader unfamiliar with the project installs it, performs arithmetic, finds the appropriate certificate or matrix operation, interprets a rejected domain and locates the mathematical source without assistance. Record gaps and repair them. This is separate from independent mathematical/implementation release review.

## PR #14 definition of done

- New users have a coherent five-minute route and task-first navigation; each of the 12 public modules has a complete, tested walkthrough.
- All 73 functions/methods and 161 authored API entries have discoverable reference paths; all 63 selected contracts link to mathematical justification and exact fixtures.
- All 31 registered source records and the updated 21/26/29 November bibliography remain visible; Lean references retain actual roles and immutable identities.
- Every caller workspace and result state is explained. All tested recipe cases, including representative invalid inputs, execute on the staged consumer package. No unsupported feature or certification claim.
- Explicit consumer package allowlist and exact link closure are verified. Original tests, 279 references, 65 controls, six soundness files, source registry, BUILD_PLAN and all 52 protected hashes remain intact.
- Existing development/review authorities remain available. Full documentation and package candidate CI passes; publication stays false, no stable tag or claim of independent admission.
- Any edit to crate-root or module rustdoc comments is a separate explicit frozen-source change, even if semantics are unchanged. Prefer external guide pages and existing rustdoc for this milestone.

## Audit boundaries

This plan comes from the actual core source bodies, Cargo manifest/toolchain, public inventory, six examples, eight integration-test target inventories, current API and mathematical documents, package staging scripts, proof-index and repository tree. It is not a new local Rust build or a human usability test. The implementation can be prepared on a stacked draft while PR #13 is open; its final qualified integrated tree must be reconciled before merging. This documentation candidate is not yet a qualified release. No runtime semantics, frozen file identities or publication policy are changed by this plan.

## Implementation disposition

The consumer-facing README, documentation home, getting-started page, eight guide chapters, cookbook, complete 161-entry declaration index, updated mathematical foundations bibliography, current architecture, contributor guide, scope/limitation documentation and concise historical changelog are implemented in this branch. Eighteen canonical programs cover the 12 public modules and error handling. The package plan uses a local actual Cargo archive rather than only copying tracked listed bytes; `publish = false` is unchanged. Consumer recipe evidence is joined by the existing final reporter, retaining the 13-job and 14-output-artifact architecture. The original README and milestone records are accessible through immutable links; the frozen source and soundness file paths are not moved. Hosted execution, final PR #13 integration, post-retarget fresh CI, independent review and the human usability test remain separate. No local Rust compilation or actual hosted pass is claimed by this document.

## Final integration and Windows portability repair

PR #13 merged into main at `449a1995eaac0a523e8fcb18494e27e827f6c554` after all thirteen jobs passed in [run 46463614903](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/46463614903). PR #14 already contains that entire implementation; synchronize its ancestry without a history rewrite and retarget it to main. Run [46463627461](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/46463627461) demonstrated the full compiler audit, archive reconciliation, clean reproduction and Linux/macOS consumer package and recipe execution. Windows stopped at the Cargo listing because native separators were compared directly to POSIX names. Normalize only the listing at the Windows boundary, retain exact allowlist/duplicate and canonical tar-member/evidence checks, exercise cross-platform and unsafe-path controls, repair reviewer heading navigation and update the onboarding pin to the merged technical-qualification revision. Keep citation line endings stable across checkouts and retain NOTICE unchanged with an explicit packaged provenance route. Requalify the repaired PR and eventual integrated tree; neither earlier success nor this repair is an independent review or publication authorization.
