"""Recount decisions, check source proofs and re-run negative controls. Requires a matching checkout."""

import csv
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions must be enabled")
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from run import audit, bank, digest, load, out, provenance, rec, summarize


def saved(name):
    with gzip.open(out / (name + ".json.gz")) as f:
        return json.load(f)


subprocess.run(["sha256sum", "-c", "--quiet", "INPUTS.sha256"], cwd=here, check=True)
for guard in ("LOCK.sha256", "SEARCH.sha256"):
    subprocess.run(["sha256sum", "-c", "--quiet", guard], cwd=rec, check=True)
report = json.loads((out / "summary.json").read_bytes())
assert report["screened_sha256"] == hashlib.sha256((rec / "screened.py").read_bytes()).hexdigest()
panels = dict(primary=bank(""), holdout=bank("holdout_"), confirmation=bank("confirmation_"))
all_x = [x for batches in panels.values() for batch in batches for x in batch]
predictions, proofs, states = map(saved, ["predictions", "certificates", "methods"])
history = load("methods")
events = json.loads((out / "timeline.json").read_bytes())
assert len(events) == len(predictions) == 28 and len(states) == len(history) == 21
assert digest(proofs) == report["certificate_digest"]
with gzip.open(out / "attempts.csv.gz", "rt") as f:
    rows = [
        {k: v if k in ("panel", "id", "arm", "route", "via") else int(v) for k, v in row.items()}
        for row in csv.DictReader(f)
    ]
lookup = {(r["id"], r["arm"]): r for r in rows}
assert len(rows) == len(lookup) == report["attempts"]
seen = set()
stage = 0
count = 0
for panel, batches in panels.items():
    for g, batch in enumerate(batches, 1):
        block = predictions[stage]
        event = events[stage]
        prior = g - 1 if panel == "primary" else 20
        assert (event["panel"], event["batch"], event["frozen"]) == (panel, g, digest(block))
        assert event["new_snapshot_before"] == digest(states[prior])
        assert event["new_snapshot_after"] == digest(
            states[g] if panel == "primary" else states[20]
        )
        provenance(states[prior], seen, proofs)
        provenance(history[prior], seen, proofs)
        for k, answers in block.items():
            assert len(answers) == len(batch)
            for x, result in zip(batch, answers):
                row = lookup[x["id"], k]
                assert row["panel"] == panel and row["batch"] == g
                assert row["verified"] == (result["v"] == x["reference"])
                assert row["proposed"] == bool(result["v"])
                assert row["fallback"] == result.get("fallback_used", False)
                assert row["via"] == result["via"]
                if row["verified"]:
                    assert result["v"] == proofs[x["id"]]["law"]
                if k.endswith("_default"):
                    short_row = lookup[x["id"], k.replace("_default", "_screened")]
                    if short_row["verified"]:
                        assert row["verified"] and not row["fallback"]
                    if row["fallback"]:
                        assert not short_row["verified"]
                count += 1
        if panel == "primary":
            seen.update(x["id"] for x in batch)
        stage += 1
assert count == len(rows)
updates = json.loads((out / "update_times.json").read_bytes())
assert summarize(rows, updates) == report["arms"]
assert audit(all_x, rows, proofs) == report["audit"]
print(
    "Validated",
    count,
    "attempts,",
    len(proofs),
    "distinct source proofs and",
    sum(report["audit"]["negative_controls"].values()),
    "negative controls.",
)
