//! A crossing potential bounds paths in the support graph. It does not bound
//! the last nonzero page. Compute and check the two facts independently.
use super::*;
use num_bigint::BigInt;
use num_traits::{One, Signed, ToPrimitive, Zero};
use std::collections::BTreeMap;

pub(super) fn analyze(pages: &V, stable: usize, chain: usize, m: &mut Meter) -> Res<V> {
    let answer = &pages["evidence"]["result"];
    let conclusion = &answer["conclusion"];
    let first = idx(&conclusion["stable_from"], 33)?;
    let degrees = &answer["proof"]["degrees"];
    let n = array(degrees)?.len();
    if n == 0 {
        return Ok(
            json!({"scope":"empty_block","stable_from":first,"chain_bound":0,
            "stable_by_met":first<=stable,"chain_at_most_met":true}),
        );
    }
    // A single positive scale preserves support and square-zero identities.
    let d = cols(&pages["goal"]["complex"]["d"], n, n, m)?;
    let mut scale = BigInt::one();
    for x in d.iter().flatten() {
        scale = Q::new(scale, x.denom().clone()).numer() * x.denom();
        need(scale.bits() <= 4096, "denominator scale too large")?;
    }
    // A positive scalar does not change the support graph. Cancel the
    // common content before conversion, never on an integral Smith input.
    let mut content = BigInt::zero();
    let mut narrow = false;
    for x in d.iter().flatten() {
        let v = (x.numer() * (&scale / x.denom())).abs();
        narrow |= v > BigInt::from(1_000_000);
        if !v.is_zero() {
            content = if content.is_zero() {
                v
            } else {
                &content / Q::new(content.clone(), v).numer()
            };
        }
    }
    let factor = if narrow { content } else { BigInt::one() };
    let mut rows = vec![vec![0i32; n]; n];
    for (j, col) in d.iter().enumerate() {
        for (i, x) in col.iter().enumerate() {
            rows[i][j] = (x.numer() * (&scale / x.denom()) / &factor)
                .to_i32()
                .ok_or("integer coefficient")?;
        }
    }
    let subject = json!({"kind":"parametric","ring":"Z","index":"N","grading":"cochain",
        "assembly":"product","filtration":"tail","target":"chain_bound","variables":[],
        "law":{"type":"differential","degrees":degrees,"matrix":rows}});
    let (a, cost, _) = crate::conditions::measured(&subject, m.remaining(), 63, 1)?;
    m.charge(cost)?;
    let bound = idx(&a["certificate"]["bound"], 12)?;
    let active: Vec<_> = array(&conclusion["pages"])?
        .iter()
        .filter(|row| row[2] != 0)
        .map(|row| &row[0])
        .collect();
    Ok(
        json!({"scope":"selected_block","scale":Q::new(scale,factor).to_string(),"subject":subject,
        "root":{"family_sha256":crate::digest(&subject),"conditions":a},
        "active_pages":active,"stable_from":first,"chain_bound":bound,
        "stable_by_met":first<=stable,"chain_at_most_met":bound<=chain}),
    )
}

pub(super) fn translate(pages: &V, step: usize, m: &mut Meter) -> Res<V> {
    let g = &pages["goal"];
    if array(&g["complex"]["degrees"])?.is_empty() {
        return Ok(json!({"status":"empty_block"}));
    }
    let tower = json!({"format":g["format"],"kind":"convergence.strong","method":"boardman_whole",
        "ring":"Q","complex":g["complex"],"filtration":g["filtration"],"step":step,"compute_W":true});
    bridges::compare_tower(&tower, pages, m)
}

fn conditions(op: &str, data: &V, m: &mut Meter) -> Res<V> {
    let compressed = op == "compressed_tower";
    let (source, input) = if compressed {
        fields(data, "source block step stable_by chain_at_most")?;
        (
            "schur_pages",
            json!({"source":data["source"],"block":data["block"]}),
        )
    } else {
        fields(data, "operation data stable_by chain_at_most")?;
        (
            data["operation"].as_str().ok_or("page operation")?,
            data["data"].clone(),
        )
    };
    need(
        matches!(
            source,
            "filtered_page_ranks" | "schur_pages" | "boardman_pages" | "family_pages"
        ),
        "expected a filtered page source",
    )?;
    let stable = idx(&data["stable_by"], 33)?;
    let chain = idx(&data["chain_at_most"], 12)?;
    let subject = dispatch(source, &input, m)?;
    let mut report = json!({});
    for (key, field) in [("original", "pages"), ("reduced", "reduced_pages")] {
        if let Some(pair) = subject.get(field) {
            report[key] = analyze(pair, stable, chain, m)?;
            if compressed {
                report[key]["translation"] = translate(pair, idx(&data["step"], 4096)?, m)?;
            }
        }
    }
    need(report.get("original").is_some(), "missing original pages")?;
    report["subject"] = subject;
    Ok(report)
}

// The whitelist also excludes nested searches. A duplicate refers to the first
// witness by index. The verifier derives the same partition from the questions.
fn predicate(op: &str, r: &V, t: i32) -> Res<&'static str> {
    let yes = match op {
        "discover_conditions" | "compressed_tower" => {
            int(&r["original"]["stable_from"], 0, 33)? <= t
        }
        "jets_erasure" => int(&r["common_dimension"], 0, 12)? >= t,
        "filtered_defect" => {
            r["greatest_shift"].is_null() || int(&r["greatest_shift"], -32, 32)? >= t
        }
        "division_inclusion" if r["status"] == "vacuous" => return Ok("vacuous"),
        "division_inclusion" => r["status"] == "included",
        "realize_legs" => r["status"] == "realized",
        _ => {
            int(
                &r["pages"]["evidence"]["result"]["conclusion"]["stable_from"],
                0,
                33,
            )? <= t
        }
    };
    Ok(if yes { "pass" } else { "fail" })
}
fn select(data: &V, m: &mut Meter) -> Res<V> {
    let partial = data.get("partial").is_some();
    fields(
        data,
        if partial {
            "operation candidates threshold partial start limit"
        } else {
            "operation candidates threshold"
        },
    )?;
    if partial {
        need(data["partial"] == true, "partial mode must be enabled")?;
    }
    let op = data["operation"].as_str().ok_or("candidate operation")?;
    let (metric, lo, hi) = match op {
        "jets_erasure" => ("common_dimension_at_least", 0, 12),
        "filtered_defect" => ("shift_at_least", -33, 33),
        "division_inclusion" => ("nonvacuous_inclusion", 1, 1),
        "realize_legs" => ("realizable", 1, 1),
        "filtered_page_ranks"
        | "boardman_pages"
        | "family_pages"
        | "schur_pages"
        | "discover_conditions"
        | "compressed_tower"
        | "transport_page" => ("stable_by", 0, 33),
        _ => return Err("unsupported candidate family".into()),
    };
    let threshold = int(&data["threshold"], lo, hi)?;
    let candidates = array(&data["candidates"])?;
    need(
        (1..=if partial { 256 } else { 16 }).contains(&candidates.len()),
        "expected a bounded candidate list",
    )?;
    let mut ids = BTreeMap::new();
    let mut witnesses = vec![];
    let mut decisions = vec![];
    let mut bytes = 0;
    let start = if partial {
        idx(&data["start"], candidates.len() - 1)?
    } else {
        0
    };
    let width = if partial {
        idx(&data["limit"], 16)?
    } else {
        16
    };
    need(width > 0, "empty chunk")?;
    let end = candidates.len().min(start + width);
    let mut covered = 0;
    for (index, candidate) in candidates.iter().enumerate().take(end).skip(start) {
        let attempt = (|| -> Res<V> {
            let key = candidate.to_string();
            m.charge(key.len())?;
            let i = if let Some(&known) = ids.get(&key) {
                known
            } else {
                let w = dispatch(op, candidate, m)?;
                let len = w.to_string().len();
                need(
                    bytes + len <= if partial { 158_000 } else { 163840 },
                    "budget",
                )?;
                bytes += len;
                ids.insert(key, witnesses.len());
                witnesses.push(w);
                witnesses.len() - 1
            };
            let status = predicate(op, &witnesses[i], threshold)?;
            Ok(json!({"witness":i,"status":status}))
        })();
        let mut row = match attempt {
            Ok(v) => {
                covered += 1;
                v
            }
            Err(err) if partial => {
                json!({"status":"unresolved","reason":if err=="budget" {"capacity"}else{"outside_contract"}})
            }
            Err(err) => return Err(err),
        };
        if partial {
            row["index"] = json!(index);
        }
        decisions.push(row);
    }
    if partial {
        return Ok(
            json!({"scope":"listed_candidates","metric":metric,"decisions":decisions,"witnesses":witnesses,
        "covered":covered,"complete":covered==candidates.len(),"next":if end<candidates.len(){Some(end)}else{None}}),
        );
    }
    Ok(
        json!({"scope":"listed_candidates","metric":metric,"decisions":decisions,"witnesses":witnesses}),
    )
}

pub(super) fn solve(op: &str, data: &V, m: &mut Meter) -> Res<V> {
    match op {
        "flag_joint" | "filtered_page_ranks" => {
            fields(data, "goal")?;
            let g = &data["goal"];
            need(g["method"] == op, "wrong goal method")?;
            let pair = json!({"goal":g,"evidence":solver_leaf(g,m)?});
            Ok(if op == "flag_joint" {
                json!({"joint":pair})
            } else {
                json!({"pages":pair})
            })
        }
        "discover_conditions" | "compressed_tower" => conditions(op, data, m),
        "select_candidates" => select(data, m),
        _ => Err("unknown discovery operation".into()),
    }
}
