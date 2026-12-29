//! An alternative proposer for the existing q_sparse contract. Only the
//! independent full-system replay can authorize a candidate. No rank hint,
//! search trace or locally solved equation is proof of membership.
use super::*;
use crate::relation::{compile, System};
use enc_arbitrary::linear::{self as lin, matrix::bit_length, Budget, SolveCertificate as Cert};
use num_traits::{One, Zero};

/// A column occurring in just one row is a private pivot. If every nonzero
/// row has one, the corresponding square minor is diagonal and nonsingular.
/// Deleting zero rows gives the matching upper bound on rank.
fn diagonal(sys: &System, m: &mut Meter, log: &mut V) -> Res<Cert> {
    let (a, b) = sys.panel_data()?;
    let (h, n, nz) = (a.rows(), a.columns(), a.nonzeros());
    m.charge(n + h + 2 * nz)?;
    let mut support = vec![0; n];
    let mut active = vec![false; h];
    let mut pivots = vec![None; h];
    for (i, j, _) in a.entries() {
        support[*j] += 1;
        active[*i] = true;
    }
    for (i, j, x) in a.entries() {
        if support[*j] == 1 {
            pivots[*i].get_or_insert((*j, x));
        }
    }
    let lower = pivots.iter().flatten().count();
    let upper = active.iter().filter(|v| **v).count();
    log["rank_bounds"] = json!([lower, upper]);
    need(lower == upper, "uncertified_rank")?;
    log["rank"] = json!(lower);
    need(nz <= 2 * upper || nz * 3 <= h * n, "dense")?;
    if let Some(i) = (0..h).find(|&i| !active[i] && !b[i].is_zero()) {
        let mut y = vec![num_rational::BigRational::zero(); h];
        y[i] = One::one();
        return Ok(Cert::Inconsistent(y));
    }
    let mut x = vec![num_rational::BigRational::zero(); n];
    let mut growth = 0;
    for (i, pivot) in pivots.into_iter().enumerate() {
        if let Some((j, d)) = pivot {
            let input_bits = bit_length(&b[i]).max(bit_length(d));
            m.charge(1 + (input_bits as usize / 64))?;
            let value = &b[i] / d;
            let bits = bit_length(&value);
            growth = growth.max(bits.saturating_sub(input_bits));
            log["bit_growth"] = json!(growth);
            need(
                bits <= m.max_bits as u64
                    && growth <= 64
                    && lin::rational_text(&value).len() <= 2050,
                "bit_growth",
            )?;
            x[j] = value;
        }
    }
    Ok(Cert::Solution(x))
}

fn evidence(sys: &System, goal: &V, cert: &Cert) -> Res<V> {
    Ok(
        json!({"format":"encabulator/relation-member-v1","goal_sha256":digest(goal),
        "row_keys_sha256":sys.key_hash(),"leaf":sys.panel_leaf(cert)?}),
    )
}

impl Search<'_> {
    pub(super) fn adaptive_direct(&mut self, direct: &Choice) -> Res<Result<V, String>> {
        let root = &direct.slots[0];
        let goal = self.req.goal(direct, root)?;
        self.reserve()?;
        let sys = compile(&goal, &mut self.build)?;
        let (a, b) = sys.panel_data()?;
        let (h, n, nz) = (a.rows(), a.columns(), a.nonzeros());
        // Exactly linear::solve's admission test, not a prediction of cost.
        // If that test fails, no direct solve could have used this budget.
        // Otherwise finish and recheck direct BEFORE any speculative work.
        let admission = h * (n + 1) * h.min(n + 1);
        let admitted = self.build.remaining() >= admission;
        let mut log = json!({"event":"adaptive","shape":[h,n],"nonzeros":nz,
            "direct_admitted":admitted,"route":"direct"});
        let mut saved = None;
        let mut worth_trying = true;
        if admitted {
            let mut work = Budget::new(self.build.remaining() as u64);
            let result = lin::solve(a, b, &mut work);
            // Settle even failed elimination before considering another route.
            // Budget::charge records even its refused final increment.
            self.build
                .charge((work.used() as usize).min(self.build.remaining()))?;
            match result {
                Ok(cert) => {
                    let v = match &cert {
                        Cert::Solution(v) | Cert::Inconsistent(v) => v,
                    };
                    let bits = v.iter().map(bit_length).max().unwrap_or_default();
                    log["direct_bits"] = json!(bits);
                    if bits <= self.req.bits as u64
                        && v.iter().all(|q| lin::rational_text(q).len() <= 2050)
                    {
                        let ev = evidence(&sys, &goal, &cert)?;
                        composition_leaf(&goal, &mut self.replay, Some(&ev))?;
                        saved = Some(ev);
                        worth_trying = bits > 8 && matches!(cert, Cert::Solution(_));
                    }
                }
                Err(lin::LinearError::WorkLimit | lin::LinearError::Capacity) => (),
                Err(e) => return Err(e.to_string()),
            }
        }
        let replay_price = budget::panel_cost(&goal)?.1;
        log["remaining"] = json!([
            self.build.remaining(),
            self.replay.remaining(),
            self.req.attempts - self.attempts
        ]);
        // A speculative branch can add digits to work counters even when
        // we drop its trace. Reserve wrapper space around the original leaf.
        let export_room = match &saved {
            Some(ev) => size(ev)? + size(&json!(self.trace))? + 3072 <= self.req.bytes,
            None => true,
        };
        let room = export_room
            && self.replay.remaining() >= replay_price
            && self.build.remaining() >= usize::from(admitted) + n + h + 2 * nz
            && (!admitted || self.attempts < self.req.attempts);
        if worth_trying && room {
            if admitted {
                self.reserve()?;
            }
            match diagonal(&sys, &mut self.build, &mut log) {
                Ok(cert) => {
                    let ev = evidence(&sys, &goal, &cert)?;
                    if saved.as_ref().map(size).transpose()?.unwrap_or(usize::MAX) > size(&ev)? {
                        match composition_leaf(&goal, &mut self.replay, Some(&ev)) {
                            Ok(_) => {
                                saved = Some(ev);
                                log["route"] = json!("private_pivots");
                            }
                            Err(reason) if saved.is_some() => log["fallback"] = json!(reason),
                            Err(reason) => return Err(reason),
                        }
                    } else {
                        log["fallback"] = json!("no_saving");
                    }
                }
                Err(reason) => log["fallback"] = json!(reason),
            }
        } else {
            log["skip"] = json!(if room { "small_witness" } else { "reserve" });
        }
        if saved.is_none() {
            log["route"] = json!("open");
        }
        self.trace.push(log);
        let ev = saved.ok_or("budget")?;
        let record = node(root, &goal, ev, &BTreeMap::new())?;
        Ok(Ok(
            json!({"rule":direct.rule,"strategy":direct.strategy,"nodes":[record]}),
        ))
    }
}
