"""Machine-readable strategy contracts shared by search and exports."""
import json


def contract(domain, successor, relation, preserves, guards, fails, replay, authorities):
    return {"input_goal_types": list(domain), "output": successor, "relation": relation,
            "preserves": preserves, "hypotheses": guards, "failure": fails,
            "admission": replay, "authorities": authorities,
            "arithmetic": "exact rational with explicit work and width caps"}


POLY_SOURCE = "https://doi.org/10.1093/bioinformatics/btab010"
BLOCK_SOURCE = "https://doi.org/10.1137/090779966"
DISP_SOURCE = "https://doi.org/10.1137/16M1062855"
INHERITED = "v2:ctr:P20B-EXACT-SYSTEM"
LINEAR = "linear_solve"
BLOCK = "block_decomposition"
TANGENT = "tangent_observable"

POLY = contract(("polynomial",), "minimal linear polynomial quotient", "exact output factorization",
                "all declared linear outputs and polynomial vector field on the quotient",
                "finite sparse polynomial field over Q, full row rank, Jacobian closure",
                "cap or shape refusal is open", "polynomial_lump", [POLY_SOURCE])
PROJECTOR = contract((BLOCK,), "metric reducing sectors or certified one-block obstruction",
                     "invertible similarity with metric congruence",
                     "all operators in the original metric",
                     "Q, SPD metric, exact commuting complement",
                     "commutant search cap proves no impossibility", "block_projector", [BLOCK_SOURCE])
TANGENT_DIRECT = contract((TANGENT,), "affine observation disposition",
                          "equality to original target row",
                          "specified ordered product at the supplied anchors",
                          "exact polynomial derivatives; one consistent point for forced or ambiguity",
                          "arithmetic refusal remains open", "tangent_direct", [INHERITED])
STRUCTURED = contract((LINEAR,), "unique solution", "invertible coordinate representation",
                      "same full matrix and right-hand side",
                      "checked displacement generators and family-specific uniqueness",
                      "shape false or leading pivot failure leaves other routes open",
                      "structured", [DISP_SOURCE, INHERITED])
RULES = {
    "inherited_exact": contract(("quotient", "observable"), "original companion certificate",
                                "exact original statement", "rational observable or invariant span",
                                "original companion wire and bounds", "inherited cap",
                                "inherited_exact", ["v2:ctr:S08-COMPLETE-KRYLOV-SPAN",
                                                    "v2:ctr:X08-MINIMUM-NORM-RECOVERY"]),
    "projected_gradient_lump": POLY,
    "coefficient_matrix_lump": POLY,
    "jacobian_product": contract(("polynomial_blocks",), "independent product field or exact obstruction",
                                 "invertible change of variables",
                                 "all derivatives, not a local linearization",
                                 "commuting selected coefficient matrices plus all full-field quotient identities",
                                 "one unresolved sector cannot establish absence of split",
                                 "polynomial_product", [POLY_SOURCE, BLOCK_SOURCE]),
    "coordinate_sectors": PROJECTOR,
    "metric_commutant": PROJECTOR,
    "ambient_tangent": TANGENT_DIRECT,
    "cached_tangent": TANGENT_DIRECT,
    "lump_then_differentiate": contract((TANGENT,), "affine observation disposition",
                                       "quotient factorization and chain rule",
                                       "original ordered tangent row and affine information",
                                       "reviewed polynomial quotient, derivative at transformed anchor",
                                       "full-dimensional quotient may be a valid but disadvantageous chart",
                                       "tangent_quotient", [POLY_SOURCE, INHERITED]),
    "reuse_quotient": contract((TANGENT,), "affine observation disposition",
                               "replayed quotient with a new output factorization",
                               "original target with new anchors, word and measurements",
                               "same exact polynomial field; new output in verified row space",
                               "changed field, forged proof or unspanned target rejects reuse",
                               "tangent_quotient", [POLY_SOURCE, INHERITED]),
    "fraction_free": contract((LINEAR,), "unique solution", "original exact system",
                              "rational solution and uniqueness", "row pivot, clearing denominators",
                              "rank or capacity refusal leaves exact elimination open",
                              "fraction_free", [INHERITED]),
    "exact_elimination": contract((LINEAR,), "linear affine disposition", "original exact system",
                                  "existence and uniqueness, ambiguity or inconsistency",
                                  "exact rational field and original observations",
                                  "work or width cap", "dense", [INHERITED]),
    "shift_toeplitz": STRUCTURED,
    "shift_hankel": STRUCTURED,
    "reciprocal_rank": STRUCTURED,
    "permuted_shift": STRUCTURED,
    "sector_solves": contract((LINEAR,), "unique original solve", "invertible similarity then lifting",
                              "every original equation and uniqueness",
                              "verified direct sum and independently solved children",
                              "nonunique sector, invalid lift or work cap",
                              "block_solve", [BLOCK_SOURCE, INHERITED]),
}

# A route's estimate is instance-dependent and supplied by the bounded search.
# The static rule registry sets admissible source types and the bridge semantics.
RULES["shift_toeplitz"] = {**STRUCTURED, "chart": "Toeplitz shift", "execution_cost": "quadratic recurrence"}
RULES["shift_hankel"] = {**STRUCTURED, "chart": "Hankel reversal then Toeplitz",
                        "execution_cost": "quadratic recurrence"}
RULES["reciprocal_rank"] = {**STRUCTURED, "chart": "scaled Cauchy with separately distinct nodes",
                           "execution_cost": "quadratic rational interpolation and residues"}
RULES["permuted_shift"] = {**STRUCTURED, "chart": "row and column permutations then Toeplitz",
                           "inverse": "replay both recorded permutations",
                           "execution_cost": "quadratic recurrence after candidate path search"}
RULES["commutant_sector_solves"] = {
    **RULES["sector_solves"], "chart": "dense metric commutant with a verified direct sum",
    "guards": "cheap-first automatic mode attempts this after displacement when auxiliary maps are present"}


FILTER = "positiveRealHingeV1"
WORDS = "orderedWordSumV1"

for name, requirement in (
        ("filter_dictionary", "a normalized filter from the coordinate dictionary"),
        ("filter_active", "rational intersections of active hinge rows in the l1 ball")):
    RULES[name] = contract((FILTER,), "exact global positive-real hinge optimum",
                           "upper cost equals the common Toeplitz lower bound",
                           "one polynomial, one permitted sign, original row order",
                           requirement, "incomplete sign coverage or a gap leaves the optimum open",
                           "filter_optimum", ["Fejér–Riesz factorization", "positive-part box duality"])

for name, requirement in (("ordered_words", "bounded ordered Cartesian product"),
                          ("grouped_words", "commuting letters, identical masks and class-symmetric weights")):
    RULES[name] = contract((WORDS,), "exact weighted word sum", "linear action on a column vector",
                           "all slot masks, multiplicities and original weights", requirement,
                           "failed grouping leaves the ordered route available", name,
                           ["multinomial expansion"])
RULES["slot_sum_words"] = contract(
    (WORDS,), "exact weighted word sum", "distribute each slot action over the previous sum",
    "all slot masks, selected operators, order and prefix vectors",
    "unit weights or one rational factor per slot choice",
    "flat word weights require a separate ordered or grouped proof",
    "slot_sum_words", ["distributivity of linear maps over finite sums"])
RULES["state_sum_words"] = contract(
    (WORDS,), "exact weighted word sum", "propagate a vector per hidden state",
    "all slot masks, ordered letters, transitions and intermediate states",
    "rational transitions with matching adjacent widths and unit end widths",
    "inconsistent dimensions or any unmatched state invalidate the proof",
    "state_sum_words", ["finite weighted automaton", "distributivity of linear maps"])
RULES["stream_sum_words"] = contract(
    (WORDS,), "exact weighted word sum", "combine prefix vectors by suffix, then apply suffix actions",
    "every ordered word and its exact original weight",
    "complete canonical lexicographic stream with matching length, count and digest",
    "a missing or altered weight invalidates the proof, exhausted budgets leave the goal open",
    "stream_sum_words", ["finite sum interchange", "linearity of the suffix action"])
RULES["research_replay"] = contract((FILTER, WORDS), "freshly admitted result", "same typed subject",
    "original problem, checker version, conventions and policy", "exact retained record",
    "stale evidence declines this route", "original_leaf", ["independent leaf replay"])


if __name__ == "__main__":
    print(json.dumps({"format": "encabulator/strategy-contracts/1", "rules": RULES},
                     indent=2, sort_keys=True))
