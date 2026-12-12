use riemann_encabulator::charpoly::{CharacteristicWorkspace, ShiftError};
use riemann_encabulator::elimination::{RankWorkspace, RankWorkspaceSize};
use riemann_encabulator::inertia::{congruence_workspace_size, CongruenceOutput, PivotBlock};
use riemann_encabulator::pencil::{check_generalized_pair, GeneralizedPair, PencilError};
use riemann_encabulator::sylvester::{
    check_polynomial_separation, check_separation_certificate, check_sylvester_kernel_witness,
    polynomial_separation_into, polynomial_separation_workspace_size, separation_certificate,
    separation_workspace_size, sylvester_apply_into, sylvester_matrix_into, KernelVerdict,
    PolynomialSeparation, SeparationCertificate, SeparationWorkspace, SylvesterError,
    SylvesterScratch,
};
use riemann_encabulator::wide::{Rational128, Rational128Matrix, WideError};

fn integer(value: i128) -> Rational128 {
    Rational128::from_i128(value)
}

fn reference(identity: &str) -> Vec<Rational128> {
    include_str!("fixtures/p22b_production.tsv")
        .lines()
        .find_map(|row| row.split_once('\t').filter(|(id, _)| *id == identity))
        .unwrap()
        .1
        .split(',')
        .map(|entry| {
            let (n, d) = entry.split_once('/').unwrap_or((entry, "1"));
            Rational128::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
        })
        .collect()
}

struct RankStorage {
    integers: Vec<i128>,
    indices: Vec<usize>,
    rationals: Vec<Rational128>,
}

impl RankStorage {
    fn new(size: RankWorkspaceSize) -> Self {
        Self {
            integers: vec![0; size.integers],
            indices: vec![0; size.indices],
            rationals: vec![Rational128::ZERO; size.rationals],
        }
    }

    fn workspace(&mut self) -> RankWorkspace<'_> {
        RankWorkspace {
            integers: &mut self.integers,
            indices: &mut self.indices,
            rationals: &mut self.rationals,
        }
    }
}

fn pair<'a>(
    n: usize,
    h: &'a [Rational128],
    g: &'a [Rational128],
) -> Result<GeneralizedPair<'a>, PencilError> {
    let size = congruence_workspace_size(n).unwrap();
    let mut perm = vec![0; size.permutation];
    let mut lower = vec![Rational128::ZERO; size.lower];
    let mut pivots = vec![PivotBlock::Zero; size.pivots];
    let mut scratch = RankStorage::new(size.scratch);
    check_generalized_pair(
        Rational128Matrix::new(n, n, h).unwrap(),
        Rational128Matrix::new(n, n, g).unwrap(),
        CongruenceOutput {
            permutation: &mut perm,
            lower: &mut lower,
            pivots: &mut pivots,
        },
        scratch.workspace(),
    )
}

struct SeparationStorage {
    dense: Vec<Rational128>,
    kernel: Vec<Rational128>,
    rank: RankStorage,
}

impl SeparationStorage {
    fn new(e: usize, o: usize, cap: usize) -> Self {
        let size = separation_workspace_size(e, o, cap).unwrap();
        Self {
            dense: vec![Rational128::ZERO; size.dense],
            kernel: vec![Rational128::ZERO; size.kernel],
            rank: RankStorage::new(size.rank),
        }
    }

    fn workspace(&mut self) -> SeparationWorkspace<'_> {
        SeparationWorkspace {
            dense: &mut self.dense,
            kernel: &mut self.kernel,
            rank: self.rank.workspace(),
        }
    }
}

struct PolynomialStorage {
    output: Vec<Rational128>,
    bezout: Vec<Rational128>,
    matrix: Vec<Rational128>,
    integers: Vec<i128>,
    indices: Vec<usize>,
    interpolation: Vec<Rational128>,
}

impl PolynomialStorage {
    fn new(domain: usize, codomain: usize) -> Self {
        let (output, bezout, size) =
            polynomial_separation_workspace_size(domain, codomain).unwrap();
        Self {
            output: vec![Rational128::ZERO; output],
            bezout: vec![Rational128::ZERO; bezout],
            matrix: vec![Rational128::ZERO; size.matrix],
            integers: vec![0; size.integers],
            indices: vec![0; size.indices],
            interpolation: vec![Rational128::ZERO; size.interpolation],
        }
    }

    fn discover<'a>(
        &'a mut self,
        domain: GeneralizedPair<'_>,
        codomain: GeneralizedPair<'_>,
        points: &'a [Rational128],
    ) -> Result<Option<PolynomialSeparation<'a>>, ShiftError> {
        polynomial_separation_into(
            domain,
            codomain,
            points,
            &mut self.output,
            CharacteristicWorkspace {
                matrix: &mut self.matrix,
                integers: &mut self.integers,
                indices: &mut self.indices,
                interpolation: &mut self.interpolation,
            },
            &mut self.bezout,
        )
    }
}

#[test]
fn generalized_pair_requires_actual_symmetric_form_and_spd_metric() {
    let positive = [2, 1, 1, 2].map(integer);
    let symmetric_form = [0, 1, 1, 0].map(integer);
    let expected = reference("REF-P22B-PENCIL-SPD");
    assert!(expected[0] > Rational128::ZERO && expected[1] == Rational128::ZERO);
    assert!(pair(2, &symmetric_form, &positive).is_ok());
    assert!(matches!(
        pair(2, &symmetric_form, &symmetric_form),
        Err(PencilError::MetricNotPositiveDefinite)
    ));
    let singular = [1, 1, 1, 1].map(integer);
    assert!(matches!(
        pair(2, &symmetric_form, &singular),
        Err(PencilError::MetricNotPositiveDefinite)
    ));
    let asymmetric = [1, 1, 2, 1].map(integer);
    assert!(matches!(
        pair(2, &asymmetric, &positive),
        Err(PencilError::AsymmetricForm)
    ));
    assert!(matches!(
        pair(2, &positive, &asymmetric),
        Err(PencilError::AsymmetricMetric)
    ));
    assert!(pair(0, &[], &[]).is_ok());
    println!("RUST_REFERENCE_CASE REF-P22B-PENCIL-SPD: PASS");
}

#[test]
fn rectangular_application_matches_basis_and_full_contraction() {
    let he = [2, 1, 1, -1].map(integer);
    let ge = [3, 1, 1, 2].map(integer);
    let ho = [1, 2, -1, 2, 0, 1, -1, 1, 3].map(integer);
    let go = [4, 1, 0, 1, 3, 1, 0, 1, 2].map(integer);
    let domain = pair(2, &he, &ge).unwrap();
    let codomain = pair(3, &ho, &go).unwrap();
    let vector = [1, 2, 0, -1, 3, 1].map(integer);
    let mut result = [Rational128::ZERO; 6];
    let mut scratch = [Rational128::ZERO; 6];
    let matrix = Rational128Matrix::new(3, 2, &vector).unwrap();
    sylvester_apply_into(domain, codomain, matrix, &mut result, &mut scratch).unwrap();
    // Independently computed as a direct double sum in original coordinates.
    let expected: [Rational128; 6] = reference("REF-P22B-RECTANGULAR-ACTION").try_into().unwrap();
    assert_eq!(result, expected);

    let mut operator = [Rational128::ZERO; 36];
    let operator = sylvester_matrix_into(domain, codomain, 6, &mut operator).unwrap();
    for position in 0..6 {
        let mut basis = [Rational128::ZERO; 6];
        basis[position] = Rational128::ONE;
        let v = Rational128Matrix::new(3, 2, &basis).unwrap();
        sylvester_apply_into(domain, codomain, v, &mut result, &mut scratch).unwrap();
        for (row, &entry) in result.iter().enumerate() {
            assert_eq!(operator.get(row, position), Some(entry));
        }
    }

    let he_shifted: [_; 4] = std::array::from_fn(|i| {
        he[i]
            .checked_add(ge[i].checked_mul(integer(7)).unwrap())
            .unwrap()
    });
    let ho_shifted: [_; 9] = std::array::from_fn(|i| {
        ho[i]
            .checked_add(go[i].checked_mul(integer(7)).unwrap())
            .unwrap()
    });
    let shifted_domain = pair(2, &he_shifted, &ge).unwrap();
    let shifted_codomain = pair(3, &ho_shifted, &go).unwrap();
    sylvester_apply_into(
        shifted_domain,
        shifted_codomain,
        matrix,
        &mut result,
        &mut scratch,
    )
    .unwrap();
    assert_eq!(result, expected);
    let he_identity_shift = [9, 1, 1, 6].map(integer);
    let ho_identity_shift = [8, 2, -1, 2, 7, 1, -1, 1, 10].map(integer);
    let wrong_domain = pair(2, &he_identity_shift, &ge).unwrap();
    let wrong_codomain = pair(3, &ho_identity_shift, &go).unwrap();
    sylvester_apply_into(
        wrong_domain,
        wrong_codomain,
        matrix,
        &mut result,
        &mut scratch,
    )
    .unwrap();
    assert_ne!(result, expected);
    println!("RUST_REFERENCE_CASE REF-P22B-RECTANGULAR-ACTION: PASS");
}

#[test]
fn witness_contractions_preserve_coordinate_order_and_signed_overflow() {
    let id = [1, 0, 0, 1].map(integer);
    let form = [2, -1, -1, 3].map(integer);
    let pencil = pair(2, &form, &id).unwrap();
    let check = |entries: &[Rational128]| {
        check_sylvester_kernel_witness(
            pencil,
            pencil,
            Rational128Matrix::new(2, 2, entries).unwrap().transpose(),
        )
    };
    assert_eq!(check(&id), Ok(KernelVerdict::Verified));
    assert_eq!(check(&form), Ok(KernelVerdict::Verified));
    assert_eq!(
        check(&[1, 0, 0, -1].map(integer)),
        Ok(KernelVerdict::NonzeroResidual { row: 0, column: 1 })
    );
    assert_eq!(
        check(&[0, 0, 0, i128::MIN].map(integer)),
        Err(SylvesterError::Arithmetic(WideError::Overflow))
    );
    assert_eq!(
        check_sylvester_kernel_witness(pencil, pencil, Rational128Matrix::new(1, 4, &id).unwrap()),
        Err(SylvesterError::DimensionMismatch)
    );
}

#[test]
fn spectral_ratios_govern_collision_and_supplied_evidence() {
    let one = [integer(1)];
    let two = [integer(2)];
    let four = [integer(4)];
    let domain = pair(1, &two, &one).unwrap(); // generalized value 2
    let colliding = pair(1, &four, &two).unwrap(); // generalized value 2
    let separated = pair(1, &two, &two).unwrap(); // generalized value 1
    let expected = reference("REF-P22B-PHYSICAL-COLLISION");
    let mut storage = SeparationStorage::new(1, 1, 1);
    let SeparationCertificate::Collision(witness) =
        separation_certificate(domain, colliding, 1, storage.workspace()).unwrap()
    else {
        panic!("expected a collision")
    };
    assert_eq!(
        check_sylvester_kernel_witness(domain, colliding, witness),
        Ok(KernelVerdict::Verified)
    );
    assert_eq!(
        check_sylvester_kernel_witness(domain, separated, witness),
        Ok(KernelVerdict::NonzeroResidual { row: 0, column: 0 })
    );
    let zero = [Rational128::ZERO];
    let zero = Rational128Matrix::new(1, 1, &zero).unwrap();
    assert_eq!(
        check_sylvester_kernel_witness(domain, colliding, zero),
        Ok(KernelVerdict::ZeroWitness)
    );

    let SeparationCertificate::Separated(rank) =
        separation_certificate(domain, separated, 1, storage.workspace()).unwrap()
    else {
        panic!("expected separation")
    };
    let mut dense = [Rational128::ZERO];
    let mut minor = [Rational128::ZERO];
    assert_eq!(
        check_separation_certificate(domain, separated, 1, rank, &mut dense, &mut minor),
        Ok(true)
    );
    assert_eq!(
        check_separation_certificate(domain, colliding, 1, rank, &mut dense, &mut minor),
        Ok(false)
    );
    assert_eq!(expected, [Rational128::ONE, Rational128::ZERO]);
    println!("RUST_REFERENCE_CASE REF-P22B-PHYSICAL-COLLISION: PASS");
}

#[test]
fn manuscript_limiting_carriers_at_cutoff_three() {
    let nodes = [1, 2, 3];
    let squared = nodes.map(|node| node * node);
    let even = [5, -8, 3];
    let odd = std::array::from_fn::<_, 3, _>(|i| nodes[i] * even[i]);
    assert_eq!(even.iter().sum::<i128>(), 0);
    assert_eq!((0..3).map(|i| squared[i] * even[i]).sum::<i128>(), 0);
    assert_eq!((0..3).map(|i| odd[i] / nodes[i]).sum::<i128>(), 0);
    assert_eq!((0..3).map(|i| nodes[i] * odd[i]).sum::<i128>(), 0);
    let compress = |frame: [i128; 3]| {
        let g = frame.iter().map(|x| x * x).sum::<i128>();
        let h = (0..3)
            .map(|i| squared[i] * frame[i] * frame[i])
            .sum::<i128>();
        (integer(h), integer(g), Rational128::new(h, g).unwrap())
    };
    let (he, ge, lambda_e) = compress(even);
    let (ho, go, lambda_o) = compress(odd);
    assert_eq!(lambda_e, Rational128::new(181, 49).unwrap());
    assert_eq!(lambda_o, Rational128::new(889, 181).unwrap());
    assert_eq!(
        reference("REF-P22B-PAPER-K3-LIMIT"),
        [he, ge, lambda_e, ho, go, lambda_o]
    );
    let (he, ge, ho, go) = ([he], [ge], [ho], [go]);
    let domain = pair(1, &he, &ge).unwrap();
    let codomain = pair(1, &ho, &go).unwrap();
    let mut storage = SeparationStorage::new(1, 1, 1);
    let SeparationCertificate::Separated(rank) =
        separation_certificate(domain, codomain, 1, storage.workspace()).unwrap()
    else {
        panic!("limiting K=3 pencils must be separated")
    };
    assert!(check_separation_certificate(
        domain,
        codomain,
        1,
        rank,
        &mut [Rational128::ZERO],
        &mut [Rational128::ZERO],
    )
    .unwrap());
    println!("RUST_REFERENCE_CASE REF-P22B-PAPER-K3-LIMIT: PASS");
}

#[test]
fn rectangular_collision_witness_retains_physical_coordinate_shape() {
    let he = [2, 0, 0, 6].map(integer);
    let ge = [1, 0, 0, 2].map(integer);
    let ho = [9, 0, 0, 0, 8, 0, 0, 0, 7].map(integer);
    let go = [3, 0, 0, 0, 2, 0, 0, 0, 1].map(integer);
    let domain = pair(2, &he, &ge).unwrap(); // generalized values 2, 3
    let codomain = pair(3, &ho, &go).unwrap(); // generalized values 3, 4, 7
    let mut storage = SeparationStorage::new(2, 3, 6);
    let SeparationCertificate::Collision(witness) =
        separation_certificate(domain, codomain, 6, storage.workspace()).unwrap()
    else {
        panic!("expected a collision")
    };
    assert_eq!((witness.rows(), witness.cols()), (3, 2));
    assert_eq!(witness.get(0, 1), Some(integer(-1)));
    let mut result = [integer(99); 6];
    let mut scratch = [Rational128::ZERO; 6];
    sylvester_apply_into(domain, codomain, witness, &mut result, &mut scratch).unwrap();
    assert_eq!(result, [Rational128::ZERO; 6]);
}

#[test]
fn empty_shapes_and_dense_limits_preflight() {
    let empty = pair(0, &[], &[]).unwrap();
    let one = [Rational128::ONE];
    let unit = pair(1, &one, &one).unwrap();
    let mut storage = SeparationStorage::new(0, 1, 0);
    let SeparationCertificate::Separated(rank) =
        separation_certificate(empty, unit, 0, storage.workspace()).unwrap()
    else {
        panic!("expected vacuous separation")
    };
    assert_eq!(
        check_separation_certificate(empty, unit, 0, rank, &mut [], &mut []),
        Ok(true)
    );
    assert_eq!(
        check_sylvester_kernel_witness(empty, unit, Rational128Matrix::new(1, 0, &[]).unwrap()),
        Ok(KernelVerdict::ZeroWitness)
    );
    assert!(matches!(
        sylvester_apply_into(
            empty,
            unit,
            Rational128Matrix::new(0, 1, &[]).unwrap(),
            &mut [],
            &mut []
        ),
        Err(SylvesterError::DimensionMismatch)
    ));
    assert_eq!(
        sylvester_apply_into(
            empty,
            unit,
            Rational128Matrix::new(1, 0, &[]).unwrap(),
            &mut [],
            &mut []
        ),
        Ok(())
    );

    let mut sentinel = [integer(99)];
    assert!(matches!(
        sylvester_matrix_into(unit, unit, 0, &mut sentinel),
        Err(SylvesterError::DenseOrderLimit {
            requested: 1,
            maximum: 0
        })
    ));
    assert_eq!(sentinel, [integer(99)]);
    let scalar = Rational128Matrix::new(1, 1, &one).unwrap();
    assert_eq!(
        sylvester_apply_into(unit, unit, scalar, &mut sentinel, &mut []),
        Err(SylvesterError::InsufficientWorkspace {
            scratch: SylvesterScratch::Application,
            required: 1,
            available: 0,
        })
    );
    assert_eq!(sentinel, [integer(99)]);
    assert_eq!(
        separation_workspace_size(usize::MAX, 2, usize::MAX),
        Err(SylvesterError::SizeOverflow)
    );
}

#[test]
fn mixed_coordinates_recover_a_genuine_rank_dependency() {
    // Apply invertible upper triangular basis changes to diagonal pairs
    // with values (2,3) and (3,4,7). The common value is exactly 3.
    let he = [2, 2, 2, 8].map(integer);
    let ge = [1, 1, 1, 3].map(integer);
    let ho = [9, 9, 9, 9, 17, 17, 9, 17, 24].map(integer);
    let go = [3, 3, 3, 3, 5, 5, 3, 5, 6].map(integer);
    let domain = pair(2, &he, &ge).unwrap();
    let codomain = pair(3, &ho, &go).unwrap();
    let mut storage = SeparationStorage::new(2, 3, 6);
    let SeparationCertificate::Collision(witness) =
        separation_certificate(domain, codomain, 6, storage.workspace()).unwrap()
    else {
        panic!("expected a collision");
    };
    assert_eq!(witness.get(0, 0), Some(integer(1)));
    assert_eq!(witness.get(0, 1), Some(integer(-1)));

    let shifted_form: [_; 9] = std::array::from_fn(|i| ho[i].checked_add(go[i]).unwrap());
    let shifted = pair(3, &shifted_form, &go).unwrap(); // values (4,5,8)
    let SeparationCertificate::Separated(rank) =
        separation_certificate(domain, shifted, 6, storage.workspace()).unwrap()
    else {
        panic!("expected separation");
    };
    let mut dense = [Rational128::ZERO; 36];
    let mut minor = [Rational128::ZERO; 36];
    assert_eq!(
        check_separation_certificate(domain, shifted, 6, rank, &mut dense, &mut minor),
        Ok(true)
    );
    assert_eq!(
        check_separation_certificate(domain, codomain, 6, rank, &mut dense, &mut minor),
        Ok(false)
    );

    let points = [0, 1, 2, 3].map(integer);
    let mut compact = PolynomialStorage::new(2, 3);
    assert_eq!(compact.matrix.len(), 9);
    assert!(compact
        .discover(domain, codomain, &points)
        .unwrap()
        .is_none());
    let claim = compact.discover(domain, shifted, &points).unwrap().unwrap();
    assert_eq!(claim.domain.coefficients, &[12, -10, 2].map(integer));
    assert_eq!(
        claim.codomain.coefficients,
        &[960, -552, 102, -6].map(integer)
    );
    let mut matrix = [Rational128::ZERO; 9];
    let mut rows = [0; 3];
    let separated = check_polynomial_separation(domain, shifted, &claim, &mut matrix, &mut rows)
        .unwrap()
        .unwrap();
    assert!(
        check_polynomial_separation(domain, codomain, &claim, &mut matrix, &mut rows)
            .unwrap()
            .is_none()
    );

    let proposed = [1, 2, 0, -1, 3, 1].map(integer);
    let v = Rational128Matrix::new(3, 2, &proposed).unwrap();
    let operator = sylvester_matrix_into(domain, shifted, 6, &mut dense).unwrap();
    let mut rhs: [_; 6] = std::array::from_fn(|i| {
        (0..6).fold(Rational128::ZERO, |sum, j| {
            let term = operator
                .get(i, j)
                .unwrap()
                .checked_mul(proposed[j])
                .unwrap();
            sum.checked_add(term).unwrap()
        })
    });
    let [mut out, mut scratch] = [[Rational128::ZERO; 6]; 2];
    assert_eq!(
        separated.check_solution(
            v,
            Rational128Matrix::new(3, 2, &rhs).unwrap(),
            &mut out,
            &mut scratch
        ),
        Ok(true)
    );
    rhs[5] = rhs[5].checked_add(Rational128::ONE).unwrap();
    assert_eq!(
        separated.check_solution(
            v,
            Rational128Matrix::new(3, 2, &rhs).unwrap(),
            &mut out,
            &mut scratch
        ),
        Ok(false)
    );
    let forged = PolynomialSeparation {
        constant: claim.constant.checked_neg().unwrap(),
        ..claim
    };
    assert!(
        check_polynomial_separation(domain, shifted, &forged, &mut matrix, &mut rows)
            .unwrap()
            .is_none()
    );
}

#[test]
fn compact_separation_handles_empty_orders_and_rejects_bad_work_or_shifts() {
    let empty = pair(0, &[], &[]).unwrap();
    let one = [Rational128::ONE];
    let nonempty = pair(1, &one, &one).unwrap();
    let points = [Rational128::ZERO, Rational128::ONE];
    let mut compact = PolynomialStorage::new(0, 1);
    let claim = compact.discover(empty, nonempty, &points).unwrap().unwrap();
    assert_eq!(claim.constant, Rational128::ONE);
    let checked =
        check_polynomial_separation(empty, nonempty, &claim, &mut [Rational128::ZERO], &mut [0])
            .unwrap()
            .unwrap();
    let rectangular = Rational128Matrix::new(1, 0, &[]).unwrap();
    assert_eq!(
        checked.check_solution(rectangular, rectangular, &mut [], &mut []),
        Ok(true)
    );
    assert_eq!(
        compact
            .discover(empty, nonempty, &[Rational128::ONE; 2])
            .err(),
        Some(ShiftError::DuplicateShift)
    );
    assert_eq!(
        compact.discover(empty, nonempty, &points[..1]).err(),
        Some(ShiftError::ShiftCount)
    );
    compact.bezout.pop();
    compact.output.fill(integer(99));
    assert_eq!(
        compact.discover(empty, nonempty, &points).err(),
        Some(ShiftError::InsufficientWorkspace)
    );
    assert!(compact.output.iter().all(|&x| x == integer(99)));
    assert_eq!(
        polynomial_separation_workspace_size(usize::MAX, 1).err(),
        Some(ShiftError::SizeOverflow)
    );
}
