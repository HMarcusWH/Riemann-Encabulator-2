use riemann_encabulator::{
    signed_atoms::{
        canonical_atoms_into, check_canonical_atoms, jordan_mass, support_gap_empty,
        weighted_atomic_mass, Atom, Endpoint,
    },
    signed_spectral::{group_residues_into, response, SpectralAtom, SpectralError},
    wide::{Rational128 as Q, WideError},
};

const EMPTY: Atom = Atom {
    coordinate: Q::ZERO,
    mass: Q::ZERO,
};

fn q(value: &str) -> Q {
    let (n, d) = value.split_once('/').unwrap_or((value, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn atoms(field: &str) -> Vec<Atom> {
    if field == "-" {
        return Vec::new();
    }
    field
        .split(',')
        .map(|entry| {
            let (coordinate, mass) = entry.split_once(':').unwrap();
            Atom {
                coordinate: q(coordinate),
                mass: q(mass),
            }
        })
        .collect()
}

#[test]
fn x19_exact_coalescence_and_variation() {
    for line in include_str!("data/x19.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let [id, supplied, expected, weights, totals] = fields.as_slice() else {
            panic!("bad X19 fixture");
        };
        let supplied = atoms(supplied);
        let expected = atoms(expected);
        let weights: Vec<_> = if *weights == "-" {
            vec![]
        } else {
            weights.split(',').map(q).collect()
        };
        let totals: Vec<_> = totals.split(',').map(q).collect();
        let mut out = vec![EMPTY; supplied.len()];
        let table = canonical_atoms_into(&supplied, &mut out).unwrap();
        assert_eq!(table.entries(), expected, "{id}");
        let verified = check_canonical_atoms(&supplied, &expected)
            .unwrap()
            .unwrap();
        assert_eq!(verified.entries(), table.entries(), "{id}");
        let unweighted = jordan_mass(&table).unwrap();
        let weighted = weighted_atomic_mass(&table, &weights).unwrap();
        assert_eq!(
            [
                unweighted.positive,
                unweighted.negative,
                unweighted.variation,
                weighted.signed,
                weighted.variation
            ],
            totals.as_slice(),
            "{id}"
        );
        println!("RUST_REFERENCE_CASE {id}: PASS");
    }
}

#[test]
fn x19_support_boundary_and_incomplete_coalescence() {
    let supplied = atoms("0:5,0:-5,1:3,2:-4");
    let mut out = [EMPTY; 4];
    let table = canonical_atoms_into(&supplied, &mut out).unwrap();
    let o = Endpoint::Open;
    let c = Endpoint::Closed;
    assert_eq!(support_gap_empty(&table, q("0"), c, q("1"), o), Ok(true));
    assert_eq!(support_gap_empty(&table, q("0"), c, q("1"), c), Ok(false));
    assert_eq!(support_gap_empty(&table, q("1"), c, q("1"), c), Ok(false));
    assert_eq!(support_gap_empty(&table, q("1"), o, q("1"), c), Ok(true));
    assert_eq!(support_gap_empty(&table, q("1"), c, q("1"), o), Ok(true));
    assert_eq!(
        support_gap_empty(&table, q("2"), c, q("1"), c),
        Err(WideError::InvalidDomain)
    );
    for bad in [
        "0:0,1:3,2:-4",
        "1:3",
        "1:6,2:-4",
        "2:-4,1:3",
        "1:1,1:2,2:-4",
    ] {
        assert!(
            check_canonical_atoms(&supplied, &atoms(bad))
                .unwrap()
                .is_none(),
            "{bad}"
        );
    }
}

#[test]
fn x19_strict_spectral_poles_keep_canceled_groups() {
    let supplied = [
        SpectralAtom {
            pole: Q::ONE,
            residue: q("4"),
        },
        SpectralAtom {
            pole: Q::ONE,
            residue: q("-4"),
        },
    ];
    let mut out = supplied;
    let count = group_residues_into(&supplied, &mut out).unwrap();
    assert_eq!(count, 1);
    assert_eq!(out[0].residue, Q::ZERO);
    assert_eq!(
        response(&out[..count], Q::ONE),
        Err(SpectralError::ShiftAtPole { index: 0 })
    );
}

#[test]
fn cancellation_replays_even_when_the_input_prefix_overflows() {
    let atom = |mass| Atom {
        coordinate: Q::ONE,
        mass: Q::from_i128(mass),
    };
    for high in [i128::MAX, i128::MIN] {
        for values in [
            [high, 1, -1],
            [high, -1, 1],
            [1, high, -1],
            [1, -1, high],
            [-1, high, 1],
            [-1, 1, high],
        ] {
            let input = values.map(atom);
            let mut out = [EMPTY; 3];
            let canonical = canonical_atoms_into(&input, &mut out).unwrap();
            assert_eq!(canonical.entries(), &[atom(high)]);
            assert!(check_canonical_atoms(&input, canonical.entries())
                .unwrap()
                .is_some());
            for wrong in [&[][..], &[atom(1)][..]] {
                assert!(check_canonical_atoms(&input, wrong).unwrap().is_none());
            }
        }
    }
    // Equal masses must be consumed separately, including for a vanished group.
    let m = i128::MAX;
    let input = [m, m, -m, -m].map(atom);
    assert!(check_canonical_atoms(&input, &[]).unwrap().is_some());
    assert!(check_canonical_atoms(&input, &[atom(1)]).unwrap().is_none());
    assert!(matches!(
        check_canonical_atoms(&[atom(m), atom(1)], &[]),
        Err(WideError::Overflow)
    ));
}
