//! Compile finite presentations to one integral system. A tensor has one
//! coefficient vector, shared by every panel, including the side conditions.
use crate::{array, exact, Res};
use num_bigint::BigInt as Z;
use num_traits::{One, Zero};
use serde_json::{json, Value as V};
use std::collections::BTreeSet;

pub(crate) const KINDS: &[&str] = &[
    "joint_tensor_lift",
    "tower_section",
    "k0_comparison",
    "product_difference",
    "variable_lag",
    "countable_sweep",
    "finite_field_prediction",
    "strict_augmentation",
];
mod classes;
mod extensions;
mod tower;
fn require(ok: bool, why: &str) -> Res<()> {
    if ok {
        Ok(())
    } else {
        Err(why.into())
    }
}
fn integer(v: &V) -> Res<Z> {
    let s = v.as_str().filter(|s| s.len() <= 42).ok_or("integer")?;
    let z = s.parse::<Z>().map_err(|_| "integer")?;
    require(z.to_string() == s && z.bits() <= 128, "integer range")?;
    Ok(z)
}
fn modulus(v: &V) -> Res<Z> {
    let z = integer(v)?;
    require(z.is_zero() || z > Z::one(), "cyclic relation")?;
    Ok(z)
}
fn vector(v: &V, n: usize) -> Res<Vec<Z>> {
    let xs = array(v)?;
    require(xs.len() == n, "vector dimension")?;
    xs.iter().map(integer).collect()
}
fn encode(v: &[Z]) -> Vec<String> {
    v.iter().map(ToString::to_string).collect()
}

struct System {
    names: Vec<String>,
    rows: Vec<(Vec<Z>, Z, Z)>,
}
impl System {
    fn finish(self) -> Res<V> {
        let n = self.names.len();
        let k = self.rows.iter().filter(|r| !r.2.is_zero()).count();
        require(
            n > 0 && n + k <= 64 && !self.rows.is_empty() && self.rows.len() <= 64,
            "bounded system dimensions",
        )?;
        let (mut matrix, mut rhs) = (vec![], vec![]);
        let mut slack = n;
        for (mut row, y, m) in self.rows {
            require(row.len() == n, "basis mismatch")?;
            row.resize(n + k, Z::zero());
            if !m.is_zero() {
                row[slack] = -m;
                slack += 1;
            }
            matrix.push(encode(&row));
            rhs.push(y.to_string());
        }
        Ok(json!({"basis":self.names,"matrix":matrix,"rhs":rhs}))
    }
}

struct Factor {
    degree: i64,
    relation: Z,
    label: String,
}
fn factors(v: &V) -> Res<Vec<Factor>> {
    let xs = array(v)?;
    require((1..=16).contains(&xs.len()), "factor width")?;
    let mut ids = BTreeSet::new();
    xs.iter()
        .map(|x| {
            exact(x, &["id", "degree", "order"])?;
            let name = x["id"].as_str().ok_or("label")?;
            require(
                !name.is_empty()
                    && name.len() <= 40
                    && name.bytes().all(|c| c.is_ascii_alphanumeric() || c == b'_')
                    && ids.insert(name),
                "basis id",
            )?;
            Ok(Factor {
                label: name.to_owned(),
                degree: x["degree"]
                    .as_i64()
                    .filter(|i| i.unsigned_abs() <= 1_000_000)
                    .ok_or("degree")?,
                relation: modulus(&x["order"])?,
            })
        })
        .collect()
}
fn tensor(s: &V) -> Res<System> {
    exact(s, &["kind", "ring", "left", "right", "panels", "factors"])?;
    let (a, b) = (factors(&s["left"])?, factors(&s["right"])?);
    let n = a.len() * b.len();
    let panels = array(&s["panels"])?;
    require(n <= 32 && (1..=32).contains(&panels.len()), "panel count")?;
    let mut sys = System {
        names: a
            .iter()
            .flat_map(|x| b.iter().map(move |y| format!("{}*{}", x.label, y.label)))
            .collect(),
        rows: vec![],
    };
    let mut labels = BTreeSet::new();
    for p in panels {
        exact(p, &["id", "order", "coefficients", "rhs", "modulus"])?;
        let name = p["id"].as_str().ok_or("panel name")?;
        require(
            !name.is_empty() && name.len() <= 80 && labels.insert(name),
            "duplicate panel",
        )?;
        let swap = match p["order"].as_str() {
            Some("LR") => false,
            Some("RL") => true,
            _ => return Err("tensor order".into()),
        };
        let m = modulus(&p["modulus"])?;
        let co = vector(&p["coefficients"], n)?;
        let mut row = vec![];
        for (i, x) in a.iter().enumerate() {
            for (j, y) in b.iter().enumerate() {
                let mut k = co[if swap {
                    j * a.len() + i
                } else {
                    i * b.len() + j
                }]
                .clone();
                if swap && x.degree % 2 != 0 && y.degree % 2 != 0 {
                    k = -k;
                }
                for r in [&x.relation, &y.relation] {
                    let t = r * &k;
                    require(
                        t.is_zero() || (!m.is_zero() && (t % &m).is_zero()),
                        "map fails tensor descent",
                    )?;
                }
                row.push(k);
            }
        }
        sys.rows.push((row, integer(&p["rhs"])?, m));
    }
    if !s["factors"].is_null() {
        let f = &s["factors"];
        exact(f, &["left", "right"])?;
        let l = vector(&f["left"], a.len())?;
        let r = vector(&f["right"], b.len())?;
        for i in 0..n {
            let mut e = vec![Z::zero(); n];
            e[i] = Z::one();
            sys.rows
                .push((e, &l[i / b.len()] * &r[i % b.len()], Z::zero()));
        }
    }
    Ok(sys)
}

/// The pivot must be a unit on the zeroth quotient. A zero transition
/// is a separate positive product-difference case (identity map).
fn stream(s: &V) -> Res<System> {
    require(s["ring"] == "Z", "integral streams")?;
    let scalar = |x: &V| -> Res<Z> {
        let v = integer(x)?;
        require(v.bits() <= 20, "stream coefficient")?;
        Ok(v)
    };
    if s.get("model").is_some() {
        exact(
            s,
            &[
                "kind", "ring", "model", "assembly", "relation", "rank", "diagonal",
            ],
        )?;
        require(
            s["kind"] == "variable_lag"
                && s["model"] == "growing_cyclic_v1"
                && s["assembly"] == "product"
                && s["relation"] == "2"
                && s["rank"] == "n+1"
                && matches!(s["diagonal"].as_str(), Some("0" | "1")),
            "unregistered varying-rank presentation",
        )?;
        // A right inverse on the zeroth quotient needs d*x = 1 mod 2.
        // On this model it extends by the strictly earlier inclusion.
        return Ok(System {
            names: vec!["inverse_unit".to_owned()],
            rows: vec![(vec![scalar(&s["diagonal"])?], Z::one(), Z::from(2))],
        });
    }
    let pivot = if s["kind"] == "product_difference" {
        exact(s, &["kind", "ring", "transition"])?;
        let t = &s["transition"];
        let m = if t.is_object() {
            exact(t, &["law", "start", "between"])?;
            require(
                t["law"] == "square_reset" && matches!(t["start"].as_u64(), Some(0..=65536)),
                "reset tower",
            )?;
            scalar(&t["between"])?;
            // Each coordinate hits a zero transition after finitely many steps.
            // No inverse is required on the intermediate transitions.
            Z::one()
        } else {
            scalar(t)?
        };
        if m.is_zero() {
            Z::one()
        } else {
            m
        }
    } else {
        if let Some(head) = s.get("head") {
            exact(
                s,
                &[
                    "kind",
                    "ring",
                    "diagonal",
                    "divisor",
                    "slope",
                    "offset",
                    "head",
                    "square_sign",
                ],
            )?;
            require(
                array(head)?.len() <= 128 && s["square_sign"].is_boolean(),
                "lag head or sign",
            )?;
            for t in array(head)? {
                scalar(t)?;
            }
            if s["square_sign"] == true {
                require(
                    s["kind"] == "variable_lag"
                        && matches!(s["diagonal"].as_str(), Some("-1" | "1")),
                    "variable sign needs unit",
                )?;
            }
        } else {
            exact(
                s,
                &["kind", "ring", "diagonal", "divisor", "slope", "offset"],
            )?;
        }
        require(
            matches!(s["divisor"].as_u64(), Some(2..=64)),
            "nondecreasing dependency",
        )?;
        scalar(&s["slope"])?;
        scalar(&s["offset"])?;
        scalar(&s["diagonal"])?
    };
    Ok(System {
        names: vec!["inverse_unit".to_owned()],
        rows: vec![(vec![pivot], Z::one(), Z::zero())],
    })
}

pub(crate) fn compile(s: &V) -> Res<V> {
    require(
        matches!(s["ring"].as_str(), Some("Z" | "Q")),
        "expected Z or Q",
    )?;
    let system = match s["kind"].as_str() {
        Some("joint_tensor_lift") => tensor(s)?,
        Some("tower_section") => tower::tower(s)?,
        Some("k0_comparison") => classes::classes(s)?,
        Some("finite_field_prediction") => extensions::field(s)?,
        Some("strict_augmentation") => extensions::augmentation(s)?,
        Some("variable_lag" | "countable_sweep" | "product_difference") => stream(s)?,
        _ => return Err("unknown linear presentation".into()),
    };
    system.finish()
}
