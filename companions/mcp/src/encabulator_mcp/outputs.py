"""Advertised success and failure contracts for every MCP tool.

Negative, conditional, stopped and open mathematical results are ordinary
responses. Operational failures retain the exact tool name, recovery actions,
and an undetermined mathematical status. A new tool must supply a contract.
"""
from typing import get_args

from .batches import MAX_BATCH
from .case_proposals import Adapter
from .failures import Code
from .result_contracts import SCHEMAS as GENERAL
from .recurrence_planner import BATCH_OUTPUT_SCHEMA, OUTPUT_SCHEMA as PLAN_RECURRENCE

UNCONSTRAINED = {"type": "object", "additionalProperties": True}
NATURAL = {"type": "integer", "minimum": 0}
HEX = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
RATIONAL = {"type": "string", "pattern": "^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$"}
INTEGER_TEXT = {"type": "string", "pattern": "^-?(0|[1-9][0-9]*)$"}
SPARSE = {"type": "array", "items": {"type": "array", "prefixItems": [NATURAL, RATIONAL], "items": False,
                                      "minItems": 2}}
TRANSPORT = {
    "type": "object",
    "required": ["tool", "worker_bytes", "worker_limit", "legacy_bytes", "modern_bytes",
                 "message_limit", "reserve_bytes", "max_extra_bytes", "route", "replay_sha256"],
    "properties": {"tool": {"type": "string"}, "worker_bytes": NATURAL, "worker_limit": NATURAL,
                   "legacy_bytes": NATURAL, "modern_bytes": NATURAL, "message_limit": NATURAL,
                   "reserve_bytes": NATURAL, "max_extra_bytes": NATURAL, "route": {"type": "string"},
                   "replay_sha256": HEX},
}
DELIVERY = {"type": "object", "required": ["status"],
            "properties": {"status": {"enum": ["inline", "offline", "not_requested"]},
                           "route": {"type": "string"}, "reason": {"type": "string"},
                           "bytes": NATURAL, "limit": NATURAL, "transport": TRANSPORT}}
CERTIFIED = {"checked": {"const": True}, "verified": {"const": True}, "replay": {"type": "object"},
             "certificate": {"type": "object"}, "certificate_sha256": HEX, "certificate_bytes": NATURAL,
             "certificate_omitted": {"type": "string"}, "delivery": DELIVERY, "matrix_sha256": HEX}

FAILURE = {
    "type": "object",
    "required": ["tool", "message", "code", "mathematical_status", "recovery", "alternatives"],
    "properties": {
        "tool": {"type": "string"}, "message": {"type": "string"},
        "code": {"enum": [code.value for code in Code]},
        "mathematical_status": {"const": "undetermined"},
        "recovery": {
            "type": "object", "required": ["action", "instruction", "check", "automatic_retry", "requires", "example"],
            "properties": {"action": {"type": "string"}, "instruction": {"type": "string"}, "check": {"type": "string"},
                           "automatic_retry": {"const": False}, "requires": {"type": "string"},
                           "example": {"type": "string"}, "offline_route": {"type": "string"}}}, "stage": {"type": "string"}, "blocked": {"type": "array"},
        "alternatives": {"type": "array", "items": {"type": "object", "required": ["guidance"],
                                                    "properties": {"guidance": {"type": "string"}}}},
    },
}


def _success(required, properties, extra=()):
    shape = {"type": "object", "required": sorted(set(required) | {"checked", "verified", "replay"}),
             "properties": {**CERTIFIED, **properties}}
    if extra:
        shape["allOf"] = list(extra)
    return shape


SUPPORT = _success(
    ["support", "weights", "size", "counts", "matrix_sha256", "target_sha256", "certificate_sha256"],
    {"support": {"type": "array", "items": NATURAL, "minItems": 1}, "weights": SPARSE,
     "size": {"type": "integer", "minimum": 1}, "counts": {"type": "array", "items": NATURAL},
     "target_sha256": HEX})

LEVEL = {"type": "object", "required": ["size", "eligible", "span_exceptions"],
         "properties": {"size": {"type": "integer", "minimum": 1}, "eligible": NATURAL,
                        "span_exceptions": NATURAL}}
EXCLUSION = _success(
    ["status", "excluded_through", "through_size", "levels", "scope", "matrix_sha256", "target_sha256"],
    {"status": {"enum": ["excluded_through", "hit", "open"]}, "excluded_through": NATURAL,
     "through_size": {"type": "integer", "minimum": 1, "maximum": 6}, "levels": {"type": "array", "items": LEVEL},
     "scope": {"type": "string"}, "target_sha256": HEX,
     "support": {"type": "array", "items": NATURAL, "minItems": 1}, "weights": SPARSE,
     "size": {"type": "integer", "minimum": 1},
     "stopped": {"type": "object", "required": ["reason", "at_size"],
                 "properties": {"reason": {"enum": ["work", "time", "bytes"]}, "at_size": NATURAL}}},
    [{"if": {"properties": {"status": {"const": "hit"}}}, "then": {"required": ["support", "weights", "size"]}},
     {"if": {"properties": {"status": {"const": "open"}}}, "then": {"required": ["stopped"]}}])

PROOF = {"type": "object", "required": ["policy", "established"],
         "properties": {"policy": {"type": "string"}, "established": {"type": "boolean"},
                        "proofSha256": HEX, "goalSha256": HEX, "bytes": NATURAL, "goalBytes": NATURAL,
                        "admission": {"type": "object", "required": ["status"],
                                      "properties": {"status": {"enum": ["passed", "rejected"]}}},
                        "export": {"type": "object", "required": ["status"],
                                   "properties": {"status": {"const": "omitted"}}},
                        "delivery": DELIVERY, "document": {"type": "object"}, "goal": {"type": "object"}}}
PROGRAM = _success(
    ["status", "matrix_sha256", "objective_sha256", "rhs_sha256", "certificate_sha256", "proof"],
    {"status": {"enum": ["optimal", "infeasible", "unbounded"]}, "value": RATIONAL,
     "objective_sha256": HEX, "rhs_sha256": HEX, "proof": PROOF},
    [{"if": {"properties": {"status": {"const": "optimal"}}}, "then": {"required": ["value"]}}])

DECISION = {"enum": ["holds", "fails", "open", "not_run"]}
ORBIT = {
    "type": "object", "required": ["status", "scope", "taps"],
    "properties": {"status": {"enum": ["verified", "rejected", "open"]},
                   "scope": {"const": "given_initial_state"},
                   "taps": {"type": "array", "items": INTEGER_TEXT},
                   "minimal": {"type": "boolean"}, "validity": DECISION, "minimality": DECISION},
    # Without detail the strict contract always reports minimal; with detail, an open minimum omits it.
    "allOf": [{"if": {"not": {"required": ["validity"]}}, "then": {"required": ["minimal"]}},
              {"if": {"required": ["validity"]}, "then": {"required": ["minimality"]}}],
}

SCHEMAS = {"linear_support": SUPPORT, "linear_exclude": EXCLUSION, "linear_program": PROGRAM, "native_orbit": ORBIT}


def _object(**fields):
    return {"type": "object", "required": sorted(fields), "properties": fields}


_IDS = {"type": "array", "items": {"type": "string"}}
_MEASURE = {"anyOf": [{"type": "null"}, _object(unit={"type": "string"}, count=NATURAL)]}
_EFFORT = _object(search=_MEASURE, verification=_MEASURE, budget_unit={"const": "adapter_work"},
                  remaining_estimate=_MEASURE)
_CHECKED = _object(status={"const": "checked"}, adapter={"enum": list(get_args(Adapter))}, checked={"const": True},
                   conclusion={"type": "object"}, assumptions=_IDS, work=NATURAL,
                   delivery={"type": "object", "required": ["status", "replay_bytes"],
                             "properties": {"status": {"enum": ["inline", "offline"]}, "replay_bytes": NATURAL}})
_CHECKED["properties"]["effort"] = _EFFORT
_CHECKED["oneOf"] = [
    {"required": ["evidence"], "properties": {"evidence": {"type": "object"}, "evidence_sha256": False,
     "delivery": {"properties": {"status": {"const": "inline"}}}}},
    {"required": ["evidence_sha256"], "properties": {"evidence_sha256": HEX, "evidence": False,
     "delivery": _object(status={"const": "offline"}, request_sha256=HEX, route={"type": "string"})}}]
# Only these generators can currently stop without producing evidence. Keep
# the route tied to the generator so a checked result cannot masquerade as open.
_OPEN = _object(status={"const": "open"}, checked={"const": False},
                adapter={"type": "string"}, route=_object(reason={"type": "string", "minLength": 1}))
_OPEN["oneOf"] = [
    {"properties": {"adapter": {"const": "recurrence_route"},
                    "route": _object(status={"const": "open"}, checked={"const": False},
                                     attempts={"type": "array"}, remaining=NATURAL, work_limit=NATURAL,
                                     scope={"enum": ["samples", "given_initial_state", "all_states"]},
                                     strategy={"type": "string"})}},
    {"properties": {"adapter": {"enum": ["gain_exclusion", "simultaneous_lifts", "flag_descent", "trace_recurrence"]},
                    "route": _object(reason={"const": "bounded search open"})}},
]
_OPEN["properties"].update(evidence=False, evidence_sha256=False, delivery=False, conclusion=False, effort=_EFFORT)
SCHEMAS.update({
    "native_plan_recurrence": PLAN_RECURRENCE,
    "native_plan_recurrence_batch": BATCH_OUTPUT_SCHEMA,
    "exact_arithmetic_batch": {
        "type": "object", "required": ["values"],
        "properties": {"values": {"type": "array", "minItems": 1, "maxItems": 128,
                                  "items": {"type": "string"}}}},
    "linear_program_batch": {
        "type": "object", "required": ["results"],
        "properties": {"results": {"type": "array", "minItems": 1, "maxItems": 8, "items": PROGRAM}}},
    "convert_convention": _object(convention={"type": "string"}, values={"type": "array"}, source={"type": "object"}),
    "linear_exactness": _success(["kind", "gap", "exact", "replay_operands", "certificate_sha256"],
        {"kind": {"enum": ["gap", "exactness"]}, "gap": NATURAL, "exact": {"type": "boolean"},
         "replay_operands": {"enum": [["M", "S"], ["J", "S"]]}},
        [{"if": {"properties": {"gap": {"const": 0}}}, "then": {"properties": {"exact": {"const": True}}},
          "else": {"properties": {"exact": {"const": False}, "kind": {"const": "gap"}}}}]),
    "verify_sparse_linear": _object(format={"const": "encabulator/sparse-linear-receipt-v1"},
        status={"const": "established"}, work=NATURAL, proofSha256=HEX, goalSha256=HEX,
        policySha256=HEX, problemSha256=HEX),
    "case_adapters": _object(kind={"const": "adapter_catalogue"}, count=NATURAL,
        adapters={"type": "array", "items": {"type": "object", "required": ["adapter", "adapter_version", "missing"]}}),
    "case_replay": _object(kind={"const": "replay"}, replayed={"type": "boolean"}, established=_IDS,
        conditional=_IDS, unresolved=_IDS, nodes={"type": "array", "items": {"type": "object"}},
        objectives=_object(met=_IDS, unmet=_IDS, unspecified=_IDS, complete={"type": "boolean"})),
    "case_propose": {"oneOf": [_CHECKED, _OPEN]},
    "shtuka": {"oneOf": [
        _object(status={"const":"planned"},plan={"type":"object"}),
        _object(status={"const":"evaluated"},verified={"const":True},assessment={"type":"object"}),
        _object(status={"const":"composed"},verified={"const":True},evidence={"type":"object"},
                conclusion={"type":"object"}),
        _object(status={"const": "catalogue"}, count=NATURAL,
                operations={"type": "object", "additionalProperties": _object(
                    group={"type": "string"}, description={"type": "string"},
                    example=_object(action={"const": "solve"}, operation={"type": "string"},
                                    data={"type": "object"}))},
                limits=_object(input_bytes=NATURAL, evidence_bytes=NATURAL, batch=NATURAL),
                replay={"type": "string"}),
        _object(status={"const": "checked"}, verified={"const": True},
                delivery=_object(input_bytes=NATURAL,input_remaining=NATURAL,evidence_bytes=NATURAL,
                                 evidence_remaining=NATURAL,replay={"type":"object"},replay_remaining=NATURAL),
                handoffs={"type": "object", "additionalProperties": _object(request={"type": "object"})},
                evidence=_object(format={"const": "encabulator/shtuka-v1"},
                                 operation={"type": "string", "minLength": 1},
                                 input_sha256=HEX, result={"type": "object"}))]},
    "goal_plan": _object(status={"const": "planned"}, goal_sha256=HEX, objective_sha256=HEX,
                         scope={"type": "string"}, routes={"type": "array", "minItems": 1}),
    "goal_solve": {"oneOf": [
        _object(status={"const": "checked"}, goal_sha256=HEX, objective_sha256=HEX,
                scope={"type": "string"}, route={"type": "string"}, conclusion={"type": "object"},
                objective_met={"type": "boolean"}, delivery=DELIVERY, evidence={"type": "object"}),
        _object(status={"const": "checked"}, goal_sha256=HEX, objective_sha256=HEX,
                scope={"type": "string"}, route={"type": "string"}, answer_sha256=HEX,
                objective_met={"type": "boolean"}, delivery=DELIVERY, evidence_sha256=HEX,
                conclusion_sha256=HEX, request_sha256=HEX),
        _object(status={"const": "open"}, goal_sha256=HEX, objective_sha256=HEX,
                scope={"type": "string"}, reason={"type": "string"}, objective_met={"const": False},
                missing={"type": "array", "minItems": 1})]},
})


def _batch_output(name):
    single = SCHEMAS[name]
    row = {"oneOf": [
        _object(index=NATURAL, request_sha256=HEX, result=single),
        _object(index=NATURAL, request_sha256=HEX, failure=FAILURE),
    ]}
    batch = _object(kind={"const": "batch"}, tool={"const": name},
                    items={"type": "array", "minItems": 1, "maxItems": MAX_BATCH, "items": row})
    return {"oneOf": [single, batch]}


for _name in ("goal_solve", "case_replay", "shtuka"):
    SCHEMAS[_name] = _batch_output(_name)


def _composition_outputs():
    from pydantic import TypeAdapter
    from .solver_composition import Plan, Result, Verification

    # Inline the single nested schema. MCP outputSchema wraps both successes and failures.
    checked = TypeAdapter(Verification).json_schema()
    result = TypeAdapter(Result).json_schema()
    result.pop("$defs")
    result["properties"]["verification"] = {"anyOf": [checked, {"type": "null"}]}
    result["properties"]["delivery"] = dict(_object(status={"const": "inline"}), additionalProperties=False)
    result["properties"]["delivery"]["properties"]["transport"] = TRANSPORT
    result["required"].append("delivery")
    result["oneOf"] = [
        {"properties": {"status": {"const": "checked"}, "verification": checked, "proof": {"type": "object"}}},
        {"properties": {"status": {"const": "open"}, "verification": {"type": "null"},
                        "proof": {"type": "null"}, "objective_met": {"const": False}}},
    ]
    delivery = _object(status={"const": "offline"}, reason={"enum": ["request_limit", "result_limit", "client_limit"]},
                       bytes=NATURAL, limit=NATURAL, route={"type": "string"})
    delivery["properties"]["transport"] = TRANSPORT
    receipt = _object(format={"const": "encabulator/composition-delivery-v1"}, result_sha256=HEX, request_sha256=HEX,
                      status={"enum": ["checked", "open"]}, objective_met={"type": "boolean"}, delivery=delivery)
    receipt["properties"]["proof_sha256"] = HEX
    receipt.update(additionalProperties=False, oneOf=[
        {"properties": {"status": {"const": "checked"}}, "required": ["proof_sha256"]},
        {"properties": {"status": {"const": "open"}, "objective_met": {"const": False}},
         "not": {"required": ["proof_sha256"]}},
    ])
    plan = TypeAdapter(Plan).json_schema()
    definitions = plan.pop("$defs")
    plan["properties"]["alternatives"]["items"] = definitions["Alternative"]
    definitions["Alternative"]["properties"]["slots"]["items"] = definitions["Slot"]
    definitions["Alternative"]["properties"]["estimate"] = definitions["Estimate"]
    linked = _object(format={"const": "encabulator/linked-review-v2"}, journey={"const": "J06"},
                     request_sha256=HEX, source_request_sha256=HEX, evidence_sha256=HEX, checker_sha256=HEX,
                     records={"type": "array", "items": _object(id={"type": "string"}, method={"type": "string"},
                              parents={"type": "array"}, receipt_sha256=HEX)}, pending=_IDS,
                     status={"enum": ["stopped", "replayed"]})
    linked["properties"]["verification"] = checked
    linked.update(additionalProperties=False, oneOf=[
        {"properties": {"status": {"const": "replayed"}, "pending": {"maxItems": 0}}, "required": ["verification"]},
        {"properties": {"status": {"const": "stopped"}, "pending": {"minItems": 1}},
         "not": {"required": ["verification"]}},
    ])
    support = _object(format={"const":"encabulator/linked-review-v2"}, journey={"const":"J07"},
                      status={"const":"replayed"}, rule={"const":"lp_to_support"}, request_sha256=HEX,
                      evidence_sha256=HEX,program_sha256=HEX,portable_sha256=HEX,checker_sha256=HEX,
                      conclusion=_object(feasible={"const":True},labels=_IDS,minimum_proved={"type":"boolean"},
                                         exclusion={"type":["object","null"]},witness={"type":"array"},
                                         pairing={"const":"1"}),pending=_IDS)
    signed = _object(format={"const":"encabulator/linked-review-v2"}, journey={"const":"J05"},
                     request_sha256=HEX, status={"const":"stopped"}, coefficient=INTEGER_TEXT,
                     pending=_IDS, records={"type":"array","minItems":1,"maxItems":2,
                     "items":_object(id={"enum":["tensor","relation"]}, receipt_sha256=HEX, proof_sha256=HEX)},
                     obligations={"const":["quotient_comparison","overlap","global_vanishing"]})
    signed["properties"]["finite_comparison"] = {"const":True}
    signed.update(additionalProperties=False, oneOf=[
        {"properties":{"pending":{"const":["relation"]},"records":{"maxItems":1}},
         "not":{"required":["finite_comparison"]}},
        {"properties":{"pending":{"maxItems":0},"records":{"minItems":2}},"required":["finite_comparison"]}])
    work = _object(attempts=NATURAL, nodes=NATURAL, construct=NATURAL, replay=NATURAL,
                   billing={"const":"sum_with_reserved_children"})
    record = _object(id={"type":"string"}, method={"type":"string"}, parents={"type":"array"},
                     receipt_sha256=HEX, conclusion_sha256=HEX, work=work)
    v3 = _object(format={"const":"encabulator/linked-review-v3"}, journey={"type":"string"},
                 rule={"type":"string"}, workflow={"type":"string"}, request_sha256=HEX,
                 arithmetic={"const":"encabulator/calculus-v1/outward-rational"},
                 source_request_sha256=HEX, checker_sha256=HEX, evidence_sha256=HEX,
                 status={"enum":["stopped","replayed"]}, pending=_IDS,
                 records={"type":"array","minItems":1,"maxItems":16,"items":record})
    v3["properties"].update(verification=checked, obligations={"type":"array"})
    v3.update(additionalProperties=False, allOf=[{"oneOf":[
        {"properties":{"journey":{"const":j},"workflow":{"const":w},"rule":{"const":r}}}
        for j,w,r in (("J09","W76","common_window_v1"), ("J10","W74","strip_transfer_v1"),
                      ("J11","W75","pole_obstruction_v1"))]}], oneOf=[
        {"properties":{"status":{"const":"replayed"},"pending":{"maxItems":0}},
         "required":["verification","obligations"]},
        {"properties":{"status":{"const":"stopped"},"pending":{"minItems":1}},
         "not":{"anyOf":[{"required":["verification"]},{"required":["obligations"]}]}}])
    return {"linked_review": {"oneOf":[signed,linked,support,v3]}, "composition_plan": plan, "composition_solve": {"oneOf": [result, checked, receipt]}}


SCHEMAS.update(_composition_outputs())


SCHEMAS.update(GENERAL)


def schema_for(name):
    """The output schema the catalogue advertises for a tool."""
    failure = dict(FAILURE, properties={**FAILURE["properties"], "tool": {"const": name}},
                   additionalProperties=False)
    # Fixed records already exclude the failure discriminator.
    success = SCHEMAS[name]
    if name not in GENERAL or name == "engine_status":
        success = {**success, "not": {"required": ["mathematical_status"]}}
    return {"type": "object", "anyOf": [success, failure]}
