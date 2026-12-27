"""Measure checked cold rebuild and warm replay on one retained source envelope."""
import argparse
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter_ns

SOURCE = Path("companions/discovery/analysis")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / SOURCE))
import analysis_cli as api
import weil_source as current


def require(condition):
    if not condition:
        raise ValueError("analytical response, cache, or goal mismatch")


def compare(baseline, count):
    before = baseline / SOURCE / "weil_source.py"
    if before.resolve() == Path(current.__file__).resolve():
        raise ValueError("supply a distinct baseline checkout")
    spec = importlib.util.spec_from_file_location("reference_weil", before)
    old = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = old
    spec.loader.exec_module(old)
    times = {"before": [], "after": []}
    fingerprints = {}
    for i in range(count):
        arms = [("before", old), ("after", current)]
        for name, module in arms[::-1 if i % 2 else 1]:
            start = perf_counter_ns()
            channels, ledger = module._compute_source()
            times[name].append(perf_counter_ns()-start)
            digest = api.digest(module._certificate(channels, ledger))
            require(digest == fingerprints.setdefault(name, digest))
    require(fingerprints["before"] == fingerprints["after"])
    return {"build_ns": times, "certificate": fingerprints["after"],
            "source_sha256": {k: sha256(p.read_bytes()).hexdigest()
                              for k, p in (("before", before), ("after", Path(current.__file__)))},
            "ratio_of_medians": median(times["before"])/median(times["after"])}


def replay(count):
    goal, = current.samples()
    packet = api.wire(api.construct(goal))
    original = api.replay(goal, json.loads(packet))
    require(original["status"] == "established")
    samples = {"cold": [], "warm": []}
    for _ in range(count):
        current._rebuild.cache_clear()
        for mode, times in samples.items():
            for changed in ("goal", "proof"):
                candidate = json.loads(packet)
                target = dict(goal)
                if changed == "goal":
                    target["aperture"] = "51/4"
                else:
                    candidate["target"] = "0"*64
                try:
                    api.replay(target, candidate)
                except ValueError:
                    pass
                else:
                    raise ValueError("changed request passed")
            require(current._rebuild.cache_info().misses == (0 if mode == "cold" else 1))
            evidence = json.loads(packet)
            start = perf_counter_ns()
            result = api.replay(goal, evidence)
            times.append(perf_counter_ns()-start)
            require(result == original and current._rebuild.cache_info().misses == 1)
            bad = json.loads(packet)
            bad["proofs"][api.digest(goal)]["unrecognized_premise"] = 1
            try:
                api.replay(goal, bad)
            except ValueError:
                pass
            else:
                raise ValueError("unknown premise accepted")
    return {"goal": api.digest(goal), "packet_sha256": sha256(packet).hexdigest(),
            "samples_ns": samples, "rejections": 6*count, "python": platform.python_version()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, help="trusted, separate checkout for paired rebuilds")
    parser.add_argument("--repeats", type=int, default=6, choices=range(1, 33))
    args = parser.parse_args()
    report = replay(args.repeats)
    if args.baseline:
        report["paired"] = compare(args.baseline.resolve(), args.repeats)
    print(json.dumps(report, indent=2))
