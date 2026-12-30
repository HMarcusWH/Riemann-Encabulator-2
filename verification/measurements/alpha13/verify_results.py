"""Recheck the stored observations and recompute the comparisons in RESULTS.md.

This is an integrity and aggregation check. Run the independent proof reviewers
and the fresh installation procedures in README.md to regenerate observations.
"""
from collections import Counter
import csv
from fractions import Fraction as Q
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "samples"
ROOT = HERE.parents[2]


def require(condition, label):
    if not condition:
        raise ValueError(str(label)[:240])


def read(name):
    return json.loads((SAMPLES / (name + ".json")).read_bytes())


def lines(name):
    return [json.loads(row) for row in (SAMPLES / (name + ".jsonl")).read_bytes().splitlines()]


def digest(data):
    return sha256(data).hexdigest()


def verify_files():
    index = json.loads((HERE / "samples.json").read_bytes())
    files = index["files"]
    require(index["format"] == "alpha13-observations/v1", "unknown observation set")
    actual = {f.relative_to(SAMPLES).as_posix() for f in SAMPLES.rglob("*") if f.is_file()}
    require(set(files) == actual, set(files) ^ actual)
    require(set(index["groups"]) == {key.split("/")[0] for key in files}, "unindexed group")
    identities = {}
    for key, meta in files.items():
        data = (SAMPLES / key).read_bytes()
        require(len(data) == meta["bytes"] and digest(data) == meta["sha256"], key)
        if "crlf_sha256" in meta:
            if meta.get("csv_record_endings"):
                # The SDK error message contains lone LF bytes inside a quoted field.
                out = StringIO(newline="")
                csv.writer(out).writerows(csv.reader(StringIO(data.decode(), newline="")))
                data = out.getvalue().encode()
            else:
                data = data.replace(b"\n", b"\r\n")
            require(digest(data) == meta["crlf_sha256"], key)
        identities[key] = digest(data)
    for group, name in (("semantic", "campaign"), ("installed", "index"), ("installed-retest","index"), ("window", "index"),
                        ("competition", "report"), ("competition-retest","report")):
        row = read(f"{group}/{name}")
        require(row["complete"] is True and row["commit"] == index["groups"][group]["revision"], group)
    print("Verified", len(files), "indexed observations including original Windows byte identities")
    return identities


def semantic(identities):
    run = read("semantic/campaign")
    require(run["full"] and run["first_failure"] is None, "partial campaign")
    for name, metadata in run["outputs"].items():
        if name.endswith((".json", ".jsonl")):
            require(identities["semantic/" + name] == metadata["sha256"], name)
    rows = lines("semantic/variants") + lines("semantic/compositions")
    expected = read("semantic/semantic")
    with (ROOT / "qa/calculus/test-plan.csv").open(encoding="utf-8", newline="") as file:
        plan = list(csv.DictReader(file))
    require(len(rows) == len(plan) == expected["cases"] == 480, "semantic coverage")
    actual = {r["case_id"]: r["actual"] for r in rows}
    require(len(actual) == 480 and Counter(actual.values()) == expected["counts"]
            and actual == {r["case_id"]:r["expected"] for r in plan}, "missing or repeated case")
    require(all(row["commit"] == run["commit"] and row["tree"] == run["tree"]
                and row["solver"] == run["solver"] and row["plan"] == run["plan"]
                and row["actual"] == row["expectation"] and not row["first_failure"]
                for row in rows), "different subject, cost or result")
    require(digest((ROOT / "qa/calculus/test-plan.csv").read_bytes()) == run["plan"], "plan identity")
    require(all(sum(key.startswith(code) for key in actual) == 6
                for code in list(read("semantic/variants")) + list(read("semantic/compositions"))),
            "expected six cases per target")
    require(len(read("semantic/variants")) == 62 and len(read("semantic/compositions")) == 18, "target count")
    print("Semantic campaign", dict(Counter(actual.values())))


def comparisons(identities):
    first, second = [compare_rounds(identities, name) for name in ("competition", "competition-retest")]
    require(first["inputs"] == second["inputs"] and first["questions"] == second["questions"]
            and first["versions"] == second["versions"], "changed comparison inputs")
    for side in ("peer","re2"):
        a, b = [study["rounds"][0]["sides"][side]["cases"] for study in (first,second)]
        for key in a:
            for field in ("decision","proof_bytes","wire_status","work","objective_met","rejected","wire_rejected"):
                require(a[key].get(field) == b[key].get(field), (side,key,field))
            changed = a[key]["proof_sha256"] != b[key]["proof_sha256"]
            require(changed == (side == "re2" and a[key]["decision"] != "open"), (side,key,"binding"))
    mathematical_controls()


def compare_rounds(identities, name):
    data = read(name+"/report")
    ids = set(data["questions"])
    require(len(ids) == 17 and set(read("competition/questions")) == ids
            and identities["competition/questions.json"] == data["inputs"], "comparison IDs")
    require(data["samples"] == 5 and data["warmups"] == 1 and len(data["rounds"]) == 6, "rounds")
    for index, row in enumerate(data["rounds"]):
        require(row["index"] == index and row["order"] == (["re2","peer"] if index % 2 else ["peer","re2"]),
                "run order")
        for side in ("peer", "re2"):
            cases = row["sides"][side]["cases"]
            first = data["rounds"][0]["sides"][side]["cases"]
            require(set(cases) == ids, side)
            for key, case in cases.items():
                for field in ("decision","proof_sha256","proof_bytes","wire_status","work","objective_met"):
                    require(case.get(field) == first[key].get(field), (key,field,"drift"))
    for side, records in data["summary"].items():
        for key in ids:
            for field, summary in records[key].items():
                times = [r["sides"][side]["cases"][key][field] for r in data["rounds"][1:]]
                if summary is None:
                    require(times == [None]*5, (field,"missing timing"))
                    continue
                require(summary["samples"] == 5 and median(times) == summary["median"]
                        and median(abs(t-median(times)) for t in times) == summary["mad"], (side,key,field))
    first = data["rounds"][0]["sides"]
    for side,field,target in (("peer","rejected",44),("re2","rejected",60),("re2","wire_rejected",44)):
        require(sum(len(x[field]) for x in first[side]["cases"].values()) == target,(side,field))
    cases = first["re2"]["cases"]
    require(Counter(c["decision"] for c in cases.values()) == {"same_decision":13,"strictly_tighter":2,"open":2},
            "decisions")
    require(Counter(c["wire_status"] for c in cases.values()) == {"checked":11,"offline_required":4,"open":2},
            "client outcomes")
    require({k for k,c in cases.items() if c["decision"] == "open"} == {"C06-no-hit","B11-missing"},
            "unresolved controls")
    require({k for k,c in cases.items() if c["decision"] == "strictly_tighter"} == {"B11-default","B11-later"},
            "bound comparisons")
    for c in cases.values():
        if c["wire_status"] == "offline_required":
            require(c["work"]["replay"] > 100_000 and c["proof_bytes"] > 0, "offline boundary")
    return data


def mathematical_controls():
    reference = read("hosted/peer/peer")["cases"]["B11-default"]["review"]
    candidate = read("semantic/compositions")["B11"]["conclusion"]
    lo, hi = map(Q, candidate["worst_case"])
    require(reference["worst_case_interval"] == [candidate["prefix"],candidate["prefix_majorant"]]
            and Q(candidate["prefix"]) < lo < hi < Q(candidate["prefix_majorant"]) < Q(candidate["coarse"])
            and candidate["coarse"] == reference["upper"] == "1/72", "lag bounds")
    print(f"B11  upper {float(hi):.14f}  width {float(hi-lo):.6g}  reduction {float(100*(1-72*hi)):.6f}%")
    peer = read("hosted/peer/sweep")
    levels = read("semantic/projected")
    require(len(levels) == len(peer["rows"]) == 24 and peer["denominator"] == 10**12, "sweep length")
    for r, (a, b) in enumerate(zip(levels,peer["rows"],strict=True),5):
        require(a["r"] == b["r"] == r, "level alignment")
        for field in ("q","extra","short_squared"):
            require(Q(a[field])*10**12 == b[field], (field,r))
        for field in ("full","positive"):
            left,right = map(Q,a[field])
            lower,upper = b[field]
            require(lower <= left*10**12 <= right*10**12 <= upper, (field,r))
    require(peer["rejected"] == "underpaid full energy" and peer["regenerated_wrong_q"] < b["q"],
            "full versus positive regression")
    print("C06  24 matching projections, level 28 upper",float(Q(a["q"])))
    profiles = read("competition/profiles")
    require(len(profiles)==7 and all(len(v["workflows"])==19 and v["server"]=="0.11.0"
                                  for v in profiles.values()), "workflow routing")


def causal():
    panels = [read("causal/"+k) for k in ("original","projection","before-optimization")]
    current = read("semantic/direct-sum")
    ids = [(r["id"],r["request_sha256"]) for r in current]
    require(len(set(ids)) == len(current) == 240, "direct sum questions")
    for p in panels:
        require([(r["id"],r["request_sha256"]) for r in p] == ids, "changed request")
    require([r["proof_sha256"] for r in panels[2]] == [r["proof_sha256"] for r in current], "causal digest")
    require(sum(r["mutations_refused"] for r in current) == 1056, "causal mutations")
    for index in (0,1):
        outcomes = [Counter(r["status"] for r in panel[index::2]) for panel in [*panels,current]]
        require(outcomes[0] == dict(certified=6,obstructed=18 if index else 90,open=96 if index else 24)
                and outcomes[1] == dict(certified=6,obstructed=90,open=24)
                and outcomes[2] == outcomes[3] == dict(certified=6,incomplete_target=90,nonseparated_target=24),
                "causal statuses")
    counts = [tuple(sum(r["work"][field] for r in p[1::2]) for field in ("attempts","construct"))
              for p in (panels[2],current)]
    require(counts == [(744,11_019_688),(600,6_492_760)], "automatic work")
    print("Causal automatic attempts and construction work", counts)


def action_rechecks(rows, heap):
    """Match the full action by result and resource contract before comparing time."""
    archive = "5bd08c9d6390216ffdc60871a0405b79706529f1649abbd8534ed55c3ee7972b"
    require(heap["implementation_sha256"] == archive, "original secant source")
    current = read("centered/heap")
    require(current["implementation_sha256"] == digest((ROOT/"profiles/arbitrary-precision/src/secant.rs").read_bytes()),
            "current secant source")
    require(current["source_sha256"] == heap["source_sha256"]
            and current["rows"] == heap["rows"], "centered allocation check")
    varying = {"cold_action_ns","warm_action_ns","warm_median_ns","warm_mad_ns","review_ns",
               "oracle_ns","dense_ns","setup_ns","rss"}

    def compare(name):
        trial = read("centered/"+name)
        require(trial["complete"] is True and trial["rows"].keys()==rows.keys(), "incomplete "+name)
        medians = {}
        for n in sorted(rows,key=int):
            r, rep = rows[n],trial["rows"][n]
            require(rep.keys()==r.keys() and all(rep[k]==r[k] for k in r.keys()-varying), name+" output "+n)
            t = rep["warm_action_ns"]
            require(len(t)==20 and all(type(value) is int and value>0 for value in t)
                    and rep["warm_median_ns"]==median(t)
                    and rep["warm_mad_ns"]==median(abs(a-median(t)) for a in t)
                    and 0 < rep["rss"]["sampled_peak_sum_rss_bytes"] < 2**31, name+" measures "+n)
            medians[n] = rep["warm_median_ns"]
        return medians

    compare("initial")
    for pair in ("a","b"):
        prior = compare(pair+"-prior")
        revised = compare(pair+"-revised")
        print("Centered basis repeat", pair, "median change (%)",
              {n:round(100*(revised[n]/prior[n]-1),2) for n in prior})


def actions(identities):
    rows = read("structured/summary")["rows"]
    heap = read("structured/heap")
    action_rechecks(rows,heap)
    require(heap["source_sha256"] == digest((HERE/"allocations.rs").read_bytes()),"heap instrumentation")
    require(len(rows) == len(heap["rows"]) == 4, "sizes")
    for n in ("257","1025","4097","34423"):
        r, stats = rows[n],heap["rows"][n]
        times = sorted(r["warm_action_ns"])
        require(len(times) == 20 and r["warm_median_ns"] == median(times), "synthetic repeat count")
        require(r["checked"] == int(n) and stats["work"] == r["work"] and r["fractional_bits"] == 128
                and 0 < 2*Q(r["max_radius"]) == Q(r["max_width"]) < 1 and
                0 < stats["largest_request_bytes"] <= stats["peak_additional_live_bytes"] < 8192*int(n)
                and 0 < r["rss"]["sampled_peak_sum_rss_bytes"] < 2**31, "synthetic action "+n)
        print(n, "median and p95 in ms", median(times)/1e6, times[18]/1e6)
    index = read("window/index")
    require(not index["smoke"] and len(index["phases"]) == 6, "window phases")
    for k, item in index["phases"].items():
        name = "window/"+k
        require(item["success"] and item["usage_sha256"] == identities[name+"-usage.json"]
                and item["result_sha256"] == identities[name+".json"], name)
        rss = read(name+"-usage")
        require(rss["returncode"] == 0 and 0 < rss["sampled_peak_sum_rss_bytes"] < 2**31, "campaign RSS")
    source = read("window/source")
    require(source["ledger"]["events"] == 9195 and source["ledger"]["positive_pairs"] == 158255145,
            "source terms")
    export, replay = read("window/export"), read("window/replay")
    require(replay["verified"] and replay["coordinates"] == 34423 and
            replay["proof_sha256"] == index["proof_sha256"] == source["sha256"]
            and replay["blocks"] == 135 and replay["bytes"] == 42597831
            and all(export[x] == replay[x] for x in ("blocks","bytes","proof_sha256","work","max_radius")),
            "streaming replay")
    for k, met in (("finite_action",True),("complete_spectral_positivity",False)):
        result = read("window/"+k)
        require(result["request"] == k and result["verified"] and result["objective_met"] is met
                and result["checks"] == {"c1":False,"common_energy":True,"s5":True}
                and Q(result["quotient_upper"]) < Q(result["requested_upper"]) == Q(97,500)
                and result["open_obligations"] == ["complete_physical_slices"]
                and result["action"]["proof_sha256"] == index["proof_sha256"], k)
    print("Level 307 verified finite action, spectral positivity unresolved")


def installations(identities):
    inv = read("compatibility/installed")
    revised = read("revised-wheel/inventory")
    require(inv["wheel"]["package_files"] == 532 and revised["wheel"]["package_files"] == 533
            and revised["wheel"]["checkout_byte_match"] is True
            and all(inv[key] == revised[key] for key in inv if key not in {"wheel","sdist_sha256","revision","tree"}),
            "wheel or installed public contract drift")
    tools = inv["tools"]
    require(inv["package"] == "0.11.0" and tools["distinct"] == 160 and tools["memberships"] == 280
            and tools["generic_output_count"] == 0 and tools["enum_occurrences"] ==
            {"direct_or_optional":310,"nested_or_repeated":62}, "installation inventory")
    lean = [r["result"] for r in read("compatibility/lean")]
    require(len(lean) == 28 and sum(r.get("code") == "INVALID_INPUT" for r in lean) == 4 and
            {r["index"] for r in lean if r.get("kernel_checked") is True and r["status"] == "verified"
             and r["group"] == "orbit"} == set(range(24)), "Lean orbit")
    sessions = read("compatibility/sessions")
    require(not sessions["failures"] and {r["workflow"] for r in sessions["results"]} ==
            {f"W{i}" for i in range(71,89)}, "sessions")
    require(Counter(r["outcome"] for r in lines("compatibility/end-to-end")) ==
            dict(retained_semantic_expectation=210,objective_false=70,reject_evidence=70), "solver routes")
    for folder in ("installed", "installed-retest"):
        panels = read(folder+"/index")["panels"]
        require(len(panels)==13 and all(p["verified"] and p["returncode"] == 0
                and identities[folder+"/"+p["path"]] == p["output_sha256"] for p in panels.values()), "panels")
        base, current = (read(name+"/integrated") for name in ("alpha12",folder))
        require(base["corpus_sha256"] == current["corpus_sha256"] and base["rounds"] == current["rounds"] == 5,
                "integrated questions")
        for name in base["workloads"]:
            for route, rows in base["workloads"][name]["samples"].items():
                for a,b in zip(rows,current["workloads"][name]["samples"][route],strict=True):
                    require(all(a[k] == b[k] for k in ("expanded_sha256","worker_calls","proposals","replays",
                                                        "request_bytes","response_bytes")), (name,route))
    proofs = set()
    for tag in ("development","holdout"):
        d = read("archives/"+tag)
        require(d["counts"] == dict(proved=72,refuted=24,open=24) and d["mutations"] == 384 and
                len(d["results"]) == 120 and all(x["expected"]==x["actual"] for x in d["results"]),tag)
        require(all(("proof_sha256" in x) == (x["actual"] != "open") for x in d["results"]), tag)
        proofs.update(x["proof_sha256"] for x in d["results"] if x["actual"] != "open")
    require(len(proofs) == 192, "archive proof identities")
    print("Checked installed, integrated and archived controls")


def arithmetic():
    probe,grid,full = [read("analytic/"+k) for k in ("arb","grid","cutoffs")]
    require(probe["enclosures"] == 612 and probe["rejected"] == 14 and
            probe["probe_sha256"] == grid["probe_sha256"] == full["probe_sha256"]
            and probe["rustc"].startswith("rustc 1.100.1"), "Arb probe")
    require(grid["outcomes"] == dict(euler=15372,ramp=2205,outside=3833) and
            len(grid["recovered_endpoints"]) == 6, "endpoint grid")
    require(full["total"] == 1_496_105 and sum(p["ok"] for p in full["by_exponent"].values()) == 1_195_020
            and sum(p.get("err",0) for p in full["by_exponent"].values()) == 301_085, "cutoffs")
    print("Checked arithmetic outcomes for", full["total"], "cutoffs")


def paired():
    """Recompute every timing summary after matching both releases to the reference corpus."""
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location("paired_measurement", HERE/"paired_installs.py")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = read("alpha12/integrated")
    fixtures = {f"{name}/{route}":rows[0] for name,group in base["workloads"].items()
                for route,rows in group["samples"].items()}
    require(len(fixtures)==12,"reference panel")
    revisions = {
        "linux-pairs": ("1adb7b54eba5ecfc6654a0599a7119cf95f85b98", 52742642996),
        "windows-pairs": ("1adb7b54eba5ecfc6654a0599a7119cf95f85b98", None),
        "windows-retest": ("a70e07e34406b1f9ff907ced9b0d393de193e073", None),
        "linux-repeat": ("1303772f6a00354ecd8839708681c8974f7b1d2b", 52759510382),
        "linux-retest": ("12d735b5cbae8dc9585149661025c2f629c24cb2", 52750801213),
    }
    for folder, (revision, run) in revisions.items():
        results = sorted((SAMPLES/folder).glob("pair-*.json"))
        require(len(results)==2,"missing repeat")
        engines = None
        reports = []
        for f in results:
            sample = json.loads(f.read_bytes())
            require(sample["complete"] and not sample["smoke"] and len(sample["rounds"]) == 5
                    and sample["corpus_sha256"] == base["corpus_sha256"]
                    and sample["base"] == "312cd70ce7b1c7e50c802fd6eb198ad41b45606b"
                    and sample["commit"] == revision, f.name)
            if run is not None:
                require(int(sample["run"])==run and int(sample["attempt"])==1,"paired attempt")
            if engines is not None:
                require(sample["engines"]==engines,"paired provider drift")
            engines = sample["engines"]
            for i, row in enumerate(sample["rounds"]):
                require(i == row["index"] and row["panels"].keys() == fixtures.keys(), "paired route drift")
                order = []
                for key, record in row["panels"].items():
                    require(sorted(record["order"])==["a12","a13"],"unpaired sample")
                    order.append(record["order"][0])
                    for version in record["order"]:
                        require(all(record[version][field]==fixtures[key][field] for field in module.IDS),
                                ("paired response",key,version))
                require(order.count("a13")==6,"unbalanced order")
            stats,review = module.summarize(sample["rounds"],fixtures.keys())
            require(stats==sample["summary"] and sorted(review)==sorted(sample["review"]), "paired results")
            reports.append(set(map(tuple,review)))
        if len(reports)>=2:
            print(folder, "repeated median increases above 15%", sorted(set.intersection(*reports)))


def cli_expectations():
    """Expected replies independent of cli.csv, including intentional rejections."""
    with (ROOT / "qa/calculus/variants.csv").open(newline="",encoding="utf-8") as file:
        routes = {row["route"] for row in csv.DictReader(file)}
    kinds = {case["kind"] for case in json.loads(
        (ROOT / "qa/calculus/compositions.json").read_bytes()).values()}
    require((len(routes), len(kinds)) == (16,18), "wrong CLI inventory")
    solver, bridge = "encabulator-solver", "encabulator-mcp-native"
    expected = {}
    for route in sorted(routes):
        path = "$TEMP/" + route
        for op, state in (("plan","planned"), ("expect","ok"), ("solve","checked"), ("check","ok")):
            args = f"{op} --request {path}.json"
            if op == "check":
                args = f"check --case {path} --expect {path}.json"
            if op == "solve":
                args += " --out " + path
            expected[solver, op, route, args] = ("0", state)
        for op in ("solver/plan", "solver/solve", "solver/check"):
            expected[bridge, op, route, ""] = ("0", "ok")
        expected[bridge, "solver/check", route+" changed route", ""] = ("0", "unbound answer or objective")
    for kind in sorted(kinds):
        fixture = f"examples/composition/{kind}.json"
        for action, state in (("plan", "planned"), ("solve", "open")):
            # The native composition solver hands these to the Python provider.
            op = "compose-" + action
            expected[solver, op, fixture, op+" --request $TEMP/compose.json"] = ("0", state)
            expected[bridge, "composition/"+action, fixture, ""] = ("0", "ok")
    require(len(expected) == 200, "new CLI fixture count")
    return expected


def check_cli_additions(observed):
    expected = cli_expectations()
    require(observed.keys() == expected.keys(), "changed CLI fixture identity")
    for key, verdict in expected.items():
        require(observed[key] == verdict, ("unexpected CLI outcome", key, verdict, observed[key]))


def public_surface():
    """Compare normalized identities with the supplied Alpha 12 audit, preserving repeated names."""
    def rows(name):
        with (SAMPLES / "surface" / (name + ".csv")).open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    def saved(name):
        return read("surface/" + name)

    previous = saved("prior")

    def retained(key, current, counts):
        baseline = Counter(map(tuple, previous[key]))
        observed = Counter(map(tuple, current))
        require((baseline.total(), observed.total()) == counts and not baseline - observed, key)
        return observed - baseline

    releases = saved("builds")
    require(releases["before"]["head"] == "1303772f6a00354ecd8839708681c8974f7b1d2b"
            and releases["after"]["head"] == "da01f1c5bb0130352234783ed3ebb6b39654c884"
            and set(releases["wheel_diff"]) == {
                "encabulator_mcp/_engine/verification/check_polynomial.py",
                "encabulator_mcp/result_contracts.py", "riemann_encabulator_mcp-0.11.0.dist-info/RECORD"
            }, "MCP wheel comparison")
    tests = saved("tests")
    manifests = tests["manifests"]
    require(len(manifests) == 16 and
            [sum(x[f] for x in manifests.values()) for f in ("api", "passed", "ignored_rerun")] ==
            [1069, 870, 4], "Rust test totals")
    retained("tests", tests["rust"], (861, 870))
    retained("doc", tests["doc"], (23, 28))
    rust = rows("rust")
    require(all(int(r["hits"]) > 0 and r["coverage_sources"] for r in rust)
            and len({(r["file"], r["line"], r["column"]) for r in rust}) == len(rust), "Rust entry hits")
    require(Counter(r["manifest"] for r in rust) == Counter({k:v["api"] for k,v in manifests.items()}),
            "rustdoc inventory")
    retained("rust", ((r["manifest"], r["file"], r["name"], r["const"]) for r in rust), (1055, 1069))

    cli = rows("cli")
    def key(r):
        return tuple(r[k].replace("\\", "/") for k in ("executable", "operation", "fixture", "argv"))

    previous_exits = {tuple(t[:-1]): t[-1] for t in previous["cli"]}
    current = {key(r): int(r["exit"]) for r in cli}
    require(len(previous_exits) == 1141 and len(current) == len(cli) == 1341
            and previous_exits.keys() <= current.keys(), "missing CLI fixture")
    changes = {k:current[k] for k,rc in previous_exits.items() if rc != current[k]}
    require(all(k[0] == "encabulator-linear" and previous_exits[k] == 0 and rc in (1, 2)
                for k,rc in changes.items()) and len(changes) == 6 and {k[2] for k in changes} == {
                    "modulus test", "duplicate flag", "unused delta", "check --out",
                    "rank --modulus 7 inconsistent option", "lll --delta 3/4 inconsistent option"
                }, "changed CLI verdicts")
    check_cli_additions({key(r): (r["exit"],r["status"]) for r in cli if key(r) not in previous_exits})
    modulus = saved("modulus")
    require(modulus["rank7"]["rank"] == 0 and modulus["rank11"]["rank"] == 1
            and "error" in modulus["wireCheckAs11"] and not modulus["checkOutFileCreated"],
            "linear replay mismatch")

    summary = saved("summary")
    python = saved("python-api")
    require(len(previous["python"]) == 35 and len(python) == 40
            and all(python[k]["kind"] == v for k,v in previous["python"].items())
            and all(x["returns"] > 0 for x in python.values()) and
            python.keys() - previous["python"].keys() == {"SolverReview", "SolverCapabilities",
                "solver_capabilities", "review_calculus", "review_composition"}, "Python SDK")
    caps = saved("typed-dict")
    require((caps["version"], caps["goals"], caps["routes"]) == (2, 57, 70)
            and len(caps) == 8 and python["SolverCapabilities"]["kind"] == "TypedDict"
            and summary["python"]["root_exports"] == sum("." not in k for k in python) == 25,
            "capability record")

    node = rows("node-exports")
    identities = {(r["subpath"], r["binding"], r["kind"]) for r in node}
    internal = {("./domains/internal/solve-square", name, "function") for name in
                ("solveSquare", "factorSquare", "solveSquareMany")}
    internal.add(("./domains/internal/propose-squares", "proposeSquares", "function"))
    catalogue = saved("node-api")
    require(identities | internal == set(map(tuple, previous["node"])) and not identities & internal
            and identities == {("." + path, name, kind) for path, block in catalogue["inventory"].items()
                               for name, kind in block.items()}, "Node export drift")
    require(len(catalogue["inventory"]) == 45 and len(catalogue["testpaths"]) == 39
            and set(saved("blocked")) == set(catalogue["testpaths"]) | {r[0][1:] for r in internal},
            "Node private paths")
    functions = [r for r in node if r["kind"] in ("function", "class")]
    constants = {r["subpath"][1:] + "#" + r["binding"] for r in node if r not in functions}
    require(len(constants) == 13 and constants == saved("constants").keys() and len(functions) == 228
            and all(int(r["returned"]) > 0 and int(r["calls"]) == int(r["returned"]) + int(r["threw"])
                    for r in functions), "Node calls")
    require(sum(int(r["calls"]) for r in functions) == summary["node"]["calls"] == 50433
            and sum(int(r["threw"]) for r in functions) == summary["node"]["thrown_calls"] == 1720,
            "Node instrumentation totals")
    shape = saved("boundaries")
    require(set(shape) == {"shortLeft", "shortRight", "shortVectorAdd", "raggedMatrix", "typed"}
            and all(value.get("thrown") == "ProofError" and "returned" not in value for value in shape.values()),
            "inconsistent dimensions")

    def selection(r):
        return r["tool"], r["variant"], r["case"]

    before = rows("variants-before")
    after = rows("variants")
    retained("variants", map(selection, after), (98, 98))
    require(Counter(map(selection, before)) == Counter(map(selection, after)) and
            [selection(r) for r in before if r["success"] != "1"] == [("polynomial_factor","squarefree","enum")],
            "pre-repair schema observation")
    require(sum(r["case"] == "enum" for r in after) == 48 and sum(r["case"] == "negative" for r in after) == 6
            and all(r["success"] == "1" and int(r["tool_error"]) == (r["case"] == "negative") for r in after),
            "MCP selector failure")
    primary = rows("mcp-actions")
    fresh = rows("mcp-fresh")
    retained("actions", {(r["tool"], r["key"], r["value"]) for r in primary}, (27, 27))
    require(len(primary) == 31 and len(fresh) == 3 and all(r["error"] == "False" for r in primary + fresh),
            "MCP actions or fresh review")
    require([r["value"] for r in fresh] == ["evaluate","review","evaluate"]
            and fresh[1]["result_sha256"] == next(r["result_sha256"] for r in primary
                if r["tool"] == "shtuka" and r["value"] == "compose"), "changed fresh review")
    print("Surface: 1069 Rust calls, 870 tests, 28 doctests, 1341 CLI cases, 228 Node and 40 Python bindings")


def linux_repeat():
    """Bind the final Linux pairing and the report of differences to their inputs."""
    join = read("linux-repeat/join")
    require((join["head"], join["against"], join["run"], join["attempt"]) == (
        "1303772f6a00354ecd8839708681c8974f7b1d2b", "8aa131ae1755de39d482cfc76c41a9343e24a517",
        52759510382, 1), "different Linux runs")
    require(len(join["paired"]) == 2, "missing paired installation")
    for number, item in enumerate(join["paired"], 1):
        name = f"pair-{number}.json"
        data = (SAMPLES / "linux-repeat" / name).read_bytes()
        panel = json.loads(data)
        require(item["file"] == name and item["sha256"] == digest(data)
                and item["review"] == sorted(panel["review"])
                and item["eight_distinct"] == panel["summary"]["eight_distinct/separate"]["warm_handler_ms"]
                and item["wide_batch"] == panel["summary"]["wide_rationals/batch"]["native_ms"],
                "different paired results")
    groups = join["groups"]
    require({k:len(v) for k,v in groups.items()} == {
        "fresh":8, "peer":4, "recurrence":13, "native":7, "math":1, "structure":38
    }, "missing study results")
    checked = 0
    for group, files in groups.items():
        for path, record in files.items():
            require(Path(path).as_posix() == path and not Path(path).is_absolute()
                    and ".." not in Path(path).parts, "unexpected file")
            changes = record["changes"]
            require(set(changes) <= {"revision_or_binary", "worker_or_timing_input", "timing_or_resources"}
                    and all(type(n) is int and n > 0 for n in changes.values()), "unclassified change")
            for key in ("old_sha256", "new_sha256"):
                value = record[key]
                require(len(value) == 64 and bytes.fromhex(value).hex() == value, "invalid study digest")
            original = SAMPLES / "hosted" / group / path
            if original.is_file():
                require(record["old_sha256"] == digest(original.read_bytes()), path)
                checked += 1
    sweep = groups["peer"]["sweep.json"]
    require(checked == 16 and not sweep["changes"] and sweep["old_sha256"] == sweep["new_sha256"],
            "Green sweep or reference sample drift")
    print("Linux repeat: 71 file comparisons, 16 local reference hashes, two installed panels")


def handlers():
    previous = dict(read("windows-pairs/profile")["engines"]["a13"],
                    handler_sha256="64a28ac0375da0fb506b0a4fb7fb9b29689b79240559baaa384171f36d9e9d17")
    current = None
    response = None
    for name in ("control-first", "optimized-first"):
        data = read("handler/"+name)
        control, candidate = ("a12","a13") if name=="control-first" else ("a13","a12")
        before, after = (data["engines"][k] for k in (control, candidate))
        require(data["same_version"] is True and before == previous, "control identity")
        current = current or after
        require(current == after and before["handler_sha256"] != after["handler_sha256"]
                and dict(before, handler_sha256=after["handler_sha256"]) == after, "handler identity")
        require(len(data["rounds"])==26,"missing handler measurements")
        for i, row in enumerate(data["rounds"], -1):
            require(row["index"]==i and row["order"]==(["a13","a12"] if i%2 else ["a12","a13"])
                    and row["kind"]==("warmup" if i==-1 else "profile" if i==24 else "sample"),
                    "handler order")
            for key in (control,candidate):
                result = row[key]
                response = response or result["response_sha256"]
                require(result["response_sha256"]==response and result["calls"]==8 and
                        result["total_ns"]==result["native_ns"]+result["residual_ns"]
                        and min(result["native_ns"],result["residual_ns"])>0, "handler response")
        print(name, "control and revised median (ms)",
              [median(x[k]["total_ns"] for x in data["rounds"][1:-1])/1e6 for k in (control,candidate)])


def interactions():
    report = read("interfaces/summary")
    campaign = read("interfaces/run")
    require(campaign["complete"] and not campaign["membership_only"] and
            all(step["success"] and step["returncode"]==0 for step in campaign["steps"].values()), "interfaces")
    require(sum(report["by_group"].values()) == report["total"] == 18_795 and
            report["typed_failures"] == {"CERTIFICATE_REJECTED":296,"INVALID_INPUT":1260,"RESOURCE_LIMIT":72},
            "interface coverage")
    require(report["wire_exchanges"] == {p+" "+version:4879 for p in ("stdio","http-loopback")
                                        for version in ("2025-11-25","2026-07-28")}, "transport coverage")
    joins = report["checked_joins"]
    for k,n in (("schema",7),("composition",42),("review",42),("handoff",70),("navigation",749),
                ("variant_goal_sha256",62),("variant_conclusion_sha256",62),("variant_proof_sha256",62)):
        require(joins[k]==n, k)
    print("Verified",report["total"],"distinct interactions")


def inherited():
    holdout = read("installed/holdout")
    require(not holdout["regressions"] and holdout["count"]==72 and
            [holdout["totals"][k]["decided"] for k in ("solve","adaptive")]==[36,45], "holdout")
    for rotation in range(4):
        row = read(f"hosted/fresh/run-{rotation}")
        require(row["rotation"]==rotation and row["fresh"] == {"distinct_laws":400,"laws_seen_before":0},
                "rotation")
        for key,n,short in (("primary",1000,909),("fresh_a",200,140),("fresh_b",200,122)):
            methods = row["panels"][key]["arms"]
            require({k:v["verified"] for k,v in methods.items()} ==
                    {"BM":n,"screen_only":short,"screen_then_full":n,"wide":n}, "fresh decisions")
    controls = read("hosted/native/research")
    require(controls["promotion"]=="none" and len(controls["observations"]) == 6 and
            all(len(row["pairs"])==16 for row in controls["observations"]), "paired research")
    for name in ("alpha12/native","rust/native","hosted/native/native"):
        d = read(name)
        require(len(d["median_ns_per_call"]) == 22 and d["trials"] == 5, "native trials")
    def exact_fields(d):
        return [{k:v for k,v in row.items() if k not in ("elapsed_ns","setup_ns")} for row in d["rows"]]
    for key in ("rust/math","hosted/math/math"):
        d = read(key)
        require(len(d["rows"])==30 and exact_fields(d)==exact_fields(read("alpha12/math")),key)
        require(d["p24"]["trials"]==5 and d["p24"]["exact"]==read("rust/math")["p24"]["exact"],key)
    print("Checked the holdout, native panels and four rotations of 1,400 models")


def load_test():
    from math import ceil
    index = read("queue/index")
    report = index["report"]
    require(report["complete"] is True and report["repeated_task_sets"] == 3, "incomplete load test")
    layout = {("arithmetic", "separate"): (72, 72, "ok"),
              ("blocks", "separate"): (216, 216, "checked"),
              ("blocks", "batch"): (27, 216, "ok"),
              ("blocks", "block_window"): (27, 216, "checked"),
              ("formal", "compressed_tower"): (24, 24, "composed"),
              ("recurrence", "direct"): (24, 24, "verified")}
    expected = {(case, route, clients, slots) for case, route in layout
                for clients in (1, 2, 4, 8) for slots in (0, 2)}
    expected.update(("mutation", "compressed_tower", 8, slots) for slots in (0, 2))
    layout["mutation", "compressed_tower"] = (8, 8, "CERTIFICATE_REJECTED")
    covered, checked, inputs, counts = set(), {}, {}, Counter()
    require(len(report["rows"]) == len(expected), "missing concurrency level")
    for pos, entry in enumerate(report["rows"]):
        require(entry.endswith(".json") and Path(entry).name == entry, "invalid queue reference")
        row = read("queue/"+entry[:-5])
        report["rows"][pos] = row
        key = (row["case"], row["route"], row["clients"], row["queue"])
        case = key[0]
        require(key in expected and key not in covered and row["worker_slots"] == 2, key)
        covered.add(key)
        n, tasks, outcome = layout[key[:2]]
        require(row["calls_finished"] == row["requests"] == n and row["tasks"] == tasks, key)
        require(inputs.setdefault(key[:2], row["input_sha256"]) == row["input_sha256"], key)
        if case != "mutation":
            proof = row["expanded_sha256"], row["expanded_item_sha256"]
            require(len(proof[1]) == tasks and checked.setdefault(case, proof) == proof, key)
        attempts = {i: [] for i in range(n)}
        statuses = Counter()
        for item in row["attempts"]:
            status = item["status"]
            request = attempts[item["index"]]
            require(item["attempt"] == len(request)+1 and not item["timeout"] and item["signal"] is None, key)
            require((status == "BUSY" and item["worker_pid"] is None and item["exit_code"] is None)
                    or (status == outcome and item["worker_pid"] and item["exit_code"] == 0), key)
            require(not request or request[-1] == "BUSY", "work after a completed call")
            request.append(status)
            statuses[status] += 1
        require(all(seq and seq[-1] == outcome for seq in attempts.values()), "lost request")
        require(dict(statuses) == row["outcomes"], "outcome drift")
        counts.update(statuses)
        times = sorted(row["completed_including_retries_ms"])
        require(len(times) == n and all(0 < t <= row["elapsed_ms"] for t in times), key)
        require(row["p95_including_retries_ms"] == (times[ceil(.95*n)-1] if n >= 20 else None), "p95")
        require(row["memory"]["tree_peak_bytes"] > 0 and row["memory"]["processes"], "no process samples")
    require(covered == expected, "load coverage")
    raw = (json.dumps(report, indent=2, allow_nan=False)+"\n").encode()
    require(digest(raw) == index["sha256"], "raw load test identity")
    print("Queue attempts including retries", dict(counts))


def compiler_controls():
    references = None
    cover = set()
    for i in (1, 2):
        usage = read(f"compiler/resources-{i}")
        require(usage["returncode"] == 0 and usage["commit"] == "8794931e6e7a32cc062e136c8c0f55ab290df159",
                "compiler process")
        observed = lines(f"compiler/compile-{i}")
        require(len(observed) == 108 and all(r["compiler_sha256"] == usage["pins"]["lean.exe"]
                and r["status"] == "checked" and r["exit_code"] == 0 and r["threads"] == 1
                and r["elapsed_ns"] > 0 and r["sampled_workspace_peak_bytes"] > 0
                and r["signal"] is None for r in observed), "compiler run")
        ids = Counter((r["reviewer"],r["module"],r["source_sha256"],r["input_sha256"],
                       r["compiler_sha256"],r["output_sha256"]) for r in observed)
        summary = (SAMPLES/f"compiler/subjects-{i}.txt").read_bytes()
        require(len([s for s in summary.splitlines() if s.startswith(b"PASS ") and len(s.split()[-1])==64]) == 42,
                "composition inventory")
        if references is not None:
            require(references == (ids, summary), "different replay identities")
        references = (ids, summary)
    expected = dict(first="checked",cold="checked",concurrent="checked",constrained="workspace_limit",
                    rejected="rejected",untrusted="unexpected_axioms")
    for row in lines("compiler/controls"):
        k = row["phase"], row["reviewer"]
        require(k not in cover and expected[k[0]] == row["status"] and row["compiler_sha256"] == usage["pins"]["lean.exe"], k)
        require((row["exit_code"] is None) == (k[0]=="constrained") and
                (row["status"] != "checked" or row["exit_code"] == 0), "unlaunched or misclassified control")
        cover.add(k)
    require(cover == {(p,r) for p in expected for r in ("formal","schur")}, "missing compiler control")
    print("Both compiler paths passed six controls and 108 + 108 cold-run compilations")


def linux_install():
    d = read("linux-install/test-report")
    require(d["success"] and d["counts"] == {"complete":525} and d["total"] == len(d["records"]) == 525
            and d["discovered"] == d["included"] and d["shard"] == "joined", "profile reports")
    for name in ("full-engine","from-bundle"):
        record = read("linux-install/"+name)
        require(record["commit"] == d["commit"] and record["returncode"] == 0 and
                record["initial_bytes"] >= 0 and record["samples"] > 0 and record["seconds"] > 0 and
                record["sampled_peak_sum_rss_bytes"] > 0 and record["sampled_peak_tracked_bytes"] > 0, name)
    check = read("linux-install/doctor")
    require(check["equivalent"] is False and not check["drift"] and check["read_only"]
            and check["differences"] == {"kind":{"a":"full-source","b":"bundle"}}, "bundle comparison")
    print("Linux installation and reinstall differ only in installation kind")


def controls():
    prior = read("prior-load/lean")["rows"]
    failures = [r for r in prior if r["http_first"] != r["http_final"]]
    require(len(prior) == 6 and len(failures) == 1
            and all(r["tool"] == "lean_recurrence" and r["stdio_first"] == r["http_final"] for r in prior)
            and [failures[0][k] for k in ("profile","mode","input","http_first","http_final")]
                == ["formal","legacy","example","TOOL_ERROR","OK"], "legacy first attempt")
    for profile in ("formal","full"):
        smoke = read("prior-load/serial-"+profile)
        require(smoke["profile"]["name"] == profile and smoke["server"]["version"] == "0.10.0"
                and "lean_recurrence" in smoke["passed"], "prior serial control")
    batch = read("controls/frames")
    outcomes = Counter((r["mode"], r["status"], r["outcome"]) for r in batch["rows"])
    require(batch["invalid_streams_refused"] == 3 and outcomes == {
        (0, 0, "established"): 1, (0, 1, "rejected"): 1,
        (1, 0, "conditional"): 1, (1, 1, "rejected"): 1,
        (2, 0, "established"): 23, (2, 1, "rejected"): 23,
    }, "mixed frames")
    routing = read("controls/routing")
    require(routing["baseline_rows"] == 658 and routing["bindings_checked"]
            and routing["candidate_checked"] and routing["candidate_execution"] == "unmeasured"
            and set(routing["subjects"]) == {f"{k}{i:02}" for k,n in (("C",6),("B",12))
                                             for i in range(1,n+1)}, "static routing")
    old, new = (read("controls/verification-"+label) for label in ("old","current"))
    require(len(old) == len(set(old)) == 791 and len(new) == len(set(new)) == 816
            and set(old) < set(new), "verification test discovery")
    upstream = read("controls/s5")
    require(upstream["upstream"] == "f2df1d937f1da73bd216174cf21344da90aeea81"
            and upstream["sources"] == "c38115fdc383afc8af2319b6d79e26235d93d5e260a1d3c03fb570d937cad44f"
            and len(upstream["reconstructed"]) == 9
            and all(x["sha256"] == x["reconstructed_lf"] != x["reconstructed_windows"]
                    for x in upstream["reconstructed"].values()), "S5 reconstruction comparison")
    print("50 mixed frames, 18 routing subjects, 791 + 25 verification IDs, nine S5 comparisons")


def platforms():
    baseline = json.loads((HERE / "alpha12-tests.json").read_bytes())
    original = set(baseline["names"])
    ids = set()
    for host, counts, restored in (
        ("ubuntu-latest", {"complete":525}, 0),
        ("windows-latest", {"complete":349, "partial":1, "skipped":175}, 0),
        ("macos-15", {"complete":495, "skipped":30}, 132),
    ):
        diff = read(f"providers/{host}/coverage-change")
        report = read(f"providers/{host}/test-report")
        for record in (diff, report):
            require(record["commit"] == "b0967cb31cab29e46c426cbcd339a216653a367a"
                    and record["attempt"] == "1" and record["counts"] == counts, host)
        rows = report["records"]
        names = set(rows)
        checksum = digest(("\n".join(sorted(names))+"\n").encode())
        require(report["success"] and report["shard"] == "joined" and diff["provider"] == host
                and diff["baseline"] == baseline["commit"] and diff["prior_count"] == len(original) == 513
                and report["total"] == diff["current_count"] == len(names) == 525
                and checksum == diff["ids_sha256"] == report["discovered"] == report["included"]
                and names - original == set(diff["added"]) and original < names
                and (not ids or names == ids) and len(diff["restored"]) == restored
                and (host != "macos-15" or report["machine"] == "arm64"), host+" identities")
        require(Counter(row["status"] for row in rows.values()) == counts
                and all(not row["failures"] for row in rows.values()), host+" failures")
        for status in ("skipped", "partial"):
            require(set(diff[status]) == {k for k,v in rows.items() if v["status"] == status},
                    host+" "+status)
        ids = names
    print("525 joined test IDs on all three providers in run 52750772574, attempt 1")


def main():
    identities = verify_files()
    semantic(identities)
    comparisons(identities)
    causal()
    actions(identities)
    installations(identities)
    arithmetic()
    paired()
    linux_repeat()
    public_surface()
    handlers()
    load_test()
    compiler_controls()
    linux_install()
    controls()
    platforms()
    interactions()
    inherited()


if __name__ == "__main__":
    main()
