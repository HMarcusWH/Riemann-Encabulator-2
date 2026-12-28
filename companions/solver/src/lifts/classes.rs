//! Equality in a specified finite Grothendieck presentation. Only named
//! standard split triples are relations. Comparison via dimension is a
//! separate objective in the full category of rational vector spaces.
use super::*;

pub(super) fn classes(s: &V) -> Res<System> {
    exact(
        s,
        &[
            "kind",
            "category",
            "ring",
            "degree",
            "comparison",
            "objects",
            "triples",
            "left",
            "right",
        ],
    )?;
    require(
        s["category"] == "split_Q" && s["degree"] == 0 && s["ring"] == "Z",
        "expected integral K0 of split Q",
    )?;
    let objects = array(&s["objects"])?;
    let n = objects.len();
    require((1..=24).contains(&n), "object count")?;
    let mut ids = BTreeSet::new();
    let dims = objects
        .iter()
        .map(|g| {
            exact(g, &["id", "dimension"])?;
            let name = g["id"].as_str().ok_or("object name")?;
            require(
                !name.is_empty() && name.len() <= 40 && ids.insert(name),
                "nonunique object",
            )?;
            g["dimension"]
                .as_u64()
                .filter(|x| *x <= 1_000_000)
                .ok_or("dimension".into())
        })
        .collect::<Res<Vec<_>>>()?;
    let mut cols = vec![];
    let triples = array(&s["triples"])?;
    require(triples.len() <= 48, "triple count")?;
    for t in triples {
        let index = |k: usize| {
            objects
                .iter()
                .position(|g| g["id"] == t[k])
                .ok_or("missing object")
        };
        require(array(t)?.len() == 3, "split triple")?;
        let (l, m, r) = (index(0)?, index(1)?, index(2)?);
        require(
            dims[l] + dims[r] == dims[m],
            "inconsistent split dimensions",
        )?;
        let mut col = vec![Z::zero(); n];
        col[m] += 1;
        col[l] -= 1;
        col[r] -= 1;
        cols.push(col);
    }
    let right = vector(&s["right"], n)?;
    let diff = vector(&s["left"], n)?
        .into_iter()
        .zip(right)
        .map(|(x, y)| x - y)
        .collect::<Vec<_>>();
    match s["comparison"].as_str() {
        Some("presentation") => {
            require(!cols.is_empty(), "empty relation list")?;
            Ok(System {
                names: (0..cols.len()).map(|i| format!("split_{i}")).collect(),
                rows: diff
                    .into_iter()
                    .enumerate()
                    .map(|(i, x)| (cols.iter().map(|v| v[i].clone()).collect(), x, Z::zero()))
                    .collect(),
            })
        }
        Some("dimension") => {
            let z = diff.iter().zip(dims).map(|(x, d)| x * d).sum();
            Ok(System {
                names: vec!["zero".into()],
                rows: vec![(vec![Z::zero()], z, Z::zero())],
            })
        }
        _ => Err("unsupported comparison".into()),
    }
}
