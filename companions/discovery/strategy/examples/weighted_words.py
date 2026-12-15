"""Write deterministic nonseparable goals into a new directory."""
from hashlib import sha256
import json
from pathlib import Path


def cases(slots, directory):
    base = dict(kind="orderedWordSumV1", dimension=2, initial=["0", "1"],
                operators=[[["1", "1"], ["0", "1"]], [["1", "0"], ["1", "1"]],
                           [["1", "0"], ["0", "1"]], [["2", "0"], ["0", "1"]]],
                masks=[list(range(4)) for _ in range(slots)])
    # Keep the last letter in the hidden state. Exclude adjacent repeats.
    train = []
    for t in range(slots):
        sources = [None] if t == 0 else range(4)
        targets = [None] if t == slots-1 else range(4)
        train.append([[["1" if a != i and b in (None, i) else "0" for b in targets]
                       for a in sources] for i in range(4)])
    target = directory / "weights.txt"
    digest = sha256()
    with target.open("xb") as stream:
        for index in range(4**slots):
            value = int.from_bytes(sha256(index.to_bytes(4, "big")).digest()[:4], "big") % 17 - 8
            line = f"{value}\n".encode("ascii")
            stream.write(line)
            digest.update(line)
    spec = dict(encoding="rational-lines-v1", order="lexicographic", count=4**slots,
                bytes=target.stat().st_size, sha256=digest.hexdigest())
    return {"train": dict(base, weightTrain=train), "stream": dict(base, weightStream=spec)}


if __name__ == "__main__":
    from argparse import ArgumentParser

    cli = ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--slots", choices=range(1, 11), type=int, default=10)
    args = cli.parse_args()
    args.directory.mkdir()
    for name, goal in cases(args.slots, args.directory).items():
        (args.directory / (name + ".json")).write_text(json.dumps(goal, indent=2) + "\n", encoding="ascii")
