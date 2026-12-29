//! Bound a source once, then retain independent witnesses per block.
//! Open rows do not assert anything about feasibility.
use super::*;
use std::collections::BTreeMap;

mod observations;

fn transport(data: &V, m: &mut Meter) -> Res<V> {
    fields(data, "source block page")?;
    let s = &data["source"];
    let receipt = bridges::prepare(s, m)?;
    let mut local = bridges::compare(s, &receipt, &data["block"], idx(&data["page"], 63)?, m)?;
    local["schur"] = receipt;
    Ok(local)
}

fn report(local: &mut V, shared: &mut V, step: usize, m: &mut Meter) -> Res<()> {
    for (side, key) in [("original", "pages"), ("reduced", "reduced_pages")] {
        let pair = &local[key];
        if shared.get(side).is_none() {
            let mut fact = discovery::analyze(pair, 33, 12, m)?;
            for field in [
                "chain_at_most_met",
                "stable_by_met",
                "active_pages",
                "stable_from",
            ] {
                fact.as_object_mut().unwrap().remove(field);
            }
            shared[side] = fact;
        }
        let claim = &pair["evidence"]["result"]["conclusion"];
        let active: Vec<_> = array(&claim["pages"])?
            .iter()
            .filter(|v| v[2] != 0)
            .map(|v| &v[0])
            .collect();
        let mut row = json!({"stable_from":claim["stable_from"],"active_pages":active});
        if step != 0 {
            row["translation"] = discovery::translate(pair, step, m)?;
        }
        local[side] = row;
    }
    Ok(())
}

fn window(d: &V, m: &mut Meter) -> Res<V> {
    fields(d, "source blocks step start limit partial")?;
    let blocks = array(&d["blocks"])?;
    need((1..=256).contains(&blocks.len()), "block list")?;
    let start = idx(&d["start"], blocks.len() - 1)?;
    let limit = idx(&d["limit"], 32)?;
    need(limit > 0, "empty chunk")?;
    let end = blocks.len().min(start + limit);
    let step = idx(&d["step"], 4096)?;
    let partial = d["partial"].as_bool().ok_or("partial requires boolean")?;
    let source = &d["source"];
    let schur = bridges::prepare(source, m)?;
    let mut shared = json!({});
    let mut keys = BTreeMap::new();
    let mut rows = Vec::new();
    let mut witnesses = Vec::new();
    let mut bytes = schur.to_string().len();
    let mut unresolved = 0;
    for (i, block) in blocks.iter().enumerate().take(end).skip(start) {
        let result = (|| -> Res<usize> {
            let n = int(block, -1_000_000, 1_000_000)?;
            if let Some(&j) = keys.get(&n) {
                return Ok(j);
            }
            let mut local = bridges::compare(source, &schur, block, 1, m)?;
            let mut new_shared = shared.clone();
            report(&mut local, &mut new_shared, step, m)?;
            let len = local.to_string().len();
            need(
                bytes + len + new_shared.to_string().len() < 152_000,
                "budget",
            )?;
            bytes += len;
            shared = new_shared;
            let j = witnesses.len();
            keys.insert(n, j);
            witnesses.push(local);
            Ok(j)
        })();
        rows.push(match result {
            Ok(j)=>json!({"index":i,"witness":j}),
            Err(err) if partial=>{
                unresolved+=1;
                json!({"index":i,"unresolved":if err=="budget" {"capacity"}else{"outside_contract"}})
            },
            Err(err)=>return Err(err),
        });
    }
    Ok(
        json!({"scope":"listed_blocks","schur":schur,"support":shared,
        "rows":rows,"witnesses":witnesses,"covered":end-start-unresolved,
        "complete":start==0 && end==blocks.len() && unresolved==0,
        "next":if end<blocks.len(){Some(end)}else{None}}),
    )
}

pub(super) fn solve(op: &str, data: &V, m: &mut Meter) -> Res<V> {
    match op {
        "transport_page" => transport(data, m),
        "block_window" => window(data, m),
        _ => observations::solve(op, data, m),
    }
}
