//! Small, exact, symmetric forms. Subspace vectors are stored by row.
use super::*;
pub(super) type Mat = Vec<Vec<Q>>;

pub(super) fn vector(v: &V, n: usize) -> Res<Vec<Q>> {
    need(array(v)?.len() == n, "vector dimension")?;
    array(v)?.iter().map(q).collect()
}
pub(super) fn vec_json(x: &[Q]) -> V {
    json!(x.iter().map(ToString::to_string).collect::<Vec<_>>())
}
pub(super) fn wire(a: &Mat) -> V {
    V::Array(a.iter().map(|r| vec_json(r)).collect())
}
pub(super) fn eye(n: usize) -> Mat {
    (0..n)
        .map(|i| (0..n).map(|j| int((i == j) as usize)).collect())
        .collect()
}
pub(super) fn dim(v: &V, m: &mut Meter) -> Res<usize> {
    let n = array(v)?.len();
    need((1..=64).contains(&n), "expected 1 to 64 rows")?;
    m.charge(n * n * n)?;
    Ok(n)
}
pub(super) fn matrix(v: &V, n: usize) -> Res<Mat> {
    if v == "identity" {
        return Ok(eye(n));
    }
    need(array(v)?.len() == n, "matrix size")?;
    let a: Mat = array(v)?.iter().map(|r| vector(r, n)).collect::<Res<_>>()?;
    need(
        (0..n).all(|i| (0..i).all(|j| a[i][j] == a[j][i])),
        "symmetric matrix required",
    )?;
    Ok(a)
}
pub(super) fn dot(a: &[Q], b: &[Q]) -> Q {
    debug_assert_eq!(a.len(), b.len());
    a.iter().zip(b).map(|(x, y)| x * y).sum()
}
pub(super) fn apply(a: &Mat, v: &[Q]) -> Vec<Q> {
    a.iter().map(|row| dot(row, v)).collect()
}
pub(super) fn transpose(a: &Mat) -> Mat {
    (0..a[0].len())
        .map(|i| a.iter().map(|row| row[i].clone()).collect())
        .collect()
}
pub(super) fn mul(a: &Mat, b: &Mat) -> Mat {
    let t = transpose(b);
    a.iter().map(|row| apply(&t, row)).collect()
}
pub(super) fn congruence(a: &Mat, rows: &Mat) -> Mat {
    mul(&mul(rows, a), &transpose(rows))
}
pub(super) fn add(a: &mut Mat, c: &Q, b: &Mat) {
    for (row, r) in a.iter_mut().zip(b) {
        for (x, y) in row.iter_mut().zip(r) {
            *x += c * y;
        }
    }
}
pub(super) fn basis(v: &V, n: usize) -> Res<Mat> {
    if v == "full" {
        return Ok(eye(n));
    }
    let rows = array(v)?;
    need(!rows.is_empty() && rows.len() <= n, "basis size")?;
    let b = rows.iter().map(|r| vector(r, n)).collect::<Res<Mat>>()?;
    need(
        inertia(congruence(&eye(n), &b))[0] == b.len(),
        "dependent basis",
    )?;
    Ok(b)
}
/// Positive, negative, zero inertia by rational symmetric elimination.
/// For an all-zero diagonal a nonzero off-diagonal yields a pivot on e_i+e_j.
pub(super) fn inertia(mut a: Mat) -> [usize; 3] {
    let n = a.len();
    let mut counts = [0; 3];
    for k in 0..n {
        if a[k][k].is_zero() {
            if let Some(i) = (k..n).find(|&i| !a[i][i].is_zero()) {
                a.swap(k, i);
                for r in &mut a {
                    r.swap(k, i)
                }
            } else if let Some(j) = (k + 1..n).find(|&j| !a[k][j].is_zero()) {
                a[k][k] = int(2) * &a[k][j];
                for i in k + 1..n {
                    let t = a[j][i].clone();
                    a[k][i] += t;
                    a[i][k] = a[k][i].clone();
                }
            } else {
                counts[2] += 1;
                continue;
            }
        }
        let pivot = a[k][k].clone();
        counts[usize::from(pivot.is_negative())] += 1;
        for i in k + 1..n {
            let z = &a[i][k] / &pivot;
            for j in i..n {
                let b = &z * &a[k][j];
                a[i][j] -= b;
                a[j][i] = a[i][j].clone();
            }
        }
    }
    counts
}
pub(super) fn inverse(mut a: Mat) -> Res<Mat> {
    let n = a.len();
    let mut b = eye(n);
    for k in 0..n {
        let i = (k..n)
            .find(|&i| !a[i][k].is_zero())
            .ok_or("singular evaluation")?;
        a.swap(i, k);
        b.swap(i, k);
        let pivot = a[k][k].clone();
        for r in [&mut a, &mut b] {
            for x in &mut r[k] {
                *x /= &pivot;
            }
        }
        for i in 0..n {
            if i == k {
                continue;
            }
            let power = a[i][k].clone();
            if power.is_zero() {
                continue;
            }
            for r in [&mut a, &mut b] {
                for j in 0..n {
                    let term = &power * &r[k][j];
                    r[i][j] -= term;
                }
            }
        }
    }
    Ok(b)
}
pub(super) fn lower(a: &Mat, b: &Mat) -> Res<Q> {
    // Gershgorin on ambient coordinates is invariant under restriction
    // when the same Gram matrix is retained with the projected form.
    let ambient = a
        .iter()
        .enumerate()
        .map(|(i, row)| &row[i] + row[i].abs() - row.iter().map(Q::abs).sum::<Q>())
        .min()
        .ok_or("empty subspace")?;
    let mut form = congruence(a, b);
    let gram = congruence(&eye(a.len()), b);
    if b.len() == 1 {
        return Ok(&form[0][0] / &gram[0][0]);
    }
    add(&mut form, &(-&ambient), &gram);
    need(inertia(form)[1] == 0, "lower form check failed")?;
    Ok(ambient)
}

pub(super) fn flow(g: &V, m: &mut Meter) -> Res<Evaluation> {
    let path = array(&g["path"])?;
    need(
        !path.is_empty() && path.len() <= 9,
        "polynomial path through degree eight",
    )?;
    let n = dim(&path[0], m)?;
    m.charge(n * n * n * path.len())?;
    let b = basis(&g["subspace"], n)?;
    let mut a = path
        .iter()
        .map(|v| Ok(congruence(&matrix(v, n)?, &b)))
        .collect::<Res<Vec<_>>>()?;
    let value = |t: &Q, rows: &[Mat]| {
        let mut out = vec![vec![Q::zero(); b.len()]; b.len()];
        for (i, c) in rows.iter().enumerate() {
            add(&mut out, &t.pow(i as i32), c);
        }
        out
    };
    let op = text(&g["op"])?;
    if op == "bracket" {
        let (l, r) = interval(&g["endpoints"])?;
        need(
            g["continuity"] == "polynomial" && l < r,
            "continuous path on a nonempty interval required",
        )?;
        let i = inertia(value(&l, &a));
        let j = inertia(value(&r, &a));
        // Equal inertias can conceal an even-order zero or two crossings.
        // Neither the number nor the uniqueness of roots follows from this test.
        let yes = i != j || i[2] > 0 || j[2] > 0;
        return answer(
            json!({"existence":yes.then_some(true),"conditions":if yes{json!([])}else{json!(["no_inertia_change"])},"unique":null}),
            json!({"left":i,"right":j}),
            if yes { "exact" } else { "unresolved" },
        );
    }
    let t = q(&g["parameter"])?;
    if op == "inertia" {
        let metric = matrix(&g["metric"], n)?;
        need(inertia(metric)[0] == n, "positive definite metric required")?;
        let form = value(&t, &a);
        return answer(
            json!({"counts":inertia(form.clone())}),
            json!({"restriction":wire(&form)}),
            "exact",
        );
    }
    let z = q(&g["z"])?;
    let gram = congruence(&eye(n), &b);
    add(&mut a[0], &(-z), &gram);
    let base = value(&t, &a);
    let inv = match inverse(base.clone()) {
        Err(_) if op == "resolvent" => {
            m.charge(b.len().pow(3))?;
            let nullity = inertia(base.clone())[2];
            need(nullity > 0, "could not certify singularity")?;
            return answer(
                json!({"inverse":null,"residual":null,"reason":"singular","nullity":nullity}),
                json!({"matrix":wire(&base)}),
                "unresolved",
            );
        }
        other => other?,
    };
    need(mul(&base, &inv) == eye(b.len()), "resolvent product failed")?;
    if op == "resolvent" {
        return answer(
            json!({"inverse":wire(&inv),"residual":"0"}),
            json!({"matrix":wire(&base)}),
            "exact",
        );
    }
    let order = count(&g["order"], 0, 8)?;
    m.charge(n * n * n * (order + 1).pow(2))?;
    let mut derivatives = vec![inv.clone()];
    let mut shifted = Vec::new();
    for j in 1..=order {
        // Taylor coefficients at t. Convert to ordinary derivatives only at output.
        a = a
            .into_iter()
            .enumerate()
            .skip(1)
            .map(|(i, mut c)| {
                for row in &mut c {
                    for x in row {
                        *x *= frac(i, j);
                    }
                }
                c
            })
            .collect();
        shifted.push(value(&t, &a));
        let mut rhs = vec![vec![Q::zero(); b.len()]; b.len()];
        for k in 1..=j {
            add(
                &mut rhs,
                &int(-1),
                &mul(&shifted[k - 1], &derivatives[j - k]),
            );
        }
        derivatives.push(mul(&inv, &rhs));
    }
    let mut factorial = 1;
    let mut jets = vec![];
    for (i, mut a) in derivatives.into_iter().enumerate() {
        factorial *= i.max(1);
        for row in &mut a {
            for x in row {
                *x *= int(factorial);
            }
        }
        jets.push(wire(&a));
    }
    answer(
        json!({"jets":jets}),
        json!({"matrix":wire(&base),"normalization":"ordinary_derivatives"}),
        "exact",
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn gershgorin_excludes_signed_diagonal_from_radius() {
        let a = vec![vec![int(-1), int(2)], vec![int(2), int(5)]];
        assert_eq!(lower(&a, &eye(2)), Ok(int(-3)));
        assert_eq!(lower(&a, &vec![vec![int(0), int(1)]]), Ok(int(5)));
    }
}
