//! Source-bound extensions of the finite adapters. Infinite conclusions
//! require their own assembly, presentation and theorem witnesses.
use super::*;
use crate::{composition, ic, schur, Composer};
use num_traits::{One, Zero};

mod integral;
mod intervals;

const FORMAT: &str = "encabulator/solver-goal-v1";

fn target_law(kind: &V) -> Res<&'static str> {
    match kind.as_str() {
        Some("shift" | "polynomial") => Ok("ordinary_cohomology"),
        Some("shear") => Ok("ML"),
        Some("affine") => Ok("exactness"),
        Some("differential" | "crossing") => Ok("chain_bound"),
        _ => Err("unsupported parameterized family".into()),
    }
}

fn symbolic(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "assembly variables law assignment")?;
    let target = target_law(&data["law"]["type"])?;
    let subject = json!({"kind":"parametric","ring":"Z","index":"N","grading":"cochain",
        "assembly":data["assembly"],"filtration":"tail","target":target,
        "variables":data["variables"],"law":data["law"]});
    let (a, work, _) = crate::conditions::measured(&subject, m.remaining(), 63, 256)?;
    m.charge(work)?;
    need(a["formula"].is_array(), "no supported family derivation")?;
    let variables = array(&subject["variables"])?;
    let point = data["assignment"].as_object().ok_or("assignment")?;
    need(
        point.len() == variables.len(),
        "expected complete assignment",
    )?;
    for name in variables {
        int(
            point
                .get(name.as_str().ok_or("variable")?)
                .ok_or("unassigned variable")?,
            -1_000_000,
            1_000_000,
        )?;
    }
    let mut evaluations = vec![];
    let mut ok = true;
    for clause in array(&a["formula"])? {
        let mut total = 0i64;
        for term in array(&clause["terms"])? {
            let factors = array(&term[1])?;
            m.charge(1 + factors.len())?;
            let mut x = term[0].as_i64().ok_or("coefficient")?;
            for name in factors {
                let y = point
                    .get(name.as_str().ok_or("variable")?)
                    .and_then(V::as_i64)
                    .ok_or("parameter")?;
                x = x
                    .checked_mul(y)
                    .filter(|x| *x != i64::MIN)
                    .ok_or("budget")?;
            }
            total = total
                .checked_add(x)
                .filter(|x| *x != i64::MIN)
                .ok_or("budget")?;
        }
        let holds = if clause["test"] == "unit" {
            total.abs() == 1
        } else {
            total == 0
        };
        ok &= holds;
        evaluations.push(json!({"value":total,"holds":holds}));
    }
    let exact = a["equivalence"] == true;
    let status = if ok {
        "satisfied"
    } else if exact {
        "refuted"
    } else {
        "open"
    };
    let family_status = if !array(&a["obligations"])?.is_empty() {
        "conditional"
    } else if a["satisfying"].is_null() {
        "empty"
    } else {
        "certified"
    };
    let digest = crate::digest(&subject);
    Ok(
        json!({"subject":subject,"root":{"family_sha256":digest,"conditions":a},
        "scope":"specified_integral_family","family_status":family_status,
        "quantifiers":["for_all_parameters","for_all_levels"],
        "implication":if exact {"necessary_and_sufficient"} else {"sufficient"},
        "evaluations":evaluations,"instance":{"assignment":point,"family_sha256":digest,"target":target,
          "status":status,"obligations":a["obligations"]}}),
    )
}

// Reserve separate bounded allowances for construction, embedded verification
// and standalone native replay. The portable reviewer rebuilds every parent.
fn contracted(subject: &V, projection: bool, m: &mut Meter) -> Res<V> {
    let registry = composition::registry();
    let rule = if projection {
        "projected_cokernel_v1"
    } else {
        "contraction_to_couple_v1"
    };
    let policy = array(&registry["rules"])?
        .iter()
        .find(|r| r["rule"] == rule)
        .ok_or("missing source rule")?;
    let mut objective = registry["contracts"]["contracted_convergence"].clone();
    objective["required_rule"] = json!(rule);
    objective["formal"] = json!(false);
    objective["allowed_assumptions"] = json!([]);
    let request = json!({"format":"encabulator/composition-request-v1","objects":{"problem":subject},"subject":"problem",
        "objective":objective,"policy":{"version":2,"allowed_operations":policy["requires"],"allow_experimental":false},
        "limits":{"max_nodes":16,"max_depth":16,"max_attempts":32,"max_bits":4096,
            "max_request_bytes":262144,"max_result_bytes":524288,"construct_work":1000000,"replay_work":1000000}});
    m.charge(3_000_000)?;
    let answer = Composer::solve(&request)?;
    need(
        answer["status"] == "constructed",
        "contracted target proof unavailable",
    )?;
    let candidate = &answer["candidate"];
    Composer::check(&request, candidate)?;
    Ok(json!({"request":request,"candidate":candidate}))
}

fn causal(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "source levels")?;
    let subject = &data["source"];
    fields(subject, "kind source grading target")?;
    let x = &subject["source"];
    need(
        subject["kind"] == "contracted_convergence"
            && subject["grading"] == "cohomological"
            && (subject["target"] == "colimit"
                || (subject["target"] == "limit" && x["assembly"] != "direct_sum"))
            && x["kind"] == "causal_complex"
            && x["objective"] == "strong",
        "expected a causal source target",
    )?;
    let levels = idx(&data["levels"], 6)?;
    need(levels > 0, "positive prefix")?;
    // The full polynomial checks are independent of this finite quotient.
    ic::validate(x)?;
    let bands = array(&x["bands"])?;
    let y = array(&bands[0])?.len();
    let z = array(&bands[0][0])?.len();
    let n = levels * (y + z);
    need(n <= 12 && y <= 6 && z <= 6, "prefix extent")?;
    let mut columns = vec![vec![json!("0"); n]; n];
    let mut degrees = vec![];
    let mut filtration = vec![];
    for (degree, width) in [(0, z), (1, y)] {
        for j in 0..levels * width {
            degrees.push(degree);
            filtration.push(j / width);
        }
    }
    for t in 0..levels {
        for (lag, band) in bands.iter().take(levels - t).enumerate() {
            for i in 0..y {
                for j in 0..z {
                    columns[t * z + j][levels * z + (t + lag) * y + i] = band[i][j].clone();
                }
            }
        }
    }
    let goal = json!({"format":FORMAT,"kind":"spectral.page_ranks","method":"filtered_page_ranks",
        "ring":"Q","filtration":filtration,"complex":{"grading":"cochain","degrees":degrees,"d":columns}});
    let prefix = dispatch(
        "discover_conditions",
        &json!({"operation":"filtered_page_ranks",
        "data":{"goal":goal},"stable_by":levels,"chain_at_most":1}),
        m,
    )?;
    m.charge(1_000_000)?;
    let polynomial = ic::solve(x)?;
    let projection = polynomial["witness"].get("projection").is_some();
    let (route, proof) = if polynomial["conclusion"]["status"] == "unknown" {
        ("open", V::Null)
    } else if projection {
        ("one_way_refutation", contracted(subject, true, m)?)
    } else {
        ("filtered_contraction", contracted(subject, false, m)?)
    };
    // A projected quotient transfers a negative verdict only. Its
    // displayed torsion and delay need not be those of the source.
    let mut summary = json!({"assembly":x["assembly"],"target":subject["target"],
        "source_status":"open","strong_convergence":null});
    if !proof.is_null() {
        let root = &array(&proof["candidate"]["nodes"])?
            .last()
            .ok_or("no source verdict")?["evidence"];
        need(
            root["target"] == subject["target"]
                && (!projection
                    || (polynomial["conclusion"]["compression"] == false
                        && root["strong_convergence"] == false)),
            "wrong source transfer",
        )?;
        summary["source_status"] = root["status"].clone();
        summary["strong_convergence"] = root["strong_convergence"].clone();
    }
    Ok(
        json!({"prefix":prefix,"prefix_scope":"rational_mod_z_power",
       "polynomial":polynomial,"route":route,"source_proof":proof,"summary":summary}),
    )
}

pub(super) fn solve(op: &str, data: &V, m: &mut Meter) -> Res<V> {
    match op {
        "symbolic_conditions" => symbolic(data, m),
        "causal_pages" => causal(data, m),
        "integral_pages" => integral::pages(data, m),
        "pivot_plan" => integral::plan(data, m),
        "translated_couple" => intervals::translate(data, m),
        "sparse_family_pages" => intervals::sparse(data, m),
        "indexed_family_pages" => intervals::family(data, m),
        _ => Err("unknown advanced operation".into()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bounded_dependencies() {
        let cases: V =
            serde_json::from_str(include_str!("../../data/shtuka/advanced.json")).unwrap();
        for (op, case) in cases.as_object().unwrap() {
            assert!(
                solve(op, &case["data"], &mut Meter::new(1, 65536)).is_err(),
                "{op}"
            );
            let mut stray = case["data"].clone();
            stray["formal"] = json!(true);
            assert!(
                solve(op, &stray, &mut Meter::new(10000000, 65536)).is_err(),
                "{op}"
            );
        }
    }

    #[test]
    fn scalar_candidates_preserve_symbolic_filtration() {
        let source = json!({"kind":"integral_schur","degree":0,"index":{"assembly":"direct_sum",
              "absolute":[[0,0],[1]],"linear":[[0,0],[0]]},"pivot":null,
              "weights":[[0,0],[0]],"ring":"Z","differentials":[[["2","3"]]],"rhs":["1"]});
        let mut data = json!({"source":source,"pools":[]});
        let evaluate = |d: &V| solve("pivot_plan", d, &mut Meter::new(10000000, 65536));
        // At the origin all levels agree, yet there are no global units.
        let symbolic = evaluate(&data).unwrap();
        assert_eq!(symbolic["ranked"], json!([0]));
        assert_eq!(symbolic["candidates"][0]["score"][0], 3);
        data["pools"] = json!([{"rows":[0],"columns":[0]}]);
        assert!(evaluate(&data).is_err());
        data["pools"] = json!([]);
        data["source"]["index"] = V::Null;
        let local = evaluate(&data).unwrap();
        assert_eq!(local["ranked"][0], 0);
        assert_eq!(local["candidates"][0]["score"][0], 1);
    }
}
