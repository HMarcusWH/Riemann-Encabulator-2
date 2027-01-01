use super::roles::Binding;
use super::*;
use std::sync::OnceLock;
pub fn registry() -> &'static V {
    static DATA: OnceLock<V> = OnceLock::new();
    DATA.get_or_init(|| {
        serde_json::from_str(include_str!("../../data/composition.json"))
            .expect("embedded composition registry")
    })
}

pub struct CompositionRequest<'a> {
    pub input: &'a V,
    pub subject: &'a V,
    pub(super) kind: &'a str,
    pub(super) bits: usize,
    pub(super) construct: usize,
    pub(super) replay: usize,
    pub(super) attempts: usize,
    pub(super) bytes: usize,
    pub(super) integral: Option<crate::ic::Prepared<'a>>,
}

fn number(x: &V, cap: u64) -> Res<usize> {
    x.as_u64()
        .filter(|n| *n > 0 && *n <= cap)
        .map(|n| n as usize)
        .ok_or("invalid composition limits".into())
}
fn label(v: &V) -> Res<&str> {
    v.as_str()
        .filter(|s| {
            s.len() <= 64
                && s.starts_with(|c: char| c.is_ascii_lowercase())
                && s.bytes()
                    .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'_' || c == b'-')
        })
        .ok_or("invalid identifier".into())
}
fn unique(v: &V) -> Res<Vec<&str>> {
    let xs = array(v)?.iter().map(label).collect::<Res<Vec<_>>>()?;
    need(
        xs.iter().collect::<BTreeSet<_>>().len() == xs.len(),
        "duplicate labels",
    )?;
    Ok(xs)
}
fn term(x: &V) -> V {
    if x == "0" {
        json!([])
    } else {
        json!([["entry", x]])
    }
}
fn block(r: &V) -> Res<V> {
    exact(r, &["id", "coefficients", "rhs"])?;
    let coeff = array(&r["coefficients"])?;
    let mut target = term(&r["rhs"]);
    // A cancelling pair keeps even an all-zero equation in the labelled matrix.
    if r["rhs"] == "0" && coeff.iter().all(|x| x == "0") {
        target = json!([["entry", "1"], ["entry", "-1"]]);
    }
    Ok(
        json!({"id":label(&r["id"])?,"columns":coeff.iter().map(term).collect::<Vec<_>>(),"target":target}),
    )
}
fn pilot_shape(k: &str, s: &V) -> Res<()> {
    let model = match k {
        "filtered_pages" => {
            let field = crate::homological::Field::page(s)?;
            let mut fields = vec!["kind", "ring", "basis", "complex", "filtration", "page"];
            if s["ring"] == "F_p" {
                fields.push("prime");
            }
            exact(s, &fields)?;
            let c = &s["complex"];
            exact(c, &["grading", "degrees", "d"])?;
            let n = array(&c["degrees"])?.len();
            let labels = array(&s["basis"])?;
            let distinct: BTreeSet<_> = labels.iter().map(|x| x.as_str()).collect();
            let filtration = &s["filtration"];
            let levels = if filtration.is_object() {
                exact(filtration, &["increasing"])?;
                &filtration["increasing"]
            } else {
                filtration
            };
            need(
                n <= field.page_limit()
                    && labels.len() == n
                    && distinct.len() == n
                    && labels.iter().all(|v| {
                        v.as_str().is_some_and(|x| {
                            !x.is_empty()
                                && x.len() <= 64
                                && x.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_')
                        })
                    })
                    && s["page"].as_u64().is_some_and(|x| x <= 63)
                    && array(levels)?.len() == n
                    && array(levels)?
                        .iter()
                        .all(|v| v.as_i64().is_some_and(|v| (-16..=16).contains(&v)))
                    && array(&c["d"])?.len() == n
                    && array(&c["d"])?
                        .iter()
                        .all(|v| v.as_array().is_some_and(|col| col.len() == n)),
                "filtered subject shape",
            )?;
            // The three checked leaves independently validate the differential,
            // filtration and representatives before any conclusion is issued.
            return Ok(());
        }
        "dual_action" => include_str!("../../data/pilots/dual_action.json"),
        "dual_sequence" => include_str!("../../data/pilots/dual_sequence.json"),
        "weil_export" => include_str!("../../data/pilots/weil_export.json"),
        "model_orbit" => {
            exact(s, &["kind", "ring", "basis", "model", "taps", "start"])?;
            let m = &s["model"];
            exact(m, &["matrix", "initial", "output"])?;
            let n = array(&m["matrix"])?.len();
            let b = if n == 2 {
                json!(["x", "y"])
            } else {
                json!((0..n.min(9)).map(|i| format!("x{i}")).collect::<Vec<_>>())
            };
            let taps = array(&s["taps"])?;
            need(
                s["ring"] == "Q"
                    && (1..=8).contains(&n)
                    && s["basis"] == b
                    && s["start"].as_u64().is_some_and(|x| x <= 64)
                    && (2..=9).contains(&taps.len())
                    && taps.last() == Some(&json!("1")),
                "orbit shape",
            )?;
            for (v, width) in array(&m["matrix"])?
                .iter()
                .chain([&m["output"], &m["initial"]])
                .map(|r| (r, n))
                .chain([(&s["taps"], taps.len())])
            {
                let row = array(v)?;
                need(
                    row.len() == width
                        && row.iter().all(|x| {
                            x.as_str().is_some_and(|t| {
                                t.parse::<i32>()
                                    .is_ok_and(|i| i.unsigned_abs() <= 1024 && i.to_string() == t)
                            })
                        }),
                    "invalid orbit row",
                )?;
            }
            return Ok(());
        }
        _ => return Err("unknown pilot".into()),
    };
    let mut a: V = serde_json::from_str(model).map_err(|e| e.to_string())?;
    if &a == s {
        return Ok(());
    }
    if k == "dual_action" {
        a["basis"] = json!(["left", "right", "edge"]);
        a["algebra"] = json!("interval_cochains");
        a["filtration"] = json!([0, 0, 0]);
        a["arity"] = json!(2);
        a["page"] = json!(0);
    }
    need(&a == s, "unsupported pilot subject")
}
// Normalize the AND premises backwards from each admissible OR branch.
// An alias may bind a checked ancestor once, never an unfinished obligation.
fn visit<'a>(
    name: &'a str,
    index: &BTreeMap<&'a str, &'a Slot>,
    active: &mut BTreeSet<&'a str>,
    done: &mut BTreeMap<&'a str, usize>,
    order: &mut Vec<Slot>,
) -> Res<usize> {
    if let Some(depth) = done.get(name) {
        return Ok(*depth);
    }
    need(active.insert(name), "cyclic prerequisite")?;
    let slot = index.get(name).ok_or("missing prerequisite")?;
    let mut height = 1;
    for parent in &slot.parents {
        height = height.max(1 + visit(parent, index, active, done, order)?);
    }
    active.remove(name);
    done.insert(name, height);
    order.push((*slot).clone());
    Ok(height)
}

impl<'a> CompositionRequest<'a> {
    pub fn parse(input: &'a V) -> Res<Self> {
        exact(
            input,
            &[
                "format",
                "objects",
                "subject",
                "objective",
                "limits",
                "policy",
            ],
        )?;
        let l = &input["limits"];
        exact(
            l,
            &[
                "max_nodes",
                "max_depth",
                "max_attempts",
                "construct_work",
                "replay_work",
                "max_bits",
                "max_request_bytes",
                "max_result_bytes",
            ],
        )?;
        let request_bytes = number(&l["max_request_bytes"], 64 << 20)?;
        number(&l["max_nodes"], 256)?;
        number(&l["max_depth"], 64)?;
        need(
            size(input)? <= request_bytes,
            "composition request too large",
        )?;
        let name = label(&input["subject"])?;
        exact(&input["objects"], &[name])?;
        let s = &input["objects"][name];
        let k = label(&s["kind"])?;
        let spec = &registry()["contracts"][k];
        let o = &input["objective"];
        let mut names = vec![
            "predicate",
            "scope",
            "quantifiers",
            "required_rule",
            "allowed_assumptions",
        ];
        if o.get("formal").is_some() {
            names.push("formal");
            need(o["formal"].is_boolean(), "formal flag")?;
        }
        exact(o, &names)?;
        need(
            input["format"] == "encabulator/composition-request-v1"
                && spec.is_object()
                && ["predicate", "quantifiers", "scope"]
                    .iter()
                    .all(|key| o[key] == spec[key])
                && array(&o["allowed_assumptions"])?.is_empty(),
            "inadmissible composition objective",
        )?;
        let family: Vec<_> = array(&registry()["rules"])?
            .iter()
            .filter(|r| r["kind"] == k)
            .collect();
        need(
            o["required_rule"].is_null() || family.iter().any(|r| r["rule"] == o["required_rule"]),
            "unknown required rule",
        )?;
        let p = &input["policy"];
        let mut keys = vec!["version", "allowed_operations", "allow_experimental"];
        if let Some(h) = p.get("preferred_strategies") {
            keys.push("preferred_strategies");
            for key in unique(h)? {
                need(
                    family.iter().any(|r| r["strategy"] == key),
                    "unknown strategy hint",
                )?;
            }
        }
        exact(p, &keys)?;
        need(
            (p["version"] == 1 || p["version"] == 2) && p["allow_experimental"] == false,
            "unsupported rule policy",
        )?;
        for name in unique(&p["allowed_operations"])? {
            need(
                family.iter().any(|r| {
                    r["requires"]
                        .as_array()
                        .is_some_and(|ops| ops.contains(&json!(name)))
                }),
                "unknown operation",
            )?;
        }
        let mut q = Self {
            input,
            subject: s,
            kind: k,
            bits: number(&l["max_bits"], 131072)?,
            construct: number(&l["construct_work"], 1_000_000_000)?,
            replay: number(&l["replay_work"], 1_000_000_000)?,
            attempts: number(&l["max_attempts"], 256)?,
            bytes: number(&l["max_result_bytes"], 64 << 20)?,
            integral: None,
        };
        match k {
            "rational_panels" => {
                exact(s, &["kind", "ring", "variables", "rows"])?;
                need(
                    s["ring"] == "Q"
                        && (1..=512).contains(&unique(&s["variables"])?.len())
                        && (1..=64).contains(&array(&s["rows"])?.len()),
                    "invalid panel shape",
                )?;
                crate::relation::compile(
                    &q.panels(None)?,
                    &mut crate::Meter::new(8_000_000, q.bits),
                )?;
            }
            "filtered_family" => {
                exact(s, &["kind", "source", "target"])?;
                need(
                    s["source"] == registry()["source"] && s["target"] == "colimit",
                    "unsupported filtered translation",
                )?;
            }
            "indexed_couple" => {
                exact(s, &["kind", "couple", "target"])?;
                need(
                    s["couple"].is_object()
                        && size(&s["couple"])? <= 131073
                        && matches!(s["target"].as_str(), Some("limit" | "colimit")),
                    "invalid indexed couple",
                )?;
                enc_boardman::couples::validate(&s["couple"])?;
            }
            k if crate::lifts::KINDS.contains(&k) => {
                crate::lifts::compile(s)?;
            }
            "integral_schur" => {
                integral::normalize(s)?;
            }
            "contracted_convergence" => {
                need(p["version"] == 2, "source derivation requires policy 2")?;
                contracted::validate(s)?;
            }
            "parametric" => crate::conditions::validate(s)?,
            k if crate::ic::KINDS.contains(&k) => q.integral = Some(crate::ic::prepare(s)?),
            k if roles::schema(k).is_object() => {
                need(
                    input["policy"]["version"] == 2,
                    "calculus requires policy 2",
                )?;
                roles::validate(s, family[0], o)?
            }
            _ => pilot_shape(k, s)?,
        }
        Ok(q)
    }

    fn panels(&self, index: Option<usize>) -> Res<V> {
        let s = self.subject;
        let rows = array(&s["rows"])?;
        let selected = if let Some(i) = index {
            rows.get(i..=i).ok_or("unknown row")?
        } else {
            rows
        };
        Ok(
            json!({"format":"encabulator/solver-goal-v1","kind":"relation.member","method":"q_sparse","ring":"Q","variables":s["variables"],"blocks":selected.iter().map(block).collect::<Res<Vec<_>>>()?}),
        )
    }

    pub(super) fn goal(&self, a: &Choice, slot: &Slot) -> Res<V> {
        if self.kind == "contracted_convergence" {
            return Ok(
                json!({"method":slot.method,"source":self.subject,"rule":a.rule,"request_sha256":digest(self.input),"source_sha256":digest(&self.subject["source"])}),
            );
        }
        if crate::lifts::KINDS.contains(&self.kind)
            || matches!(self.kind, "integral_schur" | "parametric")
            || crate::ic::KINDS.contains(&self.kind)
        {
            return Ok(json!({"method":slot.method,"source":self.subject,"rule":a.rule}));
        }
        if self.kind == "rational_panels" {
            return self.panels(if slot.id == "root" {
                None
            } else {
                Some(
                    slot.id
                        .strip_prefix("row_")
                        .and_then(|i| i.parse().ok())
                        .ok_or("unknown panel")?,
                )
            });
        }
        let couple = if self.kind == "filtered_family" {
            &registry()["couple"]
        } else {
            &self.subject["couple"]
        };
        let target = &self.subject["target"];
        let data = match slot.id.as_str() {
            "root" => {
                let theorem = match a.strategy.as_str() {
                    "entering" => "7.1",
                    "exiting" => "6.1",
                    "whole_limit" => "whole_limit",
                    _ => "8.2",
                };
                let obstruction = if theorem == "8.2" {
                    a.strategy.as_str()
                } else {
                    "auto"
                };
                json!({"couple":couple,"target":target,"theorem":theorem,"obstruction":obstruction})
            }
            "target" => json!({"couple":couple,"target":target}),
            _ => couple.clone(),
        };
        let kind = enc_boardman::descriptor(&slot.method)?.0;
        Ok(
            json!({"format":"encabulator/solver-goal-v1","kind":kind,"method":slot.method,"data":data}),
        )
    }

    pub(super) fn choices(&self) -> Res<Vec<Choice>> {
        self.choices_from(None)
    }

    pub(super) fn choices_from(&self, prior: Option<&V>) -> Res<Vec<Choice>> {
        let mut result = vec![];
        let p = &self.input["policy"];
        let l = &self.input["limits"];
        let o = &self.input["objective"];
        let allowed = array(&p["allowed_operations"])?;
        let hints = p["preferred_strategies"].as_array();
        for r in array(&registry()["rules"])?
            .iter()
            .filter(|v| v["kind"] == self.kind)
        {
            let mut slots: Vec<Slot> = vec![];

            let mut missing = Vec::new();
            let binding = Binding::parse(self.kind, r)?;
            let derived = binding == Binding::Derived;
            let calculus = binding == Binding::Calculus;
            if derived
                && r["strategy"] == "projected_refutation"
                && self.subject["source"]["assembly"] != "direct_sum"
            {
                missing.push("direct_sum".into());
            }
            if self.kind == "finite_field_prediction"
                && self.subject["comparison"] == "unconditional"
            {
                missing.push("finite_field_K_group_comparison".into());
            }
            if r["strategy"] == "whole_limit" && self.subject["target"] != "limit" {
                missing.push("limit_target".to_owned());
            }
            let rule = label(&r["rule"])?.to_owned();
            let strategy = label(&r["strategy"])?.to_owned();
            if !o["required_rule"].is_null() && o["required_rule"] != rule {
                missing.push("required_rule".to_owned());
            }
            for x in array(&r["requires"])? {
                if !allowed.contains(x) {
                    missing.push(label(x)?.to_owned());
                }
            }
            let causal = self.kind == "causal_complex"
                && self.subject["assembly"] != "direct_sum"
                && self.subject["objective"] == "compression"
                && array(&self.subject["cells"])?.iter().any(|c| c[0] != 0);
            let translated = self.kind == "parametric"
                && matches!(
                    self.subject["law"]["type"].as_str(),
                    Some("shift" | "shear" | "differential")
                );
            if o["formal"] == true
                && !derived
                && !translated
                && !causal
                && !crate::lifts::KINDS.contains(&self.kind)
                && !matches!(
                    self.kind,
                    "k_calculation" | "graded_adapter" | "filtered_family" | "integral_schur"
                )
            {
                missing.push("formal_instance".to_owned());
            }
            for s in array(&r["slots"])? {
                let mut ids = vec![label(&s[0])?.to_owned()];
                if self.kind == "rational_panels" && ids[0] == "panels" {
                    let n = array(&self.subject["rows"])?.len();
                    if n < 2 {
                        missing.push("distinct_panels".to_owned());
                    }
                    ids = (0..n).map(|i| format!("row_{i}")).collect();
                }
                let links = if self.kind == "rational_panels" && s[2] == json!(["panels"]) {
                    slots.iter().map(|x| x.id.clone()).collect()
                } else {
                    unique(&s[2])?
                        .into_iter()
                        .map(str::to_string)
                        .collect::<Vec<_>>()
                };
                for id in ids {
                    slots.push(Slot {
                        id,
                        method: s[1].as_str().ok_or("invalid method")?.into(),
                        parents: links.clone(),
                    });
                }
            }
            let index: BTreeMap<_, _> = slots.iter().map(|s| (s.id.as_str(), s)).collect();
            let mut ordered = vec![];
            let h = visit(
                "root",
                &index,
                &mut BTreeSet::new(),
                &mut BTreeMap::new(),
                &mut ordered,
            )?;
            need(
                ordered.len() == slots.len(),
                "duplicate or disconnected premise",
            )?;
            // The producer uses the reviewed topological order, which can
            // differ from DFS at joins. All legacy plans retain DFS order.
            let (slots, h, total) = if calculus {
                let schema = roles::schema(self.kind);
                let schema = if self.subject["layout"] == "shared_cells_v1" {
                    &schema["shared_cells_v1"]
                } else {
                    schema
                };
                let variable = match self.kind {
                    "centered_observations" => {
                        2 * self.subject["data"]["through"].as_u64().unwrap().min(11) as usize
                    }
                    "uniform_inertia" => array(&self.subject["data"]["grid"])?
                        .len()
                        .saturating_sub(1),
                    _ => 0,
                };
                let n = slots.len() + variable + schema["nested_nodes"].as_u64().unwrap() as usize;
                (slots, h.max(schema["depth"].as_u64().unwrap() as usize), n)
            } else {
                let n = ordered.len();
                (ordered, h, n)
            };
            if h > l["max_depth"].as_u64().unwrap() as usize {
                missing.push("max_depth".into());
            }
            if total > l["max_nodes"].as_u64().unwrap() as usize {
                missing.push("max_nodes".into());
            }
            let priority = hints
                .and_then(|v| v.iter().position(|x| x == &strategy))
                .unwrap_or(usize::MAX);
            let mut choice = Choice {
                rule,
                strategy,
                engine: label(&r["engine"])?.into(),
                depth: h,
                slots,
                missing,
                priority,
                estimate: V::Null,
            };
            let n = choice.slots.len();
            let (mut bytes, mut reserve) = (0, n);
            if choice.engine == "python" {
                bytes = size(self.subject)?;
                reserve = if self.kind == "common_window"
                    && !self.subject["data"]["selection"].is_null()
                {
                    window::estimate(self.subject, n, bytes, l, &mut choice.missing)?
                } else if calculus {
                    roles::estimate(self.kind, self.subject, total)?
                } else {
                    4096 * n
                };
            } else {
                for slot in &choice.slots {
                    let goal = self.goal(&choice, slot)?;
                    bytes += size(&goal)?;
                    if !derived
                        && !crate::ic::KINDS.contains(&self.kind)
                        && !crate::lifts::KINDS.contains(&self.kind)
                        && !matches!(
                            self.kind,
                            "rational_panels" | "integral_schur" | "parametric"
                        )
                    {
                        reserve += 4095 + 4 * (size(&goal["data"])? - 1);
                    }
                }
            }
            if crate::ic::KINDS.contains(&self.kind) {
                reserve = indexed::reserve(self.subject);
            } else if derived && self.subject["source"]["kind"] == "causal_complex" {
                reserve = indexed::reserve(&self.subject["source"]) + n;
            }
            let attempts = total + usize::from(self.kind == "parameter_energy");
            choice.estimate =
                json!({"min_attempts":attempts,"goal_bytes":bytes,"min_replay_work":reserve});
            result.push(choice);
        }
        // Keep the declared policy classes (composed before fallback,
        // crossing before direct). Prefer cheaper premise tuples within class.
        result.sort_by_key(|r| {
            (
                r.missing.len(),
                r.priority,
                r.strategy == "direct",
                r.estimate["min_replay_work"].as_u64(),
                r.slots.len(),
                r.estimate["goal_bytes"].as_u64(),
                r.rule.clone(),
            )
        });
        if p["version"] == 2 && result.len() > 1 {
            budget::prioritize(self, &mut result, prior)?;
        }
        Ok(result)
    }
}
