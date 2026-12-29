"""Read-only experiments on the separately installed research checkout."""
import csv
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path
import runpy
import shlex
import shutil
import subprocess
import sys
import tempfile
from typing import Annotated, Any, Literal

from pydantic import ConfigDict, Field, StrictInt, StrictStr, validate_call

from .failures import Code, ToolFailure
from .registry import tool


_STRICT = ConfigDict(strict=True)
_ORIGINAL_KITS = ("archive", "overlap", "graphs", "spectral", "finite", "stability")
_KITS = (*_ORIGINAL_KITS, "shtuka")
_REFERENCES = ("correlation", "covariance", "rounding", "height", "signed-sums",
               "displacement", "minors", "restrictions", "shared-labels",
               "tensors", "comparisons", "spectral")
_BENCH = "research/recurrence-benchmarks"
# The argument schema and the runner share the same closed set. No argument is
# interpreted as a file, program, command-line switch or environment setting.
_SCRIPTS = {
    "kits": ("research/kits/replay.py", "--full"),
    **{name: (f"research/kits/{name}/replay.py",) for name in _ORIGINAL_KITS},
    "shtuka": ("research/kits/shtuka/run.py",),
    "overlap-discovery": ("research/kits/overlap/replay.py", "--discover"),
    "stability-direct": ("research/kits/stability/replay.py", "--direct"),
    "theorems": ("research/theorems/validate_archive.py",),
    "rule14": ("research/theorems/rule14.py",),
    "local-stability": ("research/theorems/stability/audit.py",),
    "scale": ("research/theorems/scale/verify.py", "evidence"),
    "spectral-windows": ("research/theorems/spectral/run.py",),
    "calibration": ("research/theorems/spectral/calibration.py",),
    "ratios": ("research/theorems/spectral/ratio.py",),
    "accumulation": ("research/accumulation/reproduce.py", "--quick"),
    "power-sums": ("research/accumulation/spectral/check.py",),
    "cellular": ("research/accumulation/ca/replay.py",),
    "screening": ("qa/integration/test_screened.py",),
    "autonomous": ("research/autonomous/banks.py",),
    "boundary": ("research/autonomous/boundary/check.py",),
    "ode": ("research/autonomous/ode/check.py", "evidence"),
    "spectral-reductions": ("research/autonomous/spectral/run.py", "check", "evidence"),
    "implicit": ("research/autonomous/implicit/recheck.py",),
    "obstructions": ("verification/replay_integration.py", "--obstructions"),
    "filters": ("qa/integration/filter/test_discover.py",),
    **{f"qa-{name}": (f"qa/integration/{name}/reference.py",) for name in _REFERENCES},
}
_Suite = Literal[tuple(_SCRIPTS) + ("benchmarks",)]
_TABLES = {
    "cases": "research/autonomous/cases.csv",
    "orders": "research/autonomous/order-results.json",
    "shtuka": "research/kits/shtuka/results/elliptic.json",
    "judgments": "research/theorems/data/registry.json",
    "outcomes": "research/theorems/data/outcomes.csv",
    "counterexamples": "research/theorems/data/counterexamples.json",
    "theorem-transfers": "research/theorems/data/transfer.json",
    "dependencies": "research/theorems/data/dependencies.json",
    "theorem-graph": "research/theorems/data/graph.json",
    "spectral-claims": "research/theorems/spectral/claims.json",
    "predictions": "research/theorems/data/predictions.json",
    "mutations": "research/theorems/data/mutations.json",
    "followup": "research/theorems/data/followup.json",
    "bm": "research/theorems/data/bm.json",
    "controls": "research/accumulation/analysis/controls.csv",
    "growth": "research/accumulation/analysis/growth.csv",
    "decisions": "research/accumulation/analysis/decisions.csv",
    "transfers": "research/accumulation/analysis/transfers.csv",
    "earned": "research/accumulation/analysis/registry.json",
    "cellular": "research/accumulation/ca/classes.json",
    "short": f"{_BENCH}/short/ambiguous.json",
    "polynomial": f"{_BENCH}/poly/results/cases.csv",
    "universal": f"{_BENCH}/universal/results/cases.jsonl",
    "dense": f"{_BENCH}/dense/results/summary.json",
    "learning": f"{_BENCH}/learning/results/summary.json",
    "overlap": "research/kits/overlap/laws.jsonl",
    "graphs": "research/kits/graphs/results.json",
    "integration": "qa/integration/manifest.json",
    "obstructions": "qa/integration/obstructions/index.json",
}
_Collection = Literal[tuple(_TABLES)]


def required_sources():
    """Check all named tables and replay entry points when probing the full installation."""
    yield from _TABLES.values()
    yield from (args[0] for args in _SCRIPTS.values())
    yield "research/accumulation/screened.py"
    yield "research/accumulation/capability.py"
    yield f"{_BENCH}/dense/summarize.py"
    yield f"{_BENCH}/controls/corruption.py"
    yield "verification/research/consumer.mjs"
    for case in ("poly", "short", "universal", "learning"):
        yield f"{_BENCH}/{case}/audit.py"


def _installed(key):
    path = Path(os.environ.get(key, ""))
    available = path.is_dir() if key == "ENCABULATOR_SOURCE" else path.is_file() and os.access(path, os.X_OK)
    if not path.is_absolute() or not available:
        raise ToolFailure(Code.UNAVAILABLE, f"{key} unavailable. Run the full Encabulator installer.")
    return path.resolve()


def _file(relative):
    root = _installed("ENCABULATOR_SOURCE")
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ToolFailure(Code.UNAVAILABLE, f"Missing research file {relative}. Reinstall the full Encabulator.")
    return path


def _wire(value):
    """Preserve integers on clients whose JSON numbers use binary64."""
    if type(value) is int and abs(value) >= 2**53:
        return str(value)
    if isinstance(value, dict):
        return {key: _wire(v) for key, v in value.items()}
    if isinstance(value, list):
        return [_wire(v) for v in value]
    return value


@tool
@validate_call(config=_STRICT)
def study_records(collection: _Collection,
                  query: Annotated[StrictStr, Field(max_length=128)] = "",
                  offset: Annotated[StrictInt, Field(ge=0, le=100000)] = 0,
                  limit: Annotated[StrictInt, Field(ge=1, le=25)] = 10) -> dict[str, Any]:
    """Page through saved studies, filtering by literal case-insensitive text in each row.
    Search judgments for a key to recheck, or obstructions for a failed method.
    These are historical records. Use replay_study to check the recorded scope.
    """
    source = _TABLES[collection]
    data = _file(source).read_bytes()
    if source.endswith(".csv"):
        rows = list(csv.DictReader(StringIO(data.decode("utf-8"), newline="")))
    elif source.endswith(".jsonl"):
        rows = [json.loads(line) for line in data.splitlines()]
    else:
        rows = json.loads(data)
        if collection in ("integration", "earned"):
            rows = rows["cases" if collection == "integration" else "earned"]
        if isinstance(rows, dict):
            rows = [{"key": k, "record": v} for k, v in rows.items()]
    if query:
        needle = query.casefold()
        rows = [r for r in rows if needle in json.dumps(r, ensure_ascii=False).casefold()]
    end = offset + limit
    return dict(status="lookup_only", collection=collection, source=source,
                sha256=sha256(data).hexdigest(), matched=len(rows), offset=offset,
                next_offset=end if end < len(rows) else None, rows=_wire(rows[offset:end]))


@tool
@validate_call(config=_STRICT)
def recheck_theorem(key: Annotated[StrictStr, Field(min_length=1, max_length=80)]) -> dict[str, Any]:
    """Rejudge one saved sequence or ODE submission using the independent archive checker.
    Give a key from study_records('judgments'). Includes the task, proof or counterexample.
    Supported means sample agreement only. Unresolved means no candidate.
    """
    saved = sys.path[:]
    try:
        archive = runpy.run_path(str(_file("research/kits/archive/replay.py")))
    finally:
        sys.path[:] = saved
    archive["sources"]()
    read = archive["read"]
    folder = "research/theorems/data/"
    item = read(folder + "registry.json").get(key)
    if item is None:
        raise ValueError("Unknown submission. Choose a key from study_records('judgments').")
    task, model = (next(row for row in read(folder + name + ".json") if row["id"] == item["id"])
                   for name in ("public", "private"))
    if key != item["id"] + "/" + item["arm"] or item["kind"] != task["kind"]:
        raise ValueError("Submission binding differs")
    verdict = archive["judge"](task, model, item)
    return _wire(dict(key=key, verdict=verdict, task=task, model=model, submission=item))


def _run(command, cwd, *, env=None, codes=(0,), merge=False):
    settings = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1",
                    MKL_NUM_THREADS="1", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    if env:
        settings.update(env)
    # The outer MCP worker owns the deadline and the entire process group.
    result = subprocess.run(command, cwd=cwd, env=settings, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT if merge else subprocess.PIPE)
    if result.returncode not in codes:
        raise ValueError(f"Study failed (exit {result.returncode}). Check runtimes and frozen input hashes.")
    return result.stdout


def _python(script, *args, **kwargs):
    path = _file(script)
    # These historical scripts import siblings directly. The worker clears the
    # caller's Python environment. Keep user site packages disabled as well.
    siblings = ("/test_discover.py", "/corruption.py", "/validate_archive.py")
    mode = "-sB" if script.endswith(siblings) else "-IB"
    return _run([sys.executable, mode, "-X", "utf8", path, *args], path.parent, **kwargs)


def _sha_environment(work):
    """Some historical scripts use GNU sha256sum -c [--quiet] on pinned lists."""
    if shutil.which("sha256sum"):
        return {}
    fallback = shutil.which("shasum")
    if not fallback or os.name != "posix":
        raise ToolFailure(Code.UNAVAILABLE, "This historical replay needs sha256sum or POSIX shasum on PATH.")
    folder = work / "tools"
    folder.mkdir()
    shim = folder / "sha256sum"
    shim.write_text(f'#!/bin/sh\nexec {shlex.quote(fallback)} -a 256 "$@"\n', encoding="utf-8")
    shim.chmod(0o700)
    return {"PATH": str(folder) + os.pathsep + os.environ["PATH"]}


def _benchmarks(work):
    """Follow recurrence-benchmarks/audit.py using installed controls without Cargo or Bash."""
    root = _installed("ENCABULATOR_SOURCE")
    acc = _installed("ENCABULATOR_ACCUMULATE")
    sparse = _installed("ENCABULATOR_SPARSE")
    env = dict(_sha_environment(work), ACC_BIN=str(acc))
    report = []
    for case, args in (("poly", [root]), ("short", []), ("universal", []),
                       ("learning", [root, "results"])):
        report.append(_python(f"{_BENCH}/{case}/audit.py", *args, env=env))
    dense = f"{_BENCH}/dense"
    for name in ("predictions.json.gz", "times.csv.gz"):
        shutil.copyfile(_file(f"{dense}/results/{name}"), work / name)
    _python(f"{dense}/summarize.py", work)
    for name in ("summary.json", "diagnostics.json"):
        if (work / name).read_bytes() != _file(f"{dense}/results/{name}").read_bytes():
            raise ValueError(f"Dense replay differs from {name}")
    controls = f"{_BENCH}/controls"
    corruption = _python(f"{controls}/corruption.py", env={
        "ACC_BIN": str(acc), "PYTHONPATH": str(root / "research/accumulation")})
    for name, actual in (("sparse", _run([sparse], work)), ("corruption", corruption)):
        if actual.replace(b"\r\n", b"\n") != _file(f"{controls}/{name}.json").read_bytes():
            raise ValueError(f"{name} control differs")
    report.append(b"Dense tables, sparse and corruption controls match. No new timings.")
    return b"\n".join(report)


def _consumer(work):
    # Resolve the reference consumer against the local package. No npm, links
    # to the caller's working directory or network access are required.
    package = _file("companions/proof-runtime/package.json").parent
    destination = work / "node_modules/@riemann-encabulator/proof-runtime"
    shutil.copytree(package, destination, ignore=shutil.ignore_patterns("node_modules", "test", "lean"))
    return shutil.copyfile(_file("verification/research/consumer.mjs"), work / "consumer.mjs")


@tool
@validate_call(config=_STRICT)
def replay_study(suite: _Suite) -> dict[str, Any]:
    """Run a local replay. 'kits' runs the original six. 'shtuka' runs both CI checks.
    'autonomous' rechecks archived scores. It does not conduct new blind searches.
    'benchmarks' audits stored outcomes and recomputes controls. 'obstructions' checks the
    inventory and four compact countermodels. Review-only rows carry no verdict.
    See STUDIES.md for scopes, dependencies and longer runs.
    """
    result = {"suite": suite, "status": "replayed",
              "study": {"execution": "recorded_replay", "split": "published",
                        "new_holdout": False, "general_gain_established": False}}
    if suite == "autonomous":
        cases = list(csv.DictReader(StringIO(_file(_TABLES["cases"]).read_text(encoding="utf-8"))))
        orders = json.loads(_file(_TABLES["orders"]).read_bytes())
        original = [row for row in cases if row["bank"] in ("control", "science")]
        disagreements = [row["id"] for row in orders if row["bank"] in ("control", "science")
                         and row["chronological"] != row["written"]]
        result["study"].update(original_order_disagreements=len(disagreements),
                               disagreement_ids=disagreements, original_cases=len(original),
                               strict_successes=sum(int(r["strict_success"]) for r in original),
                               possible_reductions=sum(int(r["rank"]) < int(r["n"]) for r in original),
                               reordered_science_is_new_holdout=False,
                               splits=["original_controls", "original_holdout", "confirmation_controls",
                                       "reordered_original_holdout"])
    elif suite in ("shtuka", "overlap-discovery", "stability-direct"):
        result["study"].update(execution="fresh_solve_and_replay", split="development", kits=[suite.split("-")[0]])
    elif suite in _ORIGINAL_KITS or suite == "kits":
        result["study"].update(split="development", kits=list(_ORIGINAL_KITS) if suite == "kits" else [suite])
    with tempfile.TemporaryDirectory() as name:
        work = Path(name)
        if suite == "benchmarks":
            output = _benchmarks(work)
        else:
            script, *args = _SCRIPTS[suite]
            result["script"] = script
            result["script_sha256"] = sha256(_file(script).read_bytes()).hexdigest()
            env = {}
            if suite == "kits":
                args.extend(["--out", work / "receipt.json"])
            elif suite in ("theorems", "accumulation", "cellular"):
                env.update(_sha_environment(work))
            elif suite == "qa-spectral":
                args.append(_consumer(work))
            elif suite == "screening":
                env["ACC_BIN"] = str(_installed("ENCABULATOR_ACCUMULATE"))
            if suite == "shtuka":
                root = _installed("ENCABULATOR_SOURCE")
                outputs = [_python(script), _python(script, "--re2", root)]
                result["study"]["passes"] = [
                    dict(mode=mode, checks=sum(line.startswith(b"PASS ") for line in data.splitlines()),
                         output_sha256=sha256(data).hexdigest())
                    for mode, data in zip(("standalone", "cross_check"), outputs, strict=True)]
                output = b"".join(outputs)
            elif suite == "autonomous":
                # The CLI also stages alpha.2 native dependencies. Its archived
                # scoring API checks the pinned banks without a native rebuild.
                replay = ("import banks, sys\nfrom pathlib import Path\n"
                          "banks.pins()\nbanks.replay_archive(Path(sys.argv[1]))")
                output = _run([sys.executable, "-sB", "-c", replay, work], _file(script).parent)
            else:
                output = _python(script, *args, env=env, merge=suite in ("filters", "screening"))
            if suite == "kits":
                result["receipt"] = json.loads((work / "receipt.json").read_bytes())
            elif suite == "obstructions":
                result["records"] = json.loads(output)
    result["output_sha256"] = sha256(output).hexdigest()
    if suite not in ("kits", "obstructions"):
        decoded = output.decode("utf-8", errors="replace")
        result["output"] = decoded[-16384:]
        result["truncated"] = len(decoded) > 16384
    return _wire(result)


_Entry = Annotated[StrictInt, Field(ge=-10000, le=10000)]
_Vector = Annotated[list[_Entry], Field(min_length=1, max_length=16)]
_Matrix = Annotated[list[_Vector], Field(min_length=1, max_length=16)]
_Sample = (Annotated[StrictInt, Field(ge=-(2**53 - 1), le=2**53 - 1)] |
           Annotated[StrictStr, Field(pattern=r"^(0|-?[1-9][0-9]{0,127})$")])
_Prefix = Annotated[list[_Sample], Field(min_length=32, max_length=32)]


def _search_status(result, *, samples_only, proposal):
    """Keep resource stops separate from a genuine miss or failed model check."""
    prediction = result["prediction"]
    if result["verified"]:
        return "verified"
    if prediction.get("error") in {"width", "input-width", "work", "kernel-budget", "program-budget"}:
        return "open"
    if not prediction["v"]:
        return "miss"
    return proposal if samples_only else "rejected"


@tool
@validate_call(config=_STRICT)
def screened_recurrence(samples: _Prefix | None = None, matrix: _Matrix | None = None,
                        initial: _Vector | None = None, observation: _Vector | None = None,
                        generation: Annotated[StrictInt, Field(ge=0, le=10)] = 10,
                        bounded_only: bool = False) -> dict[str, Any]:
    """Search the frozen generation's methods for a minimum-order integer recurrence.
    Supply exactly 32 samples (safe JSON integers or decimal strings) for a proposal,
    or matrix A, initial x and observation c for a checked source c A^n x of dimension 1..16.
    Set bounded_only to skip the full Hankel fallback. Coefficients run lowest shift first.
    """
    acc = _installed("ENCABULATOR_ACCUMULATE")
    args = ["--generation", str(generation)]
    if bounded_only:
        args.append("--bounded-only")
    with tempfile.TemporaryDirectory() as name:
        if samples is not None:
            if any(v is not None for v in (matrix, initial, observation)):
                raise ValueError("Choose either samples or a source model")
            prefix = list(map(int, samples))
            args.extend(["--samples", json.dumps(prefix)])
        else:
            if matrix is None or initial is None or observation is None:
                raise ValueError("Provide 32 samples or matrix, initial and observation")
            if any(len(row) != len(matrix) for row in [*matrix, initial, observation]):
                raise ValueError("The square matrix and both vectors must have the same dimension")
            prefix = []
            state = initial
            for _ in range(32):
                prefix.append(sum(x * y for x, y in zip(observation, state, strict=True)))
                state = [sum(x * y for x, y in zip(row, state, strict=True)) for row in matrix]
            model = dict(id="mcp", A=matrix, x=initial, c=observation, train=prefix)
            target = Path(name) / "model.json"
            target.write_bytes(json.dumps(model).encode())
            args.extend(["--model", str(target)])
        output = _python("research/accumulation/screened.py", *args,
                         env={"ACC_BIN": str(acc)}, codes=(0, 2))
    if not output:
        raise ValueError("Screening failed to return a prediction")
    result = json.loads(output)
    result.update(generation=generation, samples=prefix,
                  status=_search_status(result, samples_only=samples is not None, proposal="proposal"))
    return _wire(result)


EXAMPLES = {
    "study_records": {"collection": "obstructions", "query": "F01"},
    "recheck_theorem": {"key": "00b18897df340644c02f8a94/assisted"},
    "replay_study": {"suite": "archive"},
    "screened_recurrence": {"matrix": [[1, 1], [1, 0]], "initial": [1, 0], "observation": [0, 1]},
}
OPTIONAL = dict.fromkeys(EXAMPLES, "research")
# Reading saved tables needs only the source tree; replay needs the full research runtime.
OPTIONAL["study_records"] = "study tables"


def readable_collections():
    """{collection: bool}: which saved tables a lookup can read in this installation."""
    root = Path(os.environ.get("ENCABULATOR_SOURCE", ""))
    if not root.is_absolute() or not root.is_dir():
        return dict.fromkeys(_TABLES, False)
    return {name: (root / relative).is_file() for name, relative in _TABLES.items()}
