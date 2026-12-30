//! A one-way obstruction when A has no polynomial inverse.
use super::*;

// Since d(0) is ±1, a polynomial quotient has a unique prefix of length
// deg(f)-deg(d)+1. Multiplying back checks every omitted coefficient too.
pub(super) fn divide(f: &Polynomial, d: &Polynomial) -> Option<Polynomial> {
    let count = f.0.len().saturating_sub(d.0.len() - 1);
    let q = f.quotient(d, count).ok()?;
    if q.0.iter().any(|a| a.bits() > 512) {
        return None;
    }
    let mut remainder = f.clone();
    remainder.add_product(d, &q, true);
    remainder.0.is_empty().then_some(q)
}

pub(super) fn detect(problem: &Problem, reduction: &Reduction) -> Option<(Value, Value)> {
    // H = -C adj(A)/d may be polynomial even if A⁻¹ is not. Then
    // [H I] D = [0 F+HB] and [H I] is filtered, with a filtered section
    // on output coordinates. It need not give a contraction.
    let mut ca = problem.c.product(&reduction.adj);
    for f in ca.rows.iter_mut().flatten() {
        *f = divide(f, &reduction.det)?;
    }
    let residual = ca
        .product(&problem.b)
        .sub_from_scaled(&Polynomial::one(), &problem.f);
    if residual
        .rows
        .iter()
        .flatten()
        .flat_map(|f| &f.0)
        .any(|a| a.bits() > 512)
    {
        return None;
    }
    let (delay, m) = residual.monomial_quotient(&Polynomial::one())?;
    let (projected, _) = convergence(delay, &m, true);
    // Lift partial sums of a nonzero repeated cokernel class through the
    // section. Any finite-support limit would project to a finite-support
    // limit of those partial sums. A kernel or a finite head cannot do this.
    if projected["cokernel_free"] == 0 && projected["torsion"] == json!([]) {
        return None;
    }
    let mut h = ca;
    for f in h.rows.iter_mut().flatten() {
        f.negate();
    }
    let witness =
        json!({"correction":h.series(h.length()),"residual":residual.series(residual.length())});
    Some((projected, witness))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn query() -> Value {
        // d=-1+z, C=2d, F-2B=3z.
        json!({"kind":"causal_complex","objective":"strong","assembly":"direct_sum",
            "cells":[[1,1,1]],"bands":[[["-1","1"],["-2","2"]],[["1","0"],["2","3"]]]})
    }

    #[test]
    fn exact_projection_detects_free_and_torsion_but_never_supplies_an_inverse() {
        let mut q = query();
        let reply = solve(&q).unwrap();
        assert_eq!(
            reply["witness"]["projection"]["correction"],
            json!([[["-2"]]])
        );
        assert_eq!(
            reply["conclusion"]["projected_target"]["torsion"],
            json!(["3"])
        );
        assert_eq!(reply["conclusion"]["pivot_obstruction"], "infinite_inverse");
        assert_eq!(reply["conclusion"]["status"], "obstructed");
        assert!(reply["conclusion"]["convergence"].is_null());
        assert!(truncation(&q, 1).is_err());
        q["bands"][1][1][1] = json!("0");
        assert_eq!(
            solve(&q).unwrap()["conclusion"]["projected_target"]["cokernel_free"],
            1
        );
        q["objective"] = json!("compression");
        let reply = solve(&q).unwrap();
        assert_eq!(reply["conclusion"]["obstruction"], "infinite_inverse");
        assert!(reply["witness"].get("projection").is_none());
    }

    #[test]
    fn no_inference_from_prefix_division_head_or_kernel_alone() {
        let mut late = query();
        late["bands"][1][1][0] = json!("3");
        let mut head = query();
        head["bands"][1][1][1] = json!("1");
        let mut kernel = head.clone();
        kernel["cells"] = json!([[1, 2, 1]]);
        for band in kernel["bands"].as_array_mut().unwrap() {
            for row in band.as_array_mut().unwrap() {
                row.as_array_mut().unwrap().push(json!("0"));
            }
        }
        let mut mixed = query();
        mixed["bands"][0][1][1] = json!("3");
        for q in [late, head, kernel, mixed] {
            let reply = solve(&q).unwrap();
            assert_eq!(reply["conclusion"]["status"], "unknown");
            assert!(reply["witness"].get("projection").is_none());
        }
    }
}
