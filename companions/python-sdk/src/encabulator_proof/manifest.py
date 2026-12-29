"""A transport for native wire objects, never a cross-family proof conversion."""
from hashlib import sha256
import importlib.util
from pathlib import Path

from ._client import ProofVerifier
from ._wire import canonical_bytes

FORMAT = "encabulator/evidence-manifest-v1"
_LIMIT = 8 << 20


def _need(condition, reason):
    if not condition:
        raise ValueError(reason)


def _load_engine(root):
    # The reviewer chooses this installation. No import is named by a packet.
    path = Path(root).resolve(strict=True) / "companions/discovery/research_case.py"
    spec = importlib.util.spec_from_file_location("_manifest_research_case", path)
    rc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rc)

    class ClosedProof:
        version = 1
        checkers = ["verification/check_proof_v1.py"]

        def check(self, goal, evidence, parents, params, policy):
            _need(not parents and not params and not policy, "closed proof must stand alone")
            judge = rc.load_module("_manifest_closed", rc.ROOT / self.checkers[0])
            return judge.replay(evidence, goal), [], 1

    # Private to this invocation. Existing case inference rules remain closed.
    rc.ADAPTERS["proof_v1"] = ClosedProof()
    return rc


def _review(rc, request, evidence):
    rc.exact(request, ("nodes", "requested"))
    _need(type(request["nodes"]) is list and 1 <= len(request["nodes"]) <= 16,
          "expected one to sixteen nodes")
    _need(type(evidence) is dict and type(request["requested"]) is list
          and request["requested"], "missing goals or evidence")
    records, loaded, expected = [], {}, {}
    for entry in request["nodes"]:
        rc.exact(entry, ("id", "family", "goal", "objective", "parents"))
        nid, goal, family = entry["id"], entry["goal"], entry["family"]
        _need(type(nid) is str and nid not in loaded and type(goal) is dict
              and type(evidence.get(nid)) is dict, "duplicate node or missing raw evidence")
        if family == "solver":
            adapters = {r["adapter"] for r in rc.SOLVER_ROUTES if r["goal"] == goal.get("kind")}
            _need(len(adapters) == 1, "unsupported solver family")
            name, = adapters
        else:
            _need(family in ("shtuka", "trace_recurrence", "proof_v1"), "unsupported proof family")
            name = family
        checker = rc.ADAPTERS[name]
        obj = rc.exact(entry["objective"], ("scope", "allowed_assumptions", "conclusion"),
                       ("allowed_hypotheses", "allowed_source_obligations"))
        paths = set(checker.checkers) | {"verification/check_case_contract.py",
                                         "companions/discovery/research_case.py"}
        _need(all((rc.ROOT / path).is_file() for path in paths), "incomplete reviewer installation")
        record = dict(id=nid, adapter=name, adapter_version=checker.version, parameters={},
                      scope=obj["scope"], parents=entry["parents"],
                      allowed_assumptions=obj["allowed_assumptions"], checker_sha256=rc.fingerprint(paths))
        loaded[nid] = dict(goal=goal, evidence=evidence[nid], policy={})
        for key, value in loaded[nid].items():
            data = rc.canonical(value)
            record[key + "_ref"] = dict(sha256=rc.sha256(data), bytes=len(data), format=key)
        rc._node_shape(record, rc.RECORD_KEYS)
        _need(all(edge.get("role") == "inference" for edge in entry["parents"]),
              "manifest dependencies require an inference rule")
        records.append(record)
        expected[nid] = dict(adapter=name, goal_sha256=record["goal_ref"]["sha256"],
                             allowed_assumptions=obj["allowed_assumptions"],
                             parents=entry["parents"], objective=obj)
    _need(set(loaded) == set(evidence), "unbound evidence")
    order = rc.topological(records)
    want = rc.read_expected(dict(format=rc.EXPECTED, nodes=expected,
                                 requested=request["requested"], max_work=100_000))
    report = rc._check_loaded({"source_revision": FORMAT}, order, loaded, want)
    reviews = {}
    for row in report["nodes"]:
        _need(row["status"] == "replayed" and row["objective"]["status"] == "met",
              "review or objective failed at " + row["id"])
        reviews[row["id"]] = dict(
            checker_sha256=row["recorded_checker_sha256"], version=rc.ADAPTERS[row["adapter"]].version,
            **{key: row[key] for key in ("goal_sha256", "evidence_sha256", "conclusion_sha256",
                                         "verified_scope", "evidence_level", "source_obligations",
                                         "external_hypotheses", "dependency_provenance")})
    return reviews


def pack_manifest(request, evidence, *, root):
    """Check all independent goals before returning a movable, canonical JSON packet."""
    rc = _load_engine(root)
    raw = rc.canonical(dict(format=FORMAT, request=request, evidence=evidence))
    _need(len(raw) <= _LIMIT, "manifest exceeds eight MiB")
    packet = rc.strict_json(raw, "manifest")
    packet["reviews"] = _review(rc, packet["request"], packet["evidence"])
    wire = rc.canonical(packet)
    _need(len(wire) <= _LIMIT, "manifest exceeds eight MiB")
    return wire


def replay_manifest(bundle: bytes, *, expected_request, root, verifier: ProofVerifier | None = None):
    """Rebuild the packet using the reviewer's request and trusted local checkers.

    Only closed proof-v1 nodes can additionally be sent to a caller-selected
    native verifier. Its verdict is separate from the independent Python checks.
    """
    _need(type(bundle) is bytes and len(bundle) <= _LIMIT, "invalid manifest size")
    rc = _load_engine(root)
    packet = rc.strict_json(bundle, "manifest")
    rc.exact(packet, ("format", "request", "evidence", "reviews"))
    _need(packet["format"] == FORMAT and rc.canonical(packet["request"]) == rc.canonical(expected_request),
          "different manifest format, dependency graph, goal or objective")
    reviews = _review(rc, packet["request"], packet["evidence"])
    _need(rc.canonical(packet["reviews"]) == rc.canonical(reviews),
          "checker identity, conclusion or obligations changed")
    native = {}
    for entry in packet["request"]["nodes"]:
        nid = entry["id"]
        native[nid] = {"status": "not_run"}
        if verifier is not None and entry["family"] == "proof_v1":
            result = verifier.verify(canonical_bytes(packet["evidence"][nid]),
                                     goal=canonical_bytes(entry["goal"]), policy=verifier.policy())
            native[nid] = {"status": result.status.value}
            if result.receipt is not None:
                native[nid].update(registry_sha256=result.receipt.registry_sha256,
                                   verifier_source_sha256=result.receipt.verifier_source_sha256,
                                   receipt_sha256=result.receipt.receipt_sha256)
    return dict(python=dict(status="verified", reviews=reviews), native=native,
                manifest_sha256=sha256(bundle).hexdigest())
