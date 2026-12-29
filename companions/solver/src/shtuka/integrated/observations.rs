//! Exhaustive small design problems. Each retained mask is solved once,
//! including every permitted loss. A charge path is never a cost bound.
use super::*;
use enc_core::{
    charges::{charge_branch_into, check_charge_branch, ChargeNode},
    elimination::{rank_with_certificate, rank_workspace_size, RankWorkspace},
    recovery::{
        minimum_norm_recovery_into, recovery_workspace_size, RecoveryOutcome, RecoveryOutput,
        RecoveryWorkspace,
    },
    solve::prepare_linear_system,
    wide::{Rational128 as W, Rational128Matrix},
};
use num_traits::ToPrimitive;

fn wide(q: &Q) -> Res<W> {
    W::new(
        q.numer().to_i128().ok_or("numerator")?,
        q.denom().to_i128().ok_or("denominator")?,
    )
    .map_err(|e| e.to_string())
}
fn encode(v: &[W]) -> Vec<String> {
    v.iter().map(ToString::to_string).collect()
}

fn estimate(rows: &[W], target: &[W], radius: W, m: &mut Meter) -> Res<(V, Option<W>)> {
    let n = target.len();
    let k = rows.len() / n;
    m.charge(1 + (n + k).pow(3))?;
    let a = Rational128Matrix::new(k, n, rows)
        .map_err(|e| e.to_string())?
        .transpose();
    let sz = rank_workspace_size(n, k).map_err(|e| e.to_string())?;
    let mut ix = vec![0; sz.indices];
    let mut ints = vec![0; sz.integers];
    let mut fractions = vec![W::ZERO; sz.rationals];
    let cert = rank_with_certificate(
        a,
        RankWorkspace {
            indices: &mut ix,
            integers: &mut ints,
            rationals: &mut fractions,
        },
    )
    .map_err(|e| e.to_string())?;
    let rank = cert.rank();
    let mut work = vec![W::ZERO; rank * rank];
    let mut pivots = vec![0; rank];
    let problem =
        prepare_linear_system(a, cert, &mut work, &mut pivots).map_err(|e| e.to_string())?;
    let sz = recovery_workspace_size(rank).map_err(|e| e.to_string())?;
    let (mut decoder, mut coords, mut obstruction) =
        (vec![W::ZERO; k], vec![W::ZERO; n], vec![W::ZERO; n]);
    let outcome = minimum_norm_recovery_into(
        &problem,
        target,
        RecoveryOutput {
            estimator: &mut decoder,
            range_coordinates: &mut coords,
            obstruction: &mut obstruction,
        },
        RecoveryWorkspace {
            rationals: &mut vec![W::ZERO; sz.0],
            indices: &mut vec![0; sz.1],
        },
    )
    .map_err(|e| e.to_string())?;
    Ok(match outcome {
        RecoveryOutcome::Recovered(a) => {
            let bound = a
                .conditional_noise_squared(radius)
                .map_err(|e| e.to_string())?;
            (
                json!({"decoder":encode(&decoder),"coordinates":encode(&coords),
                "gain_squared":a.squared().to_string(),"error_squared":bound.to_string()}),
                Some(bound),
            )
        }
        RecoveryOutcome::Unrecoverable => (json!({"separator":encode(&obstruction)}), None),
    })
}

fn design(d: &V, m: &mut Meter) -> Res<V> {
    fields(d, "measurements costs target loss radius max_error_squared")?;
    let input = &d["measurements"];
    let mut parent = V::Null;
    let matrix = if input.is_object() {
        parent = dispatch("jets_erasure", input, m)?;
        &parent["measurements"]
    } else {
        input
    };
    let raw = cols(matrix, 8, 12, m)?;
    let count = raw.len();
    let n = raw.first().ok_or("empty design")?.len();
    let costs = array(&d["costs"])?
        .iter()
        .map(|x| idx(x, 1_000_000))
        .collect::<Res<Vec<_>>>()?;
    let multiple = array(&d["target"])?.first().is_some_and(V::is_array);
    let inputs = if multiple {
        d["target"].clone()
    } else {
        json!([d["target"]])
    };
    let targets = cols(&inputs, 8, 12, m)?;
    need(
        n > 0
            && costs.len() == count
            && !targets.is_empty()
            && targets.iter().all(|v| v.len() == n),
        "design dimensions",
    )?;
    let targets = targets
        .iter()
        .map(|t| t.iter().map(wide).collect::<Res<Vec<_>>>())
        .collect::<Res<Vec<_>>>()?;
    let loss = idx(&d["loss"], 1)?;
    let radius = wide(&scalar(&d["radius"], m)?)?;
    let cap = wide(&scalar(&d["max_error_squared"], m)?)?;
    need(radius >= W::ZERO && cap >= W::ZERO, "negative noise")?;
    let rows = raw
        .iter()
        .map(|v| v.iter().map(wide).collect::<Res<Vec<_>>>())
        .collect::<Res<Vec<_>>>()?;
    let mut panels = Vec::new();
    let mut errors: Vec<Option<W>> = Vec::new();
    let mut panel_bytes = 0;
    let mut best = None;
    let mut winners = Vec::new();
    let mut feasible = Vec::new();
    for mask in 0..1usize << count {
        let selected: Vec<_> = (0..count).filter(|i| mask & (1 << i) != 0).collect();
        let data = selected
            .iter()
            .flat_map(|&i| rows[i].iter().copied())
            .collect::<Vec<_>>();
        // The target subspace is the span of the supplied generators. The
        // scalar noise cap applies to each listed generator independently.
        let mut proofs = Vec::new();
        let mut err = Some(W::ZERO);
        for target in &targets {
            let (proof, bound) = estimate(&data, target, radius, m)?;
            proofs.push(proof);
            err = err.zip(bound).map(|(x, y)| x.max(y));
        }
        let receipt = if multiple {
            V::Array(proofs)
        } else {
            proofs.pop().unwrap()
        };
        panel_bytes += receipt.to_string().len();
        need(panel_bytes <= 163840, "budget")?;
        panels.push(receipt);
        errors.push(err);
        let mut worst = err;
        if loss == 1 {
            for &i in &selected {
                worst = worst.zip(errors[mask ^ (1 << i)]).map(|(x, y)| x.max(y));
            }
        }
        if let Some(value) = worst.filter(|&x| x <= cap) {
            let cost: usize = selected.iter().map(|&i| costs[i]).sum();
            feasible.push(json!([mask, cost, value.to_string()]));
            if best.is_none_or(|x| cost < x) {
                winners.clear();
                best = Some(cost);
            }
            if best == Some(cost) {
                winners.push(mask);
            }
        }
    }
    Ok(json!({"parent":parent,"panels":panels,"feasible":feasible,
        "minimum_cost":best,"winners":winners,"scope":"all_subsets_declared_loss"}))
}

fn charge(d: &V, m: &mut Meter) -> Res<V> {
    fields(d, "leaves threshold exponent")?;
    let leaves = array(&d["leaves"])?;
    let n = leaves.len();
    need(n.is_power_of_two() && n <= 128, "balanced leaf count")?;
    m.charge(n * 8)?;
    let mut tree: Vec<_> = (0..n - 1)
        .map(|i| ChargeNode::Fork {
            left: 2 * i + 1,
            right: 2 * i + 2,
        })
        .collect();
    for v in leaves {
        tree.push(ChargeNode::Leaf(i128::from(int(v, -1_000_000, 1_000_000)?)));
    }
    let threshold = i128::from(int(&d["threshold"], -1_000_000, 1_000_000)?);
    let exponent = idx(&d["exponent"], 32)?;
    let mut scratch = vec![0; 2 * n - 1];
    let mut totals = vec![0; 2 * n - 1];
    let mut path = vec![0; 2 * n - 1];
    let len = charge_branch_into(
        &tree,
        threshold,
        exponent,
        &mut scratch,
        &mut totals,
        &mut path,
    )
    .map_err(|e| e.to_string())?;
    path.truncate(len);
    need(
        check_charge_branch(&tree, threshold, exponent, &path, &mut scratch, &mut totals)
            .map_err(|e| e.to_string())?,
        "charge branch",
    )?;
    Ok(json!({"scope":"signed_branch_only","path":path,"totals":&totals[..2*n-1]}))
}

fn moments(d: &V, m: &mut Meter) -> Res<V> {
    fields(d, "nodes center through")?;
    let center = int(&d["center"], -16, 16)?;
    let through = idx(&d["through"], 10)?;
    let nodes = array(&d["nodes"])?;
    need((1..=12).contains(&nodes.len()), "moment dimension")?;
    let nodes = nodes
        .iter()
        .map(|x| int(x, -16, 16))
        .collect::<Res<Vec<_>>>()?;
    let mut before = Vec::new();
    let mut after = Vec::new();
    let mut ranks = Vec::new();
    for order in 0..=through {
        let col = |offset: i32| -> Vec<Q> {
            nodes
                .iter()
                .map(|&x| Q::from_integer(i128::from(x - offset).pow(order as u32).into()))
                .collect()
        };
        before.push(col(0));
        after.push(col(center));
        let f = crate::flags::bands::reduce(nodes.len(), &before, &after, m)?;
        let b = crate::flags::bands::reduce(nodes.len(), &after, &before, m)?;
        need(
            f.selected.is_empty() && b.selected.is_empty(),
            "centering changed flag",
        )?;
        ranks.push(
            crate::flags::bands::reduce(nodes.len(), &[], &after, m)?
                .selected
                .len(),
        );
    }
    let source: Vec<_> = (0..=through).rev().collect();
    let map = json!({"source":source,"target":vec![0;nodes.len()],"columns":strings(&after)});
    let profile = dispatch("match_image", &map, m)?;
    Ok(json!({"ranks":ranks,"map":map,"profile":profile}))
}

fn transfer(d: &V, m: &mut Meter) -> Res<V> {
    fields(d, "parent data source target subspace shift")?;
    let op = d["parent"].as_str().ok_or("missing map parent")?;
    let mut parents = vec![];
    let columns = match op {
        "division_split" => {
            let input = &d["data"];
            fields(input, "divisor cap")?;
            let cap = idx(&input["cap"], 4)?;
            need(cap > 0, "degree cap")?;
            let basis = (0..cap)
                .flat_map(|i| (0..cap - i).map(move |j| (i, j)))
                .collect::<Vec<_>>();
            let mut columns = vec![];
            for &(i, j) in &basis {
                let question = json!({"divisor":input["divisor"],"input":[[i,j,"1"]],"independent":[],"cap":cap});
                let result = dispatch(op, &question, m)?;
                let mut column = vec!["0".to_string(); basis.len()];
                for t in array(&result["remainder"])? {
                    let pair = (idx(&t[0], cap)?, idx(&t[1], cap)?);
                    let k = basis
                        .iter()
                        .position(|a| *a == pair)
                        .ok_or("degree overflow")?;
                    column[k] = t[2].as_str().ok_or("coefficient")?.into();
                }
                columns.push(column);
                parents.push(result);
            }
            json!(columns)
        }
        "trace_transport" => {
            let result = dispatch(op, &d["data"], m)?;
            let map = result["forward"]
                .get("map")
                .cloned()
                .ok_or("forward trace transport obstructed")?;
            parents.push(result);
            map
        }
        "action_inspect" => {
            parents.push(dispatch(op, &d["data"], m)?);
            need(
                array(&d["data"]["operators"])?.len() == 1,
                "one action required",
            )?;
            d["data"]["operators"][0].clone()
        }
        _ => return Err("unknown map parent".into()),
    };
    let a = array(&d["source"])?.len();
    let b = array(&d["target"])?.len();
    let map =
        json!({"source":d["source"],"target":d["target"],"columns":columns,"shift":d["shift"]});
    let defect = dispatch("filtered_defect", &map, m)?;
    let mut generators = vec![];
    for (i, col) in array(&columns)?.iter().enumerate() {
        let mut v = vec![json!("0"); a];
        need(i < a, "source length")?;
        v[i] = json!("1");
        v.extend_from_slice(array(col)?);
        generators.push(v);
    }
    need(generators.len() == a, "source length")?;
    let relation = json!({"relation":{"source":a,"target":b,"generators":generators},"subspace":d["subspace"]});
    let image = dispatch("relation_image", &relation, m)?;
    Ok(json!({"parents":parents,"columns":columns,"defect":defect,"image":image}))
}

pub(super) fn solve(op: &str, d: &V, m: &mut Meter) -> Res<V> {
    match op {
        "recovery_design" => design(d, m),
        "charge_branch" => charge(d, m),
        "moment_observations" => moments(d, m),
        "map_transfer" => transfer(d, m),
        _ => Err("unknown observation".into()),
    }
}
