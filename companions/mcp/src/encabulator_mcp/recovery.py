"""Diagnostic procedures for every command, including failures before worker startup.

These checks describe what a new result must cover. Only the bounded route
checkers in fallbacks.py may recommend a different mathematical operation.
"""

from .failures import Code

# An error never authorizes a retry by the server, a different proof policy
# or an approximation. Keep unclassified failures and rejections terminal.
ACTIONS = {
    Code.INVALID: ("correct_input", "Compare the request with the schema and example. Correct the input before resubmitting."),
    Code.UNAVAILABLE: ("restore_runtime", "Check encabulator://catalog and restore the required runtime before repeating the original call."),
    Code.BUSY: ("wait", "Wait for a worker slot before resubmitting the unchanged request."),
    Code.TIMEOUT: ("review_deadline", "Check the deadline. Keep the goal open until a complete run finishes."),
    Code.LIMIT: ("review_limits", "Check request, result and work limits. Never infer a full result from a truncated run."),
    Code.CAPACITY: ("review_capacity", "Keep exact inputs. If no listed route covers the goal, stop until sufficient exact capacity is available."),
    Code.REJECTED: ("stop_rejected", "Stop and audit the failed check against the original goal. Do not bypass the checker."),
    Code.FAILED: ("stop_unknown", "Stop and diagnose the failure. No mathematical alternative follows from the error text."),
}

# Keep these explicit. A new tool needs a reviewed postcondition even if
# there is no independent engine for it. No client data goes in this table.
CHECKS = {
    "linked_review": "Supply the original linked question and checked proof. A stopped prefix certifies no final claim.",
    "composition_plan": "Retain the original request and policy. A planned alternative proves no mathematical claim.",
    "composition_solve": "Use action check with the original request and full proof. Check the rule, assumptions and objective_met.",
    "goal_plan": "Compare the immutable goal and objective digests. A plan alone proves nothing.",
    "goal_solve": "Match every original row, replay the evidence with case_replay and inspect objectives.complete.",
    "shtuka": "Use action=check with the original operation, data and complete evidence. Inspect evidence.result for obstructions and remaining obligations.",
    # Portable mathematics
    "linear_program_batch": "Compare each certificate with its own original LP in request order. Inspect proof admission separately.",
    "exact_arithmetic_batch": "Check the ordered results against each original operation. Split a refused batch before resubmitting.",
    "native_plan_recurrence_batch": "Replay the source once and each target separately in order. Never infer a missing or open law.",
    "exact_arithmetic": "Keep the operand order and reduced fractions. Check divisors and exponent domains.",
    "exact_interval": "Preserve closed endpoints. Exclude zero from divisors and distinguish an empty intersection.",
    "exact_matrix": "Check dimensions and the original equations. For inertia require symmetry and count null directions.",
    "exact_polynomial": "Use ascending powers. Check division by A = BQ + R with R zero or of lower degree than B.",
    "threshold_determinant": "Retain the strict y < x test and nonincreasing order. The empty determinant is one.",
    "signed_mobius_sums": "Keep the open endpoints and the exact scale. Include the zero cell and every requested index.",
    # Discovery
    "discover_recurrence": "Replay coefficients with check_recurrence on the same model and initial-state scope. Check minimality separately.",
    "check_recurrence": "Keep the supplied law and initial-state scope. A different valid law cannot verify this one.",
    "fit_recurrence": "Check every complete window in the original sample. A fit alone makes no claim about unseen terms.",
    "forecast_recurrence": "Keep the oldest-first seed and coefficients. Check every new term against its preceding window.",
    "solve_strategy": "Retain the original problem and check new evidence with check_strategy. Preserve any open obligations.",
    "check_strategy": "Replay the original evidence against the independently retained problem at the requested precision.",
    # Analysis
    "analytical_examples": "Select a listed goal kind. An example supplies input only.",
    "prove_analysis": "Replay the envelope with verify_analysis against the original goal. Carry all assumptions and bounds.",
    "verify_analysis": "Keep the original goal, evidence and allow_bounds policy. A bound cannot certify an optimum.",
    "hidden_rank": "Check feasibility at the proposed rank and exclusion below it, including any multiplicity constraint.",
    "signed_comb": "Keep the spacing and gap fixed. A finite decision alone cannot justify a continuous lift.",
    "trace_rank": "Reconstruct signed outer products and the positive-index cap from the supplied factors.",
    "trace_rank_bound": "Retain the moment and positive-index assumptions. Round the exact lower bound upward.",
    "psd_budget": "Check 0 ≤ η < ε and the shifted core floor. A failed sufficient test is inconclusive.",
    "psd_budget_batch": ("Give each item a unique id and check its own status: an invalid item leaves its "
                         "siblings unchanged. A failed sufficient test is inconclusive, never a counterexample."),
    "signed_sum": "Carry every weight radius, bias and tail assumption. A finite sum alone omits the tail.",
    "gaussian_weights": "Keep knot order and decay intervals. Require enclosures for every cell.",
    "eigenvalue_bracket": "Check both the strict lower certificate and upper Rayleigh witness on the same enclosure.",
    # Proof-v1
    "build_goal": "Retain the typed expression and dimensions. Inspect the built goal independently before planning.",
    "show_goal": "Compare the formula and digest to the retained goal. Display alone proves no statement.",
    "plan_proof": "Retain the independent goal and family. Replay only an established proof against that goal.",
    "admit_proof": "Keep the closed proof and independent goal together. Require a completed admission for a Node result.",
    "verify_native": "Bind the receipt to the exact proof, goal, policy and authorized assumptions. Require Rust for a native receipt.",
    "verify_proof": "Use the same closed proof, independent goal and policy. Require established status.",
    # Research kits
    "affine_matrix_bound": ("Keep shared parameters as parameters; an entrywise box forgets them. Declare a degree-2 "
                            "source with its interval rather than endpoint values, and keep arithmetic sources conditional."),
    "case_adapters": "Check the adapter version, goal fields, file inventory and missing dependencies.",
    "case_propose": "Retain the original goal, review assumptions and replay the evidence with case_replay.",
    "case_replay": ("Bind goals and allowed assumptions independently. Preserve unresolved parents and "
                    "finite scope. Check objectives.complete before claiming the requested conclusion."),
    "linear_exactness": "Keep all rows. Replay compact exactness with M and S, or a gap certificate with J=M and S.",
    "verify_sparse_linear": "Retain the independent sparse goal and policy. A rejected packet cannot be used as evidence.",
    "case_summary": ("Pass the manifest and an expected statement written independently of the evidence. "
                     "Use case_replay for inline evidence or research_case.py check for a bundle."),
    "rule90_intersection": "Keep all times and the first reference row. Pairwise intersections cannot determine the joint intersection.",
    "rule90_spectrum": "Check residue minima and witness times for the same multiplier. A finite scan cannot establish completeness.",
    "stern_moments": "Recompute the transfer with the same order and weight from depth zero through the requested depth.",
    "graph_stack": "Retain every mask and the cycle width. Check the failing word directly or verify the all-height quotient.",
    "prefix_continuations": "Keep the monic law and prefix. Test the integer progression and its excluded value.",
    "spectral_tail_rank": "Retain the tail allowance, power and every extra disturbance. Replay both attainment and exclusion.",
    "stability_certificate": "Match rule, width, mode and scope to the archived record. Lookup alone is historical evidence.",
    "replay_stability": "Recompute the original certificate at the same scope. An archived value cannot replace replay.",
    # Composition
    "compose_analysis": "Replay the returned graph with check_analysis_graph. Compare any refined target with the requested one.",
    "check_analysis_graph": "Check all dependencies against the retained graph. Preserve unresolved premises and any requested slack.",
    "analysis_graph_batch": "Pair graphs and proofs by index. For separate runs require a complete ordered set of verdicts.",
    "positive_real_filter": "Preserve the boundary and objective. Distinguish checked lower and upper bounds from equality.",
    "discover_quotient": "Replay the quotient with check_quotient against the original problem, including reuse and route evidence.",
    "check_quotient": "Check the original observation and all transition identities. A matching sample trace is insufficient.",
    "search_strategy": "Keep the problem, policy and weight runs. Check evidence with replay_strategy under the same assumptions.",
    "replay_strategy": "Preserve the original evidence and expanded weight order. Require complete replay before accepting.",
    # Native core
    "core_linear": "Check Ax=b or yᵀA=0 and yᵀb≠0. Full rank evidence needs a nonsingular minor and spanning columns.",
    "core_rank_check": "Check the specified minor and every free-column identity with the original indices and coefficients.",
    "core_witness_check": "Substitute the supplied vector into the requested identity or strict inequality. Never replace the vector.",
    "core_schur": "For symmetric A solve Ax=b. If consistent use corner − bᵀx. Otherwise require a left obstruction.",
    "core_gram": "Check the constructed direction on the original weighted difference of outer products, including the sign.",
    "core_tree": "Recheck the original tree, delay and limit. Require a valid stopping cover or a strict high path.",
    "core_hermite": "Check every factorial-normalized jet at the distinct nodes and the degree bound from total multiplicity.",
    "core_laplace": "Keep positive nodes, multiplicities and basis convention. Check both Gram entries and determinant.",
    "core_moments": "Keep the centered odd window. Check the three adjusted sites and vanishing moments of orders 0, 1 and 2.",
    "core_moment_jet": "Verify all lower moments vanish before interpreting the scaled derivative and Taylor coefficient.",
    "core_integral": "Use a common knot refinement and transform both local coordinates and the signed weight on each cell.",
    "core_dirichlet": "Check each divisor sum on 1..N. For inversion require convolution with the original to give the unit.",
    "core_hyperbola": "Keep the original cutoff and weights. Check the direct sum against 2E − T.",
    "core_eigenvalue": "Retain the positive definite metric, ordered index, closed endpoints and all tied indices.",
    "core_shift": "Check projection, leakage, core positivity and shift together. Failure of this test leaves positivity open.",
    "core_cookbook": "Match the recipe ID to the compiled revision and compare its full output with the documented example.",
    "core_characteristic": "Check det(A − tG) at all n+1 distinct shifts with the same metric and degree at most n.",
    "core_inertia": "Count positive, negative and zero directions. To certify native factors require the permuted LDLᵀ identity.",
    "core_residual": "Keep both metrics and the step rule. Check descent or the zero adjoint residual for stationarity.",
    "core_kernel_energy": "Compare the moment sum with the direct double sum. Keep any grid tolerance and comparison kernel.",
    "core_weighted_gram": "Retain signed weights and scale. Compare twice the determinant with the full ordered-minor sum.",
    "core_polynomial": "Retain ascending coefficients and derivative order. For interpolation recheck all distinct node values.",
    "core_laguerre": "Check monicity and the defining polynomial recurrence. Preserve positive delta in the scaled norm.",
    "core_laurent": "Track lower exponents and the exclusive cutoff. Never fill an unknown tail with zeros.",
    "core_sparse_frequency": "Keep canonical increasing prime keys and signed exponents. Check duplicates in original order.",
    "core_atoms": "Sum masses at equal coordinates exactly, remove zeros and check both Jordan masses.",
    "core_pick": "Keep signed residues and pole order. Check that all samples avoid poles before computing the Gram matrix.",
    "core_jensen": "Preserve the sample mode, order and nonnegative weights. Check the weighted moments and budget.",
    # Arithmetic profiles
    "arbitrary_arithmetic": "Keep exact operands and the declared bit budget for native metering. Check Euclidean remainders against |divisor|.",
    "arbitrary_ratio": "Check Q(0)=1 and every observed transition. Require a nonzero denominator for a forecast.",
    "finite_threshold": "Use strict comparison on both nonincreasing lists. Check for duplicate or zero rows.",
    "finite_mobius": "Sum only over k² < n < p k²/q. Keep the exact scale and every cell through height − 1.",
    "finite_sphere": "Check the modulus bound, full bucket counts, tie rule and zero-based rank before unranking.",
    "complex_arithmetic": "Keep real and imaginary parts exact. For division require a nonzero squared norm.",
    "complex_gram": "Use the conjugate transpose. Check A* A and the real block convention together.",
    "complex_solve": "Check the complex solution or y* A=0 and y* b≠0 against the original pairs.",
    "complex_inertia": "Verify conjugate symmetry. Realification doubles all three eigenvalue counts, including nullity.",
    "complex_laplace": "Preserve complex frequencies, positive real parts, multiplicities and factorial normalization.",
    "complex_poles": "Group by exact pole and order before testing the center against surviving poles.",
    "complex_pick": "Retain signed atoms and sample conjugation. Check the Hermitian form before counting signs.",
    "multivariate_polynomial": "Keep variable and exponent order. Check every partial after the specified operation and substitution.",
    "multivariate_residue": "Use the original modulus and coefficient order. Trim only trailing zero residues.",
    "multivariate_roots": "Check each required factor power over the original residue ring, including repeated roots.",
    "multivariate_weight": "Preserve the prime, exponent and modulus power. Check divisibility before any modular division.",
    "validated_interval": "Enclose the entire interval, including interior extrema. Check the domain of the requested function.",
    "validated_rectangle": "Enclose the entire complex box and check the operation's domain and branch conditions.",
    "validated_dynamics": "Keep the complete box and time horizon. Enclose each coordinate and verify any claimed invariance.",
    "validated_integral": "Check positive decay and factorial normalization over the full ray before using the integral bound.",
    "validated_system": "Retain all interval data, preconditioner, trial and weights. A midpoint solve alone is insufficient.",
    "validated_positive_definite": "Check the uniform margin relative to the supplied factor and shift over the entire interval family.",
    "lattice_hermite": "Check the integral unimodular transform and row Hermite conditions. Rational rank alone is insufficient.",
    "lattice_smith": "Verify both unimodular transforms and diagonal divisibility. Preserve the integer or modular solution domain.",
    "lattice_homology": "Check the chain identity and both integral Smith forms. Retain the torsion factors.",
    "lattice_module": "Keep the modulus and projection. Verify each generator and any primitive vector against every row.",
    # Certified sparse linear algebra
    "linear_rank": "Keep the field. A nonzero minor mod p bounds the rank below; only an exact kernel bounds it above.",
    "linear_kernel": "Check A Z = 0 exactly and the identity block on the free columns. A modular kernel holds only mod p.",
    "linear_solve": "Replay A x = b exactly, or check y A = 0 with y b nonzero, against the original rational system.",
    "linear_gap": "Require J S = 0. Check every functional against S, the representatives against J and the dual pairing.",
    "linear_smith": "Check U A V = D, both inverses and the divisibility chain. Rational entries change the lattice.",
    "linear_lll": "Check |det U| = 1, B' = U B, size reduction and the Lovasz condition for the stated delta.",
    "linear_check": "Match every input digest before replay. A certificate proves nothing about other inputs.",
    "linear_reduce": "Keep every row of S and T, exterior rows included. Check Y S = 0, Y U = I and T = S X + U C.",
    "law_min_support": ("Raise degree_cap or max_terms only as far as the question needs; optimal needs every "
                        "cheaper support excluded. Use domain Z for integer laws: a rational optimum is not one."),
    "distinguish_models": ("Give every candidate enough seed values and a homogeneous kind. After measuring, add the "
                           "value to observations and ask again; agreement on a finite menu is not equivalence."),
    "linear_conflict": ("Keep the original row ids and protect rows that must not change. A conflict is "
                        "inclusion-minimal only with a deletion point per row; a smallest claim needs smallest = true."),
    "linear_affine_support": "Bind matrix, RHS and charged columns. Check the original solution and the support lower bound.",
    "linear_block_quotient": ("Give every slot of J a block and a nonzero weight. Check J = W B on every column, "
                              "B S = 0, J S = 0 and rank S = slots - blocks before trusting a minimum."),
    "linear_support": "Keep D, z and every smaller subset. Check D v = 0, z.v != 0 and each exclusion record.",
    "linear_exclude": ("Keep D and z. A completed level excludes supports of that size only, and open keeps the "
                       "last completed level. Recompute rows met once and check y D_T = z_T for each exception."),
    "linear_program": "Check A x = b, x >= 0, A^T y <= c and equal values, or A^T y >= 0 with b.y < 0.",
    "polynomial_factor": "Expand content times the factors exactly. Treat each unchecked irreducibility as open.",
    "polynomial_gcd": "Check gcd times each cofactor. Maximality holds only when certified by coprime cofactors.",
    "polynomial_resultant": "Recompute from the Sylvester matrix over Q. Keep the elimination variable and order.",
    "parametric_solve": "Check A N = d b by expansion. The formula holds only where the denominator is nonzero.",
    # Native laws
    "native_observable": "Require minimality for all starting states. A single observed orbit may hide a mode.",
    "native_orbit": "Retain the initial state and monic taps. Check every-shift validity and minimality separately.",
    "native_conjecture": "Keep the order and support restrictions. Check all observed windows and label any fit as sample-only.",
    "native_filter": "Use ascending monic taps and complete windows only. Check a product by exact convolution.",
    "native_transfer": "Retain the target orbit and transfer method. Check any proposed law on the full target model.",
    "native_plan_recurrence": ("Recheck the source and retained target. Verify the proposed taps on the original "
                               "initial state, including minimality. An open search leaves the goal unresolved."),
    "convert_convention": "Retain the source convention and values. Convert back and check the same operation.",
    "native_law_bank": "Preserve source IDs and models. Replay every law and the complete snapshot with matching identifiers.",
    "native_recurrence_study": "Check the generation digest and source selection. Require minimality and rejection of altered laws.",
    "historical_capability": "Preserve the archived generation, policy arm and input type. A new search cannot reproduce a frozen run.",
    "native_analytic_batch": "Keep CLI argument order and inspect each row's status. A partial batch leaves missing rows open.",
    # Formal evidence, archive and inventory
    "lean_recurrence": "Keep the exact integer model and all-state proposition. Only a fresh kernel check supplies Lean evidence.",
    "lean_replay": "Restore the pinned compiler and source digests. Audit the requested declarations and axioms in a fresh process.",
    "lean_export": "Keep the closed proof, independent goal and adapter. Generated source still requires kernel checking.",
    "lean_receipts": "Match the stored report hashes and source revision. Report archived evidence separately from fresh checks.",
    "study_records": "Preserve collection and query across pages. Check source identities and distinguish records from replay.",
    "recheck_theorem": "Use the original submission key and frozen inputs. Require the independent checker verdict.",
    "replay_study": "Restore pinned inputs and dependencies for the named suite. Require every requested control to finish.",
    "screened_recurrence": "Keep generation and search restrictions. Separate finite sample fits from verified model recurrences.",
    "core_contracts": "Check the contract ID and binding relation across pages. A contextual source alone cannot prove the claim.",
    "core_replay": "Use the same compiled revision. Require every mapped test for the requested ID or complete harness.",
    "engine_status": "Check the server installation and read encabulator://catalog. Confirm availability again before use.",
    "domain_catalog": "Select a listed domain and read its positional signatures before constructing a call.",
    "domain_call": "Look up the original operation in domain_catalog. Preserve positional order, exact inputs and any weight runs.",
}


def offline_routes():
    """Shared local commands. Some need a previously checked delivery receipt."""
    from .case_proposals import OFFLINE
    from .linear_export import OFFLINE_TOOLS
    from .research_math import _OFFLINE
    from .solver import OFFLINE_ROUTES
    offline = dict.fromkeys(OFFLINE_TOOLS,
                            "python -m encabulator_mcp.linear_export --request REQUEST.json --out NEW_DIR")
    offline.update(dict.fromkeys(("case_adapters", "case_replay", "case_summary"), _OFFLINE))
    offline.update(
        case_propose=OFFLINE,
        **OFFLINE_ROUTES,
        linear_exactness="encabulator-linear exactness M.json S.json --out CERT.json",
        linear_check="python3 -IB verification/check_linear.py CERT.json OPERANDS...",
        verify_sparse_linear="python3 -IB verification/check_sparse_linear.py PROOF.json GOAL.json POLICY.json",
    )
    return offline


def procedure(name, code, arguments=None):
    from .registry import backend_for

    action, instruction = ACTIONS[code]
    result = {"action": action, "instruction": instruction, "check": CHECKS[name],
              "automatic_retry": False,
              "requires": backend_for(name), "example": "encabulator://examples/" + name}
    if name in {"goal_plan", "goal_solve", "case_replay", "linear_exactness", "linear_check",
                "linear_program", "linear_exclude", "linear_support", "verify_sparse_linear"}:
        result["offline_route"] = offline_routes()[name]
    if name == "shtuka" and isinstance(arguments, dict):
        from .shtuka_pipeline import FORMAT
        verb = arguments.get("action")
        evidence = arguments.get("evidence")
        bundle = isinstance(evidence, dict) and evidence.get("format") == FORMAT
        if verb == "solve":
            result["requires"] = "native shtuka producer"
        if verb in ("compose", "review") or (verb == "evaluate" and bundle):
            result["requires"] = ("native shtuka and composition producers, " if verb == "compose" else "") + (
                "composition checker and pinned Lean 4.37.1 for formal premises")
            result["check"] = ("Use action=review with the original operation, data and complete composed bundle. "
                               "Inspect conclusion.premises_met and outstanding obligations. "
                               "A finite check cannot establish a composed claim.")
        if verb == "evaluate":
            result["check"] += " Retain all objectives and distinguish unresolved criteria from failures."
    if name == "case_propose":
        result["instruction"] += (" The offline command only recovers a checked proposal with both request "
                                  "and evidence digests. A failed call produces no such receipt.")
    if name in ("composition_plan", "composition_solve"):
        from .solver_composition import OFFLINE_PLAN, OFFLINE_CHECK, OFFLINE_SOLVE, supports_formal
        check = name == "composition_solve" and isinstance(arguments, dict) and arguments.get("action") == "check"
        if check:
            result["requires"] = "composition checker"
        route = OFFLINE_CHECK if check else OFFLINE_PLAN if name == "composition_plan" else OFFLINE_SOLVE
        req = arguments.get("request") if isinstance(arguments, dict) else None
        objective = req.get("objective") if isinstance(req, dict) else None
        if (name == "composition_solve" and isinstance(objective, dict) and objective.get("formal") is True):
            if code in (Code.REJECTED, Code.FAILED, Code.INVALID):
                # A scope diagnosis must never override a terminal verdict or an input error.
                return result
            if not supports_formal(req):
                result.update(action="review_formal_scope", offline_route=OFFLINE_PLAN,
                              instruction="Check composition_plan for formal_instance. "
                                          "A computational receipt cannot satisfy a formal objective.")
                return result
            route += " --lean /installed/lean"
            if code == Code.UNAVAILABLE:
                result.update(action="use_offline_checker" if check else "use_offline_solver",
                              instruction="Keep the formal objective. Use the offline route with the pinned Lean compiler.")
        result["offline_route"] = route
    if name == "domain_call" and isinstance(arguments, dict):
        from .domains import _MANIFEST
        domain, op = arguments.get("domain"), arguments.get("operation")
        if isinstance(domain, str) and isinstance(op, str) and op in _MANIFEST.get(domain, {}):
            result["signature"] = {"domain": domain, "operation": op, "args": _MANIFEST[domain][op]}
    return result
