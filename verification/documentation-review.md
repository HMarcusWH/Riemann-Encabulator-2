# Documentation review · 27 December 2026

**Can someone else tell what was asked, what was proved, how to check it and what to try next?** A useful starting point is the [signed reconstruction](../docs/RESEARCH_METHODS.md#does-the-evidence-answer-the-question). A second is the [recurrence handoff](../docs/END_TO_END.md#move-and-replay-a-recurrence-case). They illustrate two ways a correct calculation can leave work to do. The reviewer may have asked for a different kind of witness, or a saved law may cease to be minimal on a new model.

## Review scope

The starting point was [the audit merge](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/a598844914bbc272e6ca3da66e9015ff86b64d77). The inventory covered all 408 Markdown files tracked there. It included 59 design records and 45 topic guides. The [four measurement pages](measurements/2026-12-27/README.md) and this review bring the total to 413.

| Area at the merge | Pages | What was checked |
| --- | ---: | --- |
| Repository root | 8 | Purpose, public claims, entry points, evidence links and source versus registry instructions |
| Documentation | 156 | Setup, contracts, receipts, version boundaries, architecture, provenance and roadmap |
| Companions | 101 | Installed tools and their prerequisites, replay, interpretation of objectives and proof scope |
| Profiles | 12 | Crate entry points, minimum compiler, package links and example procedures |
| Integration and QA | 13 | Fixture scope, replay routes and correspondence with the studies |
| Research | 80 | Study protocols, pinned environments, answer provenance and benchmark claims |
| Verification | 38 | Current checks, archived controls and what each receipt can establish |

The review combined a repository-wide scan of commands, numerical and version claims, status language and proof scope with checks of active guides against code and recorded outputs. Historical protocol files, earlier measurements and source-bound records retain their original scope. The navigation check covers file and directory destinations, anchors, package boundaries and reachability from the front page. GitHub links to this project at fixed revisions were also checked against local Git history. This does not certify third-party websites or independently prove each cited theorem.

## Decisions a reader can verify

- **Choose a build.** The [release guide](../docs/RELEASE_STATUS.md) identifies twelve published alpha.8 Rust crates. The [source walkthrough](../INTEGRATED-BUILD.md#current-checkout) uses a commit for the newer case workflow and planner. The package consumer runs on Rust 1.85.0 in debug and 1.100.1 in release. Earlier records that used 1.85.1 keep that version.
- **Ask a precise question.** A manifest tells the reader which files arrived. A checker establishes the indicated calculation. An independent expectation can also require the parent inference, a scope or a particular conclusion. The [regression test](test_documentation_examples.py) replays the worked example and changes the objective.
- **Compare like with like.** The [benchmark guide](../docs/PERFORMANCE.md#current-checkout) identifies each baseline, what the clock includes, and whether the two arms established the same result. The combined Rust driver now checks both stages against the active compiler. Archived studies that require older engines use separate source trees.
- **Inspect availability.** The full installed server passed 151 tool examples against the measured checkout. The profile reported 57 base tools. A client with other dependencies available should check its own installation. The [formal tools](../companions/mcp/FORMAL.md) distinguish current Lean runs from previously recorded evidence.
- **Keep an open result open.** The [campaign](measurements/2026-12-27/proof/README.md) counts verified outcomes, budget stops and checker failures separately. The [roadmap](../docs/ROADMAP.md) describes the fresh data needed to test a change in generalization.

## Repeat the checks

Use a full Git checkout with tags and the [build prerequisites](../CONTRIBUTING.md). Stage new files before auditing navigation. For packaged examples use a clean commit. These checks cover source and package consistency. Release qualification requires the [separate release procedure](../docs/ALPHA9_RELEASE_CHECKLIST.md).

```sh
git diff --check
git ls-files '*.md' | wc -l
python3 -B verification/replay_profile_packages.py --check-manifest
python3 -B verification/check_docs.py
python3 -B verification/check_markdown_links.py
python3 -B verification/test_docs.py
python3 -B verification/test_markdown_links.py
python3 -B verification/test_documentation_examples.py
python3 -B verification/replay_documentation_examples.py --runtime
python3 -B verification/test_benchmark_report.py
python3 -IB verification/test_measured_main.py
python3 -IB verification/measurements/2026-12-27/research/check.py
python3 -B verification/test_integration.py
python3 -B verification/run_production_preview.py
```

The tracked-file inventory also checked for unresolved Git entries, case-insensitive path collisions, editor leftovers and committed build or dependency directories. None were found. No historical branches, tags or evidence were removed.
