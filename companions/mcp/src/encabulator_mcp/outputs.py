"""Typed output schemas, shipped first for support, exclusion, LP and orbit results (issue #52, U7).

Every other tool keeps the unconstrained object schema. A typed schema is
`{"type": "object", "anyOf": [success, failure]}`: the success shape names each
status a tool can return, including partial successes such as an open exclusion
or a failed proof admission beside an exact LP result, and the failure shape is
the structured error that every transport returns with isError. Fields not named
stay allowed, so an addition is not a breaking change; named fields are typed.
"""
from .failures import Code

UNCONSTRAINED = {"type": "object", "additionalProperties": True}
NATURAL = {"type": "integer", "minimum": 0}
HEX = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
RATIONAL = {"type": "string", "pattern": "^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$"}
INTEGER_TEXT = {"type": "string", "pattern": "^-?(0|[1-9][0-9]*)$"}
SPARSE = {"type": "array", "items": {"type": "array", "prefixItems": [NATURAL, RATIONAL], "items": False,
                                      "minItems": 2}}
DELIVERY = {"type": "object", "required": ["status"],
            "properties": {"status": {"enum": ["inline", "offline", "not_requested"]},
                           "route": {"type": "string"}, "reason": {"type": "string"},
                           "bytes": NATURAL, "limit": NATURAL}}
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
        "recovery": {"type": "object"}, "stage": {"type": "string"}, "blocked": {"type": "array"},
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


def schema_for(name):
    """The output schema the catalogue advertises for a tool."""
    if name not in SCHEMAS:
        return UNCONSTRAINED
    return {"type": "object", "anyOf": [SCHEMAS[name], FAILURE]}
