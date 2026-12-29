//! Native finite-model applications. Matrices and matrix-valued probes use
//! ordered columns. A polynomial is a sorted list of nonzero [i,j,c] terms.
use super::*;
use crate::flags::{bands as band_ops, division as poly, jets, transport as tr};
use num_traits::{One, Zero};

fn vector(values: &[Q]) -> V {
    json!(values.iter().map(ToString::to_string).collect::<Vec<_>>())
}

fn panel(v: &V, limit: usize, n: usize, m: &mut Meter) -> Res<Vec<Columns>> {
    let a = array(v)?;
    need(a.len() <= limit, "too many matrices")?;
    a.iter().map(|x| cols(x, n, n, m)).collect()
}

fn jet_result(data: &V, with_loss: bool, m: &mut Meter) -> Res<V> {
    // Keep the entire erasure proof even when the caller requests the
    // downstream batch goals for just one retained panel.
    let export = match (with_loss, data.get("export_lost")) {
        (true, Some(j)) => {
            fields(data, "source level export_lost")?;
            Some(idx(j, 143)?)
        }
        (true, None) => {
            fields(data, "source level")?;
            None
        }
        (false, _) => {
            fields(data, "source")?;
            None
        }
    };
    let raw = &data["source"];
    fields(raw, "dimension order sites")?;
    let dimension = idx(&raw["dimension"], 12)?;
    let order = idx(&raw["order"], 12)?;
    let sites = array(&raw["sites"])?;
    need(
        (1..=12).contains(&sites.len()) && (1..=12).contains(&(dimension * order)),
        "jet dimensions",
    )?;
    let mut source = jets::JetSource {
        dimension,
        order,
        sites: Vec::new(),
    };
    for s in sites {
        fields(s, "at frame")?;
        source.sites.push(jets::Site {
            at: if s["at"].is_null() {
                None
            } else {
                Some(scalar(&s["at"], m)?)
            },
            frame: frame(&s["frame"], m)?,
        });
    }
    let level = if with_loss {
        Some(int(&data["level"], 0, 17)?)
    } else {
        None
    };
    let lift = jets::lift(&source, m)?;
    let Some(level) = level else {
        return Ok(json!({"source":raw,"bands":bands_json(&lift.bands)}));
    };
    let recovery = jets::erasure_recovery(&source, &lift, level, m)?;
    need(
        export.is_none_or(|i| i < recovery.panels.len()),
        "unknown erasure index",
    )?;
    let rank = if recovery.measurements.is_empty() {
        0
    } else {
        band_ops::reduce(lift.bands.n, &[], &recovery.measurements, m)?
            .selected
            .len()
    };
    let mut panels = vec![];
    for p in recovery.panels {
        // Only the erased target needs a nontrivial witness. All other
        // targets are already columns of the retained measurement matrix.
        let mut unit = vec![Q::zero(); recovery.measurements.len()];
        unit[p.lost] = Q::one();
        let (decoder, separator) = if p.reduction.selected.is_empty() {
            (vector(&p.reduction.coefficients.apply(&unit)), V::Null)
        } else {
            need(
                p.reduction.selected == [p.lost],
                "unexpected residual target",
            )?;
            (V::Null, vector(&p.reduction.duals.apply_left(&[Q::one()])))
        };
        let retained = rank
            .checked_sub(p.reduction.selected.len())
            .ok_or("residual rank")?;
        let goals = if export.is_none_or(|i| i == p.lost) {
            p.goals
        } else {
            vec![]
        };
        panels.push(json!({"lost":p.lost,"rank":retained,"decoder":decoder,
                           "separator":separator,"goals":goals}));
    }
    Ok(json!({"source":raw, "bands":bands_json(&lift.bands),
              "measurements":strings(&recovery.measurements),
              "common":strings(&recovery.common), "common_dimension":recovery.common.len(),
              "panels":panels}))
}

fn sites(v: &V, m: &mut Meter) -> Res<poly::Profile> {
    let pairs = array(v)?;
    need(pairs.len() <= 16, "too many sites")?;
    let mut out = poly::Profile::new();
    for pair in pairs {
        need(array(pair)?.len() == 2, "site pair")?;
        let site = scalar(&pair[0], m)?;
        need(
            out.last_key_value().is_none_or(|(t, _)| t < &site),
            "unordered sites",
        )?;
        out.insert(site, idx(&pair[1], 16)? as u16);
    }
    Ok(out)
}

fn site_table(p: &poly::Profile) -> V {
    V::Array(p.iter().map(|(s, k)| json!([s.to_string(), k])).collect())
}

fn polynomial(v: &V, m: &mut Meter) -> Res<poly::Polynomial> {
    let terms = array(v)?;
    need(terms.len() <= 561, "too many monomials")?;
    let mut out = poly::Polynomial::new();
    for term in terms {
        need(array(term)?.len() == 3, "polynomial term")?;
        let ij = (idx(&term[0], 32)? as u16, idx(&term[1], 32)? as u16);
        need(
            out.last_key_value().is_none_or(|(k, _)| *k < ij),
            "unordered monomials",
        )?;
        out.insert(ij, scalar(&term[2], m)?);
    }
    Ok(out)
}

fn terms(p: &poly::Polynomial) -> V {
    V::Array(
        p.iter()
            .map(|(&(i, j), c)| json!([i, j, c.to_string()]))
            .collect(),
    )
}

fn form(v: &V, m: &mut Meter) -> Res<poly::Form> {
    fields(v, "axis coefficients sites")?;
    let c = array(&v["coefficients"])?;
    need(c.len() == 2, "two coefficients required")?;
    Ok(poly::Form {
        coefficients: [scalar(&c[0], m)?, scalar(&c[1], m)?],
        axis: match v["axis"].as_str() {
            Some("x") => poly::Axis::X,
            Some("y") => poly::Axis::Y,
            _ => return Err("invalid axis".into()),
        },
        sites: sites(&v["sites"], m)?,
    })
}

fn inclusion(d: &V, m: &mut Meter) -> Res<V> {
    fields(d, "a b c d cap")?;
    let problem = poly::Inclusion {
        a: sites(&d["a"], m)?,
        b: sites(&d["b"], m)?,
        c: sites(&d["c"], m)?,
        d: sites(&d["d"], m)?,
        cap: idx(&d["cap"], 33)? as u16,
    };
    let answer = problem.decide(m)?;
    problem.check(&answer, m)?;
    let zero = poly::Polynomial::new();
    let (status, first, second, rem) = match &answer.outcome {
        poly::Outcome::Vacuous => ("vacuous", &zero, &zero, &zero),
        poly::Outcome::Included { first, second } => ("included", first, second, &zero),
        poly::Outcome::Obstructed {
            first,
            second,
            remainder,
        } => ("obstructed", first, second, remainder),
    };
    Ok(json!({"required":site_table(&answer.required),
        "upstream_sufficient":answer.upstream_sufficient,"status":status,
        "first":terms(first),"second":terms(second),"remainder":terms(rem)}))
}

fn relation(v: &V, m: &mut Meter) -> Res<tr::Relation> {
    fields(v, "source target generators")?;
    let a = idx(&v["source"], 16)?;
    let b = idx(&v["target"], 16)?;
    let generators = cols(&v["generators"], 32, a + b, m)?;
    tr::Relation::new(a, b, generators, m)
}

fn relation_json(r: &tr::Relation) -> V {
    let (source, target) = r.dimensions();
    json!({"source":source,"target":target,"generators":strings(r.generators())})
}

fn transfer(t: tr::Transfer) -> V {
    match t {
        tr::Transfer::Map(a) => json!({"map":strings(&a)}),
        tr::Transfer::Obstruction { probe, delta } => {
            json!({"probe":probe, "delta":strings(&delta)})
        }
    }
}

fn action(d: &V, m: &mut Meter) -> Res<V> {
    fields(d, "frame operators flags")?;
    let basis = cols(&d["frame"], 12, 12, m)?;
    let ops = panel(&d["operators"], 16, 12, m)?;
    let flags = array(&d["flags"])?;
    need(flags.len() <= 12, "too many flags")?;
    let flags = flags.iter().map(|x| frame(x, m)).collect::<Res<Vec<_>>>()?;
    let report = tr::inspect_action(&basis, &ops, &flags, m)?;
    let unstable = report
        .unstable
        .iter()
        .map(|w| {
            json!({
                "operator":w.operator, "flag":w.flag, "grade":w.grade,
                "moved":vector(&w.moved),"separator":vector(&w.separator)
            })
        })
        .collect::<Vec<_>>();
    Ok(json!({"noncommuting":report.noncommuting,"unstable":unstable}))
}

pub(super) fn solve(op: &str, data: &V, m: &mut Meter) -> Res<V> {
    match op {
        "jets_lift" | "jets_erasure" => jet_result(data, op == "jets_erasure", m),
        "division_normalize" => {
            fields(data, "form")?;
            let f = form(&data["form"], m)?;
            let n = f.normalize(m)?;
            f.check_normalization(&n, m)?;
            Ok(
                json!({"coefficients":vector(&n.coefficients),"sites":site_table(&n.sites),
                "multiplier":n.multiplier.to_string(),"monic":terms(&n.monic)}),
            )
        }
        "division_split" => {
            fields(data, "divisor input independent cap")?;
            let problem = poly::Split {
                divisor: form(&data["divisor"], m)?,
                input: polynomial(&data["input"], m)?,
                independent: sites(&data["independent"], m)?,
                cap: idx(&data["cap"], 33)? as u16,
            };
            let w = problem.prove(m)?;
            problem.check(&w, m)?;
            Ok(
                json!({"quotient":terms(&w.quotient),"remainder":terms(&w.remainder),
                    "quotient_cofactor":terms(&w.quotient_cofactor),
                    "remainder_cofactor":terms(&w.remainder_cofactor)}),
            )
        }
        "division_intersection" => {
            fields(data, "form other")?;
            let f = form(&data["form"], m)?;
            let other = sites(&data["other"], m)?;
            let w = f.intersection(&other, m)?;
            f.check_intersection(&other, &w, m)?;
            Ok(json!({"sites":site_table(&w.sites),"generator":terms(&w.generator)}))
        }
        "division_inclusion" => inclusion(data, m),
        "relation_image" | "relation_inverse_image" => {
            fields(data, "relation subspace")?;
            let r = relation(&data["relation"], m)?;
            let u = cols(&data["subspace"], 32, 16, m)?;
            let w = if op == "relation_image" {
                r.image(&u, m)?
            } else {
                r.inverse_image(&u, m)?
            };
            Ok(
                json!({"image":strings(&w.image),"vertical":strings(&w.vertical),
                "domain_intersection":strings(&w.domain_intersection),
                "kernel_intersection":strings(&w.kernel_intersection)}),
            )
        }
        "relation_converse" => {
            fields(data, "relation")?;
            Ok(relation_json(&relation(&data["relation"], m)?.converse()))
        }
        "relation_compose" => {
            fields(data, "relation next")?;
            let first = relation(&data["relation"], m)?;
            let next = relation(&data["next"], m)?;
            Ok(relation_json(&first.then(&next, m)?))
        }
        "action_inspect" => action(data, m),
        "trace_form" => {
            fields(data, "algebra")?;
            let algebra = panel(&data["algebra"], 32, 4, m)?;
            let w = tr::trace_form(&algebra, m)?;
            Ok(json!({"gram":strings(&w.gram),"radical":strings(&w.radical)}))
        }
        "trace_scaled_decoder" => {
            fields(data, "panel scale decoder")?;
            let probes = panel(&data["panel"], 32, 4, m)?;
            let k = scalar(&data["scale"], m)?;
            let decoder = cols(&data["decoder"], 32, 16, m)?;
            tr::check_scaled_decoder(&probes, &k, &decoder, m)?;
            Ok(json!({"verified":true,"scale":k.to_string(),"entries":probes[0].len().pow(2)}))
        }
        "trace_transport" => {
            fields(data, "conjugator source target")?;
            let p = cols(&data["conjugator"], 4, 4, m)?;
            let source = panel(&data["source"], 32, 4, m)?;
            let target = panel(&data["target"], 32, 4, m)?;
            let w = tr::trace_transport(&p, &source, &target, m)?;
            Ok(
                json!({"equivalent":w.equivalent(), "forward":transfer(w.forward),
                      "reverse":transfer(w.reverse)}),
            )
        }
        _ => Err("unknown application operation".into()),
    }
}
