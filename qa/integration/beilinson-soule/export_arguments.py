"""Export every encoder-2 argument with the research code's own factorization.

Run with the research repository's environment (python-flint 0.9.0):

    python -B qa/integration/beilinson-soule/export_arguments.py RESEARCH_ROOT [OUTPUT]

For the control and Mordell-Weil secant arms at degree 3 this collects A, B and
B - A for every symbol that roadmap/encoder2.py admits, with the content and
irreducible factors python-flint reports. The engine test factors each argument
again with the polynomial tools and checks the two factorizations agree.
"""
import json
from pathlib import Path
import subprocess
import sys


def main():
    research = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parent / "encoder2-arguments.json").resolve()
    sys.path[:0] = [str(research / "campaign22" / "pilot"), str(research / "roadmap")]
    import pilot as P  # noqa: E402
    import nonsplit as N  # noqa: E402
    import encoder2 as E2  # noqa: E402
    commit = subprocess.run(["git", "-C", research, "rev-parse", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()
    P.divisor, P.build = E2.divisor, E2.build2
    seen, arguments = set(), []
    for arm, (label, letters, _) in (("control", N.ARMS[0]), ("secant", N.ARMS[-1])):
        for t in E2.build2(3, letters).values():
            for side in (t[0], t[1], t[1] - t[0]):
                if side.is_constant() or str(side) in seen:
                    continue
                seen.add(str(side))
                content, factors = side.factor()
                arguments.append({"arm": arm, "polynomial": str(side), "content": str(content),
                                  "factors": sorted([str(f), int(e)] for f, e in factors)})
    document = {"format": "encabulator/encoder2-arguments-v1", "research_commit": commit, "variables": ["x", "y"],
                "degree": 3, "source": "roadmap/encoder2.py build2", "arguments": arguments}
    out.write_text(json.dumps(document, indent=1) + "\n")
    print(len(arguments), "arguments", out)


if __name__ == "__main__":
    main()
