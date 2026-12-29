//! Bounded JSON boundary for exact flag geometry. Every coordinate matrix
//! is a list of columns in the original ordered rational space.
use super::*;
use crate::flags::{bands as band_ops, intervals, joint, realize, rees};

fn grades(v: &V, len: usize, low: i32, high: i32) -> Res<Vec<i32>> {
    let a = array(v)?;
    need(a.len() <= len, "grade count")?;
    a.iter().map(|x| int(x, low, high)).collect()
}

fn vector(v: &[Q]) -> V {
    json!(v.iter().map(Q::to_string).collect::<Vec<_>>())
}

fn leg(e: &band_ops::Leg) -> V {
    json!({"cut":e.cut.to_string(), "pairs":e.pairs, "shifts":e.shifts,
        "degree":e.degree, "distance":e.distance, "squared_distance":e.squared_distance,
        "pairing":e.pairing})
}

fn profile(p: band_ops::Profile) -> V {
    json!({"bands":bands_json(&p.bands), "legs":p.legs.iter().map(leg).collect::<Vec<_>>(),
        "exp_rank":p.exp_rank.to_string(),"weight":p.weight.to_string(),
        "epsilon":p.epsilon.to_string(),"simple":p.simple})
}

fn lattice(p: &rees::Lattice) -> V {
    let t = &p.truncation;
    json!({"truncation":{"n":t.n,"height":t.height,"tail":"full_preimage",
                       "generators":strings(&t.generators)},
           "layers":p.layers.iter().map(|x|strings(x)).collect::<Vec<_>>(),
           "colength":p.colength})
}

fn maps(op: &str, data: &V, m: &mut Meter) -> Res<V> {
    let defect = op == "filtered_defect";
    fields(
        data,
        if defect {
            "columns source target shift"
        } else {
            "columns source target"
        },
    )?;
    let x = grades(&data["source"], 16, -16, 16)?;
    let y = grades(&data["target"], 16, -16, 16)?;
    let a = cols(&data["columns"], x.len(), y.len(), m)?;
    if defect {
        let shift = int(&data["shift"], -33, 33)?;
        let d = joint::filtered_defect(&a, &x, &y, shift, m)?;
        return Ok(
            json!({"greatest_shift":d.greatest_shift,"preserves":d.leaks.is_empty(),
                        "leaks":d.leaks,"shear_distance":d.shear_distance}),
        );
    }
    let pairs = joint::match_image(&a, &x, &y, m)?;
    let mut shifts: Vec<_> = pairs.iter().map(|(i, j)| j - i).collect();
    shifts.sort_unstable();
    Ok(json!({"rank":pairs.len(),"pairs":pairs,"shifts":shifts}))
}

fn incidence(op: &str, data: &V, m: &mut Meter) -> Res<V> {
    if op == "order_one_bars" {
        fields(data, "bands")?;
        let source = bands(&data["bands"], m)?;
        let bars = intervals::order_one_bars(&source, m)?;
        let rows: Vec<_> = bars
            .iter()
            .map(|a| {
                json!({
                    "left_open":a.left_open.to_string(),"right_closed":a.right_closed.to_string(),
                    "vector":vector(&a.vector)
                })
            })
            .collect();
        return Ok(json!({"bars":rows}));
    }
    fields(data, "bands grades")?;
    let g = grades(&data["grades"], 16, 1, 16)?;
    let source = bands(&data["bands"], m)?;
    let table = intervals::interval_intersections(&source, &g, m)?;
    let rows: Vec<_> = table
        .iter()
        .map(|x| {
            let levels: Vec<_> = x
                .levels
                .iter()
                .map(|w| {
                    json!({"grade":w.grade,
            "basis":strings(&w.basis),"inclusion":w.inclusion.as_ref().map(|p|strings(p))})
                })
                .collect();
            json!({"first":x.first,"last":x.last,"left_open":x.left_open.to_string(),
            "right_closed":x.right_closed.to_string(),"levels":levels})
        })
        .collect();
    Ok(json!({"intervals":rows}))
}

fn inverse_legs(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "n cuts types")?;
    let n = idx(&data["n"], 4)?;
    let raw = array(&data["cuts"])?;
    let types = array(&data["types"])?;
    need(raw.len() <= 8 && raw.len() == types.len(), "leg count")?;
    let problem = realize::Legs {
        n,
        cuts: raw.iter().map(|v| scalar(v, m)).collect::<Res<_>>()?,
        types: types
            .iter()
            .map(|v| grades(v, n, -2, 2))
            .collect::<Res<_>>()?,
    };
    Ok(match realize::realize_legs(&problem, m)? {
        realize::Realization::Witness(w) => json!({"status":"realized","bands":bands_json(&w)}),
        realize::Realization::Impossible { frontier_sizes } => {
            json!({"status":"impossible","frontier_sizes":frontier_sizes})
        }
    })
}

fn recognize(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "n height tail generators")?;
    let n = idx(&data["n"], 12)?;
    let height = idx(&data["height"], 16)?;
    need(
        data["tail"] == "full_preimage",
        "full preimage tail required",
    )?;
    let t = rees::Truncation {
        n,
        height,
        tail: rees::Tail::FullPreimage,
        generators: cols(&data["generators"], n * height, n * height, m)?,
    };
    Ok(match rees::rees_recognize(&t, m)? {
        rees::Recognition::Stable { frame, lattice: p } => json!({"status":"stable",
            "frame":frame_json(&frame),"lattice":lattice(&p)}),
        rees::Recognition::Unstable(w) => {
            let operator = match w.operator {
                rees::Operator::MultiplyByU => "multiply_by_u",
                rees::Operator::SubstituteTwiceU => "substitute_twice_u",
            };
            json!({"status":"unstable","operator":operator,"generator":w.generator,
                "image":vector(&w.image),"separator":vector(&w.separator)})
        }
    })
}

pub(super) fn solve(op: &str, data: &V, m: &mut Meter) -> Res<V> {
    match op {
        "match_image" | "filtered_defect" => return maps(op, data, m),
        "interval_intersections" | "order_one_bars" => return incidence(op, data, m),
        "realize_legs" => return inverse_legs(data, m),
        "rees_recognize" => return recognize(data, m),
        "rees_lattice" => {
            fields(data, "height frame")?;
            let height = idx(&data["height"], 16)?;
            let w = frame(&data["frame"], m)?;
            return Ok(lattice(&rees::rees_lattice(&w, height, m)?));
        }
        "rees_compare" => {
            fields(data, "height left right")?;
            let height = idx(&data["height"], 16)?;
            let a = frame(&data["left"], m)?;
            let z = frame(&data["right"], m)?;
            let r = rees::rees_compare(&a, &z, height, m)?;
            return Ok(json!({"pairs":r.pairs,"shifts":r.shifts,
                "lengths":r.lengths.into_iter().collect::<Vec<_>>(),
                "simultaneous_dual":strings(&r.simultaneous_dual),
                "simultaneous_primal":strings(&r.simultaneous_primal)}));
        }
        "bands_profile" => fields(data, "bands")?,
        "bands_evaluate" => fields(data, "bands x right")?,
        "dilation_crossing" => fields(data, "bands t mu")?,
        "bands_update" => fields(data, "bands lo hi replacement")?,
        "move_leg" => fields(data, "bands cut target")?,
        "bands_dilate" => fields(data, "bands t")?,
        "bands_pullback" => fields(data, "bands gamma")?,
        _ => return Err("unknown geometry operation".into()),
    }
    let input = bands(&data["bands"], m)?;
    let result = match op {
        "bands_profile" => band_ops::profile(&input, m)?,
        "bands_evaluate" => {
            let x = scalar(&data["x"], m)?;
            let right = data["right"].as_bool().ok_or("right must be Boolean")?;
            let w = band_ops::evaluate(&input, &x, right, m)?;
            return Ok(json!({"frame":frame_json(&w)}));
        }
        "dilation_crossing" => {
            let t = scalar(&data["t"], m)?;
            let mu = scalar(&data["mu"], m)?;
            let event = band_ops::dilation_crossing(&input, &t, &mu, m)?;
            return Ok(json!({"leg":event.as_ref().map(leg)}));
        }
        "bands_update" => {
            let lo = scalar(&data["lo"], m)?;
            let hi = scalar(&data["hi"], m)?;
            let replacement = frame(&data["replacement"], m)?;
            band_ops::update(&input, &lo, &hi, &replacement, m)?
        }
        "move_leg" => {
            let cut = scalar(&data["cut"], m)?;
            let target = scalar(&data["target"], m)?;
            band_ops::move_leg(&input, &cut, &target, m)?
        }
        "bands_dilate" => {
            let t = scalar(&data["t"], m)?;
            band_ops::dilate(&input, &t, m)?
        }
        "bands_pullback" => {
            let gamma = cols(&data["gamma"], input.n, input.n, m)?;
            band_ops::pullback(&input, &gamma, m)?
        }
        _ => return Err("unknown band operation".into()),
    };
    Ok(profile(result))
}
