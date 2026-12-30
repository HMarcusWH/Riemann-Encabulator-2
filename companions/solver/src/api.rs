//! Requests and results keep the goal and success criterion separate.
use crate::{calculus, elliptic, homological, relation, zeta, Meter};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::sync::OnceLock;

pub type Res<T> = Result<T, String>;
pub(crate) fn exact(v: &Value, names: &[&str]) -> Res<()> {
    if v.as_object()
        .is_some_and(|o| o.len() == names.len() && names.iter().all(|k| o.contains_key(*k)))
    {
        Ok(())
    } else {
        Err(format!("expected exactly {}", names.join(", ")))
    }
}
pub(crate) fn array(v: &Value) -> Res<&[Value]> {
    v.as_array()
        .map(Vec::as_slice)
        .ok_or_else(|| "expected array".into())
}
pub(crate) fn hash(b: &[u8]) -> String {
    format!("{:x}", Sha256::digest(b))
}
pub fn digest(v: &Value) -> String {
    let mut b = serde_json::to_vec(v).expect("JSON value");
    b.push(b'\n');
    hash(&b)
}
pub fn catalogue() -> &'static Value {
    static DATA: OnceLock<Value> = OnceLock::new();
    DATA.get_or_init(|| {
        serde_json::from_str(include_str!("../data/catalogue.json")).expect("static provider data")
    })
}
fn limit(v: &Value, max: u64) -> Res<usize> {
    v.as_u64()
        .filter(|x| *x > 0 && *x <= max)
        .map(|x| x as usize)
        .ok_or_else(|| "invalid solver limits".into())
}
/// Validated caller-owned question. Never reconstruct expectations from the proof.
#[derive(Clone, Debug)]
pub struct Request {
    raw: Value,
    construct: usize,
    replay: usize,
    bits: usize,
}
impl Request {
    pub fn new(goal: Value, objective: Value, limits: Value) -> Res<Self> {
        Self::parse(json!({"goal":goal,"objective":objective,"mode":"auto","limits":limits}))
    }
    pub fn parse(raw: Value) -> Res<Self> {
        exact(&raw, &["goal", "objective", "mode", "limits"])?;
        let g = &raw["goal"];
        let obj = &raw["objective"];
        let l = &raw["limits"];
        exact(
            l,
            &["construct_work", "replay_work", "max_bits", "max_attempts"],
        )?;
        let construct = limit(&l["construct_work"], 1_000_000_000)?;
        let replay = limit(&l["replay_work"], 1_000_000_000)?;
        let bits = limit(&l["max_bits"], 131072)?;
        limit(&l["max_attempts"], 32)?;
        exact(obj, &["scope", "conclusion", "allowed_assumptions"])?;
        if g["format"] != "encabulator/solver-goal-v1"
            || !g["kind"].is_string()
            || !matches!(raw["mode"].as_str(), Some("auto" | "direct"))
            || !obj["scope"].is_string()
            || !obj["conclusion"].as_object().is_some_and(|v| !v.is_empty())
            || !array(&obj["allowed_assumptions"])?.is_empty()
        {
            return Err("invalid solver goal, mode or objective".into());
        }
        if g["kind"] == "relation.member" {
            let c = &obj["conclusion"];
            if c["decided"] != true
                || c.get("member").is_some_and(|x| !x.is_boolean())
                || c.as_object()
                    .unwrap()
                    .keys()
                    .any(|k| k != "decided" && k != "member")
            {
                return Err(
                    "member objective requires decided=true and optional boolean member".into(),
                );
            }
        }
        Ok(Self {
            raw,
            construct,
            replay,
            bits,
        })
    }
    pub fn as_json(&self) -> &Value {
        &self.raw
    }
    pub fn goal(&self) -> &Value {
        &self.raw["goal"]
    }
    pub fn objective(&self) -> &Value {
        &self.raw["objective"]
    }
    fn met(&self, c: &Value) -> bool {
        if !calculus::admits(c, &self.objective()["conclusion"]) {
            return false;
        }
        self.objective()["conclusion"]
            .as_object()
            .unwrap()
            .iter()
            .all(|(k, v)| c.get(k) == Some(v))
    }
    fn exact_search(&self) -> bool {
        self.raw["mode"] == "auto"
            && self.goal()["kind"] == "chain.exact"
            && self.goal().get("method").is_none()
            && self.goal().get("shape").is_some()
    }
    fn start(&self, m: &mut Meter) -> Res<Plan> {
        self.start_route(m, None)
    }
    fn start_route(&self, m: &mut Meter, selected: Option<&str>) -> Res<Plan> {
        // A replay starts with its own meter, which may exceed the construction limit.
        let initial = m.remaining();
        let g = self.goal();
        let sys = if g["kind"].as_str().unwrap().starts_with("relation.") {
            Some(relation::compile(g, m)?)
        } else {
            None
        };
        let method = match &sys {
            Some(s) => Some(Value::String(s.route(g, self.raw["mode"] == "auto")?)),
            None if self.exact_search() => {
                let route = selected.unwrap_or("minor_pair");
                if route != "minor_pair"
                    && !(route == "gap_witness"
                        && self.raw["limits"]["max_attempts"].as_u64().unwrap() >= 2)
                {
                    return Err("unplanned exactness route".into());
                }
                Some(json!(route))
            }
            None => g.get("method").cloned(),
        };
        let mut routes = catalogue()["routes"]
            .as_array()
            .unwrap()
            .iter()
            .filter(|r| r["goal"] == g["kind"] && method.as_ref().is_none_or(|v| *v == r["id"]));
        let provider = routes.next().ok_or("unsupported goal or method")?;
        if routes.next().is_some() {
            return Err("select a method for this goal".into());
        }
        if !self.exact_search()
            && (matches!(
                provider["family"].as_str(),
                Some("homological" | "elliptic" | "boardman")
            ) != g.get("method").is_some())
            && sys.is_none()
        {
            return Err("wrong method selector for goal family".into());
        }
        if self.objective()["scope"] != provider["scope"] {
            return Err("objective outside provider scope".into());
        }
        if provider["family"] == "calculus" {
            calculus::spec(g)?;
        }
        let route = provider["id"].as_str().unwrap();
        let steps = if sys.is_some() {
            json!(["compile_union", "check_leaf", "check_original_blocks"])
        } else {
            json!(["validate_domain", "construct", "replay_source"])
        };
        let mut plan = self.base("planned");
        plan["routes"] = json!([{"route":route,"applicability":if sys.is_some(){"eligible"}else{"unknown"},"obligations":steps}]);
        if let Some(s) = &sys {
            plan["shape"] = s.shape()
        } else {
            plan["prerequisites"] = provider["prerequisites"].clone()
        }
        if self.exact_search()
            && selected.is_none()
            && self.raw["limits"]["max_attempts"].as_u64().unwrap() > 1
        {
            plan["routes"]
                .as_array_mut()
                .unwrap()
                .push(json!({"route":"gap_witness","applicability":"unknown","obligations":steps}));
        }
        if self.raw["mode"] == "auto" {
            plan["budget"] = json!({"compiled":initial-m.remaining(),"construct_remaining":m.remaining(),
              "replay_reserved":self.replay,"attempt_limit":self.raw["limits"]["max_attempts"]});
        }
        Ok(Plan {
            provider,
            sys,
            plan,
        })
    }
    fn base(&self, status: &str) -> Value {
        json!({"status":status,"goal_sha256":digest(self.goal()),"objective_sha256":digest(self.objective()),"scope":self.objective()["scope"]})
    }
    fn open(&self, task: &str) -> Value {
        let mut v = self.base("open");
        v["reason"] = json!("budget");
        v["missing"] = json!([task]);
        v["objective_met"] = json!(false);
        v
    }
}
/// A negative search result is a separate outcome, never an exception text.
/// Only this recoverable variant can trigger an alternative provider.
pub(crate) enum Construction {
    Witness(Value),
    MissingMinor { minimum: usize },
}

impl Construction {
    pub(crate) fn require(self) -> Res<Value> {
        match self {
            Self::Witness(v) => Ok(v),
            Self::MissingMinor { .. } => Err("no sufficient pair of minors".into()),
        }
    }
}

fn minor_trace() -> Value {
    json!([{"stage":"construct","route":"minor_pair","reason":"inconclusive"}])
}

struct Plan {
    provider: &'static Value,
    sys: Option<relation::System>,
    plan: Value,
}
impl Plan {
    fn route(&self) -> &str {
        self.provider["id"].as_str().unwrap()
    }
    fn domain_goal(&self, g: &Value) -> Value {
        let mut input = g.clone();
        if g["kind"] == "chain.exact" && g.get("method").is_none() {
            input["method"] = json!(self.route());
        }
        input
    }
    fn construct(&self, req: &Request, m: &mut Meter) -> Res<Construction> {
        let g = req.goal();
        if let Some(s) = &self.sys {
            let proof = s.solve(g, self.route(), m)?;
            return Ok(Construction::Witness(
                json!({"format":if g["kind"]=="relation.batch"{"encabulator/relation-batch-v1"}else{"encabulator/relation-member-v1"},
                "goal_sha256":digest(g),"row_keys_sha256":s.key_hash(),"leaf":proof}),
            ));
        }
        let result = match self.provider["family"].as_str() {
            Some("elliptic") => elliptic::solve(g, m)?,
            Some("homological") => match homological::propose(&self.domain_goal(g), m)? {
                Construction::Witness(v) => v,
                absent => return Ok(absent),
            },
            Some("boardman") => crate::boardman::solve(g, m)?,
            Some("calculus") => calculus::solve(g, m)?,
            Some("zeta") => zeta::solve(g, m)?,
            _ => return Err("unavailable solver".into()),
        };
        Ok(Construction::Witness(
            json!({"format":"encabulator/solver-evidence-v1","goal_sha256":digest(g),"result":result}),
        ))
    }
    fn verify(&self, g: &Value, ev: &Value, m: &mut Meter) -> Res<Value> {
        if ev["goal_sha256"] != digest(g) {
            return Err("subject changed".into());
        }
        if let Some(s) = &self.sys {
            exact(ev, &["format", "goal_sha256", "row_keys_sha256", "leaf"])?;
            let expected = if g["kind"] == "relation.batch" {
                "encabulator/relation-batch-v1"
            } else {
                "encabulator/relation-member-v1"
            };
            if ev["row_keys_sha256"] != s.key_hash() || ev["format"] != expected {
                return Err("row map or format changed".into());
            }
            return s.check(g, &ev["leaf"], m);
        }
        exact(ev, &["format", "goal_sha256", "result"])?;
        let r = &ev["result"];
        exact(r, &["scope", "route", "proof", "conclusion"])?;
        if ev["format"] != "encabulator/solver-evidence-v1"
            || r["scope"] != self.provider["scope"]
            || r["route"] != self.route()
            || !r["conclusion"]["type"].is_string()
        {
            return Err("provider binding mismatch".into());
        }
        match self.provider["family"].as_str() {
            Some("elliptic") => elliptic::check(g, r, m)?,
            Some("homological") => homological::check(&self.domain_goal(g), r, m)?,
            Some("boardman") => crate::boardman::check(g, r, m)?,
            Some("calculus") => calculus::check(g, r, m)?,
            Some("zeta") => zeta::check(g, r, m)?,
            _ => return Err("unavailable solver".into()),
        }
        Ok(r["conclusion"].clone())
    }
}
/// Each invocation starts from the original input. No producer cache is trusted.
pub struct Checker;
impl Checker {
    pub fn replay(req: &Request, ev: &Value) -> Res<Value> {
        let mut m = Meter::new(req.replay, req.bits);
        let plan = req.start_route(&mut m, ev["result"]["route"].as_str())?;
        let c = plan.verify(req.goal(), ev, &mut m)?;
        let mut answer = req.base("checked");
        answer["conclusion"] = c;
        answer["route"] = json!(plan.route());
        answer["objective_met"] = json!(req.met(&answer["conclusion"]));
        answer["evidence"] = ev.clone();
        answer["delivery"] = json!({"status":"inline"});
        Ok(answer)
    }
    pub fn check(req: &Request, answer: &Value) -> Res<()> {
        let mut checked = Self::replay(req, &answer["evidence"])?;
        // A constructor may report the branch leading to this route. Validate
        // its shape and eligibility without treating it as proof or adding
        // a search history to independently supplied evidence.
        if req.exact_search() && checked["route"] == "gap_witness" && answer.get("trace").is_some()
        {
            checked["trace"] = minor_trace();
        }
        if &checked != answer {
            return Err("unbound answer or objective".into());
        }
        Ok(())
    }
}
pub struct Solver;
impl Solver {
    pub fn plan(req: &Request) -> Res<Value> {
        req.start(&mut Meter::new(req.construct, req.bits))
            .map(|p| p.plan)
    }
    pub fn solve_checked(req: &Request) -> Res<Value> {
        let mut m = Meter::new(req.construct, req.bits);
        let mut task = "compile_union";
        let mut missing_minor = false;
        let result = (|| {
            let p = req.start(&mut m)?;
            task = "construct";
            let ev = match p.construct(req, &mut m)? {
                Construction::Witness(evidence) => evidence,
                Construction::MissingMinor { minimum } => {
                    missing_minor = true;
                    // A missing sufficient certificate says nothing about exactness.
                    if !req.exact_search() || p.plan["routes"].as_array().unwrap().len() < 2 {
                        let mut result = req.open("gap_witness");
                        result["reason"] = json!("inconclusive");
                        return Ok(result);
                    }
                    // The second constructor and independent checker must
                    // each be able to read the shape and both matrix blocks.
                    if req.replay < minimum {
                        task = "check_leaf";
                        return Err("budget".into());
                    }
                    if m.remaining() < minimum {
                        return Err("budget".into());
                    }
                    req.start_route(&mut m, Some("gap_witness"))?
                        .construct(req, &mut m)?
                        .require()?
                }
            };
            task = "check_leaf";
            Checker::replay(req, &ev)
        })();
        let mut answer = match result {
            Err(e) if e == "budget" => req.open(task),
            other => other?,
        };
        if missing_minor {
            answer["trace"] = minor_trace();
        }
        Ok(answer)
    }
}
/// Fixed operations, with no executable or path supplied by a request.
pub fn run(op: &str, args: &Value) -> Res<Value> {
    match op {
        "capabilities" => {
            exact(args, &[])?;
            Ok(
                json!({"version":2,"solver":env!("CARGO_PKG_VERSION"),"routes":catalogue()["route_count"],
                    "goals":catalogue()["goal_count"],"catalogue_sha256":digest(catalogue()),
                    "calculus_sha256":digest(calculus::contracts()),
                    "composition_sha256":digest(crate::composition::registry()),
                    "roles_sha256":digest(crate::composition::role_table())}),
            )
        }
        "plan" => Solver::plan(&Request::parse(args.clone())?),
        "solve" => Solver::solve_checked(&Request::parse(args.clone())?),
        "check" => {
            exact(args, &["request", "answer"])?;
            let req = Request::parse(args["request"].clone())?;
            Checker::check(&req, &args["answer"])?;
            Ok(json!({"verified":true,"objective_met":args["answer"]["objective_met"]}))
        }
        _ => Err("unknown solver operation".into()),
    }
}

// Composition uses one ledger for all rule attempts, including failed ones.
// Reuse Request's routing and verification without resetting fuel per leaf.
pub(crate) fn composition_leaf(
    goal: &Value,
    meter: &mut Meter,
    evidence: Option<&Value>,
) -> Res<Value> {
    let scope = if goal["kind"] == "relation.member" {
        "finite_dictionary"
    } else {
        let row = array(&catalogue()["routes"])?
            .iter()
            .find(|r| {
                r["goal"] == goal["kind"]
                    && (r["id"] == goal["method"]
                        || (r["family"] == "calculus" && goal.get("method").is_none()))
            })
            .ok_or("unsupported leaf")?;
        row["scope"].as_str().ok_or("missing scope")?
    };
    let req = Request::parse(
        json!({"goal":goal,"mode":"direct","objective":{"scope":scope,"conclusion":{"decided":true},"allowed_assumptions":[]},
        "limits":{"construct_work":meter.remaining().max(1),"replay_work":meter.remaining().max(1),"max_bits":meter.max_bits,"max_attempts":1}}),
    )?;
    let plan = req.start(meter)?;
    match evidence {
        Some(ev) => plan.verify(goal, ev, meter),
        None => plan.construct(&req, meter)?.require(),
    }
}

/// Route and replay a fixed leaf against its own source under the caller's ledger.
pub(crate) fn checked_leaf(goal: &Value, meter: &mut Meter) -> Res<Value> {
    let provider = array(&catalogue()["routes"])?
        .iter()
        .find(|r| {
            r["goal"] == goal["kind"]
                && (r["id"] == goal["method"]
                    || (r["family"] == "calculus" && goal.get("method").is_none()))
        })
        .ok_or("unsupported leaf")?;
    let req = Request::parse(json!({
        "goal":goal, "mode":"direct",
        "objective":{"scope":provider["scope"],"conclusion":{"type":if provider["family"]=="calculus"{&goal["kind"]}else{&goal["method"]}},"allowed_assumptions":[]},
        "limits":{"construct_work":meter.remaining().max(1),"replay_work":meter.remaining().max(1),
                  "max_bits":meter.max_bits,"max_attempts":1}
    }))?;
    let plan = req.start(meter)?;
    let ev = plan.construct(&req, meter)?.require()?;
    plan.verify(goal, &ev, meter)?;
    Ok(ev)
}
