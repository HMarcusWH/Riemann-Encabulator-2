//! Replay the independent B02 fixtures against the production implementation.
//!
//! The reference derives its expectations the opposite way round from the
//! implementation wherever it can: the splits come from declared prime
//! factorizations rather than from a gcd of a power, the primitive-projection
//! answers come from enumerating the whole solution module rather than from a
//! greedy chain, and the obstruction answers come from searching for a
//! solution rather than from a left-kernel witness.

use riemann_encabulator_integer_lattice::{
    check_primitive_certificate, module_elimination_workspace_size, multiply_residues,
    obstruction_divisor, unitary_split, verify_modular_obstruction, IntegerMatrix, LatticeError,
    SolutionModule,
};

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
        .map(|value| value.parse().expect("fixture holds decimal values"))
        .collect()
}

fn parse_indices(field: &str) -> Vec<usize> {
    if field == "-" {
        return Vec::new();
    }
    field
        .split(',')
        .map(|value| value.parse().expect("fixture holds indices"))
        .collect()
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

/// Pair a row with a vector over `Z/modulusZ`.
fn pairing(row: &[u128], vector: &[u128], modulus: u128) -> u128 {
    let mut total = 0;
    for (&a, &x) in row.iter().zip(vector) {
        total = (total + multiply_residues(a, x, modulus).expect("valid modulus")) % modulus;
    }
    total
}

/// Is `vector` an integer combination of the stored columns?
fn in_span(module: &SolutionModule<'_>, vector: &[u128]) -> bool {
    let cols = module.cols();
    let modulus = module.modulus();
    let mut coefficients = vec![0u128; cols];
    loop {
        let mut reached = vec![0u128; cols];
        for (column, &coefficient) in coefficients.iter().enumerate() {
            let entries = module.column(column).expect("column index is in range");
            for (slot, &entry) in reached.iter_mut().zip(entries) {
                let scaled = multiply_residues(coefficient, entry, modulus).expect("valid modulus");
                *slot = (*slot + scaled) % modulus;
            }
        }
        if reached == vector {
            return true;
        }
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
            return false;
        }
    }
}

#[test]
fn shared_b02_unitary_split_cases() {
    let text = fixture("unitary_split.tsv");
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\tmodulus\tentry\torder\tretained\tsplit"
    );
    let mut replayed = 0;
    for line in lines {
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 6, "{line}");
        let case = fields[0];
        let modulus: u128 = fields[1].parse().expect("modulus");
        let entry: u128 = fields[2].parse().expect("entry");
        let order: u128 = fields[3].parse().expect("order");
        let retained: u128 = fields[4].parse().expect("retained");
        let split: u128 = fields[5].parse().expect("split");

        assert_eq!(
            unitary_split(modulus, entry, order).expect("split"),
            (retained, split),
            "{case}: unitary split"
        );

        // The two parts are a factorization of the modulus into coprime
        // halves. Coprimality is what makes the later idempotent exist, and
        // it is a consequence of each part keeping whole prime powers.
        assert_eq!(
            retained * split,
            modulus,
            "{case}: parts do not multiply up"
        );
        assert_eq!(gcd(retained, split), 1, "{case}: parts share a prime");

        // The entry is a unit on the split part and shares every prime of the
        // retained part.
        if split > 1 {
            assert_eq!(gcd(entry % split, split), 1, "{case}: entry is not a unit");
        }
        replayed += 1;
    }
    assert_eq!(replayed, 50, "every published split case is replayed");
}

/// Replay one primitive-extraction fixture; returns the number of cases.
///
/// `enumerate_span` says whether the residue space is small enough to confirm
/// that the generator is a combination of the stored columns. At moduli beyond
/// enumeration that check is replaced by row soundness, which is necessary for
/// membership of the solution module but does not by itself place the vector
/// in the span.
fn replay_primitive(name: &str, enumerate_span: bool) -> usize {
    let text = fixture(name);
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\tmodulus\tcols\trow_count\tentries\tprojection\tprimitive"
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
        let projection = parse_indices(fields[5]);
        let expected = fields[6] == "1";
        assert_eq!(entries.len(), row_count * cols, "{case}");

        let size = module_elimination_workspace_size(cols).expect("workspace");
        let mut scratch = vec![0u128; size];
        let mut module = SolutionModule::new(&mut scratch, cols, modulus).expect("module");
        let rows: Vec<&[u128]> = entries.chunks(cols.max(1)).take(row_count).collect();
        for equation in &rows {
            module.push_row(equation).expect("push");
        }

        let mut generator = vec![0u128; cols];
        let found = module
            .extract_primitive_into(&projection, &mut generator)
            .expect("extraction");
        assert_eq!(found, expected, "{case}: primitive projection existence");

        if found {
            // The certificate holds, independently of how it was produced.
            assert!(
                check_primitive_certificate(&generator, &projection, modulus).expect("certificate"),
                "{case}: extracted vector fails its own certificate"
            );
            // The generator is a member of the solution module.
            for equation in &rows {
                assert_eq!(
                    pairing(equation, &generator, modulus),
                    0,
                    "{case}: generator is not a solution"
                );
            }
            if enumerate_span {
                // And it really is a combination of the stored columns.
                assert!(
                    in_span(&module, &generator),
                    "{case}: generator is outside the span of the basis"
                );
            }
        } else {
            // A rejected projection leaves the output zeroed.
            assert!(
                generator.iter().all(|&entry| entry == 0),
                "{case}: rejected extraction left a partial vector"
            );
            // No member of the module could have served either.
            assert!(
                !check_primitive_certificate(&generator, &projection, modulus)
                    .expect("certificate"),
                "{case}: the zero vector passed the certificate"
            );
        }
        replayed += 1;
    }
    replayed
}

#[test]
fn shared_b02_primitive_extraction_cases() {
    assert_eq!(
        replay_primitive("primitive_extraction.tsv", true),
        24,
        "every published primitive case is replayed"
    );
}

#[test]
fn shared_b02_wide_primitive_cases() {
    // Moduli from 2^62 to 2^127, where the residue space cannot be enumerated.
    // The expected answers come from a closed form over single-support systems
    // that the reference validates against the enumerator at small moduli.
    assert_eq!(
        replay_primitive("wide_primitive.tsv", false),
        13,
        "every published wide primitive case is replayed"
    );
}

#[test]
fn shared_b02_obstruction_divisor_cases() {
    let text = fixture("obstruction_divisor.tsv");
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\tmodulus\tpairing\tdivisor"
    );
    let mut replayed = 0;
    let mut proper = 0;
    for line in lines {
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 4, "{line}");
        let case = fields[0];
        let modulus: u128 = fields[1].parse().expect("modulus");
        let paired: u128 = fields[2].parse().expect("pairing");
        // `-` marks a pairing that vanishes, which is no obstruction.
        let expected: Option<u128> = match fields[3] {
            "-" => None,
            value => Some(value.parse().expect("divisor")),
        };

        let produced = obstruction_divisor(paired, modulus).expect("divisor");
        assert_eq!(produced, expected, "{case}: sharpened divisor");

        if let Some(divisor) = produced {
            assert!(divisor >= 2, "{case}: divisor below two");
            assert_eq!(modulus % divisor, 0, "{case}: divisor does not divide");
            assert_ne!(
                paired % divisor,
                0,
                "{case}: pairing vanishes on its own divisor"
            );
            if divisor < modulus {
                proper += 1;
            }
        }
        replayed += 1;
    }
    assert_eq!(replayed, 30, "every published divisor case is replayed");
    // The whole point of this function is to localise an obstruction below the
    // modulus. Returning the modulus every time would satisfy every assertion
    // above, so the fixture must and does exercise proper divisors.
    assert!(proper >= 10, "only {proper} proper divisors exercised");
}

#[test]
fn shared_b02_obstruction_cases() {
    let text = fixture("obstruction.tsv");
    let mut lines = text.lines();
    assert_eq!(
        lines.next().expect("header"),
        "case\tmodulus\trows\tcols\tmatrix\trhs\tsolvable"
    );
    let mut replayed = 0;
    let mut obstructed = 0;
    let mut localised = 0;
    for line in lines {
        let fields: Vec<&str> = line.split('\t').collect();
        assert_eq!(fields.len(), 7, "{line}");
        let case = fields[0];
        let modulus: u128 = fields[1].parse().expect("modulus");
        let rows: usize = fields[2].parse().expect("rows");
        let cols: usize = fields[3].parse().expect("cols");
        let matrix = parse_list(fields[4]);
        let rhs = parse_list(fields[5]);
        let solvable = fields[6] == "1";
        assert_eq!(matrix.len(), rows * cols, "{case}");
        assert_eq!(rhs.len(), rows, "{case}");

        // The left kernel of A is the solution module of A transposed, so the
        // coordinates of the module index the *rows* of A and each column of A
        // is pushed as one equation.
        let size = module_elimination_workspace_size(rows).expect("workspace");
        let mut scratch = vec![0u128; size];
        let mut module = SolutionModule::new(&mut scratch, rows, modulus).expect("module");
        for col in 0..cols {
            let equation: Vec<u128> = (0..rows).map(|row| matrix[row * cols + col]).collect();
            module.push_row(&equation).expect("push");
        }

        let signed: Vec<i128> = matrix
            .iter()
            .map(|&value| i128::try_from(value).expect("fixture entries fit i128"))
            .collect();
        let signed_rhs: Vec<i128> = rhs
            .iter()
            .map(|&value| i128::try_from(value).expect("fixture entries fit i128"))
            .collect();
        let shape = IntegerMatrix::new(rows, cols, &signed).expect("shape");

        let mut witnessed = false;
        for column in 0..rows {
            let candidate = module.column(column).expect("column index is in range");
            let paired = pairing(&rhs, candidate, modulus);
            let witness: Vec<i128> = candidate
                .iter()
                .map(|&value| i128::try_from(value).expect("residue fits i128"))
                .collect();

            if paired == 0 {
                assert_eq!(
                    obstruction_divisor(paired, modulus).expect("divisor"),
                    None,
                    "{case}: a vanishing pairing is not an obstruction"
                );
                continue;
            }
            assert!(
                !solvable,
                "{case}: a solvable system produced a nonzero pairing"
            );
            witnessed = true;

            // The modulus itself is always a valid divisor once the pairing
            // is nonzero, and the sharpened one localises the obstruction.
            let sharpened = obstruction_divisor(paired, modulus)
                .expect("divisor")
                .expect("nonzero pairing yields a divisor");
            assert_eq!(modulus % sharpened, 0, "{case}: divisor does not divide");
            assert!(sharpened >= 2, "{case}: divisor below two");
            assert_ne!(paired % sharpened, 0, "{case}: pairing vanishes on divisor");
            if sharpened < modulus {
                localised += 1;
            }

            for divisor in [modulus, sharpened] {
                assert!(
                    verify_modular_obstruction(shape, &signed_rhs, modulus, &witness, divisor)
                        .expect("obstruction"),
                    "{case}: core verifier rejected the witness at divisor {divisor}"
                );
            }
        }

        assert_eq!(
            witnessed, !solvable,
            "{case}: witness presence disagrees with solvability"
        );
        if !solvable {
            obstructed += 1;
        }
        replayed += 1;
    }
    assert_eq!(replayed, 20, "every published obstruction case is replayed");
    assert!(
        obstructed >= 10,
        "the fixture must cover unsolvable systems"
    );
    // Some witness, somewhere in the fixture, must localise its obstruction to
    // a proper divisor; otherwise the sharpening is never exercised end to end.
    assert!(
        localised >= 1,
        "no obstruction was localised below its modulus"
    );
}

#[test]
fn rejects_invalid_shapes_moduli_and_orders() {
    // The order supplies the exponent and must cover the modulus.
    assert_eq!(
        unitary_split(12, 2, 6).unwrap_err(),
        LatticeError::InvalidModulus
    );
    assert_eq!(
        unitary_split(1, 2, 12).unwrap_err(),
        LatticeError::InvalidModulus
    );
    assert_eq!(
        unitary_split(12, 2, 1).unwrap_err(),
        LatticeError::InvalidModulus
    );
    assert_eq!(
        check_primitive_certificate(&[1, 2], &[0], 1).unwrap_err(),
        LatticeError::InvalidModulus
    );
    assert_eq!(
        obstruction_divisor(3, 0).unwrap_err(),
        LatticeError::InvalidModulus
    );

    // Coordinates must index the supplied entries.
    assert_eq!(
        check_primitive_certificate(&[1, 2], &[2], 6).unwrap_err(),
        LatticeError::DimensionMismatch
    );

    let mut scratch = vec![0u128; module_elimination_workspace_size(2).unwrap()];
    let module = SolutionModule::new(&mut scratch, 2, 6).unwrap();
    let mut generator = vec![0u128; 2];
    assert_eq!(
        module
            .extract_primitive_into(&[2], &mut generator)
            .unwrap_err(),
        LatticeError::DimensionMismatch
    );
    assert_eq!(
        module
            .extract_primitive_into(&[0], &mut generator[..1])
            .unwrap_err(),
        LatticeError::DimensionMismatch
    );
}

#[test]
fn zero_shapes_repeats_and_entry_reduction_are_explicit() {
    // No coordinates: the empty projection is the only legal one and it is
    // never primitive.
    let mut empty: [u128; 0] = [];
    let module = SolutionModule::new(&mut empty, 0, 7).unwrap();
    let mut nothing: [u128; 0] = [];
    assert!(!module.extract_primitive_into(&[], &mut nothing).unwrap());
    assert!(!check_primitive_certificate(&[], &[], 7).unwrap());

    // A repeated coordinate only repeats work.
    let mut scratch = vec![0u128; module_elimination_workspace_size(2).unwrap()];
    let module = SolutionModule::new(&mut scratch, 2, 6).unwrap();
    let mut once = vec![0u128; 2];
    let mut twice = vec![0u128; 2];
    assert!(module.extract_primitive_into(&[0, 1], &mut once).unwrap());
    assert!(module
        .extract_primitive_into(&[0, 0, 1, 1], &mut twice)
        .unwrap());
    assert_eq!(once, twice);

    // Certificate entries are reduced on read, so a non-canonical entry is
    // judged by its residue.
    assert!(check_primitive_certificate(&[7], &[0], 6).unwrap());
    assert!(!check_primitive_certificate(&[6], &[0], 6).unwrap());
    assert!(!check_primitive_certificate(&[12], &[0], 6).unwrap());

    // An entry congruent to zero splits off nothing.
    assert_eq!(unitary_split(12, 0, 12).unwrap(), (12, 1));
    assert_eq!(unitary_split(12, 24, 12).unwrap(), (12, 1));
}

#[test]
fn the_obstruction_wiring_is_bounded_by_the_signed_core_api() {
    // `verify_modular_obstruction` takes `i128` entries, so the wiring cannot
    // carry a residue at or above 2^127 even though the elimination can. This
    // is a limit of the core verifier's representation, not of B01 or B02, and
    // it is pinned here so the boundary is not discovered by a wrap.
    let modulus = (1u128 << 127) + 1;
    let residue = modulus - 1;
    assert!(i128::try_from(residue).is_err());

    // Both B02 entry points still work at that width.
    let (retained, split) = unitary_split(modulus, 3, modulus).unwrap();
    assert_eq!(retained * split, modulus);
    assert!(obstruction_divisor(residue, modulus).unwrap().is_some());
}

#[test]
fn empty_projection_is_never_primitive() {
    // `extract_primitive_into` starts the chain at the modulus, which is at
    // least two, and an empty projection runs the scan zero times, so the
    // chain can never reach one. That must agree with the certificate, which
    // an empty projection also fails because every scalar annihilates it. The
    // agreement is the invariant worth pinning: the extraction and its
    // certificate must not disagree about the degenerate case.
    for modulus in [2u128, 4, 6, 7, 9, 12, (1u128 << 127) - 1] {
        assert!(
            !check_primitive_certificate(&[1, 1, 1], &[], modulus).unwrap(),
            "empty projection passed the certificate at modulus {modulus}"
        );

        let mut scratch = vec![0u128; module_elimination_workspace_size(2).unwrap()];
        let mut module = SolutionModule::new(&mut scratch, 2, modulus).unwrap();
        let mut generator = vec![0u128; 2];

        // On the identity basis, where a non-empty projection would succeed.
        assert!(module.extract_primitive_into(&[0], &mut generator).unwrap());
        assert!(!module.extract_primitive_into(&[], &mut generator).unwrap());
        assert!(generator.iter().all(|&entry| entry == 0));

        // And after a row has reduced the module.
        module.push_row(&[1, 0]).unwrap();
        assert!(!module.extract_primitive_into(&[], &mut generator).unwrap());
        assert!(generator.iter().all(|&entry| entry == 0));
    }
}

#[test]
fn composite_modulus_negative_controls() {
    // Modulus 6 with the row (2, 3). Neither coordinate is a unit on every
    // component - 3 is a unit mod 2, 2 is a unit mod 3 - so each single
    // coordinate is rejected while the pair succeeds. A rejection here must be
    // specific to the projection, not a blanket failure of the system.
    let mut scratch = vec![0u128; module_elimination_workspace_size(2).unwrap()];
    let mut module = SolutionModule::new(&mut scratch, 2, 6).unwrap();
    module.push_row(&[2, 3]).unwrap();
    let mut generator = vec![0u128; 2];
    assert!(!module.extract_primitive_into(&[0], &mut generator).unwrap());
    assert!(!module.extract_primitive_into(&[1], &mut generator).unwrap());
    assert!(module
        .extract_primitive_into(&[0, 1], &mut generator)
        .unwrap());
    assert!(check_primitive_certificate(&generator, &[0, 1], 6).unwrap());
    // The same vector is not primitive on either coordinate alone.
    assert!(!check_primitive_certificate(&generator, &[0], 6).unwrap());
    assert!(!check_primitive_certificate(&generator, &[1], 6).unwrap());

    // A prime-power modulus where the constrained coordinate keeps a factor of
    // the prime for every member, so no projection onto it alone can generate.
    let mut scratch = vec![0u128; module_elimination_workspace_size(2).unwrap()];
    let mut module = SolutionModule::new(&mut scratch, 2, 9).unwrap();
    module.push_row(&[3, 0]).unwrap();
    let mut generator = vec![0u128; 2];
    assert!(!module.extract_primitive_into(&[0], &mut generator).unwrap());
    assert!(module
        .extract_primitive_into(&[0, 1], &mut generator)
        .unwrap());

    // The certificate rejects a genuine module member whose projection is not
    // primitive, so passing the rows is not sufficient on its own.
    let member = [3u128, 0];
    assert_eq!(pairing(&[3, 0], &member, 9), 0);
    assert!(!check_primitive_certificate(&member, &[0, 1], 9).unwrap());
}

#[test]
fn the_sharpened_divisor_is_not_the_minimal_one() {
    // Documented limit, made executable. With modulus p^3 and a pairing of p
    // every prime of the modulus divides the pairing, so the unitary part is
    // trivial and the modulus itself is returned - valid, because the pairing
    // is nonzero modulo it, but not minimal.
    for prime in [2u128, 3, 5, (1u128 << 31) - 1] {
        let modulus = prime.pow(3);
        assert_eq!(
            unitary_split(modulus, prime, modulus).unwrap(),
            (modulus, 1)
        );
        assert_eq!(
            obstruction_divisor(prime, modulus).unwrap(),
            Some(modulus),
            "the trivial unitary part must fall back to the modulus"
        );

        // A strictly smaller divisor would have served.
        let smaller = prime * prime;
        assert_eq!(modulus % smaller, 0);
        assert_ne!(prime % smaller, 0);

        // The minimal divisor is the prime power one above the pairing's
        // valuation, so naming it means naming the prime. On this shape the
        // gcd substitute happens to reach it, which is why it is tempting.
        assert_eq!(modulus / gcd(modulus, prime), smaller);
    }

    // It is not sound in general. For modulus 12 and pairing 6 it returns a
    // divisor *of* the pairing, so it is not a valid obstruction divisor at
    // all, which is why it is not used as a fallback.
    let (modulus, paired) = (12u128, 6u128);
    let substitute = modulus / gcd(modulus, paired);
    assert_eq!(substitute, 2);
    assert_eq!(paired % substitute, 0, "the substitute divides the pairing");
    assert_eq!(
        obstruction_divisor(paired, modulus).unwrap(),
        Some(modulus),
        "the implementation falls back to the modulus instead"
    );

    // And where it is valid it still need not be minimal: for modulus 16 and
    // pairing 2 it gives 8, while 4 serves.
    let (modulus, paired) = (16u128, 2u128);
    let substitute = modulus / gcd(modulus, paired);
    assert_eq!(substitute, 8);
    assert_ne!(paired % substitute, 0, "valid, but not minimal");
    let minimal = 4u128;
    assert!(minimal < substitute && modulus % minimal == 0 && paired % minimal != 0);
}
