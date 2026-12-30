"""Positive and adversarial checks for installed composition and linked reviews."""
from copy import deepcopy
from functools import lru_cache
import hashlib

from interface_wire import ROOT, encode, read, require
from interface_calculus import inputs

SOLVER = ROOT/"companions/solver"
EXAMPLES = SOLVER/"examples"
REVIEWS = read(ROOT/"companions/mcp/src/encabulator_mcp/reviews.json")
CONTRACTS = read(SOLVER/"data/composition.json")


def pin(value):
    return hashlib.sha256(encode(value)+b"\n").hexdigest()


@lru_cache(maxsize=1)
def questions():
    result = {}
    for path in [EXAMPLES/"composition.json", *sorted((EXAMPLES/"composition").glob("*.json"))]:
        inline = EXAMPLES/"inline"/path.name
        q = read(inline if inline.is_file() else path)
        kind = q["objects"][q["subject"]]["kind"]
        require(kind not in result, kind)
        result[kind] = q
    require(len(result) == 42 and set(result) == set(REVIEWS), "example inventory")
    return result


def linked(client, row, state):
    key, expected = row["fixture"], row["expectation"]
    version, journey, *suffix = key.split("/")
    folder = inputs(state["out"])
    if version == "v1":
        args = read(folder/("v1-"+journey+".json"))
        client.call("linked_review", args, failure="INVALID_INPUT")
        require(expected == "invalid_input_offline_only", key)
        return dict(outcome=expected)
    task, = suffix
    if task == "unsupported":
        record = read(folder/("J06.json" if version == "v2" else "J09.json"))
        args = dict(question=dict(record["question"], journey=journey), proof=record["start"])
        client.call("linked_review", args, failure="INVALID_INPUT")
        require(expected == "invalid_input", key)
        return dict(outcome=expected)
    record = read(folder/(journey+".json"))
    original = record["question"]
    require(original["journey"] == journey and original["format"].endswith("-"+version), key)
    args = deepcopy(dict(question=original, proof=record["proof"]))
    early = task in ("prefix", "feasible_only", "unextended_prefix")
    if early:
        args["proof"] = deepcopy(record["start"])
    if task in ("resume", "stale_prefix", "feasible_to_minimum", "stale_feasible_prefix", "unextended_prefix"):
        prefix = client.call("linked_review", dict(question=original, proof=record["start"]))
        require(pin(prefix) == pin(record["early"]), (key, "prefix binding"))
        args["prefix"] = prefix
        if task.startswith("stale"):
            prefix["request_sha256"] = "0"*64
    if task == "changed_parent":
        if journey == "J07":
            args["proof"]["labels"].reverse()
        else:
            body = args["proof"]["tensor"] if journey == "J05" else args["proof"]
            body["candidate"]["nodes"][0]["goal_sha256"] = "0"*64
    if task == "changed_question":
        if journey == "J07":
            args["question"]["goals"]["support"]["labels"].reverse()
        else:
            req = (args["question"]["request"] if version == "v3" else
                   args["question"]["goals"]["tensor" if journey == "J05" else "source"])
            req["objective"]["scope"] += "_different"
    if task == "wrong_link":
        args["question"]["requested_link"] = ({"J06": "lp_to_support", "J09": "strip_transfer_v1",
                                               "J10": "pole_obstruction_v1", "J11": "common_window_v1"}
                                              .get(journey, "contraction_to_couple"))
    if expected == "refuse":
        code = ("INVALID_INPUT", "CERTIFICATE_REJECTED") if task in ("wrong_link", "changed_question") else "CERTIFICATE_REJECTED"
        client.call("linked_review", args, failure=code)
        return dict(outcome=expected, journey=journey)
    result = client.call("linked_review", args)
    require(pin(result) == pin(record["early" if early else "full"]), (key, result["status"]))
    require(result["request_sha256"] == pin(original) and result["journey"] == journey, key)
    if journey == "J07":
        require(result["conclusion"]["feasible"] and result["conclusion"]["minimum_proved"] is not early, key)
    if journey == "J05":
        require(result["status"] == "stopped" and result["obligations"] == [
            "quotient_comparison", "overlap", "global_vanishing"], key)
    return dict(outcome=expected, journey=journey, status=result["status"],
                obligations=result.get("obligations"), receipt_sha256=pin(result))


def change_subject(request, kind, formal):
    """Keep the per-request Lean translator available while changing the problem."""
    subject = request["objects"][request["subject"]]
    if not formal:
        subject["kind"] = "rational_panels" if kind != "rational_panels" else "model_orbit"
        return
    path, replacement = {
        "contracted_convergence": (("source", "rhs", 1), "2"),
        "countable_sweep": (("offset",), "1"),
        "filtered_family": (("source", "differential", 1, 0), 2),
        "finite_field_prediction": (("order",), "9"),
        "graded_adapter": (("radius", "base"), 3),
        "joint_tensor_lift": (("panels", 0, "rhs"), "8"),
        "k0_comparison": (("left", 0), "3"),
        "k_calculation": (("goal", "matrix", 1, 0), "4"),
        "product_difference": (("transition",), "2"),
        "strict_augmentation": (("products", 0), "3"),
        "tower_section": (("section_degree",), 0),
        "variable_lag": (("slope",), "4"),
    }[kind]
    for part in path[:-1]:
        subject = subject[part]
    require(subject[path[-1]] != replacement, (kind, "vacuous subject mutation"))
    subject[path[-1]] = replacement


def composition(client, row, state):
    if row["group"] != "composition":
        return linked(client, row, state)
    key, expected = row["fixture"], row["expectation"]
    if key.startswith("check/small/"):
        tag = key.split("/")[-1]
        record = read(inputs(state["out"])/(tag[:-1]+".json"))
        action = tag[-1]
        args = record[action]
        if action == "B":
            result = client.call("composition_solve", args)
            require(result["objective_met"] is False and pin(result) == record["receipt_sha256"], key)
        else:
            code = {"C": "CERTIFICATE_REJECTED", "E": "RESOURCE_LIMIT"}[action]
            client.call("composition_solve", args, failure=code)
        return dict(outcome=expected, replay_work=record["replay_work"], request_sha256=pin(args["request"]))
    action, kind = key.split(":" if ":" in key else "/")
    original = questions()[kind]
    formal = original["objective"].get("formal", False)
    receipt = dict(outcome=expected, kind=kind, formal=formal, request_sha256=pin(original))
    if action in ("composition", "review"):
        guide = client.call("engine_status", {"guide": key})
        if action == "composition":
            require(guide["tool"] == "composition_plan" and encode(guide["arguments"]) == encode(dict(request=original)), key)
            require(guide["contract"] == CONTRACTS["contracts"][kind], key)
        else:
            saved = REVIEWS[kind]
            require(guide["tool"] == "composition_solve" and encode(guide["arguments"]) == encode(saved["arguments"]), key)
            require(guide["expected_sha256"] == saved["expected_sha256"], key)
            require(not guide["arguments"]["request"]["objective"].get("formal"), "substituted formal premise")
            receipt.update(request_sha256=pin(guide["arguments"]["request"]), formal=False)
        return receipt
    if action == "plan":
        plan = client.call("composition_plan", dict(request=original))
        require(plan["status"] == "planned" and not plan["missing"], (key, plan["missing"]))
        require(plan["request_sha256"] == pin(original) and plan["registry_sha256"] == pin(CONTRACTS), key)
        require(plan["subject_sha256"] == pin(original["objects"][original["subject"]]), key)
        return receipt
    path = state["out"]/(client.protocol+"-"+row["transport"]+"-"+kind+".json")
    if action == "solve":
        result = client.call("composition_solve", dict(action="solve", request=original))
        require(result["status"] == "checked" and result["delivery"]["status"] == "inline"
                and result["objective_met"] is True, (key, result.get("missing"), result.get("delivery")))
        proof, verdict = result["proof"], result["verification"]
        require(result["request_sha256"] == verdict["request_sha256"] == pin(original), key)
        require(verdict["formal"] is formal and verdict["proof_sha256"] == pin(proof), key)
        require(verdict["status"] == "verified" and verdict["objective_met"] is True, key)
        path.write_bytes(encode(dict(request=original, proof=proof, verification=verdict)))
        return dict(receipt, proof_sha256=pin(proof), verification_sha256=pin(verdict))
    if not path.is_file() and (prior := read(state["out"]/"configuration.json").get("retry")):
        path = type(path)(prior)/path.name
    saved = read(path)
    require(encode(original) == encode(saved["request"]), key)
    args = dict(action="check", request=saved["request"], proof=saved["proof"])
    if action == "check_changed_subject":
        change_subject(args["request"], kind, formal)
        require(pin(args["request"]) != pin(original), (key, "unchanged request"))
        client.call("composition_solve", args, failure="CERTIFICATE_REJECTED")
    else:
        require(action == "check", action)
        actual = client.call("composition_solve", args)
        require(encode(actual) == encode(saved["verification"]), (key, "review differs"))
        receipt.update(proof_sha256=pin(saved["proof"]), verification_sha256=pin(actual))
        # The guide is an independent computational example on the formal rows.
        fixture = REVIEWS[kind]
        if formal:
            computational = client.call("composition_solve", fixture["arguments"])
            require(not computational["formal"] and pin(computational) == fixture["expected_sha256"], key)
        else:
            require(pin(actual) == fixture["expected_sha256"], key)
    return receipt
