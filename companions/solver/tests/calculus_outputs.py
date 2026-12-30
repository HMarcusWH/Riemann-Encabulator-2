"""Audit mathematical invariants on the delivered fields, independently of replay."""
from fractions import Fraction as Q


def bounds(x):
    if type(x) is str:
        return Q(x),Q(x)
    assert type(x) is list and len(x)==2
    a,b = map(Q,x)
    assert a<=b
    return a,b


def width(x):
    a,b = bounds(x)
    return b-a


def inspect(c):
    kind,op = c["type"],c["op"]
    if kind=="energy.moment":
        assert Q(c["remainder"])==width(c["moment"])
    if "error" in c:
        x = c.get("value")
        if kind=="energy.literal_window":
            # A common conservative bound also covers the unrequested channel.
            need = max(width(c[k]) for k in ("positive","full") if k in c)
            assert Q(c["error"])>=need
        elif kind=="transform.apply" and op in ("fourier","differentiate"):
            assert Q(c["error"])==max(map(width,x))
        elif kind=="green.quotient" and op=="split":
            if c["local"]=="Lambda":
                assert c["error"]=="0"
            else:
                (a,b),(j,k),(u,v) = [bounds(c[key]) for key in ("local","short","long")]
                lo,hi = a-k-v,b-j-u
                assert lo<=0<=hi and Q(c["error"])==hi-lo
        elif kind=="green.quotient" and op=="project":
            assert c["error"]=="0" and width(c["upper"])==0
        else:
            assert Q(c["error"])==width(x["offset"] if type(x) is dict else x)
    if kind=="contour.perron" and op=="shift" and c["errors"] is not None:
        assert Q(c["total"])==sum(map(Q,c["errors"].values()))
    if kind=="spectral.flow" and op=="bracket":
        assert c["unique"] is None
        if c["conditions"]:
            assert c["existence"] is None and c["assessment"]=="unresolved"
        else:
            assert c["existence"] is True and c["assessment"]=="exact"
    if kind=="transform.apply" and op=="shift" and "poles" in c:
        poles = list(map(Q,c["poles"]))
        assert poles==sorted(set(poles)) and len(poles)==len(c["pole_orders"])
        assert all(type(k) is int and 1<=k<=33 for k in c["pole_orders"])
    if kind=="witness.synchronize" and op in ("finite","progression"):
        assert c["found"] is (c["hit"] is not None)
        assert op=="finite" or c["found"]


def applications(node):
    """Include nested and shared roles, even when a top-level target misses."""
    if type(node) is dict:
        if node.get("format")=="encabulator/solver-evidence-v1":
            out = node["result"]
            if out["route"].startswith("calc_"):
                inspect(out["conclusion"])
            return
        for value in node.values():
            applications(value)
    elif type(node) is list:
        for value in node:
            applications(value)



def discovery():
    """Use the installed MCP resource and require a matching source catalogue."""
    import json
    from pathlib import Path
    from encabulator_mcp import solver
    from jsonschema import Draft202012Validator

    registered = json.loads((Path(__file__).resolve().parents[1]/"data/calculus.json").read_bytes())["operations"]
    validators = {}
    for kind,rule in registered.items():
        catalogue = solver.describe(kind)
        assert catalogue["schema"]==rule["schema"] and catalogue["variants"]==rule["variants"],kind
        Draft202012Validator.check_schema(catalogue["schema"])
        validators[kind] = Draft202012Validator(catalogue["schema"])

    def validate(obj):
        if type(obj) is dict:
            if obj.get("format")=="encabulator/solver-goal-v1" and obj.get("kind") in validators:
                validators[obj["kind"]].validate(obj)
                return 1
            return sum(map(validate,obj.values()))
        if type(obj) is list:
            return sum(map(validate,obj))
        return 0
    return validate
