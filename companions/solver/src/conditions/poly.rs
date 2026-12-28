//! Sparse polynomial arithmetic over Z. Monomials retain multiplicities.
use super::*;

pub(super) type Poly<'a> = BTreeMap<Vec<&'a str>, i64>;
type Block<'a> = Vec<Vec<Poly<'a>>>;

fn add<'a>(
    out: &mut Poly<'a>,
    factors: Vec<&'a str>,
    coefficient: i64,
    meter: &mut Meter,
) -> Res<()> {
    meter.charge(1)?;
    let value = out
        .get(&factors)
        .copied()
        .unwrap_or_default()
        .checked_add(coefficient)
        .ok_or("budget")?;
    if value == 0 {
        out.remove(&factors);
    } else {
        out.insert(factors, bound(value, meter)?);
        need(out.len() <= 1024, "budget")?;
    }
    Ok(())
}

pub(super) fn parse<'a>(
    p: &'a V,
    used: &mut BTreeSet<&'a str>,
    meter: &mut Meter,
) -> Res<Poly<'a>> {
    let mut out = Poly::new();
    if p.is_number() {
        add(&mut out, vec![], integer(p, meter)?, meter)?;
    } else {
        let terms = array(p)?;
        need(terms.len() <= 16, "polynomial extent")?;
        for t in terms {
            let pair = array(t)?;
            need(pair.len() == 2, "expected coefficient and factors")?;
            let factors = array(&pair[1])?;
            need(factors.len() <= 8, "monomial degree")?;
            let mut names = vec![];
            for f in factors {
                if f == "n" {
                    names.push("n");
                } else {
                    let name = label(f)?;
                    used.insert(name);
                    names.push(name);
                }
            }
            names.sort_unstable();
            add(&mut out, names, integer(&pair[0], meter)?, meter)?;
        }
    }
    Ok(out)
}

pub(super) fn parse_family<'a>(
    a: &'a V,
    used: &mut BTreeSet<&'a str>,
    meter: &mut Meter,
) -> Res<(usize, Vec<Block<'a>>)> {
    let head = array(&a["head"])?;
    let tails = array(&a["tails"])?;
    need(
        head.len() <= 16 && (1..=8).contains(&tails.len()),
        "residue classes or head extent",
    )?;
    let n = array(&tails[0])?.len();
    need((1..=6).contains(&n), "expected 1 to 6 generators")?;
    let mut blocks = Vec::new();
    for (i, b) in head.iter().chain(tails).enumerate() {
        need(array(b)?.len() == n, "unequal block dimensions")?;
        let mut block = Vec::new();
        for row in array(b)? {
            need(array(row)?.len() == n, "non-square block")?;
            let mut entries = Vec::new();
            for entry in array(row)? {
                meter.charge(1)?;
                if i < head.len() {
                    integer(entry, meter)?;
                } else {
                    entries.push(parse(entry, used, meter)?);
                }
            }
            block.push(entries);
        }
        if i >= head.len() {
            blocks.push(block);
        }
    }
    Ok((head.len(), blocks))
}

/// Laplace expansion by the last row, reusing each minor indexed by its
/// selected columns. No division in the coefficient ring is required.
fn determinant<'a>(block: &Block<'a>, meter: &mut Meter) -> Res<Poly<'a>> {
    let mut minors = vec![Poly::from([(vec![], 1i64)])];
    for mask in 1usize..(1 << block.len()) {
        let row = mask.count_ones() as usize - 1;
        let mut out = Poly::new();
        for (col, p) in block[row].iter().enumerate() {
            if mask & (1 << col) == 0 {
                continue;
            }
            let sign = if (mask >> (col + 1)).count_ones() % 2 == 0 {
                1
            } else {
                -1
            };
            for (monomial, &x) in p {
                for (tail, &y) in &minors[mask ^ (1 << col)] {
                    let mut factors = [monomial.as_slice(), tail.as_slice()].concat();
                    meter.charge(1 + factors.len())?;
                    factors.sort_unstable();
                    let product = bound(x.checked_mul(y).ok_or("budget")?, meter)?;
                    add(&mut out, factors, sign * product, meter)?;
                }
            }
        }
        minors.push(out);
    }
    minors.pop().ok_or("empty matrix".into())
}

pub(super) struct Clause<'a> {
    unit: bool,
    terms: Poly<'a>,
}

impl<'a> Clause<'a> {
    pub(super) fn zero(factors: Vec<&'a str>) -> Self {
        Self {
            unit: false,
            terms: Poly::from([(factors, 1)]),
        }
    }

    fn accepts(&self, point: &BTreeMap<&str, i64>, meter: &mut Meter) -> Res<bool> {
        let mut total = 0i64;
        for (factors, &c) in &self.terms {
            meter.charge(1 + factors.len())?;
            let mut value = c;
            for x in factors {
                let v = *point.get(x).ok_or("unknown parameter")?;
                value = bound(value.checked_mul(v).ok_or("budget")?, meter)?;
            }
            total = bound(total.checked_add(value).ok_or("budget")?, meter)?;
        }
        Ok(if self.unit {
            total.abs() == 1
        } else {
            total == 0
        })
    }
}

fn wire_poly(p: &Poly<'_>) -> V {
    V::Array(
        p.iter()
            .map(|(factors, coefficient)| json!([coefficient, factors]))
            .collect(),
    )
}

pub(super) fn wire(clauses: &[Clause<'_>]) -> V {
    V::Array(
        clauses
            .iter()
            .map(|c| {
                json!({
                    "test":if c.unit {"unit"}else{"zero"}, "terms":wire_poly(&c.terms)
                })
            })
            .collect(),
    )
}

/// Each residue class is infinite. A polynomial on that class is eventually
/// ±1 iff its positive-degree coefficients vanish and its constant is a unit.
pub(super) fn conditions<'a>(
    head: usize,
    tails: Vec<Block<'a>>,
    sum: bool,
    meter: &mut Meter,
) -> Res<(Vec<Clause<'a>>, V)> {
    let mut determinants = Vec::new();
    let mut clauses = Vec::new();
    let mut total = 0;
    for block in tails {
        let det = determinant(&block, meter)?;
        total += det.len();
        need(total <= 2048, "budget")?;
        determinants.push(wire_poly(&det));
        if sum {
            let mut coefficients: BTreeMap<usize, Poly> = BTreeMap::new();
            for (mut factors, c) in det {
                let degree = factors.iter().filter(|&&name| name == "n").count();
                factors.retain(|&name| name != "n");
                coefficients.entry(degree).or_default().insert(factors, c);
            }
            let constant = coefficients.remove(&0).unwrap_or_default();
            clauses.extend(
                coefficients
                    .into_values()
                    .map(|terms| Clause { unit: false, terms }),
            );
            clauses.push(Clause {
                unit: true,
                terms: constant,
            });
        }
    }
    Ok((
        clauses,
        json!({"determinants":determinants,"head_levels":head}),
    ))
}

/// Seed the search with exact integer roots outside the small sample grid.
/// Propagate one unknown at a time, trying both unit signs. This heuristic
/// never discharges a clause: each point still has to pass the entire formula.
fn linear_point<'a>(
    formula: &[Clause<'a>],
    names: &[&str],
    sign: i64,
    meter: &mut Meter,
) -> Res<Vec<i64>> {
    let mut known = BTreeMap::new();
    loop {
        let before = known.len();
        'atom: for clause in formula {
            let mut unknown = None;
            let mut constant = 0i64;
            for (monomial, &c) in &clause.terms {
                meter.charge(1)?;
                let factor = match monomial.as_slice() {
                    [] => 1,
                    [x] => match known.get(x) {
                        Some(&v) => v,
                        None if unknown.is_none() => {
                            unknown = Some((*x, c));
                            continue;
                        }
                        None => continue 'atom,
                    },
                    _ => continue 'atom,
                };
                let Some(next) = c.checked_mul(factor).and_then(|v| constant.checked_add(v)) else {
                    continue 'atom;
                };
                constant = next;
            }
            if let Some((x, c)) = unknown {
                let target = if clause.unit { sign } else { 0 };
                let Some(delta) = target.checked_sub(constant) else {
                    continue;
                };
                if delta.checked_rem(c) == Some(0) && bound(delta / c, meter).is_ok() {
                    known.insert(x, delta / c);
                }
            }
        }
        if known.len() == before || known.len() == names.len() {
            break;
        }
    }
    Ok(names
        .iter()
        .map(|x| known.get(x).copied().unwrap_or(0))
        .collect())
}

fn samples(len: usize, attempts: usize, mut points: Vec<Vec<i64>>) -> Vec<Vec<i64>> {
    points.extend([vec![0; len], vec![1; len], vec![-1; len]]);
    for i in 0..len {
        for x in [1, -1] {
            let mut p = vec![0; len];
            p[i] = x;
            points.push(p);
        }
    }
    for i in 0..attempts {
        let mut value = i;
        let mut point = Vec::new();
        for _ in 0..len {
            point.push([0, 1, -1, 2, -2, 3, -3, 4, -4][value % 9]);
            value /= 9;
        }
        points.push(point);
    }
    let mut seen = BTreeSet::new();
    points.retain(|p| seen.insert(p.clone()));
    points.truncate(attempts);
    points
}

/// Reject a putative sufficient region if no instance was found. A false
/// constant clause, in contrast, is an actual proof of impossibility.
pub(super) fn examples(
    formula: &[Clause<'_>],
    names: &[&str],
    exact: bool,
    attempts: usize,
    trials: &mut usize,
    meter: &mut Meter,
) -> Res<(V, V)> {
    let mut conditional = false;
    for clause in formula {
        if clause.terms.keys().any(|key| !key.is_empty()) {
            conditional = true;
        } else if !clause.accepts(&BTreeMap::new(), meter)? {
            let zero: BTreeMap<_, _> = names.iter().map(|&name| (name, 0)).collect();
            return Ok((V::Null, json!(zero)));
        }
    }
    let mut yes = V::Null;
    let mut no = V::Null;
    let mut seeds = vec![];
    if conditional
        && formula
            .iter()
            .any(|c| c.terms.len() > 1 && c.terms.contains_key(&vec![]))
    {
        for sign in [1, -1].into_iter().take(attempts) {
            seeds.push(linear_point(formula, names, sign, meter)?);
        }
    }
    for sample in samples(names.len(), attempts, seeds) {
        if exact {
            *trials += 1;
        }
        let point: BTreeMap<_, _> = names.iter().copied().zip(sample).collect();
        let mut accepts = true;
        for clause in formula {
            if !clause.accepts(&point, meter)? {
                accepts = false;
                break;
            }
        }
        if accepts && yes.is_null() {
            yes = json!(point);
        }
        if !accepts && exact && no.is_null() {
            no = json!(point);
        }
        if !yes.is_null() && (!exact || !conditional || !no.is_null()) {
            break;
        }
    }
    need(!yes.is_null(), "budget")?;
    Ok((yes, no))
}
