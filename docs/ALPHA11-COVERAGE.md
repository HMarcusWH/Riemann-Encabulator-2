# Composition coverage

These 24 subjects and 31 strategies predate Alpha 13. See the [complete composition guide](SOLVER_COMPOSITION.md) for all 42 subjects and 49 strategies, including the new calculus routes.

The installed `solver-composition` profile exposes all rows for planning, construction and independent arithmetic review. The planner needs its provider. Review can run without the producer. A formal request also needs the pinned Lean compiler and an applicable translator. A dash means no instance claim at that level. Unsupported formal requests stay open or report an unavailable provider.

| Subject and predicate | Rule and strategy | Producer | Assembly | Target | Lean positive | Lean negative | Scope |
|---|---|---|---|---|---|---|---|
| `rational_panels` · `common_solution` | `same_coefficients_v1` · joint | rust | finite | joint vector | — | — | rational image or separator |
| `rational_panels` · `common_solution` | `q_sparse` · direct | rust | finite | joint vector | — | — | rational image or separator |
| `indexed_couple` · `strong_convergence` | `boardman_6_1_v1` · exiting | rust | bars, folds | both | — | — | symbolic towers and outer maps |
| `indexed_couple` · `strong_convergence` | `boardman_7_1_v1` · entering | rust | bars, folds | both | — | — | symbolic towers and outer maps |
| `indexed_couple` · `strong_convergence` | `boardman_whole_limit_v1` · whole_limit | rust | bars, folds | both | — | — | symbolic towers and outer maps |
| `indexed_couple` · `strong_convergence` | `boardman_8_2_v1` · crossing | rust | bars, folds | both | — | — | symbolic towers and outer maps |
| `indexed_couple` · `strong_convergence` | `boardman_8_2_v1` · direct | rust | bars, folds | both | — | — | symbolic towers and outer maps |
| `filtered_family` · `strong_convergence` | `boardman_8_2_v1` · crossing | rust | registered family | colimit | registered comparison | — | exact family only |
| `filtered_family` · `strong_convergence` | `boardman_8_2_v1` · direct | rust | registered family | colimit | registered comparison | — | exact family only |
| `filtered_pages` · `page_target` | `page_target_v1` · tuple | python | finite pages | page target | — | — | tuple replay |
| `model_orbit` · `zero_tail` | `orbit_tail_v1` · tuple | python | indexed recurrence | tail | — | — | registered recurrence |
| `weil_export` · `finite_positivity` | `finite_weil_v1` · tuple | python | finite | positivity | — | — | exported finite problem |
| `dual_sequence` · `additive_relation` | `k0_relation_v1` · tuple | python | finite | additive relation | — | — | registered dual |
| `dual_action` · `page_product` | `page_product_v1` · tuple | python | finite | page product | — | — | bounded action |
| `integral_schur` · `strict_filtered_compression` | `integral_schur_v1` · smith | rust | finite, sum, product, completion | compression | filtered maps and transport | — | graded target requires source route |
| `presented_map` · `presented_map_objective` | `presented_map_v1` · presented_smith | rust | finite cyclic | map objective | — | — | presentation replay |
| `causal_complex` · `causal_complex_objective` | `causal_complex_v1` · prefix_inverse | rust | sum, product, completion | compression or strength | chosen product or completion pivot | — | source proof requires derived route |
| `integral_tower` · `integral_tower_objective` | `integral_tower_v1` · periodic_image | rust | periodic | limit and derived limit | — | — | product-difference route for rank one |
| `parametric` · `discover_conditions` | `derive_conditions_v1` · symbolic | rust | sum, product | specified condition | shift, shear, differential | specialized shift or shear | graph alone lacks coverage |
| `contracted_convergence` · `strong_convergence` | `contraction_to_couple_v1` · derived_source | rust | finite, causal product and completion, supported sum | both except sum colimit only | finite and scalar delayed | nonzero colimit or incomplete sum | basis, degree, support and target bound to request |
| `contracted_convergence` · `strong_convergence` | `projected_cokernel_v1` · projected_refutation | rust | direct sum | colimit | — | projected incompleteness | no contraction claimed |
| `joint_tensor_lift` · `common_tensor_exists` | `joint_tensor_lift_v1` · joint_tensor | rust | finite cyclic | shared lift | equations | inconsistent equations | supplied factors for purity |
| `tower_section` · `coefficientwise_right_section` | `tower_section_v1` · tower | rust | finite head, polynomial tail | section | equations | no section of that degree | surjectivity is separate |
| `k0_comparison` · `class_equality` | `k0_comparison_v1` · split_class | rust | split rational | class equality | relation system | separator | dimension and named relations differ |
| `variable_lag` · `two_sided_inverse` | `variable_lag_v1` · triangular | rust | product | filtered inverse | strict earlier recursion | zeroth coordinate | integer streams with divisor at least two or growing (Z/2)^(n+1) with extension lag |
| `countable_sweep` · `filtered_elimination` | `countable_sweep_v1` · sweep | rust | product | two-term contraction | stable cutoffs | no filtered inverse | strict earlier scalar recursion |
| `product_difference` · `surjective_difference` | `product_difference_v1` · difference | rust | integer tower | all right sides | recursion or identity | alternating sequence | constant rank-one transition |
| `finite_field_prediction` · `predicted_order` | `finite_field_prediction_v1` · field_order | rust | prime power | conditional order | order equality | order mismatch | comparison remains external |
| `strict_augmentation` · `all_arity_action` | `strict_augmentation_v1` · commutative | rust | filtered degree-zero line | positive arities | scalar composition | inconsistent powers | normalized augmentation only |
| `graded_adapter` · `strong_convergence` | `graded_adapter_v1` · symmetric_bars | rust | direct sum | limit | registered symmetric bars | diagonal W nonzero | integral exponential or diagonal radius |
| `k_calculation` · `verify_coordinates` | `k_calculation_v1` · finite_k | rust | bounded integral and rational | coordinate calculation | Smith, split, elementary, symbol and flag identities | tame residue | higher comparison excluded |

Check available actions with `engine_status` and guide `composition:<subject>`. Use `review:<subject>` for a portable computational example. The example alone does not qualify an instance theorem. See [the source proof examples](ALPHA11.md) and [handoff semantics](COMPOSITION-HANDOFF.md).

Regenerate with `python -IBS verification/measurements/alpha13/legacy_coverage.py`.
