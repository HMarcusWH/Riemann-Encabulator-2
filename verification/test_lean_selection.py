"""Conservative selection before downloading the kernel, Zeta or Mathlib."""

from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from replay_discovery_lean import GROUPS, impact, mathlib_imports, plan, selection


class LeanSelection(unittest.TestCase):
    def test_audit_and_discovery_only(self):
        for name in ("README.md", "analysis/qualify.py", "strategy/examples/example.json"):
            self.assertEqual(impact({Path("companions/discovery", name)}), (False, ()))
        self.assertEqual(impact({Path("companions/discovery/analysis/composition-lean/Proofs.txt")}),
                         (False, selection("composition")))
        self.assertEqual(impact({Path("companions/discovery/analysis/optimality-lean/dependencies.json")}),
                         (False, selection("optimality,dual")))
        with self.assertRaises(ValueError):
            selection("other")
        with self.assertRaises(ValueError):
            selection("formal,formal")

    def test_diffs_from_base_with_both_sides_of_moves(self):
        base = "1" * 40
        diff = (b"companions/discovery/analysis/formal/Proofs.txt\0"
                b"companions/discovery/strategy/formal/Proofs.txt\0"
                b"companions/discovery/README.md\0")
        with patch("subprocess.check_output", return_value=diff) as git:
            self.assertEqual(plan(base), (False, selection("formal,strategy,coefficients")))
            self.assertEqual(git.call_args.args[0], ["git", "diff", "--no-renames", "--name-only", "-z", base, "HEAD"])

    def test_slot_sum_is_an_independent_init_group(self):
        root = Path("companions/discovery/strategy/slot-sum-lean")
        group = selection("slot-sum")
        self.assertEqual(group, (("slot-sum", "strategy/slot-sum-lean/replay.py", False),))
        self.assertEqual(list(mathlib_imports(group)), [])
        for name in ("Targets.lean", "Proofs.txt", "replay.py", "dependencies.json", "verified/runs.json"):
            self.assertEqual(impact({root / name}), (False, group))
        self.assertEqual(impact({root / "Proofs.txt", root.parent / "formal/Proofs.txt"}),
                         (False, selection("strategy,coefficients,slot-sum")))

    def test_gain_uses_init_only(self):
        group = selection("gain")
        self.assertEqual(group, (("gain", "gain-lean/replay.py", False),))
        self.assertEqual(list(mathlib_imports(group)), [])
        self.assertEqual(impact({Path("companions/discovery/gain-lean/Proofs.txt")}), (False, group))

    def test_wide_instance_inputs_are_portable(self):
        self.assertEqual(impact({Path("qa/integration/beilinson-soule/obstruction-d5/proof.json")}), (True, GROUPS))
        self.assertEqual(impact({Path("qa/integration/beilinson-soule/campaign22-D.json"),
                                 Path("companions/discovery/README.md")}), (False, ()))

    def test_main_portable_inputs_and_uncertainty_are_full(self):
        for name in ("verification/check_lean_rust_gram.py", "companions/proof-runtime/lean-adapter.mjs",
                     "companions/proof-verifier/src/rules.rs", "companions/discovery/analysis/New.lean",
                     "companions/discovery/new-domain/input.json", ".github/workflows/lean-kernel.yml"):
            self.assertEqual(impact({Path(name), Path("companions/discovery/README.md")}), (True, GROUPS))
        self.assertEqual(plan(""), (True, GROUPS))
        with patch("subprocess.check_output", side_effect=subprocess.CalledProcessError(1, ["git"])):
            self.assertEqual(plan("1" * 40), (True, GROUPS))


if __name__ == "__main__":
    unittest.main()
