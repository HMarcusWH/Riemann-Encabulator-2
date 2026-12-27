"""Retain the ephemeral tables from one successful upstream replay.

Run from the study directory with a fresh destination outside the checkout.
The replay, the expected data and the comparison logic stay unchanged.
"""

import argparse
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("script", type=Path)
    parser.add_argument("args", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    target = options.destination.resolve()
    script = options.script.resolve()
    if target.exists():
        parser.error("Choose a new output directory")

    class Capture(tempfile.TemporaryDirectory):
        def __exit__(self, kind, value, traceback):
            try:
                root = Path(self.name)
                if kind is None:
                    for marker in ("draw/search-times.json", "primary/timing.json.gz", "replay/comparison.csv"):
                        if (root / marker).is_file():
                            shutil.copytree((root / marker).parent, target)
                            if (root / "endpoint.csv").is_file():
                                shutil.copy(root / "endpoint.csv", target)
            finally:
                self.cleanup()

    with patch.object(tempfile, "TemporaryDirectory", Capture), patch.object(sys, "argv", [str(script), *options.args]):
        runpy.run_path(str(script), run_name="__main__")
    if not target.is_dir():
        raise RuntimeError("No matching timing tables were produced")


if __name__ == "__main__":
    main()
