//! Keep integral cohomology and maps separate from rational page ranks.
use super::*;
use num_bigint::BigInt;

fn restriction(d: &V, at: &V) -> Res<V> {
    let rows = array(&at[1])?;
    let cols = array(&at[0])?;
    let mut kept = vec![];
    for i in rows {
        kept.push(
            cols.iter()
                .map(|j| Ok(d[idx(i, 5)?][idx(j, 5)?].clone()))
                .collect::<Res<Vec<_>>>()?,
        );
    }
    Ok(json!(kept))
}

fn homology(section: &V) -> Res<V> {
    let at = &section["coordinates"];
    let sizes = [array(&at[0])?.len(), array(&at[1])?.len()];
    let diag = &section["smith"][0];
    let entries = if diag.is_null() {
        &[][..]
    } else {
        array(&diag["diagonal"])?
    };
    let torsion = entries.iter().filter(|x| *x != "1").collect::<Vec<_>>();
    Ok(json!({"h0_free":sizes[0]-entries.len(),
      "h1":{"free_rank":sizes[1]-entries.len(),"torsion":torsion}}))
}

// A^hi -> A^lo is induced by inclusion of cells. In degree one this
// descends to an inclusion matrix on GENERATORS, not necessarily a
// monomorphism on cokernels. The latter is a presented-group computation.
fn transition(d: &V, hi: &V, lo: &V, m: &mut Meter) -> Res<V> {
    let from = &hi["A"]["coordinates"];
    let to = &lo["A"]["coordinates"];
    let mut out = json!({"from":hi["level"],"to":lo["level"],"degree":1});
    let src = array(&from[1])?;
    if src.is_empty() {
        out["kind"] = json!("zero_domain");
        return Ok(out);
    }
    let dst = array(&to[1])?;
    let inclusion: Vec<Vec<_>> = dst
        .iter()
        .map(|i| src.iter().map(|j| if i == j { "1" } else { "0" }).collect())
        .collect();
    let subject = json!({"kind":"presented_map","objective":"section",
       "source_relations":restriction(d,from)?,"target_relations":restriction(d,to)?,
       "map":inclusion,"rhs":vec!["0";dst.len()]});
    m.charge(250_000)?;
    let cert = ic::solve(&subject)?;
    let c = &cert["conclusion"];
    need(
        c["source"] == homology(&hi["A"])?["h1"] && c["target"] == homology(&lo["A"])?["h1"],
        "incompatible integral sections",
    )?;
    out["kind"] = json!("presented_map");
    out["section_status"] = c["section_status"].clone();
    out["subject"] = subject;
    out["certificate"] = cert;
    Ok(out)
}

pub(super) fn pages(data: &V, m: &mut Meter) -> Res<V> {
    let source = &data["source"];
    let weights = array(&source["weights"])?;
    need(
        weights.len() == 2
            && (1..=6).contains(&array(&weights[0])?.len())
            && (1..=6).contains(&array(&weights[1])?.len()),
        "expected two nonempty terms of rank <= 6",
    )?;
    let schur = bridges::solve("schur_pages", data, m)?;
    // Rebuild a distinct FINITE source. Equal weights at n can expose
    // extra local units, so its contraction need not be the family one.
    let f = array(&schur["pages"]["goal"]["filtration"])?;
    let k = array(&weights[0])?.len();
    let mut block = source.clone();
    block["weights"] = json!([&f[..k], &f[k..]]);
    block["index"] = V::Null;
    let subject = json!({"kind":"contracted_convergence","grading":"cohomological","target":"colimit","source":block});
    let proof = contracted(&subject, false, m)?;
    let nodes = &proof["candidate"]["nodes"];
    let sections = array(&nodes[1]["evidence"]["source"])?;
    let mut groups = vec![];
    for row in sections {
        groups.push(json!({"level":row["level"],"filtered":homology(&row["A"])?,
            "associated_graded":homology(&row["E"])?}));
    }
    let mut transitions = vec![];
    for pair in sections.windows(2) {
        transitions.push(transition(
            &source["differentials"][0],
            &pair[1],
            &pair[0],
            m,
        )?);
    }
    let root = &nodes[4]["evidence"];
    need(
        root["strong_convergence"] == true
            && root["image_member"] == schur["summary"]["integral_member"],
        "source comparison",
    )?;
    Ok(
        json!({"schur_pages":schur,"finite_proof":proof,"sections":groups,"h1_transitions":transitions,
      "summary":{"scope":"selected_integral_block","block":data["block"],"h1":groups[0]["filtered"]["h1"],
      "integral_member":root["image_member"],"finite_colimit_strong":true,"assembly_convergence":null}}),
    )
}

fn number(x: &V) -> Res<BigInt> {
    x.as_str()
        .ok_or("integer")?
        .parse()
        .map_err(|_| "integer".into())
}

fn bit_height(array: &V) -> Res<u64> {
    if let Some(a) = array.as_array() {
        let mut largest = 0;
        for v in a {
            largest = largest.max(bit_height(v)?);
        }
        return Ok(largest);
    }
    Ok(number(array)?.bits())
}

// Measure this replay directly: one unit per serialized byte read and
// one per integer multiply-add in the coordinate retraction check. The
// native Smith verifier has its own meter and is never trusted as a score.
fn replay_units(evidence: &V, m: &mut Meter) -> Res<usize> {
    let start = m.remaining();
    m.charge(evidence.to_string().len())?;
    let c = &evidence["contraction"];
    for (p, i) in array(&c["projection"])?.iter().zip(array(&c["inclusion"])?) {
        let rows = array(p)?;
        let cols = array(i)?;
        for (r, row) in rows.iter().enumerate() {
            for j in 0..rows.len() {
                let mut v = BigInt::zero();
                for (a, b) in array(row)?.iter().zip(cols) {
                    m.charge(1)?;
                    v += number(a)? * number(&b[j])?;
                }
                need(v == BigInt::from(u8::from(r == j)), "retraction")?;
            }
        }
    }
    Ok(start - m.remaining())
}

pub(super) fn plan(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "source pools")?;
    let s = &data["source"];
    let original = composition::integral::normalize(s)?;
    let dims: usize = array(&original["weights"])?
        .iter()
        .map(|x| array(x).map(|a| a.len()))
        .collect::<Res<Vec<_>>>()?
        .iter()
        .sum();
    need(dims <= 12, "pivot planner dimension")?;
    let j = idx(&s["degree"], 15)?;
    let pools = array(&data["pools"])?;
    need(pools.len() <= 7, "too many pools")?;
    // With no manual alternatives, try every permitted equal-weight
    // singleton. The original Smith fallback can combine nonunits.
    let mut singles = vec![];
    if pools.is_empty() {
        let allowed = |key: &str, t: usize| -> Res<bool> {
            Ok(s["pivot"].is_null() || array(&s["pivot"][key])?.contains(&json!(t)))
        };
        for (r, wr) in array(&original["weights"][j + 1])?.iter().enumerate() {
            for (k, wk) in array(&original["weights"][j])?.iter().enumerate() {
                if wk == wr && allowed("rows", r)? && allowed("columns", k)? {
                    let choice = json!({"rows":[r],"columns":[k]});
                    if choice != s["pivot"] {
                        singles.push(choice);
                    }
                }
            }
        }
    }
    let scope = if pools.is_empty() {
        "singletons_and_fallback"
    } else {
        "listed_pools_and_fallback"
    };
    let mut results = vec![];
    let mut order = vec![];
    let mut invariant = None;
    // The fallback preserves the caller's full allowed pool, including
    // rectangular coordinate systems where a square restriction loses units.
    for (a, pool) in std::iter::once(&s["pivot"])
        .chain(pools)
        .chain(&singles)
        .enumerate()
    {
        let mut candidate = s.clone();
        candidate["pivot"] = pool.clone();
        let normalized = composition::integral::normalize(&candidate)?;
        if a > 0 {
            fields(pool, "rows columns")?;
            for key in ["rows", "columns"] {
                for member in array(&pool[key])? {
                    need(
                        s["pivot"].is_null() || array(&s["pivot"][key])?.contains(member),
                        "pool wider than permitted",
                    )?;
                }
            }
            let weight = &original["weights"][j][idx(&pool["columns"][0], 11)?];
            for (key, k) in [("rows", j + 1), ("columns", j)] {
                for v in array(&pool[key])? {
                    need(
                        &original["weights"][k][idx(v, 11)?] == weight,
                        "unequal weight pool",
                    )?;
                }
            }
        }
        let mut cert = schur::solve(&normalized, m)?;
        schur::check(&normalized, &cert, m)?;
        let root = composition::integral::conclusion(&candidate, &cert)?;
        let property = json!([root["smith_diagonal"], root["image_member"]]);
        need(
            invariant.as_ref().is_none_or(|x| *x == property),
            "integral invariant changed",
        )?;
        invariant = Some(property);
        let remain = dims - 2 * idx(&cert["cancelled"], 6)?;
        let mut bits = bit_height(&cert["reduced"]["differentials"])?;
        for key in ["projection", "inclusion", "homotopy"] {
            bits = bits.max(bit_height(&cert[key])?);
        }
        let obj = cert.as_object_mut().ok_or("Schur evidence")?;
        let response = json!({"smith":obj.remove("smith"),"response":obj.remove("response")});
        let evidence = json!({"root":root,"contraction":cert,"response":response});
        let units = replay_units(&evidence, m)?;
        results.push(json!({"pool":pool,"score":[remain,bits,units],"evidence":evidence}));
        order.push((remain, bits, units, a));
    }
    order.sort_unstable();
    let ranked = order.iter().map(|x| x.3).collect::<Vec<_>>();
    let mut selected = s.clone();
    selected["pivot"] = results[ranked[0]]["pool"].clone();
    Ok(
        json!({"scope":scope,"score_fields":["remaining_rank","peak_bits","retraction_macs_plus_wire_bytes"],"fallback":0,"ranked":ranked,
        "candidates":results,"selected_source":selected}),
    )
}
