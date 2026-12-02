use riemann_encabulator::{
    atomic_spectral::{
        group_pole_terms_into, isolated_pole, ordinary_pole_derivative, rational_isolation_radius,
        rational_pole_jets, signed_laplace_coefficient, verify_isolation, verify_isolation_radius,
        Isolation, IsolationDisk, IsolationRequest, PoleError, PolePoint, PoleTerm,
    },
    wide::{Rational128 as Q, WideError},
};

fn q(input: &str) -> Q {
    let (n, d) = input.split_once('/').unwrap_or((input, "1"));
    Q::new(n.parse().unwrap(), d.parse().unwrap()).unwrap()
}

fn parse_list<T>(input: &str, parse: impl Fn(&str) -> T) -> Vec<T> {
    if input == "-" {
        Vec::new()
    } else {
        input.split(',').map(parse).collect()
    }
}

fn term(pole: &str, order: u64, coefficient: &str) -> PoleTerm {
    PoleTerm {
        pole: q(pole),
        order,
        coefficient: q(coefficient),
    }
}

fn parse_term(input: &str) -> PoleTerm {
    let (pole, tail) = input.split_once(':').unwrap();
    let (order, value) = tail.split_once(':').unwrap();
    term(pole, order.parse().unwrap(), value)
}

fn point(real: &str, imaginary: &str) -> PolePoint {
    PolePoint {
        real: q(real),
        imaginary: q(imaginary),
    }
}

fn parse_point(input: &str) -> PolePoint {
    let (real, imaginary) = input.split_once(':').unwrap();
    point(real, imaginary)
}

fn request(sigma: &str, lower: &str, upper: &str, cap: &str) -> IsolationRequest {
    IsolationRequest {
        sigma: q(sigma),
        lower: q(lower),
        upper: q(upper),
        radius_cap: (cap != "-").then(|| q(cap)),
    }
}

fn square(x: Q) -> Q {
    x.checked_mul(x).unwrap()
}

fn check_actual_disk(points: &[PolePoint], request: IsolationRequest, disk: IsolationDisk) {
    assert!(request.lower < disk.center_imaginary && disk.center_imaginary < request.upper);
    assert!(disk.squared_radius > Q::ZERO);
    if let Some(cap) = request.radius_cap {
        assert!(disk.squared_radius <= square(cap));
    }
    let inside = points
        .iter()
        .enumerate()
        .filter_map(|(i, point)| {
            let dx = request.sigma.checked_sub(point.real).unwrap();
            let dy = disk.center_imaginary.checked_sub(point.imaginary).unwrap();
            let distance_squared = square(dx).checked_add(square(dy)).unwrap();
            assert_ne!(distance_squared, disk.squared_radius);
            (distance_squared < disk.squared_radius).then_some(i)
        })
        .collect::<Vec<_>>();
    assert_eq!(inside, [disk.pole_index]);
}

#[test]
fn s07_fraction_jets_and_disk_cases() {
    for line in include_str!("data/s07.tsv").lines() {
        let fields = line.split('|').collect::<Vec<_>>();
        let key = fields[0];
        match &fields[1..] {
            ["J", center, n, terms, groups, expected] => {
                let center = q(center);
                let terms = parse_list(terms, parse_term);
                let mut workspace = vec![term("5", 1, "7"); terms.len()];
                let grouped = group_pole_terms_into(&terms, &mut workspace).unwrap();
                assert_eq!(grouped.original(), &terms, "{key}");
                assert_eq!(grouped.groups(), parse_list(groups, parse_term), "{key}");
                let mut out = vec![q("19"); n.parse().unwrap()];
                let result = rational_pole_jets(grouped, center, &mut out);
                if *expected == "POLE" {
                    assert_eq!(
                        result,
                        Err(PoleError::ShiftAtSurvivingPole { pole: center }),
                        "{key}"
                    );
                    assert!(out.iter().all(|&value| value == q("19")), "{key}");
                } else {
                    assert_eq!(result, Ok(()), "{key}");
                    assert_eq!(out, parse_list(expected, q), "{key}");
                }
            }
            ["D", sigma, lower, upper, cap, points, expected] => {
                let points = parse_list(points, parse_point);
                let request = request(sigma, lower, upper, cap);
                let outcome = isolated_pole(&points, request)
                    .unwrap_or_else(|error| panic!("{key}: {error}"));
                assert!(
                    verify_isolation(&points, request, outcome).unwrap(),
                    "{key}"
                );
                match (outcome, *expected) {
                    (Isolation::Isolated(disk), "DISK") => {
                        check_actual_disk(&points, request, disk)
                    }
                    (Isolation::Empty, "EMPTY") | (Isolation::NoDiskWithinCap, "CAP") => (),
                    _ => panic!("{key}: unexpected {outcome:?}, expected {expected}"),
                }
            }
            _ => panic!("unknown S07 fixture {key}"),
        }
        println!("RUST_REFERENCE_CASE {key}: PASS");
    }
}

#[test]
fn canceled_groups_are_retained_and_only_surviving_orders_reject() {
    let terms = [
        term("2", 3, "5"),
        term("2", 3, "-5"),
        term("3", 2, "2"),
        term("2", 1, "0"),
    ];
    let mut workspace = [term("9", 1, "7"); 4];
    let grouped = group_pole_terms_into(&terms, &mut workspace).unwrap();
    assert_eq!(grouped.original(), terms);
    assert_eq!(
        grouped.groups(),
        &[term("2", 1, "0"), term("2", 3, "0"), term("3", 2, "2")]
    );
    let mut out = [q("9"); 3];
    rational_pole_jets(grouped, q("2"), &mut out).unwrap();
    assert_eq!(out, [q("2"), q("4"), q("6")]);
    assert_eq!(
        rational_pole_jets(grouped, q("3"), &mut out),
        Err(PoleError::ShiftAtSurvivingPole { pole: q("3") })
    );
    assert_eq!(out, [q("2"), q("4"), q("6")]);

    let one_survives = [term("2", 1, "1"), terms[0], terms[1]];
    let grouped = group_pole_terms_into(&one_survives, &mut workspace).unwrap();
    assert_eq!(
        rational_pole_jets(grouped, q("2"), &mut []),
        Err(PoleError::ShiftAtSurvivingPole { pole: q("2") })
    );
}

#[test]
fn coefficient_conventions_and_preflight_are_explicit() {
    assert_eq!(ordinary_pole_derivative(q("3/2"), 3), Ok(q("9")));
    assert_eq!(signed_laplace_coefficient(q("3/2"), 3), Ok(q("-3/2")));
    assert_eq!(signed_laplace_coefficient(q("3/2"), 2), Ok(q("3/2")));
    assert_eq!(ordinary_pole_derivative(Q::ZERO, usize::MAX), Ok(Q::ZERO));
    assert_eq!(
        signed_laplace_coefficient(Q::from_i128(i128::MIN), 1),
        Err(PoleError::Arithmetic(WideError::Overflow))
    );

    let invalid = [term("1", 0, "0")];
    let mut workspace = [term("4", 1, "7")];
    assert_eq!(
        group_pole_terms_into(&invalid, &mut workspace),
        Err(PoleError::ZeroOrder { index: 0 })
    );
    assert_eq!(workspace, [term("4", 1, "7")]);
    let short = [term("1", 1, "1"), term("1", 2, "2")];
    assert_eq!(
        group_pole_terms_into(&short, &mut workspace),
        Err(PoleError::DimensionMismatch)
    );
    assert_eq!(workspace, [term("4", 1, "7")]);

    let large_order = [term("1", u64::MAX, "1")];
    let grouped = group_pole_terms_into(&large_order, &mut workspace).unwrap();
    let mut out = [Q::ZERO; 2];
    rational_pole_jets(grouped, Q::ZERO, &mut out).unwrap();
    assert_eq!(out, [Q::ONE, Q::from_i128(i128::from(u64::MAX))]);
}

#[test]
fn cap_feasible_intervals_do_not_use_only_the_midpoint() {
    let points = [point("0", "0")];
    let req = request("1", "-10", "1", "2");
    assert!(!verify_isolation(&points, req, Isolation::NoDiskWithinCap).unwrap());
    let Isolation::Isolated(disk) = isolated_pole(&points, req).unwrap() else {
        panic!("the cap-feasible center at zero must be found");
    };
    check_actual_disk(&points, req, disk);

    let boundary = [point("0", "6")];
    let strict = request("3", "0", "2", "5");
    assert_eq!(
        isolated_pole(&boundary, strict),
        Ok(Isolation::NoDiskWithinCap)
    );
    assert!(verify_isolation(&boundary, strict, Isolation::NoDiskWithinCap).unwrap());
    let feasible = request("3", "0", "2", "6");
    let Isolation::Isolated(disk) = isolated_pole(&boundary, feasible).unwrap() else {
        panic!("a positive inward step preserves cap slack");
    };
    check_actual_disk(&boundary, feasible, disk);
}

#[test]
fn perturbation_breaks_ties_and_respects_incoming_competitors() {
    let tied = [point("0", "-1"), point("0", "1")];
    let req = request("1", "-1/4", "1/4", "-");
    let Isolation::Isolated(disk) = isolated_pole(&tied, req).unwrap() else {
        panic!("tie must be separated");
    };
    assert_eq!(disk.pole_index, 1);
    assert!(disk.center_imaginary > Q::ZERO);
    check_actual_disk(&tied, req, disk);

    let close = [point("0", "0"), point("1/10", "9/20")];
    let req = request("1", "-1/10", "1/10", "-");
    let Isolation::Isolated(disk) = isolated_pole(&close, req).unwrap() else {
        panic!("incoming competitor must constrain the perturbation");
    };
    assert_eq!(disk.pole_index, 0);
    assert!(Q::ZERO < disk.center_imaginary && disk.center_imaginary < q("1/72"));
    check_actual_disk(&close, req, disk);
}

#[test]
fn radius_guards_are_squared_and_both_disk_boundaries_are_strict() {
    let points = [point("0", "0"), point("-1", "0")];
    let req = request("2", "-1", "1", "5/2");
    let disk = IsolationDisk {
        pole_index: 0,
        center_imaginary: Q::ZERO,
        squared_radius: q("25/4"),
    };
    assert!(verify_isolation(&points, req, Isolation::Isolated(disk)).unwrap());
    assert!(verify_isolation_radius(&points, req, 0, Q::ZERO, q("5/2")).unwrap());
    assert!(!verify_isolation_radius(&points, req, 0, Q::ZERO, q("3")).unwrap());
    let uncapped = IsolationRequest {
        radius_cap: None,
        ..req
    };
    assert!(!verify_isolation_radius(&points, uncapped, 0, Q::ZERO, q("5")).unwrap());
    for bad in [
        IsolationDisk {
            squared_radius: q("4"),
            ..disk
        },
        IsolationDisk {
            squared_radius: q("9"),
            ..disk
        },
        IsolationDisk {
            center_imaginary: req.lower,
            ..disk
        },
        IsolationDisk {
            pole_index: 1,
            ..disk
        },
        IsolationDisk {
            pole_index: 2,
            ..disk
        },
    ] {
        assert!(!verify_isolation(&points, uncapped, Isolation::Isolated(bad)).unwrap());
    }
    assert_eq!(rational_isolation_radius(&points, req, disk, 0), Ok(None));
    let radius = rational_isolation_radius(&points, req, disk, 10)
        .unwrap()
        .unwrap();
    assert!(
        verify_isolation_radius(&points, req, disk.pole_index, disk.center_imaginary, radius)
            .unwrap()
    );
    assert_eq!(
        rational_isolation_radius(
            &points,
            req,
            IsolationDisk {
                pole_index: 1,
                ..disk
            },
            10
        ),
        Err(PoleError::InvalidDisk)
    );
}

#[test]
fn malformed_inventory_and_capacity_are_distinct_from_empty_or_infeasible() {
    let req = request("1", "-1", "1", "1");
    assert_eq!(isolated_pole(&[], req), Ok(Isolation::Empty));
    assert!(verify_isolation(&[], req, Isolation::Empty).unwrap());
    assert!(!verify_isolation(&[], req, Isolation::NoDiskWithinCap).unwrap());
    assert_eq!(
        isolated_pole(&[], request("1", "1", "1", "1")),
        Err(PoleError::InvalidInterval)
    );
    assert_eq!(
        isolated_pole(&[], request("1", "-1", "1", "0")),
        Err(PoleError::NonpositiveCap)
    );
    assert_eq!(
        isolated_pole(&[point("1", "0")], req),
        Err(PoleError::PoleNotLeft { index: 0 })
    );
    assert_eq!(
        isolated_pole(&[point("0", "0"), point("0", "0")], req),
        Err(PoleError::DuplicatePoint { index: 1 })
    );
    let huge = IsolationRequest {
        sigma: Q::from_i128(i128::MAX),
        ..req
    };
    assert_eq!(
        isolated_pole(&[point("0", "0")], huge),
        Err(PoleError::Arithmetic(WideError::Overflow))
    );
    let large_cap = IsolationRequest {
        radius_cap: Some(Q::from_i128(i128::MAX)),
        ..req
    };
    assert_eq!(isolated_pole(&[], large_cap), Ok(Isolation::Empty));
    assert!(verify_isolation_radius(&[point("0", "0")], large_cap, 0, Q::ZERO, q("2")).unwrap());
}
