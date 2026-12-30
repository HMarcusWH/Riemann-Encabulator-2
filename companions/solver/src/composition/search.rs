use super::*;
use crate::{api::composition_leaf, Meter};
mod adaptive;

struct Search<'a> {
    req: CompositionRequest<'a>,
    build: Meter,
    replay: Meter,
    attempts: usize,
    cache: BTreeMap<String, V>,
    restored: BTreeSet<String>,
    trace: Vec<V>,
}

fn identity(request: &V) -> String {
    let mut copy = request.clone();
    copy.as_object_mut().unwrap().remove("limits");
    digest(&json!({"subject":copy,"registry":digest(registry())}))
}
fn previous(v: &V, total: usize) -> Res<usize> {
    let n = v.as_u64().ok_or("missing spent budget")?;
    need(n <= total as u64, "budget below work already spent")?;
    Ok(n as usize)
}

impl<'a> Search<'a> {
    fn new(req: CompositionRequest<'a>, prior: Option<&V>) -> Res<Self> {
        let mut build = Meter::new(req.construct, req.bits);
        let mut replay = Meter::new(req.replay, req.bits);
        let mut cache = BTreeMap::new();
        let mut attempts = 0;
        if let Some(p) = prior {
            exact(p, &["identity", "work", "leaves"])?;
            need(
                p["identity"] == identity(req.input),
                "checkpoint belongs to another question",
            )?;
            let w = &p["work"];
            exact(w, &["construct", "replay", "attempts"])?;
            build.charge(previous(&w["construct"], req.construct)?)?;
            replay.charge(previous(&w["replay"], req.replay)?)?;
            attempts = previous(&w["attempts"], req.attempts)?;
            let leaves = p["leaves"].as_object().ok_or("invalid checkpoint")?;
            need(
                leaves.len() <= 256 && size(p)? <= req.bytes,
                "checkpoint size",
            )?;
            for (key, ev) in leaves {
                cache.insert(key.clone(), ev.clone());
            }
        }
        let restored = cache.keys().cloned().collect();
        Ok(Self {
            req,
            build,
            replay,
            attempts,
            cache,
            restored,
            trace: vec![],
        })
    }
    fn work(&self) -> V {
        json!({"attempts":self.attempts,"construct":self.req.construct-self.build.remaining(),"replay":self.req.replay-self.replay.remaining()})
    }
    fn reserve(&mut self) -> Res<()> {
        need(self.attempts < self.req.attempts, "max_attempts")?;
        self.attempts += 1;
        self.build.charge(1)
    }
    fn leaf(&mut self, goal: &V, slot: &Slot) -> Res<(V, V)> {
        let key = digest(goal);
        if let Some(e) = self.cache.get(&key) {
            if !self.restored.contains(&key) {
                self.build.charge(1)?;
                let claim = composition_leaf(goal, &mut self.replay, Some(e))?;
                self.trace
                    .push(json!({"event":"reuse","slot":slot.id,"goal_sha256":key}));
                return Ok((e.clone(), claim));
            }
        }
        let from_checkpoint = self.restored.remove(&key);
        let e = if from_checkpoint {
            self.cache[&key].clone()
        } else {
            self.reserve()?;
            composition_leaf(goal, &mut self.build, None)?
        };
        let claim = composition_leaf(goal, &mut self.replay, Some(&e))?;
        if !from_checkpoint {
            self.cache.insert(key, e.clone());
        }
        Ok((e, claim))
    }
    /// Both panel rules need the identical complete system. In policy 2,
    /// establish that root first when a direct decision is authorized. Its
    /// checked proof survives a contradiction or an expensive local rebind.
    fn with_direct_fallback(&mut self, joint: &Choice, direct: &Choice) -> Res<Result<V, String>> {
        let root = &direct.slots[0];
        let goal = self.req.goal(direct, root)?;
        let (evidence, claim) = self.leaf(&goal, root)?;
        let reason = if claim["member"] == true {
            match self.attempt(joint, Some((evidence.clone(), claim))) {
                Ok(Ok(candidate)) => {
                    if budget::exportable(&self.req, joint, &candidate, &self.trace)? {
                        return Ok(Ok(candidate));
                    }
                    "joint_export_budget".to_owned()
                }
                Ok(Err(reason)) => reason,
                Err(reason) if reason == "budget" || reason == "max_attempts" => reason,
                Err(e) => return Err(e),
            }
        } else {
            "member".to_owned()
        };
        self.trace
            .push(json!({"rule":joint.rule,"strategy":joint.strategy,
            "event":"fallback","reason":reason}));
        let record = node(root, &goal, evidence, &BTreeMap::new())?;
        Ok(Ok(
            json!({"rule":direct.rule,"strategy":direct.strategy,"nodes":[record]}),
        ))
    }

    fn attempt(&mut self, a: &Choice, mut checked_root: Option<(V, V)>) -> Res<Result<V, String>> {
        if self.req.kind == "parametric" {
            let available = self.req.attempts - self.attempts;
            need(available > 0, "max_attempts")?;
            let (answer, work, trials) = crate::conditions::measured(
                self.req.subject,
                self.build.remaining(),
                self.req.bits,
                available,
            )?;
            self.build.charge(work)?;
            self.attempts += trials;
            if answer["formula"].is_null() {
                self.trace
                    .push(json!({"event":"unresolved","obligations":answer["obligations"]}));
                return Ok(Err(answer["obligations"][0]
                    .as_str()
                    .unwrap_or("missing_proof")
                    .into()));
            }
            self.replay.charge(work)?;
            let candidate = condition_node(&self.req, a, answer)?;
            return Ok(Ok(candidate));
        }
        if self.req.kind == "contracted_convergence" {
            let key = digest(&json!({"subject":self.req.subject,"operation":"integral_source"}));
            let src = &self.req.subject["source"];
            let mut saved = self.cache.get(&key).cloned();
            if let Some(value) = &saved {
                let from_checkpoint = self.restored.remove(&key);
                if from_checkpoint {
                    let replay = contracted::reduction(src, Some(value), &mut self.replay)?;
                    need(replay == *value, "changed source prefix")?;
                }
                self.trace
                    .push(json!({"event":if from_checkpoint{"restored"}else{"shared"},
                    "goal_sha256":key}));
            }
            // Try a verified one-way quotient before demanding an inverse.
            // A second kind of source reduction uses a reversible polynomial
            // shear to exhibit a class in every step, without cancellation.
            let deep = a.strategy == "derived_source";
            let eligible = saved.as_ref().is_none_or(|cert| {
                cert["witness"].get("projection").is_none()
                    && cert["witness"].get("nonseparation").is_none()
                    && cert["conclusion"]["convergence"].is_null()
            });
            if eligible
                && src["kind"] == "causal_complex"
                && src["assembly"] == "direct_sum"
                && (!deep || self.req.input["objective"]["formal"] != true)
            {
                for pick in crate::ic_causal::quotient_pivots(src, deep, &mut self.build)? {
                    if pick.is_null() && saved.is_none() {
                        // An explicit reduction already tests the quotient.
                        // Preserve that evidence and its original shared debit.
                        self.reserve()?;
                        let first = contracted::reduction(src, None, &mut self.build)?;
                        let obstruction = first["witness"].get("projection").is_some();
                        self.cache.insert(key.clone(), first.clone());
                        saved = Some(first);
                        if obstruction {
                            break;
                        }
                    }
                    if self.req.attempts - self.attempts < a.slots.len()
                        || self.build.remaining() < indexed::reserve(src) + 1
                    {
                        break;
                    }
                    self.reserve()?;
                    self.build.charge(indexed::reserve(src))?;
                    let found = if deep {
                        crate::ic_causal::deep_class_at(src, &pick)?
                    } else {
                        crate::ic_causal::quotient_at(src, &pick)?
                    };
                    self.trace.push(
                        json!({"event":if deep{"separation_trial"}else{"quotient_trial"},
                        "selected":pick,"established":found.is_some(),"attempts":self.attempts}),
                    );
                    if let Some(cert) = found {
                        self.cache.insert(key.clone(), cert.clone());
                        saved = Some(cert);
                        break;
                    }
                }
            }
            let mut cert = if let Some(value) = saved {
                value
            } else {
                self.reserve()?;
                let value = contracted::reduction(src, None, &mut self.build)?;
                self.cache.insert(key.clone(), value.clone());
                value
            };
            // Only automatic coordinates are proposals. A supplied pivot is
            // part of the mathematical question. Never switch it on failure.
            if a.strategy == "derived_source"
                && cert["conclusion"]["compression"] == true
                && cert["conclusion"]["convergence"].is_null()
                && !cert["witness"]["selected"].is_null()
            {
                self.build.charge(indexed::reserve(src))?;
                let input = crate::ic_causal::Input::parse(src, true)?;
                let choices = input.alternatives(
                    Some(&cert["witness"]["selected"]),
                    self.req.attempts - self.attempts + 1,
                );
                for pick in choices {
                    self.reserve()?;
                    self.build.charge(indexed::reserve(src))?;
                    let next = crate::ic_causal::replay_choice(src, &pick)?;
                    self.trace
                        .push(json!({"event":"backtrack","goal_sha256":key,
                        "reason":"residual_model","discarded":cert["witness"]["selected"],
                        "selected":pick,"attempts_remaining":self.req.attempts-self.attempts,
                        "construct_remaining":self.build.remaining(),
                        "replay_remaining":self.replay.remaining()}));
                    self.cache.insert(key.clone(), next.clone());
                    cert = next;
                    if !cert["conclusion"]["convergence"].is_null() {
                        break;
                    }
                }
            }
            if let Some(reason) = contracted::blocked(a, &cert) {
                return Ok(Err(reason));
            }
            for _ in 1..a.slots.len() {
                self.reserve()?;
            }
            let candidate = match contracted::derive(&self.req, a, &cert, None, &mut self.build)? {
                Ok(v) => v,
                Err(missing) => return Ok(Err(missing)),
            };
            contracted::verify(&self.req, a, &candidate, &mut self.replay)?;
            return Ok(Ok(candidate));
        }
        if crate::lifts::KINDS.contains(&self.req.kind)
            || self.req.kind == "integral_schur"
            || crate::ic::KINDS.contains(&self.req.kind)
        {
            // The three witnesses are one transaction. Interrupting before
            // construction has spent no attempts and may be resumed.
            need(
                self.req.attempts - self.attempts >= a.slots.len(),
                "max_attempts",
            )?;
            for _ in &a.slots {
                self.reserve()?;
            }
            if crate::lifts::KINDS.contains(&self.req.kind) {
                let candidate = lift::derive(&self.req, a, None, &mut self.build)?;
                lift::derive(&self.req, a, Some(&candidate), &mut self.replay)?;
                return Ok(Ok(candidate));
            }
            if crate::ic::KINDS.contains(&self.req.kind) {
                let candidate = indexed::build(&mut self.req, a, &mut self.build)?;
                indexed::verify(&mut self.req, a, &candidate, &mut self.replay)?;
                return Ok(Ok(candidate));
            }
            let candidate = integral::build(&self.req, a, &mut self.build)?;
            integral::verify(&self.req, a, &candidate, &mut self.replay)?;
            return Ok(Ok(candidate));
        }
        let mut records = vec![];
        // Only the freshly checked leaf cache is shared across branches.
        // Bindings, edges and failed obligations are local to this attempt.
        let mut first: Option<V> = None;
        let mut conflict = false;
        for slot in &a.slots {
            let g = self.req.goal(a, slot)?;
            let (e, c) = if slot.id == "root" {
                if let Some((e, c)) = checked_root.take() {
                    need(e["goal_sha256"] == digest(&g), "different full-system goal")?;
                    (e, c)
                } else {
                    self.leaf(&g, slot)?
                }
            } else {
                self.leaf(&g, slot)?
            };
            if let Some(reason) = check::missing(slot, a, &c) {
                return Ok(Err(reason));
            }
            if a.strategy == "joint" {
                let x = &e["leaf"]["certificate"]["solution"];
                conflict |= first.as_ref().is_some_and(|y| y != x);
                first.get_or_insert_with(|| x.clone());
            }
            records.push((slot, g, e));
        }
        if conflict {
            // Both locals can be valid but mutually incompatible. Use the
            // independently verified full solution and prove each row again.
            let (root, locals) = records.split_last_mut().ok_or("missing full system")?;
            let common = &root.2["leaf"]["certificate"]["solution"];
            self.trace.push(json!({"rule":a.rule,"strategy":a.strategy,"event":"rebind","reason":"different_local_witnesses"}));
            for (_, g, e) in locals {
                if &e["leaf"]["certificate"]["solution"] != common {
                    self.reserve()?;
                    e["leaf"]["certificate"]["solution"] = common.clone();
                    let c = composition_leaf(g, &mut self.replay, Some(e))?;
                    need(c["member"] == true, "rebound witness failed")?;
                }
            }
        }
        let mut hashes = BTreeMap::new();
        let mut nodes = vec![];
        for (s, g, e) in records {
            let n = node(s, &g, e, &hashes)?;
            hashes.insert(s.id.clone(), digest(&n));
            nodes.push(n);
        }
        Ok(Ok(
            json!({"rule":a.rule,"strategy":a.strategy,"nodes":nodes}),
        ))
    }
}

pub(super) fn solve(input: &V, prior: Option<&V>) -> Res<V> {
    search(input, prior, false)
}

pub(super) fn adaptive_solve(input: &V) -> Res<V> {
    search(input, None, true)
}

fn search(input: &V, prior: Option<&V>, adaptive: bool) -> Res<V> {
    let req = CompositionRequest::parse(input)?;
    if adaptive {
        need(
            req.kind == "rational_panels" && input["policy"]["version"] == 2,
            "adaptive search requires rational panels under policy 2",
        )?;
    }
    let mut s = Search::new(req, prior)?;
    let mut choices = s.req.choices_from(prior)?;
    if adaptive
        && input["policy"]["preferred_strategies"]
            .as_array()
            .is_none_or(Vec::is_empty)
    {
        choices.sort_by_key(|c| c.strategy != "direct" || !c.missing.is_empty());
    }
    let direct = choices.iter().find(|c| {
        s.req.kind == "rational_panels"
            && input["policy"]["version"] == 2
            && c.strategy == "direct"
            && c.missing.is_empty()
            && c.engine == "rust"
    });
    let mut missing = BTreeSet::<String>::new();
    let mut answer = None;
    let eligible = choices
        .iter()
        .any(|c| c.engine == "rust" && c.missing.is_empty());
    for a in &choices {
        let mut blocked = a.missing.clone();
        if a.engine != "rust" {
            blocked.push("python_provider".into());
        }
        if !blocked.is_empty() {
            s.trace.push(
                json!({"rule":a.rule,"strategy":a.strategy,"event":"ineligible","missing":blocked}),
            );
            if !eligible && !blocked.iter().any(|m| m == "required_rule") {
                missing.extend(blocked);
            }
            continue;
        }
        let reserve = a.estimate["min_replay_work"].as_u64().unwrap() as usize;
        if s.replay.remaining() < reserve {
            missing.insert("replay_work".into());
            s.trace.push(json!({"rule":a.rule,"strategy":a.strategy,"event":"interrupted","missing":["replay_work"]}));
            continue;
        }
        let before = s.attempts;
        let result = if adaptive && a.strategy == "direct" {
            s.adaptive_direct(a)
        } else if let Some(d) = direct.filter(|_| a.strategy == "joint") {
            s.with_direct_fallback(a, d)
        } else {
            s.attempt(a, None)
        };
        match result {
            Ok(Ok(c)) => {
                s.trace.push(json!({"rule":c["rule"],"strategy":c["strategy"],"event":"selected","attempts":s.attempts-before}));
                answer = Some(c);
                missing.clear();
                break;
            }
            Ok(Err(reason)) => {
                s.trace.push(json!({"rule":a.rule,"strategy":a.strategy,"event":"blocked","missing":[reason],"attempts":s.attempts-before}));
                missing.insert(reason);
            }
            Err(e) if e == "budget" || e == "max_attempts" => {
                let mut event = json!({"rule":a.rule,"strategy":a.strategy,
                    "event":"interrupted","missing":[e]});
                if e == "budget"
                    && (s.req.kind == "integral_schur"
                        || (s.req.kind == "contracted_convergence"
                            && s.req.subject["source"]["kind"] == "integral_schur"))
                {
                    let limit = if s.replay.work_refused {
                        "replay_work"
                    } else if s.build.work_refused {
                        "construct_work"
                    } else {
                        "max_bits"
                    };
                    event["limit"] = json!(limit);
                }
                s.trace.push(event);
                missing.insert(e);
                break;
            }
            Err(e) => return Err(e),
        }
    }
    let mut result = json!({"format":"encabulator/composition-candidate-v1","request_sha256":digest(input),"registry_sha256":digest(registry()),
    "status":if answer.is_some(){"constructed"}else{"open"},"candidate":answer,"trace":s.trace,"missing":missing,"work":s.work()});
    if answer.is_none() {
        result["checkpoint"] = json!({"identity":identity(input),"work":s.work(),"leaves":s.cache});
    }
    if adaptive && size(&result)? + 2048 > s.req.bytes {
        // Keep room for the coordinator's proof, verdict and inline receipt.
        // A diagnostic is never allowed to displace an exportable proof.
        result["trace"]
            .as_array_mut()
            .unwrap()
            .retain(|t| t["event"] != "adaptive");
    }
    need(size(&result)? <= s.req.bytes, "budget")?;
    Ok(result)
}
