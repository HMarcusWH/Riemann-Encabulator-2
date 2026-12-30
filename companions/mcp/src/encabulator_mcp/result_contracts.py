"""Machine-readable return types for the general MCP surface.

Construct contracts from the public operation branches, never from examples.
Preserve refusals, negative verdicts, unproved conjectures and missing optional
details as distinct outcomes. Mathematical checking still belongs to replay.
"""

TEXT = {"type": "string"}
INT = {"type": "integer"}
NAT = {"type": "integer", "minimum": 0}
BOOL = {"type": "boolean"}
OBJ = {"type": "object"}
ARR = {"type": "array"}
YES = {"const": True}
NO = {"const": False}
NULL = {"type": "null"}
HEX = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
Q = {"type": "string", "pattern": "^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$"}
Z = {"type": "string", "pattern": "^-?(0|[1-9][0-9]*)$"}


def array(element, **limits):
    return {"type": "array", "items": element, **limits}


def choice(*shapes):
    return {"anyOf": list(shapes)}


def variants(*names):
    return {"enum": list(names)}


def fixed(value):
    return {"const": value}


def record(optional=None, **fields):
    """Fixed wire record with explicit optional fields."""
    assert fields and not fields.keys() & (optional or {}).keys()
    return {"type": "object", "required": sorted(fields),
            "properties": {**fields, **(optional or {})}, "additionalProperties": False}


def status(name, optional=None, **fields):
    return record(optional, status=fixed(name), **fields)


def checked(optional=None, **fields):
    return record(optional, verified=YES, **fields)


NATS = array(NAT)
QS = array(Q)
ZS = array(Z)
STRINGS = array(TEXT)
MATRIX = array(QS)
PAIR = array(Q, minItems=2, maxItems=2)
INERTIA = dict(positive=NAT, negative=NAT, zero=NAT)
GRAM = record(aa=Q, ab=Q, bb=Q)
REJECTED = record(verified=NO)
NEGATIVE = record(verified=NO, reason=TEXT)
RANK = dict(rank=NAT, pivots=NATS)
WITNESS = dict(witness=QS, energy=Q)
RECIPE = dict(path=TEXT, recipe=TEXT, section=TEXT, task=TEXT)
SCHEMAS = {
    "exact_arithmetic": record(value=Q),
    "exact_interval": record(interval=choice(PAIR, {"type": "array", "maxItems": 0})),
    "exact_polynomial": choice(record(value=Q), record(coefficients=QS), record(quotient=QS, remainder=QS)),
    "exact_matrix": choice(
        record(value=Q), record(matrix=MATRIX), record(**INERTIA), record(**RANK),
        record(kind=fixed("singular"), **RANK), record(kind=fixed("invertible"), matrix=MATRIX, **RANK),
        record(kind=fixed("unique"), solution=QS, **RANK),
        record(kind=fixed("nonunique"), solution=QS, direction=QS, **RANK),
        record(kind=fixed("ambiguous"), point=QS, direction=QS, **RANK),
        record(kind=fixed("inconsistent"), left=QS, **RANK),
        record(kind=fixed("forced"), point=QS, value=Q, **{"lambda": QS}, **RANK)),
    "threshold_determinant": record(value=variants(0, 1), size=NAT),
    "signed_mobius_sums": record(scale=Q, sums=array(INT)),
    "core_atoms": checked(atoms=array(PAIR), negative=Q, positive=Q, variation=Q),
    "core_characteristic": checked(coefficients=QS),
    "core_cookbook": choice(record(recipes=array(record(**RECIPE))),
                            record(expected=TEXT, source=TEXT, stdout=TEXT, verified=BOOL, **RECIPE)),
    "core_dirichlet": choice(checked(inverse=QS), record(convolution=QS)),
    "core_eigenvalue": record(iterations=NAT, lower=Q, upper=Q, tie=choice(NATS, NULL)),
    "core_gram": checked(determinant=Q, direction=QS, energy=Q, gram=GRAM, strict_negative=BOOL),
    "core_hermite": checked(coefficients=QS, determinant=Q),
    "core_hyperbola": checked(cutoff=NAT, e=Q, mu=array(INT), t=Q, u=Q),
    "core_inertia": checked(block_diagonal=MATRIX, lower=MATRIX, permutation=NATS, **INERTIA),
    "core_integral": record(integral=Q),
    "core_jensen": record(budget=Q, first_moment=Q, mass=Q, power_moment=Q, value=Q, verified=BOOL),
    "core_kernel_energy": choice(record(energy=Q), record(energy=Q, error_budget=Q, verified=BOOL)),
    "core_laguerre": checked(coefficients=QS, scaled_norm_squared=Q),
    "core_laplace": checked(determinant=Q, gram=MATRIX),
    "core_laurent": record(coefficients=QS, exact=BOOL, known_below=choice(INT, NULL), lower=INT),
    "core_linear": checked({"solution": QS, "obstruction": QS}, rank=NAT, kernel=MATRIX,
                           certificate=record(row_indices=NATS, column_indices=NATS, coefficients=QS)),
    "core_moment_jet": record(order=NAT, ordinary=Q, taylor=Q),
    "core_moments": checked(moments=QS, projected=QS, projected_moments=QS),
    "core_pick": checked(gram=MATRIX),
    "core_polynomial": choice(record(coefficients=QS, degree=NAT), record(value=Q, derivative=Q, degree=NAT)),
    "core_rank_check": choice(checked(rank=NAT), NEGATIVE),
    "core_residual": choice(checked(after=Q, before=Q, descent=Q, residual=QS, stationary=BOOL, step=Q), NEGATIVE),
    "core_schur": choice(
        checked(WITNESS, case=fixed("regular"), range_coordinates=QS, rank=NAT, response=QS, scalar=Q),
        checked(case=fixed("resonant"), obstruction=QS, rank=NAT, **WITNESS)),
    "core_shift": choice(checked(core_inertia=record(**INERTIA), leakage_squared=Q),
                         record({"leakage_squared": Q, "core_inertia": record(**INERTIA)}, verified=NO, reason=TEXT)),
    "core_sparse_frequency": record(duplicate=choice(NATS, NULL), product=array(array(INT))),
    "core_tree": checked(indices=NATS, kind=variants("cover", "high_path"), value=Q),
    "core_weighted_gram": checked(determinant=Q, energy=Q, gram=GRAM, ordered_minors=Q),
    "core_witness_check": record(verified=BOOL),
}

COMPLEX_MATRIX = array(array(PAIR))
SOLVED = status("solved", solution=array(PAIR), verified=YES)
INCOMPATIBLE = status("incompatible", witness=array(PAIR), verified=YES)
INCONCLUSIVE = status("inconclusive")
SCHEMAS.update({
    "arbitrary_arithmetic": choice(record(value=choice(Q, variants(-1, 0, 1)), remaining_work=NAT),
                                   record(quotient=Z, remainder=Z, remaining_work=NAT)),
    "arbitrary_ratio": choice(status("candidate", numerator=QS, denominator=QS, next=Q, remaining_work=NAT),
                              status("no_match", remaining_work=NAT)),
    "complex_arithmetic": record(value=choice(Q, PAIR)),
    "complex_gram": checked(adjoint=COMPLEX_MATRIX, gram=COMPLEX_MATRIX, gram_realification=MATRIX),
    "complex_inertia": checked(realification=MATRIX, **INERTIA),
    "complex_laplace": checked(determinant=Q, gram=COMPLEX_MATRIX),
    "complex_pick": checked(gram=COMPLEX_MATRIX, realification=MATRIX, **INERTIA),
    "complex_poles": checked(coefficients=ARR, grouped=array(OBJ)),
    "complex_solve": choice(SOLVED, INCOMPATIBLE,
                            status("checked", results=array(choice(SOLVED, INCOMPATIBLE)), verified=YES)),
    "finite_mobius": record(cells=ARR, payload_bytes=NAT, sieve_length=NAT, work_bound=NAT),
    "finite_sphere": checked(cardinality=Z, digits=NATS, lower_bound=Z, member=Z, squared_norm=NAT,
                             table_entries=NAT, transition_checks=NAT),
    "finite_threshold": record(determinant=INT),
    "lattice_hermite": choice(checked(certificate=OBJ, rank=NAT), REJECTED),
    "lattice_homology": choice(checked(boundary_rank=NAT, certificate=OBJ, cycle_rank=NAT,
                                       free_rank=NAT, torsion=ZS), REJECTED),
    "lattice_module": record({"primitive": choice(ZS, NULL)}, columns=array(ZS), indices=ZS, row_soundness=YES),
    "lattice_smith": choice(checked({"solve": choice(
        status("solved", {"smith_coordinates": array(record(residue=Z, step=Z, count=Z))}, solution=ZS, verified=YES),
        status("incompatible", row=NAT, transformed_rhs=Z, divisor=Z, witness=ZS, verified=YES))},
        certificate=OBJ, kernel_basis=ARR, rank=NAT), REJECTED),
    "multivariate_polynomial": record(coefficients=QS, degree=NAT, exponents=array(NATS), partials=array(OBJ), value=Q),
    "multivariate_residue": record(coefficients=ZS, modulus=Z),
    "multivariate_roots": choice(checked(degree=NAT, quotient=ZS, total_multiplicity=NAT), REJECTED),
    "multivariate_weight": record(modulus=Z, weight=Z),
    "validated_dynamics": record({"trajectory_verified": BOOL}, image=array(PAIR), invariant=BOOL,
                                 lipschitz=choice(Q, NULL)),
    "validated_integral": record(mass=Q, right_tail=PAIR, window=PAIR),
    "validated_interval": record(enclosure=PAIR),
    "validated_positive_definite": choice(status("certified", squared_error_bound=Q), INCONCLUSIVE),
    "validated_rectangle": choice(status("enclosed", enclosure=choice(PAIR, array(PAIR))), INCONCLUSIVE),
    "validated_system": choice(status("enclosed", contraction=Q, coordinates=array(PAIR), radius=Q, residual=Q),
                               INCONCLUSIVE),
})

DETAIL = dict(certificate=OBJ, certificate_omitted=TEXT)
BASIC = dict(checked=YES, verified=YES, replay=OBJ, certificate_sha256=HEX)
LINEAR_DELIVERY = variants("summary", "inline", "omitted", "none")
LINEAR_KIND = variants("rank", "kernel", "solve", "smith", "lll", "gap", "exactness", "reduce",
                       "affine_support", "block_quotient", "support", "exclusion", "lp")


def linear(kind, optional=None, **fields):
    return record({**DETAIL, **(optional or {})}, kind=fixed(kind), work=NAT, **BASIC, **fields)


def evidence(statuses, optional=None, *, include_bytes=True, **fields):
    size = {"evidence_bytes": NAT} if include_bytes else {}
    return checked({"evidence": OBJ, "evidence_omitted": TEXT, **(optional or {})}, status=variants(*statuses),
                   replay=OBJ, evidence_sha256=HEX, problem_sha256=HEX, **size, **fields)


CONTINUATION = choice(
    status("not_needed"), status("open", reason=TEXT),
    record({"evidence": OBJ, "evidence_omitted": TEXT}, status=variants("optimal", "feasible"), replay=OBJ,
           through_cost=NAT, evidence_sha256=HEX))
AFFINE = dict(field=fixed("Q"), matrix_sha256=HEX, rhs_sha256=HEX, charged_columns_sha256=HEX,
              delivery=LINEAR_DELIVERY)
CLASS = choice(status("open", reason=TEXT), status("not_requested"), status("no_nonzero_class"),
               status("optimal", {"is_zero_class": BOOL}, objective=NAT, lower_bound=NAT,
                      support=NAT, charged_support=NAT, active_blocks=NAT))
BLOCK = dict(scope=fixed("original_slots_mod_supplied_moves"), blocks=NAT, checks=STRINGS, field=fixed("Q"),
             fixed_class=CLASS, nonzero_class=CLASS, delivery=LINEAR_DELIVERY)
SCHEMAS.update({
    "linear_check": record({"checker": fixed("python"), "continuation": record(replay=OBJ, evidence_sha256=HEX)},
                           kind=LINEAR_KIND, **BASIC),
    "linear_gap": linear("gap", {"inherited": NAT, "new": NAT}, J_sha256=HEX, S_sha256=HEX,
                         gap=NAT, kernel_J=NAT, rank_J=NAT, rank_S=NAT),
    "linear_lll": linear("lll", basis_sha256=HEX, delta=Q, first=ZS, vectors=NAT),
    "linear_reduce": linear("reduce", S_sha256=HEX, T_sha256=HEX, factorizations=NAT, field=fixed("Q"),
                            individually_obstructed=NAT, reducible_targets=NATS, relations=NAT,
                            representatives=NATS, residual_dimension=NAT, route=TEXT, rows=NAT, targets=NAT),
    "linear_smith": linear("smith", invariant_counts={"type": "object", "additionalProperties": NAT},
                           matrix_sha256=HEX, rank=NAT, torsion=ZS),
    "linear_solve": linear("solve", matrix_sha256=HEX, rhs_sha256=HEX, verdict=variants("solution", "inconsistent")),
    "linear_conflict": evidence(("consistent", "conflict_found", "inclusion_minimal"),
                                work=NAT, scope=fixed("exact rational equations; rows as labelled")),
    "linear_affine_support": choice(
        linear("affine_support", {"continuation": CONTINUATION}, status=fixed("optimal"), method=TEXT,
               objective=NAT, support_size=NAT, lower_bound=NAT, **AFFINE),
        linear("affine_support", {"continuation": CONTINUATION}, status=fixed("feasible"), reason=TEXT,
               objective=NAT, support_size=NAT, **AFFINE),
        linear("affine_support", {"continuation": CONTINUATION}, status=fixed("inconsistent"), **AFFINE)),
    "linear_block_quotient": choice(
        linear("block_quotient", status=fixed("certified"), J_sha256=HEX, S_sha256=HEX, blocks_sha256=HEX,
               charged_columns_sha256=HEX, gap=NAT, rank_J=NAT, rank_S=NAT, rank_W=NAT,
               representative_sha256=choice(HEX, NULL), slots=NAT, **BLOCK),
        status("not_applicable", {**DETAIL, "certificate_sha256": HEX, "ordinary_gap": OBJ},
               kind=fixed("block_quotient"), reason=TEXT, rank_J=choice(NAT, NULL), rank_S=choice(NAT, NULL),
               gap=choice(NAT, NULL), rank_W=NULL, certificate_kind=choice(fixed("gap"), NULL),
               checked=YES, verified=YES, **BLOCK)),
})
for _kind in ("rank", "kernel"):
    SCHEMAS["linear_" + _kind] = linear(_kind, {"minor_prime": choice(NAT, NULL)}, matrix_sha256=HEX,
                                        field={"type": "string", "pattern": "^(Q|F_[0-9]+)$"},
                                        kernel_dimension=NAT, rank=NAT)

GIVEN = fixed("given_initial_state")
ALL = fixed("all_initial_states")
BANK = dict(count=NAT, laws={"type": "object", "additionalProperties": ZS}, scope=fixed("given_initial_states"),
            snapshot={"type": "string", "pattern": "^([a-f0-9]{2})+$"}, sources=STRINGS)
TRANSFER = dict(powers=NATS, residual=ZS, factor=ZS)
QUERY = choice(
    status("conditional", operation=fixed("trace-rank"), rank_lower=Z),
    status("conditional", operation=fixed("psd-budget"), sufficient=YES),
    status("inconclusive", operation=fixed("psd-budget"), sufficient=NO),
    status("decided", operation=fixed("signed-comb"), feasible=BOOL),
    status("decided", operation=fixed("hidden-rank"), minimum_rank=Z),
    status("infeasible", operation=fixed("hidden-rank"), minimum_rank=NULL),
    record(status=variants("invalid-input", "arithmetic-limit"),
           operation=variants("trace-rank", "psd-budget", "signed-comb", "hidden-rank")))
OPEN = status("open", reason=TEXT)
REJECT = status("rejected", reason=TEXT)
LAW = dict(coefficients=QS, order=NAT)
RECURRENCE = choice(
    OPEN, status("verified", {"seed": QS, "seed_omitted": TEXT}, scope=GIVEN, minimal=BOOL, equalities_checked=NAT, **LAW),
    status("verified", scope=ALL, minimal=BOOL, equalities_checked=NAT, **LAW),
    status("rejected", scope=ALL, state_coordinate=NAT, **LAW),
    status("rejected", scope=GIVEN, residual_index=NAT, **LAW))
STRATEGY = choice(OPEN, REJECT, status("accepted", subject=OBJ, result=OBJ, metrics=OBJ))
SCHEMAS.update({
    "native_analytic_batch": record(results=array(QUERY, minItems=1, maxItems=128)),
    "native_conjecture": choice(status("open", {"route": variants("support", "hankel")}, scope=fixed("samples")),
                                status("proposed", {"stored_index": NAT}, scope=fixed("samples"), taps=ZS,
                                       route=variants("support", "hankel", "bounded", "fallback", "stored"))),
    "native_filter": record({"residual": ZS, "product": ZS}, powers=NATS),
    "native_law_bank": choice(status("verified", **BANK), status("rejected", source=TEXT)),
    "native_observable": choice(status("verified", {"basis": array(ZS), "terms": ZS}, scope=ALL, order=NAT, taps=ZS),
                                status("rejected", scope=ALL)),
    "native_recurrence_study": status("verified", alterations_rejected=NAT, generation=TEXT, sha256=HEX,
                                      models=OBJ, terms=OBJ, wide_sources=STRINGS, **BANK),
    "native_transfer": choice(status("open", TRANSFER, scope=GIVEN),
                              record(TRANSFER, status=variants("verified", "rejected"), scope=GIVEN, taps=ZS, minimal=BOOL)),
    "law_min_support": evidence(("optimal", "best_known", "excluded_through", "open"), {"orbit_check": OBJ}),
    "historical_capability": record({"reason": choice(TEXT, NULL)}, prediction=OBJ, generation=NAT, arm=TEXT,
                                    held_out=choice(TEXT, NULL), certificate=choice(OBJ, NULL), verified=BOOL,
                                    status=variants("verified", "open", "miss", "proposed", "rejected"), taps=ZS),
    "check_recurrence": RECURRENCE, "discover_recurrence": RECURRENCE,
    "fit_recurrence": choice(OPEN, status("proposed", scope=fixed("sample_only"), seed=QS,
                                          equalities_checked=NAT, **LAW)),
    "forecast_recurrence": choice(OPEN, status("conditional", scope=fixed("supplied_law_and_seed"), terms=QS)),
    "distinguish_models": evidence(("single_survivor", "no_survivor", "indistinguishable_on_menu",
                                    "open", "optimal", "best_known"), include_bytes=False),
    "solve_strategy": choice(OPEN, status("verified", {"portable_proof": OBJ}, evidence=OBJ, result=OBJ)),
    "check_strategy": STRATEGY, "replay_strategy": STRATEGY,
})

ANALYSIS_FAILURE = status("open", {"capacity": record(kind=fixed("rational-width"), stage=TEXT,
                                                     limit_bits=NAT, observed_bits=NAT),
                                   "attempts": choice(OBJ, ARR)}, reason=TEXT)
ANALYSIS = dict(status=variants("established", "conditional"), target=HEX,
                unique_goals=NAT, requested_goals=NAT, results=array(OBJ))
PRODUCE = choice(record(**ANALYSIS, goal=OBJ, evidence=OBJ), ANALYSIS_FAILURE)
GRAPH = dict(status=variants("established", "conditional"), rule=TEXT, subject=OBJ, conclusion=OBJ,
             unresolved=ARR, claim_sha256=HEX)
QUOTIENT = dict(kind=variants("forced", "ambiguous", "inconsistent", "quotient"), problem_sha256=HEX)
SEARCH = dict(policy=TEXT, metrics=OBJ, attempts=array(OBJ))
PSD = choice(status("conditional", id=TEXT, sufficient=YES, margin=Q),
             status("inconclusive", id=TEXT, sufficient=NO, margin=Q),
             status("invalid_input", id=TEXT, error=TEXT))
SUM = dict(center=Q, rounding=Q, bias=Q, finite=PAIR)
SCHEMAS.update({
    "affine_matrix_bound": evidence(("positive", "negative", "open"), assumptions=ARR),
    "analytical_examples": record(goals=array(OBJ)),
    "eigenvalue_bracket": status("established", certificate=OBJ, lower_exclusive=Q, upper_exclusive=Q,
                                 midpoint_error_row_sum=Q, dimension=NAT, metric=TEXT, rayleigh_upper=Q),
    "gaussian_weights": record(weights=QS, radii=QS),
    "hidden_rank": PRODUCE, "prove_analysis": PRODUCE, "signed_comb": PRODUCE, "trace_rank": PRODUCE,
    "verify_analysis": record(**ANALYSIS),
    "psd_budget": choice(status("conditional", sufficient=YES, margin=Q, premise=TEXT),
                          status("inconclusive", sufficient=NO, margin=Q, premise=TEXT)),
    "psd_budget_batch": record(results=array(PSD), premise=TEXT,
                               counts=record(conditional=NAT, inconclusive=NAT, invalid_input=NAT)),
    "signed_sum": choice(status("finite", **SUM),
                         status("conditional", **SUM, assumed_tail=Q, conditional_total=PAIR)),
    "trace_rank_bound": status("conditional", rank_lower=NAT, score=Q, premise=TEXT),
    "analysis_graph_batch": choice(ANALYSIS_FAILURE,
                                   record(results=array(record(**GRAPH)), source_rebuilds=NAT),
                                   record(results=array(record(**GRAPH)), source_rebuilds=NAT,
                                          cache_replayed=NAT, shared_proposals=NAT, proofs=array(OBJ))),
    "compose_analysis": choice(ANALYSIS_FAILURE, record(**GRAPH, graph=OBJ, evidence=OBJ)),
    "check_analysis_graph": record({"scope": OBJ, "portable_child": record(proof=OBJ, goal=OBJ, replay=OBJ)}, **GRAPH),
    "positive_real_filter": choice(ANALYSIS_FAILURE, record(**ANALYSIS, evidence=OBJ, attempts=OBJ,
                                                            portable=OBJ, portable_replay=OBJ)),
    "check_quotient": choice(OPEN, REJECT, status("accepted", {"route": status("accepted", **QUOTIENT)}, **QUOTIENT)),
    "discover_quotient": choice(OPEN, status("accepted", {"route_evidence": OBJ}, evidence=OBJ, work=NAT,
                                             peak_bits=NAT, **QUOTIENT)),
    "search_strategy": choice(status("verified", {"knowledge": OBJ}, result=OBJ, evidence=OBJ, **SEARCH),
                              record({"budget_estimate": OBJ}, status=variants("open", "unsupported", "rejected"),
                                     reason=TEXT, **SEARCH)),
})

ALGEBRA = dict(variables=STRINGS, proposer=TEXT, checked=STRINGS)
SPECIALIZATIONS = array(record(variable=TEXT, point={"type": "object", "additionalProperties": INT}))


def _factorization(squarefree):
    key = "squarefree" if squarefree else "irreducible"
    fields = dict(factor=TEXT, exponent={"type": "integer", "minimum": 1})
    factor = choice(
        record(**fields, **{key: fixed("certified")}, certificate=SPECIALIZATIONS if squarefree else OBJ),
        record(**fields, **{key: fixed("unchecked")}),
    )
    common = dict(polynomial=TEXT, content=Q, factors=array(factor), product_checked=YES,
                  complete=BOOL, **ALGEBRA)
    if not squarefree:
        return checked(operation=fixed("factor"), **common)
    pair = record(pair=array(NAT, minItems=2, maxItems=2, uniqueItems=True), certificate=SPECIALIZATIONS)
    schema = checked({"coprimeCertificates": array(pair)}, operation=fixed("squarefree"),
                     coprime=variants("certified", "unchecked"), **common)
    # Pair coverage depends on the number of factors and is checked in exact replay.
    supplied = {"required": ["coprimeCertificates"]}
    return {**schema, "if": {"properties": {"coprime": fixed("certified")}},
            "then": supplied, "else": {"not": supplied}}


PARAMETRIC = dict(operation=fixed("parametric"), matrix=array(STRINGS), rhs=STRINGS, rank=NAT,
                  minor=record(rows=NATS, columns=NATS), pivots=STRINGS, kernel=array(STRINGS),
                  strata=array(OBJ), **ALGEBRA)
ELIMINATE = dict(variable=TEXT, f=TEXT, result=TEXT, **ALGEBRA)
STABILITY = dict(rule=NAT, width=NAT, mode=variants("anchored", "best"), length_scope=variants("finite", "all"),
                 critical_length_limit=choice(NAT, NULL), constant=TEXT, certificate_rule=NAT, reflected=BOOL,
                 dual_identities=NAT, certificate_sha256=HEX)
SCHEMAS.update({
    "parametric_solve": choice(checked(consistent=YES, numerators=STRINGS, denominator=TEXT, **PARAMETRIC),
                               checked(consistent=NO, left=STRINGS, **PARAMETRIC)),
    "polynomial_factor": choice(_factorization(False), _factorization(True)),
    "polynomial_gcd": checked({"certificate": OBJ}, operation=fixed("gcd"), polynomials=STRINGS, gcd=TEXT,
                              cofactors=STRINGS, divides=fixed("certified"), maximal=variants("certified", "unchecked"),
                              **ALGEBRA),
    "polynomial_resultant": choice(checked(operation=fixed("resultant"), g=TEXT, **ELIMINATE),
                                   checked(operation=fixed("discriminant"), **ELIMINATE)),
    "case_summary": record(kind=fixed("inventory"), replayed=NO, note=TEXT, nodes=array(OBJ),
                           requested=STRINGS, roots=STRINGS),
    "graph_stack": choice(record(all_heights=NO, word=NATS, Z=INT, layers=NAT),
                          record(all_heights=YES, rank=NAT, quotient_checks=NAT)),
    "prefix_continuations": record({"target_possible": BOOL}, base=Z, step=Z, excluded=choice(Z, NULL)),
    "stability_certificate": status("lookup_only", **STABILITY),
    "replay_stability": status("verified", **STABILITY),
    "rule90_intersection": record(count=NAT, fraction_of_first=Q, sites=choice(array(INT), NULL)),
    "rule90_spectrum": choice(record(kind=fixed("cofinite"), modulus=NAT, minima=NATS,
                                    conductor=NAT, witness_times_hex=STRINGS),
                              record(kind=fixed("empty"), exponents=fixed([])),
                              record(kind=fixed("full_only"), exponents=fixed([0]), witness_times_hex=fixed(["0x1"]))),
    "spectral_tail_rank": status("verified", rank=NAT, goal=OBJ, certificate=OBJ),
    "stern_moments": record(terms=ZS, first_depth=fixed(0)),
    "recheck_theorem": record(key=TEXT, verdict=TEXT, task=OBJ, model=OBJ, submission=OBJ),
    "study_records": status("lookup_only", collection=TEXT, source=TEXT, sha256=HEX, matched=NAT,
                            offset=NAT, next_offset=choice(NAT, NULL), rows=ARR),
    "replay_study": status("replayed", {"script": TEXT, "script_sha256": HEX, "receipt": OBJ,
                                        "records": choice(ARR, OBJ), "output": TEXT, "truncated": BOOL},
                           suite=TEXT, study=OBJ, output_sha256=HEX),
    "screened_recurrence": record(certificate=choice(OBJ, NULL), prediction=OBJ, reason=choice(TEXT, NULL),
                                  verified=BOOL, generation=NAT, samples=array(choice(INT, Z)),
                                  status=variants("verified", "miss", "open", "proposal", "rejected")),
})

NODE = dict(backend=fixed("node"), assumptionsUsed=fixed([]), openObligations=ARR)
NODE_STOP = record(status=variants("open_obligation", "rejected", "resource_limit"),
                   message=TEXT, phase=TEXT, code=TEXT, **NODE)
FORMULA = dict(formula=TEXT, goalSha256=HEX, **NODE)
ESTABLISHED = dict(statement=OBJ, format=fixed("riemann-encabulator/proof-v1"), proofSha256=HEX, **FORMULA)
KERNEL = dict(kernel_checked=YES, compiler=TEXT, trust=fixed(0),
              source_sha256={"type": "object", "additionalProperties": HEX}, axioms=OBJ)
NATIVE = dict(backend=fixed("rust"), policy=variants("default", "filter", "bounds", "linear", "complement", "conditional"))
SCHEMAS.update({
    "admit_proof": choice(status("established", **ESTABLISHED), NODE_STOP),
    "plan_proof": choice(status("established", proof=OBJ, **ESTABLISHED), NODE_STOP),
    "build_goal": choice(status("constructed", goal=OBJ, **FORMULA), NODE_STOP),
    "show_goal": choice(status("inspected", **FORMULA), NODE_STOP),
    "verify_proof": choice(status("established", backend=fixed("python"), statement=OBJ, proofSha256=HEX,
                                  goalSha256=HEX, policy=variants("default", "filter", "bounds", "linear"),
                                  assumptionsUsed=fixed([])),
                           status("rejected", backend=fixed("python"), reason=TEXT)),
    "verify_native": choice(
        record(status=variants("established", "conditional"), receipt=OBJ, receiptSha256=HEX, **NATIVE),
        record(status=variants("invalid_input", "rejected", "unsupported", "resource_limit", "input_error"),
               phase=TEXT, message=TEXT, **NATIVE)),
    "lean_export": choice(status("generated", kernel_checked=NO, manifest=OBJ, files=OBJ),
                          status("rejected", backend=fixed("python"), reason=TEXT, kernel_checked=NO)),
    "lean_receipts": status("archive_only", kernel_checked=NO, pins=OBJ, reports=OBJ, registry=OBJ),
    "lean_recurrence": choice(status("verified", source=TEXT, scope=fixed("all_integer_trajectories"),
                                     coefficients=ZS, **KERNEL),
                              status("rejected", scope=ALL, state_coordinate=NAT, kernel_checked=NO, **LAW),
                              status("open", reason=TEXT, kernel_checked=NO)),
    "lean_replay": choice(
        status("verified", group=fixed("orbit"), index={"type": "integer", "minimum": 0, "maximum": 23}, **KERNEL),
        status("verified", group=variants("local", "ring", "spectral", "rule14", "composition", "slot-sum", "gain"),
               index=fixed(0), **KERNEL)),
    "core_contracts": record(total=NAT, contracts=array(OBJ)),
    "core_replay": status("passed", contract_id=TEXT, contracts=NAT, tests_passed=NAT, tests=STRINGS),
    "domain_call": record(domain=TEXT, operation=TEXT, result=choice(OBJ, ARR, INT, BOOL, TEXT, NULL)),
    "domain_catalog": record({"example": record(domain=TEXT, operation=TEXT, args=ARR)}, domains=OBJ, count=NAT),
})


def guide(**fields):
    # Descriptions, offline commands and optional provider-specific help
    # depend on the selected guide. Only its common envelope is fixed.
    shape = record(profile=TEXT, **fields)
    shape.pop("additionalProperties")
    return shape


SCHEMAS["engine_status"] = choice(
    record(server=OBJ, python=TEXT, node_on_path=BOOL, native_configured=BOOL, verifier_configured=BOOL,
           stability_dependencies=BOOL, backends={"type": "object", "additionalProperties": BOOL},
           groups=OBJ, unavailable=OBJ, study_collections=OBJ, available_tools=STRINGS, ready=BOOL, profile=OBJ,
           limits=OBJ, instructions=TEXT, fallback_routes=array(OBJ), recovery_actions=OBJ),
    guide(tools_by_group=OBJ, limits=OBJ, instructions=TEXT, catalogue=OBJ, lookup=TEXT),
    guide(format=fixed("encabulator/workflows-v1"), workflows=OBJ, journeys=OBJ, other_profiles=OBJ, lookup=TEXT),
    guide(id=TEXT, handoff=OBJ, title=TEXT, family=TEXT, status=variants("ready", "offline", "blocked", "check_only"),
          tools=STRINGS, availability=TEXT),
    guide(id=TEXT, title=TEXT, guides=STRINGS, edges=ARR, handoffs=OBJ),
    guide(format=fixed("encabulator/result-guide-v1"), tool=TEXT, read=TEXT, next_action=TEXT),
    guide(tool=TEXT, arguments=OBJ, capability=OBJ),
    guide(status=variants("clarify", "outside_scope", "matched"), candidates=array(OBJ)))
