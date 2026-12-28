use super::*;
use crate::{api::composition_leaf, Meter};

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
    fn attempt(&mut self, a: &Choice) -> Res<Result<V, String>> {
        if self.req.kind == "integral_schur" || crate::ic::KINDS.contains(&self.req.kind) {
            // The three witnesses are one transaction. Interrupting before
            // construction has spent no attempts and may be resumed.
            need(
                self.req.attempts - self.attempts >= a.slots.len(),
                "max_attempts",
            )?;
            for _ in &a.slots {
                self.reserve()?;
            }
            if crate::ic::KINDS.contains(&self.req.kind) {
                let candidate = indexed::build(&self.req, a, &mut self.build)?;
                indexed::verify(&self.req, a, &candidate, &mut self.replay)?;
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
            let (e, c) = self.leaf(&g, slot)?;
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
    let req = CompositionRequest::parse(input)?;
    let choices = req.choices()?;
    let mut s = Search::new(req, prior)?;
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
        match s.attempt(a) {
            Ok(Ok(c)) => {
                s.trace.push(json!({"rule":a.rule,"strategy":a.strategy,"event":"selected","attempts":s.attempts-before}));
                answer = Some(c);
                missing.clear();
                break;
            }
            Ok(Err(reason)) => {
                s.trace.push(json!({"rule":a.rule,"strategy":a.strategy,"event":"blocked","missing":[reason],"attempts":s.attempts-before}));
                missing.insert(reason);
            }
            Err(e) if e == "budget" || e == "max_attempts" => {
                s.trace.push(json!({"rule":a.rule,"strategy":a.strategy,"event":"interrupted","missing":[e]}));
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
    need(size(&result)? <= s.req.bytes, "budget")?;
    Ok(result)
}
