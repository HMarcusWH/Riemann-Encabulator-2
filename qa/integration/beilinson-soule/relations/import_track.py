"""Read-only import of the Track S archive at the reviewed BS revision."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

PIN = "e639d12716cb8626b615a9c94b430b1246593dbd"


def read(base, path):
    return json.loads(
        subprocess.check_output(["git", "-C", base, "show", PIN + ":roadmap/specialization/" + path])
    )


def archive(base):
    strata, analysis, rigour = [read(base, k + ".json") for k in ("strata", "analysis", "rigour")]
    records = []
    for i, (s, a, r) in enumerate(zip(strata["strata"], analysis, rigour["strata"], strict=True)):
        if a["index"] != i or r["index"] != i or s["cone"] != a["cone"] or a["cone"] != r["cone"]:
            raise ValueError(f"mismatched stratum {i}")

        def artifact(name):
            return read(base, f"certificates/{i:03d}/{name}.json")

        rhs = artifact("b")
        records.append(
            dict(
                id=i,
                stratum=s,
                analysis=a,
                proof=r,
                symbols=artifact("symbols"),
                A=artifact("A"),
                b=rhs,
                solve=artifact("solve") if any(map(int, rhs)) else None,
            )
        )
    return dict(pin=PIN, rays=strata["rays"], arguments=strata["args"], records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    data = json.dumps(archive(args.repo), separators=(",", ":")).encode() + b"\n"
    with args.out.open("xb") as f:
        f.write(data)
    print(sha256(data).hexdigest())
