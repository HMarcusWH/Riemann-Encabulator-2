"""Run the installed shtuka catalogue and bind measured coverage to this checkout.

ENCABULATOR_NATIVE=/path/to/encabulator-mcp-native python -IB verification/integration_manifest.py --out /tmp/coverage.json --self-test
python -IBS verification/integration_manifest.py --check /tmp/coverage.json

Optional Rust and Lean logs are separate observations from the caller's job.
They never count as catalogue solves. The offline check checks provenance and
accounting, not the authenticity of a report or the underlying mathematics.
"""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "companions/solver/data/shtuka"
FORMAT = "encabulator/integration-coverage-v1"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def raw(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode() + b"\n"


def digest(obj):
    return sha256(raw(obj)).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def snapshot():
    """Read actual bytes, including unstaged and unignored new files."""
    paths = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    rows = {}
    for name in sorted(set(paths.split(b"\0")) - {b""}):
        key = name.decode("utf-8")
        path = ROOT / key
        if path.is_symlink():
            mode, data = "symlink", os.fsencode(os.readlink(path))
        elif path.is_file():
            mode = "executable" if path.stat().st_mode & 0o111 else "regular"
            data = path.read_bytes()
        else:
            need(not path.exists(), "nested repositories are unsupported")
            continue
        rows[key] = [mode, sha256(data).hexdigest()]
    return rows


def binding(rows):
    return dict(files=len(rows), sha256=digest(rows))


def catalogue():
    cases = {}
    for path in sorted(DATA.glob("*.json")):
        for name, value in json.loads(path.read_bytes()).items():
            need(name not in cases, "duplicate operation")
            cases[name] = dict(group=path.stem, description=value["description"],
                               example=dict(action="solve", operation=name, data=value["data"]))
    need(len(cases) >= 50, "incomplete catalogue")
    return cases


def identities(cases):
    """Match the release's source fingerprint, including every adapter file."""
    rust = ROOT / "companions/solver/src/shtuka"
    main = (rust / "mod.rs").read_text()
    table = main.split("let sources = [", 1)[1].split("];", 1)[0]
    names = re.findall(r'include_str!\("([^"]+)"\)', table)
    files = sorted(p.relative_to(rust).as_posix() for p in rust.rglob("*.rs"))
    need(sorted(names) == files, "incomplete native adapter fingerprint")
    sources = [(rust / name).read_bytes().decode() for name in names]
    checked = {p.name: sha256(p.read_bytes()).hexdigest()
               for p in (ROOT / "verification").glob("check_shtuka*.py")}
    entries = {name: dict(description=q["description"], group=q["group"], data=q["example"]["data"])
               for name, q in cases.items()}
    return dict(adapter_sha256=digest(sources), checker_sha256=digest(checked),
                catalogue_sha256=digest(entries))


def installed(cases):
    """Use two actual stdio servers. The reviewer has no producer variables."""
    from encabulator_mcp import shtuka
    from encabulator_mcp.failures import Code
    from test_solver_composition import installed_server

    def batch(server, requests):
        response = server("tools/call", dict(name="shtuka", arguments=dict(batch=requests)))
        need(not response["isError"], str(response)[:400])
        items = response["structuredContent"]["items"]
        need(len(items) == len(requests), "incomplete server response")
        return items

    def verified(item):
        need("result" in item and item["result"]["verified"] is True, str(item)[:400])
        return item["result"]

    from encabulator_mcp import registry
    from encabulator_mcp.research_math import case_adapters
    ids = shtuka.identities()
    ids["inventory"] = dict(tools=len(registry.catalogue("full")),
                            adapters=case_adapters()["count"], operations=len(cases))
    guide = (ROOT / "INTEGRATED-BUILD.md").read_text(encoding="utf-8")
    for key,label in (("tools","MCP tools"), ("adapters","case adapters"),
                      ("operations","finite shtuka operations")):
        need(f'{ids["inventory"][key]} {label}' in guide, "stale build inventory for " + label)
    cap = shtuka.native("shtuka", "capabilities", {})
    ids["adapter_sha256"] = cap["adapter_sha256"]
    need(cap["catalogue_sha256"] == ids["catalogue_sha256"], "producer catalogue mismatch")
    for key, pin in identities(cases).items():
        need(ids[key] == pin, f"installed build differs from the checkout at {key}")
    need(raw(shtuka.describe()["operations"]) == raw(cases), "stale installed catalogue")
    need(shtuka.producer_available(), "no compatible producer")
    records = {}
    with installed_server(True) as producer, installed_server(False) as reviewer:
        names = sorted(cases)
        for start in range(0, len(names), 4):
            chunk = names[start:start+4]
            requests = [cases[k]["example"] for k in chunk]
            replies = batch(producer, requests)
            checks, controls = [], []
            for name, q, reply in zip(chunk, requests, replies, strict=True):
                ev = verified(reply)["evidence"]
                bound = digest(dict(operation=name, data=q["data"]))
                need(ev["input_sha256"] == bound, "producer changed input")
                check = dict(q, action="check", evidence=ev)
                checks.append(check)
                controls += [dict(check, evidence=dict(ev, input_sha256="0"*64)),
                             dict(check, evidence=dict(ev, result={}))]
                records[name] = dict(group=cases[name]["group"], input_sha256=bound,
                                     evidence_sha256=digest(ev), solve="passed")
            for name, answer, review in zip(chunk, replies, batch(reviewer, checks), strict=True):
                need(raw(verified(answer)) == raw(verified(review)), "different reviewer result")
                records[name]["replay"] = "passed"
            rejected = batch(reviewer, controls)
            for i, name in enumerate(chunk):
                for j, kind in enumerate(("wrong_digest", "empty_witness")):
                    item = rejected[2*i+j]
                    need(item.get("failure", {}).get("code") == Code.REJECTED,
                         f"{name}: {kind} was not rejected as a certificate")
                    records[name][kind] = "rejected"
        reply = batch(reviewer, [requests[0]])[0]
        need(reply.get("failure", {}).get("code") == Code.UNAVAILABLE,
             "review process can call a producer")
    return ids, records


def suite():
    """Same test discovery as the installed-wheel CI gate, retaining skips."""
    class Observed(unittest.TextTestResult):
        def addSuccess(self, test):
            rows.append(dict(test=test.id(), status="passed"))
            super().addSuccess(test)

        def addSkip(self, test, reason):
            rows.append(dict(test=test.id(), status="skipped", reason=reason))
            super().addSkip(test, reason)

    rows = []
    tests = unittest.defaultTestLoader.discover(str(ROOT/"companions/mcp/tests"),
                                                pattern="test_shtuka*.py")
    run = unittest.TextTestRunner(resultclass=Observed, verbosity=2).run(tests)
    need(run.wasSuccessful() and run.testsRun == len(rows) > 0, "installed MCP suite incomplete")
    return rows


def observations(args):
    groups = {}
    for label, path in args.rust_log:
        need(label not in groups, "duplicate test log")
        buf = Path(path).read_bytes()
        lines = buf.decode().splitlines()
        tests = []
        target = ""
        for line in lines:
            heading = re.fullmatch(r"\s*Running (?:unittests )?(.+?) \(.*\)", line)
            if heading:
                target = heading[1]
            elif line.strip().startswith("Doc-tests "):
                target = line.strip()
            m = re.fullmatch(r"test (.+?) \.\.\. (ok|ignored)(?:, .+)?", line)
            if m:
                tests.append(dict(test=f"{target}::{m[1]}", status="passed" if m[2] == "ok" else "skipped"))
        totals = [tuple(map(int, x)) for x in re.findall(
            r"test result: ok\. (\d+) passed; 0 failed; (\d+) ignored;", buf.decode())]
        need(tests and sum(x for x, _ in totals) == sum(t["status"] == "passed" for t in tests)
             and sum(y for _, y in totals) == sum(t["status"] == "skipped" for t in tests)
             and b"test result: FAILED" not in buf, "incomplete Rust test log")
        groups[label] = dict(log_sha256=sha256(buf).hexdigest(), tests=tests)
    lean = None
    if args.lean_log:
        buf = args.lean_log.read_bytes()
        mods = {}
        for module, count, pin in re.findall(
                r"^PASS (\w+): (\d+) checked declarations, source ([0-9a-f]{64})$", buf.decode(), re.M):
            paths = [ROOT / d / f"{module}.lean" for d in ("research/kits/shtuka", "companions/solver/lean")]
            files = [p for p in paths if p.is_file()]
            need(len(files) == 1 and sha256(files[0].read_bytes()).hexdigest() == pin
                 and module not in mods and int(count) > 0, "incorrect theorem source")
            mods[module] = dict(declarations=int(count), source_sha256=pin)
        need({"Advanced", "Integrated"} <= mods.keys(), "missing Lean modules")
        lean = dict(log_sha256=sha256(buf).hexdigest(), modules=mods)
    return dict(rust=groups, lean=lean)


def test_counts(rows):
    need(all(r["status"] in ("passed", "skipped") for r in rows), "invalid execution state")
    passed = [r["test"] for r in rows if r["status"] == "passed"]
    return dict(unique_run=len(set(passed)), executions=len(passed), skipped=len(rows)-len(passed))


def account(report, cases):
    results = report["examples"]
    need(results.keys() == cases.keys(), "missing operations")
    for name, item in results.items():
        q = cases[name]["example"]
        need(item["group"] == cases[name]["group"] and
             item["input_sha256"] == digest(dict(operation=name, data=q["data"])) and
             re.fullmatch("[0-9a-f]{64}", item["evidence_sha256"]) and
             item["solve"] == item["replay"] == "passed" and
             item["wrong_digest"] == item["empty_witness"] == "rejected", "incomplete example")
    n = len(results)
    observed = report["external_logs"]
    # Build modes name the executions. They are deliberately excluded from
    # a Rust test identity, so debug + release of the same suite count once.
    runs = [dict(t, test=label.split("/")[0]+"::"+t["test"])
            for label, values in observed["rust"].items() for t in values["tests"]]
    lean = observed["lean"]
    return dict(catalogue=dict(unique_inputs=n, successful_solves=n, separate_replays=n,
                rejected_negative_controls=2*n, executions=4*n,
                groups=dict(Counter(x["group"] for x in results.values()))),
                installed_tests=test_counts(report["installed_tests"]),
                rust_tests=test_counts(runs) if observed["rust"] else None,
                lean_declarations=sum(r["declarations"] for r in lean["modules"].values()) if lean else None)


def states(system, trigger):
    # Other workflows do not report to this process. A skipped trigger is
    # deterministic. No green job is inferred from this runner's success.
    host = {s: "passed" if s == system else "not_run" for s in ("Linux", "Windows", "macOS")}
    need(system in host, "unknown host platform")
    return dict(catalogue_by_host=host, hosted_mcp_matrix="unobserved",
                archive_replay="unobserved",
                bounded_replay="skipped" if trigger in ("push", "pull_request") else "unobserved")


def verify(report, rows, cases):
    need(report["format"] == FORMAT, "unrecognized coverage format")
    need(raw(report["tree"]) == raw(binding(rows)), "source tree mismatch")
    for key, pin in identities(cases).items():
        need(report["package"][key] == pin, "changed build identity")
    need(raw(report["counts"]) == raw(account(report, cases)), "changed coverage totals")
    need(report["reviewer_solve"] == "unavailable", "review isolation missing")
    need(raw(report["platforms"]) == raw(states(report["host"], report["trigger"])),
         "unobserved platform promoted")
    need(report["report_sha256"] == digest({k: v for k, v in report.items() if k != "report_sha256"}),
         "changed report")


def drift_control(report, rows, cases):
    """Rebuild the tree binding after changing the bytes of a single input."""
    with tempfile.TemporaryDirectory() as d:
        path = DATA / "advanced.json"
        scratch = Path(d) / path.name
        changed = json.loads(path.read_bytes())
        changed["sparse_family_pages"]["data"]["block"] += 1
        scratch.write_bytes(raw(changed))
        key = path.relative_to(ROOT).as_posix()
        other = dict(rows, **{key: [rows[key][0], sha256(scratch.read_bytes()).hexdigest()]})
        rebuilt = dict(report, tree=binding(other))
        try:
            verify(rebuilt, rows, cases)
        except ValueError as exc:
            need(str(exc) == "source tree mismatch", "wrong reason for drift rejection")
            return
        raise AssertionError("changed example accepted under old tree")


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path)
    mode.add_argument("--check", type=Path)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--suite", action="store_true", help="also run the installed shtuka suites")
    parser.add_argument("--rust-log", nargs=2, action="append", default=[], metavar=("CRATE/MODE", "PATH"))
    parser.add_argument("--lean-log", type=Path)
    args = parser.parse_args()
    rows = snapshot()
    cases = catalogue()
    if args.check:
        need(not (args.rust_log or args.lean_log or args.suite), "report inputs require --out")
        report = json.loads(args.check.read_bytes())
        verify(report, rows, cases)
    else:
        sys.path.insert(0, str(ROOT/"companions/mcp/tests"))
        native = Path(os.environ["ENCABULATOR_NATIVE"]).resolve(strict=True)
        executable = sha256(native.read_bytes()).hexdigest()
        ids, results = installed(cases)
        report = dict(format=FORMAT, revision=git("rev-parse", "HEAD").decode().strip(),
                      tree=binding(rows), host="macOS" if sys.platform=="darwin" else platform.system(),
                      python=platform.python_version(),
                      trigger=os.environ.get("GITHUB_EVENT_NAME", "local"),
                      native_sha256=executable, package=ids, reviewer_solve="unavailable",
                      examples=results, installed_tests=suite() if args.suite else [],
                      external_logs=observations(args))
        report["platforms"] = states(report["host"], report["trigger"])
        report["counts"] = account(report, cases)
        report["report_sha256"] = digest(report)
        verify(report, snapshot(), cases)
        need(executable == sha256(native.read_bytes()).hexdigest(), "producer changed during run")
    if args.self_test:
        drift_control(report, rows, cases)
    if args.out:
        args.out.write_bytes(raw(report))
    print(raw(dict(tree=report["tree"], counts=report["counts"], platforms=report["platforms"])).decode(), end="")


if __name__ == "__main__":
    main()
