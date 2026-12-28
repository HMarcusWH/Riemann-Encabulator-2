//! A finite head followed by a polynomial endomorphism. The unknown
//! section on the tail is itself polynomial. Coefficientwise congruence
//! implies the right-inverse identity at every natural-number index.
use super::*;

pub(super) fn tower(s: &V) -> Res<System> {
    exact(s, &["kind", "ring", "groups", "maps", "section_degree"])?;
    require(s["ring"] == "Z", "integral tower required")?;
    let groups = array(&s["groups"])?;
    let maps = array(&s["maps"])?;
    require(
        (1..=8).contains(&groups.len()) && groups.len() == maps.len(),
        "tower head length",
    )?;
    let degree = s["section_degree"]
        .as_u64()
        .filter(|x| *x <= 3)
        .ok_or("section degree")? as usize;
    let orders = groups
        .iter()
        .map(|g| {
            let r = array(g)?;
            require((1..=6).contains(&r.len()), "tower rank")?;
            r.iter().map(modulus).collect::<Res<Vec<_>>>()
        })
        .collect::<Res<Vec<_>>>()?;
    let mut system = System {
        names: vec![],
        rows: vec![],
    };
    for (i, t) in orders.iter().enumerate() {
        let a = orders.get(i + 1).unwrap_or(t);
        let count = if i + 1 == orders.len() { degree + 1 } else { 1 };
        for power in 0..count {
            for j in 0..a.len() {
                for k in 0..t.len() {
                    system.names.push(format!("s{i}_{power}_{j}_{k}"));
                }
            }
        }
    }
    let width = system.names.len();
    require(width <= 64, "tower system too large")?;
    let mut offset = 0;
    for (i, t) in orders.iter().enumerate() {
        let tail = i + 1 == orders.len();
        let a = orders.get(i + 1).unwrap_or(t);
        let (n, m) = (a.len(), t.len());
        let count = if tail { degree + 1 } else { 1 };
        let index = |power: usize, j: usize, k: usize| offset + (power * n + j) * m + k;
        let f = array(&maps[i])?;
        require(
            (1..=4).contains(&f.len()) && (tail || f.len() == 1),
            "tower transition degree",
        )?;
        let matrices = f
            .iter()
            .map(|map| {
                let rows = array(map)?;
                require(rows.len() == m, "target tower rank")?;
                rows.iter()
                    .enumerate()
                    .map(|(r, row)| {
                        let xs = vector(row, n)?;
                        for (u, z) in xs.iter().zip(a) {
                            let rel = u * z;
                            require(
                                rel.is_zero() || (!t[r].is_zero() && (rel % &t[r]).is_zero()),
                                "transition descent",
                            )?;
                        }
                        Ok(xs)
                    })
                    .collect::<Res<Vec<_>>>()
            })
            .collect::<Res<Vec<_>>>()?;
        for power in 0..count + f.len() - 1 {
            for (r, order) in t.iter().enumerate() {
                for k in 0..m {
                    let mut row = vec![Z::zero(); width];
                    for (l, d) in matrices.iter().enumerate().take(power + 1) {
                        if power - l < count {
                            for (j, u) in d[r].iter().enumerate() {
                                row[index(power - l, j, k)] = u.clone();
                            }
                        }
                    }
                    system
                        .rows
                        .push((row, Z::from(u8::from(power == 0 && r == k)), order.clone()));
                }
            }
        }
        for power in 0..count {
            for (j, order) in a.iter().enumerate() {
                for (k, z) in t.iter().enumerate() {
                    if z.is_zero() {
                        continue;
                    }
                    let mut row = vec![Z::zero(); width];
                    row[index(power, j, k)] = z.clone();
                    system.rows.push((row, Z::zero(), order.clone()));
                }
            }
        }
        offset += count * n * m;
    }
    Ok(system)
}
