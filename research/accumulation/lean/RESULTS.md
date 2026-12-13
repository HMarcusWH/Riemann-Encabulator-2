# Formal check record

During the 13 December 2026 investigation all eleven final source modules were individually compiled in dependency order, with Lean 4.35.0 (commit eb6cafb7290e8bd5f2937522d8d804f58f02bafc) using Init and one compiler job. The source files contain thirteen explicit axiom audits. Their observations were as follows.

- critical and relax used propext and Quot.sound.
- compare8, padded_bound, stability128, stability100, original, width_lower, local_global, budget_bound, stability58, stability_opt and one_length used propext, Classical.choice and Quot.sound.

Compilation was iterative. Development failures included precedence errors in Boolean expressions, a missing natural index normalization and unsuccessful cast elaboration. Some attempts received signal 9. Shorter modules and serial retries produced checked versions. No change to the semantic force of a target was required to resolve a resource failure. An early proposed sharper cutoff of 6r+2 for the long segment was withdrawn after the formal length count exposed a missing zero buffer. Only the bounds in the final declarations are reported.

The execution environment reconnected after the development checks. Its transient Lean installation and original temporary logs were lost. A clean reconstruction streamed the [official Lean 4.35.0 Linux archive](https://github.com/leanprover/lean4/releases/download/v4.35.0/lean-4.35.0-linux.tar.zst), selectively installed the compiler, shared libraries and Init, verified all source hashes, and ran replay.py on the unchanged modules. [checked.log](checked.log) contains the complete output of this fresh run. All eleven modules compiled and every one of the thirteen audited declarations passed without a retry. The checks use the same Lean version in a fresh installation. They do not constitute a cross-kernel validation or a historical novelty assessment.
