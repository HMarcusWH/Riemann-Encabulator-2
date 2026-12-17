//! Replay the independent B01 fixtures against the production implementation.
//!
//! The fixtures publish the order of each solution module and the per-row drop
//! indices, obtained in `verification/b01_reference.py` without performing the
//! production computation.
//!
//! What each fixture establishes differs, and the difference is deliberate:
//!
//! * `module_elimination.tsv` holds systems small enough for the span of the
//!   stored basis to be enumerated here. That is a completeness check — the
//!   API's own `check_row_soundness` cannot distinguish a correct basis from
//!   the zero matrix, so the order is compared against the independently
//!   counted one.
//! * `wide_elimination.tsv` holds systems at moduli beyond 64 bits, where the
//!   span cannot be enumerated at any cost. These check the drop indices, row
//!   soundness and non-degeneracy only. Completeness at those widths is *not*
//!   checked here; the division of labour is that structure is verified at
//!   small moduli and the wide arithmetic is verified at large ones.
//! * `wide_residue.tsv` checks the wide multiplication path on its own.

use std::collections::BTreeSet;

use riemann_encabulator_integer_lattice::{
    module_elimination_workspace_size, multiply_residues, LatticeError, SolutionModule,
    MAX_ELIMINATION_COLUMNS,
};

/// Largest residue space this test will enumerate.
const ENUMERATION_CEILING: u128 = 1 << 16;

fn fixture(name: &str) -> String {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/fixtures/");
    std::fs::read_to_string(format!("{path}{name}")).expect("fixture is readable")
}

fn parse_list(field: &str) -> Vec<u128> {
    if field == "-" {
        return Vec::new();
    }
    field
        .split(',')
        .map(|value| value.parse().expect("fixture holds decimal residues"))
        .collect()
}

/// Every vector in the span of the stored columns, by direct enumeration.
fn span(module: &SolutionModule<'_>) -> BTreeSet<Vec<u128>> {
    let cols = module.cols();
    let modulus = module.modulus();
    let mut found = BTreeSet::new();
    let mut coefficients = vec![0u128; cols];
    loop {
        let mut vector = vec![0u128; cols];
        for (column, &coefficient) in coefficients.iter().enumerate() {
            let entries = module.column(column).expect("column index is in range");
            for (slot, &entry) in vector.iter_mut().zip(entries) {
                let scaled = multiply_residues(coefficient, entry, modulus).expect("valid modulus");
                *slot = (*slot + scaled) % modulus;
            }
        }
        found.insert(vector);
        let mut position = 0;
        while position < cols {
            coefficients[position] += 1;
            if coefficients[position] < modulus {
                break;
            }
            coefficients[position] = 0;
            position += 1;
        }
        if position == cols {
            return found;
        }
    }
}

/// Replay one elimination fixture; returns the number of cases seen.
fn replay_elimination(name: &str) -> usize {
    let text = fixture(name);
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\tmodulus\tcols\trow_count\tentries\tdrops\tcardinality"
    );
    let mut replayed = 0;
    for line in lines {
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 7, "{line}");
        let case = fields[0];
        let modulus: u128 = fields[1].parse().expect("modulus");
        let cols: usize = fields[2].parse().expect("cols");
        let row_count: usize = fields[3].parse().expect("row count");
        let entries = parse_list(fields[4]);
        let expected_drops = parse_list(fields[5]);
        // `-` marks an order above 128 bits, which no residue can name.
        let cardinality: Option<u128> = match fields[6] {
            "-" => None,
            value => Some(value.parse().expect("cardinality")),
        };
        assert_eq!(entries.len(), row_count * cols, "{case}");
        assert_eq!(expected_drops.len(), row_count, "{case}");

        let size = module_elimination_workspace_size(cols).expect("workspace");
        let mut scratch = vec![0u128; size];
        let mut module = SolutionModule::new(&mut scratch, cols, modulus).expect("module");

        let rows: Vec<&[u128]> = entries.chunks(cols.max(1)).take(row_count).collect();
        let mut product: Option<u128> = Some(1);
        for (equation, &expected) in rows.iter().zip(&expected_drops) {
            let drop = module.push_row(equation).expect("push");
            assert_eq!(drop, expected, "{case}: drop index");
            product = product.and_then(|total| total.checked_mul(drop));
        }

        // Soundness: every stored column satisfies every supplied row.
        for equation in &rows {
            assert!(
                module.check_row_soundness(equation).expect("soundness"),
                "{case}: stored column violates a row"
            );
        }

        // The residue space, when it can be named at all.
        let space = modulus.checked_pow(u32::try_from(cols).expect("column count fits u32"));

        match space.filter(|&size| size <= ENUMERATION_CEILING) {
            Some(_) => {
                let order = cardinality.expect("small cases publish an exact order");

                // Completeness: the span has exactly the independently counted order.
                let reached = span(&module);
                assert_eq!(reached.len() as u128, order, "{case}: module order");

                // The published drops and order describe the same filtration.
                // Both sides are representable at this size.
                assert_eq!(
                    space.expect("checked above"),
                    product.expect("drop product fits a named space") * order,
                    "{case}: drop product disagrees with the module order"
                );

                // Every enumerated element really is a solution of the system.
                for vector in &reached {
                    for equation in &rows {
                        let mut total = 0u128;
                        for (&a, &x) in equation.iter().zip(vector) {
                            total = (total + multiply_residues(a, x, modulus).expect("valid"))
                                % modulus;
                        }
                        assert_eq!(total, 0, "{case}: enumerated element fails a row");
                    }
                }
            }
            None => {
                // Beyond enumeration. The published order is at least two in
                // every wide case, so a basis collapsed to the zero submodule
                // — which would still pass `check_row_soundness` — is caught.
                assert!(
                    cardinality.is_none_or(|order| order > 1),
                    "{case}: a wide case must have a non-trivial solution module"
                );
                assert!(
                    module.columns().iter().any(|&entry| entry != 0),
                    "{case}: basis collapsed to the zero submodule"
                );
            }
        }
        replayed += 1;
    }
    replayed
}

#[test]
fn shared_b01_module_elimination_cases() {
    assert_eq!(
        replay_elimination("module_elimination.tsv"),
        20,
        "every published elimination case is replayed"
    );
}

#[test]
fn shared_b01_wide_elimination_cases() {
    assert_eq!(
        replay_elimination("wide_elimination.tsv"),
        11,
        "every published wide elimination case is replayed"
    );
}

#[test]
fn shared_b01_wide_residue_cases() {
    let text = fixture("wide_residue.tsv");
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\tmodulus\tleft\tright\tproduct"
    );
    let mut replayed = 0;
    for line in lines {
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 5, "{line}");
        let case = fields[0];
        let modulus: u128 = fields[1].parse().expect("modulus");
        let left: u128 = fields[2].parse().expect("left");
        let right: u128 = fields[3].parse().expect("right");
        let expected: u128 = fields[4].parse().expect("product");
        assert_eq!(
            multiply_residues(left, right, modulus).expect("valid modulus"),
            expected,
            "{case}: wide product"
        );
        // The operation is symmetric at every width.
        assert_eq!(
            multiply_residues(right, left, modulus).expect("valid modulus"),
            expected,
            "{case}: wide product is not symmetric"
        );
        replayed += 1;
    }
    assert_eq!(replayed, 25, "every published wide case is replayed");
}

#[test]
fn rejects_invalid_shapes_moduli_and_capacity() {
    let mut scratch = vec![0u128; module_elimination_workspace_size(3).unwrap()];

    // A modulus below two is not a residue ring.
    assert_eq!(
        SolutionModule::new(&mut scratch, 3, 1).unwrap_err(),
        LatticeError::InvalidModulus
    );

    // Short workspace is a shape error, reported before any write.
    let mut short = vec![0u128; 5];
    assert_eq!(
        SolutionModule::new(&mut short, 3, 7).unwrap_err(),
        LatticeError::DimensionMismatch
    );

    // The column ceiling is a capacity error, distinct from a shape error.
    assert_eq!(
        module_elimination_workspace_size(MAX_ELIMINATION_COLUMNS + 1).unwrap_err(),
        LatticeError::Capacity
    );
    assert_eq!(
        module_elimination_workspace_size(usize::MAX).unwrap_err(),
        LatticeError::Capacity
    );

    // A row of the wrong length is rejected by both entry points.
    let mut module = SolutionModule::new(&mut scratch, 3, 7).unwrap();
    assert_eq!(
        module.push_row(&[1, 2]).unwrap_err(),
        LatticeError::DimensionMismatch
    );
    assert_eq!(
        module.check_row_soundness(&[1, 2]).unwrap_err(),
        LatticeError::DimensionMismatch
    );
    assert_eq!(
        multiply_residues(1, 1, 0).unwrap_err(),
        LatticeError::InvalidModulus
    );
}

#[test]
fn zero_shapes_exact_limits_and_shape_preflight() {
    // A system with no unknowns needs no workspace and accepts the empty row.
    assert_eq!(module_elimination_workspace_size(0).unwrap(), 0);
    let mut empty: [u128; 0] = [];
    let mut module = SolutionModule::new(&mut empty, 0, 7).unwrap();
    assert_eq!(module.cols(), 0);
    assert_eq!(module.modulus(), 7);
    assert!(module.columns().is_empty());
    assert_eq!(module.column(0), None);
    // The zero module is the whole space here, so no row can shrink it.
    assert_eq!(module.push_row(&[]).unwrap(), 1);
    assert!(module.check_row_soundness(&[]).unwrap());
    // A non-empty row still mismatches the declared shape.
    assert_eq!(
        module.push_row(&[1]).unwrap_err(),
        LatticeError::DimensionMismatch
    );

    // The preflight figure is exact: one residue short is a shape error.
    let exact = module_elimination_workspace_size(3).unwrap();
    assert_eq!(exact, 3 * 3 + 3);
    let mut sized = vec![0u128; exact];
    assert!(SolutionModule::new(&mut sized, 3, 7).is_ok());
    assert_eq!(
        SolutionModule::new(&mut sized[..exact - 1], 3, 7).unwrap_err(),
        LatticeError::DimensionMismatch
    );

    // A workspace larger than the preflight figure is accepted.
    let mut generous = vec![0u128; exact + 9];
    assert!(SolutionModule::new(&mut generous, 3, 7).is_ok());

    // The ceiling itself is reportable without being allocatable.
    assert_eq!(
        module_elimination_workspace_size(MAX_ELIMINATION_COLUMNS).unwrap(),
        MAX_ELIMINATION_COLUMNS * MAX_ELIMINATION_COLUMNS + MAX_ELIMINATION_COLUMNS
    );
}

#[test]
fn soundness_witness_does_not_establish_completeness() {
    // The documented limit of `check_row_soundness`: a module reduced to the
    // zero submodule satisfies every row, so the witness alone cannot
    // distinguish a correct basis from a degenerate one. This is why the
    // replay above enumerates the span.
    let mut scratch = vec![0u128; module_elimination_workspace_size(2).unwrap()];
    let mut module = SolutionModule::new(&mut scratch, 2, 5).unwrap();
    module.push_row(&[1, 0]).unwrap();
    module.push_row(&[0, 1]).unwrap();
    assert!(module.columns().iter().all(|&entry| entry == 0));
    for equation in [[1u128, 0], [0, 1], [3, 4], [2, 2]] {
        assert!(module.check_row_soundness(&equation).unwrap());
    }
}

#[test]
fn zero_row_leaves_the_module_unchanged() {
    let mut scratch = vec![0u128; module_elimination_workspace_size(3).unwrap()];
    let mut module = SolutionModule::new(&mut scratch, 3, 12).unwrap();
    let before = module.columns().to_vec();
    assert_eq!(module.push_row(&[0, 0, 0]).unwrap(), 1);
    assert_eq!(module.columns(), before.as_slice());
    // Entries above the modulus reduce to the same row.
    assert_eq!(module.push_row(&[12, 24, 36]).unwrap(), 1);
    assert_eq!(module.columns(), before.as_slice());
}
