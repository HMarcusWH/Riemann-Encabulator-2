"""Check the installed wheel and its offline adapters with both native executables.

Run from outside the checkout with -IB in a fresh Linux virtual environment.
The checkout supplies the tests and independent reference fixtures.
"""
import importlib.util
import os
from pathlib import Path
import sys
import unittest

import encabulator_mcp
import numpy
import scipy


TESTS = Path(__file__).resolve().parent
ENGINE = Path(encabulator_mcp.__file__).resolve().parent / "_engine"
PINS = {(3, 11): ("2.3.5", "1.17.0", False), (3, 12): ("2.5.5", "1.18.1", True)}


def check_installation():
    if not sys.flags.isolated or os.environ.get("ENCABULATOR_SOURCE"):
        raise SystemExit("Use -I and unset ENCABULATOR_SOURCE for the wheel test")
    if sys.prefix == sys.base_prefix or not ENGINE.is_relative_to(Path(sys.prefix).resolve()):
        raise SystemExit(f"Expected a wheel inside the active virtual environment, found {ENGINE}")
    expected = PINS[sys.version_info[:2]]
    actual = (numpy.__version__, scipy.__version__, importlib.util.find_spec("flint") is not None)
    if actual != expected:
        raise SystemExit(f"Expected NumPy, SciPy and FLINT availability {expected}, found {actual}")
    for key in ("ENCABULATOR_NATIVE", "ENCABULATOR_LINEAR"):
        path = Path(os.environ.get(key, ""))
        if not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK):
            raise SystemExit(f"Set {key} to the absolute path of the installed executable")


def check_adapters():
    sys.path.insert(0, str(ENGINE / "companions/discovery"))
    import graph_chain
    import prime_transfer
    import research_case

    for name, adapter in research_case.ADAPTERS.items():
        for path in adapter.checkers:
            if not (ENGINE / path).is_file():
                raise SystemExit(f"Installed adapter {name} is missing {path}")
    for module, name in ((graph_chain, "graph_chain_translate"), (prime_transfer, "prime_transfer")):
        goal = module.pilot(4)
        proof, result = module.solve(goal)
        replay, assumptions, _ = research_case.ADAPTERS[name].check(goal, proof, {}, {}, {})
        if result["r_n"] != 0 or replay["r_n"] != 0 or not assumptions:
            raise SystemExit(f"Installed pilot failed independent replay for {name}")
    print(f"Verified dependencies for {len(research_case.ADAPTERS)} adapters and replayed the graph and transfer pilots")


if __name__ == "__main__":
    check_installation()
    suite = unittest.TestSuite()
    for pattern in ("test_linear*.py", "test_affine_support_mcp.py", "test_research_math.py", "test_case_proposals.py"):
        tests = unittest.defaultTestLoader.discover(str(TESTS), pattern=pattern)
        if not tests.countTestCases():
            raise SystemExit(f"No tests found for {pattern}")
        suite.addTests(tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit("All installed linear tests must run and pass")
    check_adapters()
