"""Try a checked sector split before direct inertia on the same matrix pencil."""

import sectors
import spectral


def propose(goal, *, attempts=None):
    # Validate the original pencil and metric outside the retry boundary.
    direct, pencil, factor = sectors._prepared(goal, "spectral-auto")
    if attempts is None:
        attempts = []
    if len(pencil[2]) <= sectors.MAX_COEFFICIENT_MAPS:
        try:
            block = sectors._block_goal(goal, pencil[2], factor)
            try:
                proof = sectors._propose(goal, pencil, block)
            except sectors.SectorSearchOpen as error:
                attempts.append({"route": "sectors", "status": "open", "reason": str(error)})
            else:
                sectors._verify(goal, proof, pencil, block)
                attempts.append({"route": "sectors", "status": "established"})
                return {"source": spectral._source(goal), "route": "sectors", "proof": proof}
        except spectral.RationalWidthLimit as error:
            attempts.append({"route": "sectors", **error.report()})
    try:
        proof = spectral._propose_inertia(direct, *pencil)
        spectral._verify_inertia(direct, proof, *pencil)
    except spectral.RationalWidthLimit as error:
        attempts.append({"route": "direct", **error.report()})
        error.attempts = attempts
        raise
    attempts.append({"route": "direct", "status": "established"})
    return {"source": spectral._source(goal), "route": "direct", "proof": proof}


def verify(goal, cert):
    direct, pencil, factor = sectors._prepared(goal, "spectral-auto")
    spectral._fields(cert, ("source", "route", "proof"))
    spectral._require(cert["source"] == spectral._source(goal), "routed source mismatch")
    route = cert["route"]
    spectral._require(type(route) is str and route in ("sectors", "direct"), "unknown spectral route")
    proof = cert["proof"]
    if route == "sectors":
        result = sectors._verify(goal, proof, pencil, sectors._block_goal(goal, pencil[2], factor))
    else:
        result = {"status": "established", "scope": "original inertia by direct replay",
                  "profile": spectral._verify_inertia(direct, proof, *pencil)}
    return dict(result, route=route, exceptional_isolators=proof["boxes"])


def restrict_checked_inertia(kind, cert, profile, parent_interval, requested):
    """Restrict an already verified direct, sector or routed inertia certificate."""
    if kind == "spectral-auto":
        kind = "spectral-sectors" if cert["route"] == "sectors" else "spectral-inertia"
        cert = cert["proof"]
    proofs = cert["blocks"].values() if kind == "spectral-sectors" else (cert,)
    # Constant congruence preserves rank. The sum of sector ranks drops
    # exactly at the union of sector rank-factor zero sets, even when
    # sectors are repeated or share roots.
    factors = [tuple(spectral.Q(x) for x in p["charpoly"][p["result"]["genericRank"]])
               for p in proofs]
    return spectral._restricted_strata(profile, cert["boxes"], parent_interval, requested, factors)


def samples():
    return [
        dict(sectors.samples()[0], kind="spectral-auto"),
        {"kind": "spectral-auto", "interval": ["-1", "1"],
         "metric": [["1", "0"], ["0", "1"]],
         "coefficients": [[["1", "0"], ["0", "-2"]],
                          [["0", "1"], ["1", "0"]]]},
    ]
