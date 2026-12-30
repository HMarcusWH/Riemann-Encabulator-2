//! Source-bound inference. The two routes have different premises.
//! A one-way quotient witness must never be treated as an equivalence.
use super::*;
use crate::{ic, schur, Meter};

pub(super) fn validate(s: &V) -> Res<()> {
    exact(s, &["kind", "target", "grading", "source"])?;
    need(
        (s["target"] == "colimit"
            || (s["target"] == "limit" && s["source"]["assembly"] != "direct_sum"))
            && s["grading"] == "cohomological",
        "source target or grading",
    )?;
    let x = &s["source"];
    match x["kind"].as_str() {
        Some("integral_schur") => {
            integral::normalize(x)?;
            need(x["index"].is_null(), "indexed target needs comparison")
        }
        Some("causal_complex") => {
            ic::prepare(x)?;
            need(
                x["objective"] == "strong",
                "expected strong causal objective",
            )
        }
        _ => Err("unsupported filtered source".into()),
    }
}
pub(super) fn reduction(s: &V, prior: Option<&V>, m: &mut Meter) -> Res<V> {
    if s["kind"] == "integral_schur" {
        let q = integral::normalize(s)?;
        let mut c = if let Some(value) = prior {
            let mut cert = value["contraction"].clone();
            let obj = cert.as_object_mut().ok_or("missing contraction")?;
            for k in ["smith", "response"] {
                need(
                    obj.insert(k.to_owned(), value["response"][k].clone())
                        .is_none(),
                    "repeated response",
                )?;
            }
            schur::check(&q, &cert, m)?;
            cert
        } else {
            schur::solve(&q, m)?
        };
        let root = integral::conclusion(s, &c)?;
        let obj = c.as_object_mut().ok_or("missing contraction")?;
        let response = json!({"smith":obj.remove("smith"),"response":obj.remove("response")});
        Ok(json!({"response":response,"contraction":c,"root":root}))
    } else {
        need(m.max_bits >= 4096, "budget")?;
        m.charge(indexed::reserve(s))?;
        if let Some(cert) = prior {
            let w = &cert["witness"];
            if w.get("nonseparation").is_some() {
                return crate::ic_causal::deep_class_at(s, &w["selected"])?
                    .ok_or_else(|| "undetected cokernel class".into());
            }
            if w.get("projection").is_some() && !w["selected"].is_null() {
                return crate::ic_causal::quotient_at(s, &w["selected"])?
                    .ok_or_else(|| "inadmissible polynomial projection".into());
            }
            return crate::ic_causal::replay_choice(s, &w["selected"]);
        }
        ic::solve(s)
    }
}
fn verdict(req: &CompositionRequest, positive: bool) -> V {
    json!({"status":if positive{"certified"}else{"obstructed"},"strong_convergence":positive,
      "source_sha256":digest(&req.subject["source"]),"target":req.subject["target"],
      "formal_scope":if req.input["objective"]["formal"]!=true{"computational"}else if positive{"source_strong"}else{"source_refutation"}})
}

/// Only charge later premises after establishing their predecessor.
/// Failure of a pivot is local to this rule and permits other routes.
pub(super) fn blocked(choice: &Choice, cert: &V) -> Option<String> {
    let c = cert.get("conclusion")?;
    let projection = choice.strategy == "projected_refutation";
    if projection && cert["witness"].get("projection").is_none() {
        return Some("polynomial_projection".to_owned());
    }
    if !projection && c["compression"] != true && cert["witness"].get("nonseparation").is_none() {
        return Some(
            c["pivot_obstruction"]
                .as_str()
                .or(c["obstruction"].as_str())
                .unwrap_or("pivot")
                .to_owned(),
        );
    }
    None
}

pub(super) fn derive(
    req: &CompositionRequest,
    choice: &Choice,
    cert: &V,
    prior: Option<&V>,
    meter: &mut Meter,
) -> Res<Result<V, String>> {
    let s = &req.subject["source"];
    let mut facts = vec![cert.clone()];
    let projection = choice.strategy == "projected_refutation";
    if s["kind"] == "integral_schur" {
        need(!projection, "invalid projection")?;
        let r = &cert["root"];
        let d = &r["reduced"];
        let levels = |p: &V| {
            array(&p["weights"]).and_then(|w| {
                w.iter()
                    .flat_map(|x| x.as_array().into_iter().flatten())
                    .map(|x| x.as_i64().ok_or("weight".into()))
                    .collect::<Res<BTreeSet<_>>>()
            })
        };
        let w = levels(s)?;
        let sections = |key: &str| prior.map(|p| &p["nodes"][1]["evidence"][key]);
        let a = schur::sections(s, sections("source"), meter)?;
        let b = schur::sections(d, sections("reduced"), meter)?;
        facts.push(json!({"source":a,"reduced":b,"connecting_degree":1,"page_origin":0}));
        let inverse = req.subject["target"] == "limit";
        let mut acyclic = true;
        if inverse {
            let forms = &a[0]["A"]["smith"];
            let rank = |j: usize| forms[j]["rank"].as_u64().unwrap_or(0) as usize;
            for (j, ws) in array(&s["weights"])?.iter().enumerate() {
                acyclic &= rank(j) + j.checked_sub(1).map_or(0, rank) == array(ws)?.len();
                if let Some(values) = forms[j]["diagonal"].as_array() {
                    acyclic &= values.iter().all(|v| v == "1");
                }
            }
        }
        let mut root = verdict(req, acyclic);
        if inverse {
            root["acyclic"] = json!(acyclic);
            if !acyclic {
                root["reason"] = json!("nonzero_cohomology");
            }
        }
        let torsion = array(&r["smith_diagonal"])?
            .iter()
            .filter(|x| *x != "1")
            .collect::<Vec<_>>();
        root["torsion"] = json!(torsion);
        root["torsion_degree"] = json!(s["degree"].as_u64().ok_or("degree")? + 1);
        root["image_member"] = r["image_member"].clone();
        if let [a, b] = array(&d["weights"])? {
            if array(a)?.len() == 1
                && array(b)?.len() == 1
                && a[0].as_i64().map(|x| x + 1) == b[0].as_i64()
            {
                root["first_differential"] = d["differentials"][0][0][0].clone();
            }
        }
        facts.push(json!({"model":if inverse{"zero_inverse_limit"}else{"cycles_mod_boundaries"},"torsion":torsion,"degree":root["torsion_degree"]}));
        facts.push(json!({"criterion":if inverse{"acyclicity"}else{"exiting"},"low":w.first(),"high":w.last().map(|x|x+1)}));
        facts.push(root);
    } else if let Some(deep) = cert["witness"].get("nonseparation") {
        need(
            !projection
                && req.subject["target"] == "colimit"
                && s["assembly"] == "direct_sum"
                && req.input["objective"]["formal"] != true,
            "unsupported filtration readout",
        )?;
        let mut root = verdict(req, false);
        root["reason"] = json!("nonseparated_target");
        // The shear is a filtered isomorphism. It does not cancel the pivot.
        facts.push(
            json!({"assembly":"direct_sum","model":"polynomial_row_shear",
          "connecting_degree":1,"pivot":cert["witness"]["selected"],"correction":deep["shear"]}),
        );
        facts.push(json!({"class":deep["class"],"model":"polynomial_cokernel",
          "shift_factor":deep["shift_factor"],"unit":deep["pivot_unit"]}));
        facts.push(
            json!({"criterion":"nonseparation_v1","evaluation":deep["evaluation"],
          "functional":deep["functional"],"support":"direct_sum"}),
        );
        facts.push(root);
    } else {
        let c = &cert["conclusion"];
        if let Some(reason) = blocked(choice, cert) {
            return Ok(Err(reason));
        }
        let t = if projection {
            &c["projected_target"]
        } else {
            &c["convergence"]
        };
        let Some(strong) = t["strong"].as_bool() else {
            return Ok(Err("residual_model".into()));
        };
        if projection && strong {
            return Err("invalid projected refutation".into());
        }
        if !projection {
            let mut coupled = json!({"assembly":s["assembly"],"delay":t["delay"],"connecting_degree":1,"pivot":cert["witness"]["selected"]});
            // At the first nonzero band the numerator differs from the
            // delayed map by the unit det(A(0)), with precisely the same kernel.
            if cert["witness"].get("shears").is_none() {
                let k = t["delay"].as_u64().ok_or("missing delay")? as usize;
                let matrix = &cert["witness"]["numerator"][k];
                let rows = array(matrix)?.len();
                let cols = array(&t["smith"])?.len()
                    + t["kernel_free"].as_u64().ok_or("missing rank")? as usize;
                if rows != 1 || cols != 1 {
                    let one =
                        json!({"weights":[vec![0;cols],vec![0;rows]],"differentials":[matrix]});
                    coupled["kernel"] = schur::sections(
                        &one,
                        prior.map(|p| &p["nodes"][1]["evidence"]["kernel"]),
                        meter,
                    )?;
                }
            }
            facts.push(coupled);
        }
        let inverse = req.subject["target"] == "limit";
        let strong = if inverse {
            t["kernel_free"] == 0
                && t["cokernel_free"] == 0
                && t["head_free"] == 0
                && array(&t["torsion"])?.is_empty()
        } else {
            strong
        };
        facts.push(if inverse {
            json!({"colimit":t,"limit":"zero_threads"})
        } else {
            t.clone()
        });
        facts.push(json!({"criterion":if inverse{"zero_colimit"}else if strong{"delayed"}else{"incomplete_target"},"support":s["assembly"]}));
        let mut root = verdict(req, strong);
        for k in ["delay", "torsion", "head_free"] {
            root[k] = t[k].clone();
        }
        if !strong {
            root["reason"] = json!(if inverse {
                "nonzero_colimit"
            } else {
                "incomplete_target"
            });
        }
        facts.push(root);
    }
    need(facts.len() == choice.slots.len(), "wrong inference arity")?;
    let mut pins = BTreeMap::new();
    let mut nodes = vec![];
    for (slot, value) in choice.slots.iter().zip(facts) {
        let item = node(slot, &req.goal(choice, slot)?, value, &pins)?;
        meter.charge(1 + size(&item)? / 64)?;
        pins.insert(slot.id.clone(), digest(&item));
        nodes.push(item);
    }
    Ok(Ok(
        json!({"rule":choice.rule,"strategy":choice.strategy,"nodes":nodes}),
    ))
}
pub(super) fn verify(
    req: &CompositionRequest,
    choice: &Choice,
    candidate: &V,
    meter: &mut Meter,
) -> Res<V> {
    let supplied = &candidate["nodes"][0]["evidence"];
    let cert = reduction(&req.subject["source"], Some(supplied), meter)?;
    need(
        derive(req, choice, &cert, Some(candidate), meter)?? == *candidate,
        "source evidence mismatch",
    )?;
    Ok(candidate["nodes"][choice.slots.len() - 1]["evidence"].clone())
}
