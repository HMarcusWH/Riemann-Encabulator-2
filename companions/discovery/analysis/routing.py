"""Try a checked sector split before direct inertia on the same matrix pencil."""

import sectors
import spectral


def _goals(goal):
    spectral._fields(goal, ("kind", "interval", "metric", "coefficients"))
    spectral._require(goal["kind"] == "spectral-auto", "wrong routed spectral goal")
    direct = {"kind": "spectral-inertia", "interval": goal["interval"],
              "coefficients": goal["coefficients"]}
    _, _, coefficients = spectral._pencil(direct)
    metric = spectral._square(goal["metric"], len(coefficients[0]))
    sectors._inverse(metric)
    return {"sectors": dict(direct, kind="spectral-sectors", metric=goal["metric"]),
            "direct": direct}


def propose(goal):
    routes = _goals(goal)
    if len(goal["coefficients"]) <= sectors.MAX_COEFFICIENT_MAPS:
        try:
            proof = sectors.propose(routes["sectors"])
        except sectors.SectorSearchOpen:
            pass
        else:
            sectors.verify(routes["sectors"], proof)
            return {"source": spectral._source(goal), "route": "sectors", "proof": proof}
    proof = spectral.propose(routes["direct"])
    spectral.verify(routes["direct"], proof)
    return {"source": spectral._source(goal), "route": "direct", "proof": proof}


def verify(goal, cert):
    routes = _goals(goal)
    spectral._fields(cert, ("source", "route", "proof"))
    spectral._require(cert["source"] == spectral._source(goal), "routed source mismatch")
    route = cert["route"]
    spectral._require(type(route) is str and route in routes, "unknown spectral route")
    proof = cert["proof"]
    if route == "sectors":
        result = sectors.verify(routes[route], proof)
    else:
        result = {"status": "established", "scope": "original inertia by direct replay",
                  "profile": spectral.verify(routes[route], proof)}
    return dict(result, route=route, exceptional_isolators=proof["boxes"])


def samples():
    return [
        dict(sectors.samples()[0], kind="spectral-auto"),
        {"kind": "spectral-auto", "interval": ["-1", "1"],
         "metric": [["1", "0"], ["0", "1"]],
         "coefficients": [[["1", "0"], ["0", "-2"]],
                          [["0", "1"], ["1", "0"]]]},
    ]
