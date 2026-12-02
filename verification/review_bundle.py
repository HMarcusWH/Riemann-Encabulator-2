"""Read exact CI archives offline; never issue an admission receipt."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

MAX_ARCHIVE = 16 * 1024 * 1024
MAX_MEMBER = 16 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def parse(data):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key: " + key)
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("nonfinite JSON value: " + value)
    return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid)


def expected_members(run, attempt):
    suffix = f"-{run}-{attempt}"
    result = {"rekg-replay-" + host + suffix: {host.lower() + "-debug.json", host.lower() + "-release.json"}
              for host in ("Linux", "Windows", "macOS")}
    result.update({"rekg-replay-reference" + suffix: {"reference-normal.json", "reference-optimized.json"},
                   "rekg-structural" + suffix: {"graph.json", "summary.md", "complete.json", "qualification.json"},
                   "rekg-run-outcomes" + suffix: {"run-outcomes.json", "qualification-inventory.json"},
                   "math-benchmark" + suffix: {"math.json"}})
    return result


def safe_zip_member(entry, limit):
    # Archives can encode regular file permissions or leave the mode unset.
    # Reject links and special files even though members are read in memory.
    file_type = stat.S_IFMT(entry.external_attr >> 16)
    return not entry.is_dir() and entry.file_size <= limit and file_type in {0, stat.S_IFREG}


def read_archives(metadata, directory, run, attempt):
    """Metadata must be obtained separately from the CI provider."""
    require(type(run) is int and run > 0 and type(attempt) is int and attempt > 0, "invalid run/attempt")
    expected = expected_members(run, attempt)
    rows = metadata["artifacts"]
    require(metadata["total_count"] == len(rows) == len(expected), "artifact inventory size")
    require({r["name"] for r in rows} == set(expected), "missing, duplicate or wrong-attempt artifact")
    require(len({r["id"] for r in rows}) == len(rows), "duplicate artifact ID")
    require(all(type(r["id"]) is int and r["id"] > 0 and r["expired"] is False and
                r["workflow_run"]["id"] == run for r in rows), "invalid, expired or stale artifact")
    heads = {r["workflow_run"]["head_sha"] for r in rows}
    require(len(heads) == 1 and re.fullmatch(r"[0-9a-f]{40}", next(iter(heads))), "mixed artifact heads")
    members = {}
    digests = {}
    for row in rows:
        name, aid, digest = row["name"], row["id"], row["digest"]
        require(isinstance(digest, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", digest), "missing archive digest")
        p = directory / f"github-actions-artifact-{aid}.zip"
        require(p.is_file() and not p.is_symlink() and p.stat().st_size <= MAX_ARCHIVE, "missing or unsafe ZIP")
        raw = p.read_bytes()
        require(len(raw) <= MAX_ARCHIVE and "sha256:" + sha256(raw) == digest, "archive digest mismatch: " + name)
        # No extractall: accept only the exact flat member inventory, including
        # uniqueness, and write only fixed names to our own temporary directory.
        import io
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            require(len(entries) == len(expected[name]) and {x.filename for x in entries} == expected[name], "ZIP member inventory: " + name)
            require(all(safe_zip_member(x, MAX_MEMBER) for x in entries), "unsafe ZIP member")
            for entry in entries:
                require(entry.filename not in members, "duplicate cross-archive member")
                members[entry.filename] = archive.read(entry)
        digests[name] = {"artifact_id": aid, "sha256": digest[7:]}
    return members, digests, next(iter(heads))


def verify_context(members, head, run, attempt):
    graph = parse(members["graph.json"])
    complete = parse(members["complete.json"])
    outcomes = parse(members["run-outcomes.json"])
    inventory = parse(members["qualification-inventory.json"])
    digest = sha256(members["graph.json"])
    require(digest == complete["graph_sha256"] == outcomes["graph_sha256_expected"] == outcomes["graph_sha256_reconstructed"] == inventory["graph_sha256"], "graph digest mismatch")
    require(sha256(members["summary.md"]) == complete["summary_sha256"], "graph summary mismatch")
    source = graph["source"]
    require(source == outcomes["source"] == inventory["source"] and source["dirty"] is False, "source mismatch")
    require(head == (outcomes.get("pr_head") or source["checked_commit"]), "artifact head mismatch")
    for record in (outcomes, inventory):
        require(type(record["run_id"]) is int and record["run_id"] == run and type(record["run_attempt"]) is int and record["run_attempt"] == attempt, "record run/attempt mismatch")
    require(inventory["authentication"] == "NOT_AUTHENTICATED" and inventory["release_state"] == "BLOCKED" and inventory["publication_authorized"] is False, "unexpected admission claim")
    contracts = {n["id"]: n["data"]["contract"] for n in graph["nodes"] if n["kind"] == "contract"}
    rows = inventory["contracts"]
    require(len(rows) == len(contracts) == inventory["implemented_contract_count"] and {r["contract_id"] for r in rows} == set(contracts), "contract inventory mismatch")
    controls = {n["id"]: n["data"] for n in graph["nodes"] if n["kind"] == "evidence"}
    for row in rows:
        cid = row["contract_id"]
        c = contracts[cid]
        require(row["rust_symbol"] == c["rust_symbol"] and row["reference_cases"] == c["reference_cases"], "contract/case mismatch: " + cid)
        actual = row["negative_controls"]
        want = {k: v for k, v in controls.items() if v["contract_id"] == cid}
        require(len(actual) == len(want) and {v["id"]: v for v in actual} == want, "control mismatch: " + cid)
    return source, digest, outcomes


def verify_benchmark(members, source, run, attempt, fixture):
    b = parse(members["math.json"])
    require(b["commit"] == source["checked_commit"] and b["tree"] == source["checked_tree"] and b["run_id"] == str(run) and b["run_attempt"] == str(attempt), "benchmark identity")
    require(b["mode"] == "--measure" and b["profile"] == "release" and b["batches"] == 3 and b["iterations_per_batch"] == 1000, "benchmark scope")
    expected = {}
    for line in fixture.splitlines():
        if line and not line.startswith("#"):
            case, dims, result = line.split("\t")
            require(case not in expected, "duplicate fixture")
            expected[case] = (dims, result)
    seen = set()
    for row in b["rows"]:
        case, batch = row["case"], row["batch"]
        require(case in expected and (row["dimensions"], row["exact_expected_result"]) == expected[case], "benchmark exact result")
        require(type(batch) is int and 0 <= batch < 3 and (case, batch) not in seen, "benchmark batch")
        seen.add((case, batch))
        require(all(type(row[k]) is int and row[k] >= 0 for k in ("iterations", "accepted", "rejected", "elapsed_ns", "setup_ns", "caller_workspace_bytes")), "benchmark counters")
        require(row["iterations"] == 1000 and row["rejected"] == (1000 if case == "rational_reject" else 0) and row["accepted"] + row["rejected"] == 1000, "benchmark acceptance counts")
    require(seen == {(case, i) for case in expected for i in range(3)}, "missing benchmark batches")
    return len(seen)


def review(metadata, archives, checkout, run, attempt):
    members, digests, head = read_archives(metadata, archives, run, attempt)
    source, digest, outcomes = verify_context(members, head, run, attempt)
    # Run the historical revision's own checker, never a script from the ZIP.
    # The checkout is an explicit trusted local checkout supplied by the reviewer.
    def git(*args):
        return subprocess.run(["git", *args], cwd=checkout, check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()
    require(git("rev-parse", "HEAD") == source["checked_commit"] and git("rev-parse", "HEAD^{tree}") == source["checked_tree"] and not git("status", "--porcelain=v1", "--untracked-files=all"), "wrong or dirty checkout")
    batches = verify_benchmark(members, source, run, attempt, (checkout / "tests/fixtures/benchmark.tsv").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="encabulator-review-") as directory:
        folder = Path(directory)
        for name in ("run-outcomes.json", *sorted(n for n in members if re.fullmatch(r"(?:linux|windows|macos)-(?:debug|release)\.json|reference-(?:normal|optimized)\.json", n))):
            (folder / name).write_bytes(members[name])
        p = subprocess.run([sys.executable, "-B", "-E", *(["-O"] if sys.flags.optimize else []), str(checkout / "verification/reconcile_evidence.py"), "reconcile", "--directory", str(folder), "--run-id", str(run), "--attempt", str(attempt)], cwd=checkout, check=False, capture_output=True, text=True, encoding="utf-8")
        if p.returncode:
            lines = p.stderr.strip().splitlines()
            cause = lines[-1][:512] if lines else "no diagnostic"
            raise ValueError(f"Exact-run reconciliation failed (exit {p.returncode}): {cause!r}")
        result = parse(p.stdout)
    require(result["source"] == source and result["graph_sha256"] == digest and result["run_id"] == run and result["run_attempt"] == attempt and result["coverage"] == "STRUCTURALLY_RECONCILED", "reconciler context mismatch")
    require(result["authentication"] == "NOT_AUTHENTICATED" and result["release_state"] == "BLOCKED" and result["publication_authorized"] is False, "reconciler authority mismatch")
    return {"schema_version": 1, "archive_digests": digests, "benchmark_batches": batches, "reconciliation": result, "authentication": "NOT_AUTHENTICATED", "release_state": "BLOCKED", "publication_authorized": False,
            "authority": "Archive bytes matched supplied provider metadata; exact historical checker completed. Independent origin, review and owner authorization are separate."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--run-id", type=int, required=True)
    parser.add_argument("--attempt", type=int, required=True)
    args = parser.parse_args()
    print(json.dumps(review(parse(args.metadata.read_bytes()), args.archives.resolve(), args.checkout.resolve(), args.run_id, args.attempt), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
