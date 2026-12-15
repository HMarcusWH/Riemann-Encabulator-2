"""Re-run the exact 20 development batches and both independent draws. Inputs are in ./inputs."""

import csv
import gzip
import hashlib
import io
import json
import os
import platform
import subprocess
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter_ns as now

if not __debug__:
    raise RuntimeError("Assertions must be enabled")
repo = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
here = Path(__file__).resolve().parent
rec = repo / "research/accumulation"
os.environ.setdefault("ACC_BIN", str(here / "tmp/target/release/accumulate"))
sys.path.insert(0, str(rec))
from learn import amputate, evolve, initial, judge
from policy import Native
from policy import predict as old_predict
from screened import predict
from verify import canonical, digest, program, validate


def load(name):
    with gzip.open(here / "inputs" / (name + ".json.gz")) as f:
        return json.load(f)


def save(name, obj):
    data = (
        canonical(obj).encode()
        if name.endswith(".gz")
        else (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()
    )
    (out / name).write_bytes(gzip.compress(data, mtime=0) if name.endswith(".gz") else data)


def bank(prefix):
    manifest = json.loads((here / "inputs" / (prefix + "manifest.json")).read_bytes())
    raw = gzip.decompress((here / "inputs" / (prefix + "models.json.gz")).read_bytes())
    assert hashlib.sha256(raw).hexdigest() == manifest["models_sha256"]
    b = json.loads(raw)
    assert [digest(v) for v in b] == manifest["generation_sha256"]
    assert len(b) == (4 if prefix else 20) and all(len(g) == 50 for g in b)
    return b


def provenance(state, seen, proofs):
    assert all(
        f["from_case"] in seen
        and f["v"] == proofs[f["from_case"]]["law"]
        and f["v"] == state["sources"][f["id"]]
        for f in state["facts"]
    )
    assert all(program(p, state["sources"]) for p in state["programs"])


def propose(arm, seq, st, eng):
    if arm.endswith("_screened"):
        return predict(seq, st, eng, fallback=False)
    if arm.endswith("_default"):
        return predict(seq, st, eng)
    mode = "C" if arm.startswith("C") or arm in ("no_lookup", "ablated") else arm
    return old_predict(seq, st, eng, mode)


def run(eng, banks, history):
    states = {k: initial() for k in ("A", "B", "C", "D", "retrained_default")}
    snapshots = [states["retrained_default"]]
    seen = set()
    rows, events, predictions, updates = [], [], [], []
    proofs, maintenance = {}, []
    for name, batches in banks.items():
        training = name == "primary"
        for g, batch in enumerate(batches, 1):
            idx = g - 1 if training else 20
            assert states["C"] == history[idx]
            for k in ("B", "C", "D", "retrained_default"):
                provenance(states[k], seen, proofs)
            options = {k: states[k] for k in ("A", "C", "retrained_default")}
            options.update(
                BM=initial(),
                wide=initial(),
                no_lookup=amputate(states["C"], "no-lookup"),
                history_screened=history[idx],
                history_default=history[idx],
                retrained_screened=states["retrained_default"],
            )
            if training:
                options.update(
                    B=states["B"], D=states["D"], ablated=amputate(states["C"], "no-programs")
                )
                if g == 20:
                    options.update({"C" + str(i): history[i] for i in [0, 1, 5, 10, 15]})
            before = digest(options)
            order = list(options)
            order = order[g % len(order) :] + order[: g % len(order)]
            sequences = [x["train"][:] for x in batch]
            timings, answers = {}, {}
            for k in order:
                answers[k], timings[k] = [], []
                for seq in sequences:
                    start = now()
                    a = propose(k, seq, options[k], eng)
                    timings[k].append(now() - start)
                    answers[k].append(a)
            assert before == digest(options) and sequences == [x["train"] for x in batch]
            # No scoring or evolution before this barrier, including the control arms.
            event = dict(
                panel=name,
                batch=g,
                prior=before,
                frozen=digest(answers),
                new_snapshot_before=digest(states["retrained_default"]),
            )
            predictions.append(answers)
            scores = {}
            for k in order:
                facts = {f["id"]: f for f in options[k]["facts"]}
                programs = {p["id"]: p for p in options[k]["programs"]}
                scores[k] = {}
                for i, x in enumerate(batch):
                    z = answers[k][i]
                    j, (construct, check) = judge(x, z)
                    assert j["ok"] == (z["v"] == x["reference"])
                    if j["ok"]:
                        assert proofs.setdefault(x["id"], j["proof"]) == j["proof"]
                    scores[k][x["id"]] = {**z, **j}
                    via = z["via"]
                    source = programs.get(via)
                    fact = facts.get(source["source"] if source else via)
                    if fact:
                        assert fact["from_case"] in seen and fact["admit"] <= idx
                    route = source["kind"] if source else "lookup" if fact else via
                    if k.endswith(("_screened", "_default")):
                        assert all(key in z for key in ("fallback_used", "skipped", "determinants"))
                        assert not (k.endswith("_screened") and z["fallback_used"])
                        if j["ok"]:
                            assert bool(z["fallback_used"]) == (via == "wide")
                    rows.append(
                        dict(
                            panel=name,
                            batch=g,
                            id=x["id"],
                            arm=k,
                            verified=int(j["ok"]),
                            proposed=int(bool(z["v"])),
                            route=route,
                            via=via,
                            fallback=int(z.get("fallback_used", False)),
                            skipped=z.get("skipped", 0),
                            determinants=z.get("determinants", 0),
                            reads=z["reads"],
                            ops=z["ops"],
                            kernels=z["kernels"],
                            peak=z["peak"],
                            search_ns=timings[k][i],
                            construct_ns=construct,
                            verify_ns=check,
                        )
                    )
            if training:
                seen.update(x["id"] for x in batch)
                log, cost = {}, {}
                for k in states:
                    start = now()
                    states[k], log[k] = evolve(
                        states[k], "C" if k == "retrained_default" else k, g, scores[k], eng
                    )
                    cost[k] = now() - start
                assert states["C"] == history[g]
                snapshots.append(states["retrained_default"])
                updates.append(log["retrained_default"])
                maintenance.append(cost)
            event.update(new_snapshot_after=digest(states["retrained_default"]))
            events.append(event)
            print(
                name,
                g,
                "screened and default on new history",
                *[
                    sum(r["ok"] for r in scores[k].values())
                    for k in ("retrained_screened", "retrained_default")
                ],
                flush=True,
            )
    save("predictions.json.gz", predictions)
    save("transitions.json.gz", updates)
    save("methods.json.gz", snapshots)
    save("certificates.json.gz", proofs)
    save("timeline.json", events)
    save("update_times.json", maintenance)
    buf = io.StringIO()
    wr = csv.DictWriter(buf, fieldnames=rows[0])
    wr.writeheader()
    wr.writerows(rows)
    (out / "attempts.csv.gz").write_bytes(gzip.compress(buf.getvalue().encode(), mtime=0))
    return rows, proofs, maintenance, snapshots


def summarize(records, maintenance):
    summary = {}
    for panel in ["primary", "holdout", "confirmation"]:
        rows = [r for r in records if r["panel"] == panel]
        arms = sorted({r["arm"] for r in rows})
        passed = {k: {r["id"] for r in rows if r["arm"] == k and r["verified"]} for k in arms}
        detail = {}
        for k in arms:
            rr = [r for r in rows if r["arm"] == k]
            successes = [r for r in rr if r["verified"]]
            detail[k] = dict(
                n=len(rr),
                verified=len(successes),
                missed=len(rr) - len(successes),
                rejected=sum(r["proposed"] and not r["verified"] for r in rr),
                fallbacks=sum(r["fallback"] for r in rr),
                verified_after_fallback=sum(r["fallback"] for r in successes),
                skipped_any=sum(r["skipped"] > 0 for r in rr),
                determinants=sum(r["determinants"] for r in rr),
                routes=dict(Counter(r["route"] for r in successes)),
                search_s=sum(r["search_ns"] for r in rr) / 1e9,
                proof_s=sum(r["construct_ns"] + r["verify_ns"] for r in rr) / 1e9,
                update_s=sum(m.get(k, 0) for m in maintenance) / 1e9 if panel == "primary" else 0,
                vs_C_gains=len(passed[k] - passed["C"]),
                vs_C_losses=len(passed["C"] - passed[k]),
            )
        summary[panel] = detail
    return summary


def fail_check(x, law, packet):
    try:
        validate(x, law, packet)
    except ValueError:
        return
    raise AssertionError("Invalid proof accepted")


def audit(all_x, rows, proofs):
    prior = load("controls")
    assert digest(proofs) == prior["proof_hash"]
    matches = 0
    for r in rows:
        wanted = prior["verified"][r["id"]].get(r["arm"])
        if wanted is not None:
            assert r["verified"] == wanted
            matches += 1
    assert matches == sum(len(v) for v in prior["verified"].values())
    controls = Counter()
    for x in all_x:
        pr = proofs[x["id"]]
        law = pr["law"]
        assert validate(x, law, pr)
        fail_check(x, law, dict(pr, det=str(int(pr["det"]) + 1)))
        controls["altered_determinant"] += 1
        fail_check(dict(x, id=x["id"] + "-other"), law, pr)
        controls["changed_problem_id"] += 1
        # The shifted law annihilates this exact orbit too, but cannot be minimal.
        if len(law) <= len(x["x"]):
            altered, _ = judge(x, dict(v=[0] + law))
            assert not altered["ok"] and altered["proof"]["det"] == "0"
            assert not any(altered["proof"]["residuals"])
            controls["valid_nonminimal_annihilator"] += 1
    return dict(control_matches=matches, proofs=len(proofs), negative_controls=dict(controls))


def main():
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    code_hash = hashlib.sha256((rec / "screened.py").read_bytes()).hexdigest()
    if "--worktree" in sys.argv[3:]:
        revision += "+working-tree"
    else:
        assert (
            hashlib.sha256(
                subprocess.check_output(
                    ["git", "show", revision + ":research/accumulation/screened.py"], cwd=repo
                )
            ).hexdigest()
            == code_hash
        )
    subprocess.run(["sha256sum", "-c", "--quiet", "INPUTS.sha256"], cwd=here, check=True)
    for lock in ("SEARCH.sha256", "LOCK.sha256"):
        subprocess.run(["sha256sum", "-c", "--quiet", lock], cwd=rec, check=True)
    out.mkdir(exist_ok=False, parents=True)
    banks = dict(primary=bank(""), holdout=bank("holdout_"), confirmation=bank("confirmation_"))
    all_x = [x for bank_ in banks.values() for b in bank_ for x in b]
    archive = {
        tuple(x["train"])
        for f in (rec / "bank/data").glob("*.json")
        for x in json.loads(f.read_bytes())
    }
    assert (
        len({tuple(x["train"]) for x in all_x} - archive)
        == len({x["id"] for x in all_x})
        == len(all_x)
        == 1400
    )
    history = load("methods")
    assert len(history) == 21
    eng = Native()
    try:
        rows, proofs, maintenance, snapshots = run(eng, banks, history)
    finally:
        eng.close()
    checks = audit(all_x, rows, proofs)
    assert hashlib.sha256((rec / "screened.py").read_bytes()).hexdigest() == code_hash
    report = dict(
        arms=summarize(rows, maintenance),
        audit=checks,
        attempts=len(rows),
        python=platform.python_version(),
        revision=revision,
        screened_sha256=code_hash,
        retrained_facts=len(snapshots[-1]["facts"]),
        retrained_programs=len(snapshots[-1]["programs"]),
        certificate_digest=digest(proofs),
    )
    save("summary.json", report)
    print(checks)


if __name__ == "__main__":
    main()
