//! Topological closure and bounded exact cover selection.
use super::*;

fn names(v: &Value, min: usize, max: usize) -> Result<BTreeSet<&str>, String> {
    let a = array(v, min, max)?;
    let out: BTreeSet<_> = a.iter().map(name).collect::<Result<_, _>>()?;
    require(out.len() == a.len(), "duplicate reference")?;
    Ok(out)
}

pub(super) fn lineage(goal: &Value, meter: &mut Meter) -> Response {
    object(
        goal,
        &["kind", "format", "roots", "declarations", "forbidden"],
    )?;
    let roots = names(&goal["roots"], 1, 64)?;
    let forbidden = names(&goal["forbidden"], 0, 128)?;
    let declarations = array(&goal["declarations"], 1, 256)?;
    let n = declarations.len();
    meter.charge(n * n + roots.len() * roots.len())?;
    require(meter.max_bits >= 48, "budget")?;
    let mut nodes = BTreeMap::new();
    let mut deps = BTreeMap::new();
    let mut sources = BTreeMap::new();
    let mut source_origins = BTreeMap::new();
    for row in declarations {
        object(
            row,
            &[
                "id",
                "statement",
                "source_sha256",
                "origin",
                "body",
                "types",
                "structural",
                "schedule",
                "work",
                "open",
            ],
        )?;
        let id = name(&row["id"])?;
        let statement = name(&row["statement"])?;
        let sha = name(&row["source_sha256"])?;
        require(
            sha.len() == 64
                && sha
                    .bytes()
                    .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase()),
            "invalid source hash",
        )?;
        if !row["origin"].is_null() {
            name(&row["origin"])?;
        }
        require(nodes.insert(id, row).is_none(), "duplicate declaration")?;
        if let Some(old) = source_origins.insert(sha, &row["origin"]) {
            require(
                old == &row["origin"],
                "conflicting origin for identical source",
            )?;
        }
        let source = (sha, statement);
        if let Some(old) = sources.insert(source, row) {
            require(
                ["origin", "body", "types", "structural", "open", "work"]
                    .iter()
                    .all(|k| old[*k] == row[*k]),
                "incompatible declaration aliases",
            )?;
        }
        let mut edges = BTreeSet::new();
        for field in ["body", "types", "structural"] {
            edges.extend(names(&row[field], 0, n)?);
        }
        require(row["open"].is_boolean(), "invalid proof status")?;
        require(
            !edges.is_empty() || !row["origin"].is_null() || row["open"] == true,
            "leaf needs an origin or open status",
        )?;
        index(&row["work"], 0, 1_000_000)?;
        deps.insert(id, edges);
    }
    for (id, row) in &nodes {
        require(
            names(&row["schedule"], 0, n)?
                .iter()
                .all(|a| nodes.contains_key(a) && a != id),
            "unknown schedule reference",
        )?;
        for edge in &deps[id] {
            let child = nodes.get(edge).ok_or("unknown premise")?;
            require(
                !forbidden.contains(name(&child["statement"])?),
                "forbidden dependency",
            )?;
        }
    }
    let mut closure: BTreeMap<&str, BTreeSet<&str>> = BTreeMap::new();
    let mut pending = deps.clone();
    let mut ordering = Vec::new();
    while !pending.is_empty() {
        let id = pending
            .iter()
            .find(|(_, d)| d.iter().all(|i| closure.contains_key(i)))
            .map(|(i, _)| *i)
            .ok_or("cyclic proof dependencies")?;
        let mut seen = BTreeSet::from([id]);
        for e in &deps[id] {
            meter.charge(closure[e].len())?;
            seen.extend(closure[e].iter().copied());
        }
        require(
            seen.iter()
                .all(|x| *x == id || nodes[x]["statement"] != nodes[id]["statement"]),
            "premise reuses the desired statement",
        )?;
        closure.insert(id, seen);
        pending.remove(id);
        ordering.push(id);
    }
    let mut origins: BTreeMap<&str, BTreeSet<&str>> = BTreeMap::new();
    let mut details = BTreeMap::new();
    let mut ranking = Vec::new();
    let mut source_statements = BTreeSet::new();
    for id in &roots {
        let reach = closure.get(id).ok_or("unknown root")?;
        let node = nodes[id];
        source_statements.insert(name(&node["statement"])?);
        let mut identity = BTreeSet::new();
        let mut leaves = BTreeSet::new();
        let mut unresolved = BTreeSet::new();
        let mut cost = 0usize;
        for x in reach {
            let v = nodes[x];
            if identity.insert((name(&v["source_sha256"])?, name(&v["statement"])?)) {
                cost += index(&v["work"], 0, 1_000_000)?;
            }
            if v["open"] == true {
                unresolved.insert(*x);
            }
            if let Some(origin) = v["origin"].as_str() {
                leaves.insert(origin);
            }
        }
        require(
            !leaves.is_empty() || !unresolved.is_empty(),
            "root has no evidence",
        )?;
        origins.insert(*id, leaves.clone());
        details.insert(
            *id,
            json!({"ancestors":reach,"open":unresolved,"origins":leaves,"cost":cost}),
        );
        ranking.push((unresolved.len(), cost, *id));
    }
    require(
        source_statements.len() == 1,
        "compare suppliers for one statement",
    )?;
    let mut shared = BTreeMap::new();
    for id in &roots {
        let mut common = BTreeSet::new();
        for other in roots.iter().filter(|x| *x != id) {
            meter.charge(origins[id].len())?;
            common.extend(origins[id].intersection(&origins[other]).copied());
        }
        shared.insert(*id, common);
    }
    ranking.sort_unstable();
    let fewest = ranking[0].2;
    ranking.sort_unstable_by_key(|(u, c, r)| (*c, *u, *r));
    let cheapest = ranking[0].2;
    ranking.sort_unstable_by_key(|(u, c, r)| (shared[r].len(), *u, *c, *r));
    let distinct: BTreeSet<_> = origins.values().flatten().copied().collect();
    Ok(response(
        "supplier_audit",
        "declared_graph",
        json!({"type":"supplier_graph","root_count":roots.len(),"origins":distinct,
              "fewest_open":fewest,"least_work":cheapest,"least_overlap":ranking[0].2}),
        json!({"dependency_order":ordering,"suppliers":details,"shared":shared}),
    ))
}

pub(super) fn coverage(goal: &Value, meter: &mut Meter) -> Response {
    object(goal, &["kind", "format", "requirements", "fixtures"])?;
    require(meter.max_bits >= 128, "budget")?;
    let requirements = names(&goal["requirements"], 1, 1024)?;
    let fixtures = array(&goal["fixtures"], 1, 128)?;
    let mut covers = BTreeMap::new();
    let mut missing = requirements.clone();
    for row in fixtures {
        object(row, &["id", "covers"])?;
        let s = names(&row["covers"], 1, requirements.len())?;
        meter.charge(s.len())?;
        require(s.is_subset(&requirements), "unknown requirement")?;
        for id in &s {
            missing.remove(id);
        }
        require(
            covers.insert(name(&row["id"])?, s).is_none(),
            "duplicate fixture",
        )?;
    }
    let mut selected = BTreeSet::new();
    let mut minimum = false;
    if missing.is_empty() && requirements.len() <= 16 {
        let size = 1usize << requirements.len();
        meter.charge(size * covers.len())?;
        // Descending masks ensure each selected fixture is used at most once.
        let mut best = vec![None; size];
        best[0] = Some(0_u128);
        for (i, s) in covers.values().enumerate() {
            let mask = requirements
                .iter()
                .enumerate()
                .fold(0, |m, (j, r)| m | ((s.contains(r) as usize) << j));
            for from in (0..size).rev() {
                if let Some(prior) = best[from] {
                    let proposal = prior | (1u128 << i);
                    let dest = &mut best[from | mask];
                    if dest.is_none_or(|a| (proposal.count_ones(), proposal) < (a.count_ones(), a))
                    {
                        *dest = Some(proposal);
                    }
                }
            }
        }
        let witness = best[size - 1].ok_or("unreachable cover")?;
        for (i, id) in covers.keys().enumerate() {
            if witness & (1u128 << i) != 0 {
                selected.insert(*id);
            }
        }
        minimum = true;
    } else {
        let mut todo: BTreeSet<_> = requirements.difference(&missing).copied().collect();
        while !todo.is_empty() {
            meter.charge(todo.len() * covers.len())?;
            let (id, cover) = covers
                .iter()
                .min_by_key(|(_, s)| std::cmp::Reverse(s.intersection(&todo).count()))
                .ok_or("no fixtures")?;
            require(selected.insert(*id), "coverage stalled")?;
            todo.retain(|v| !cover.contains(v));
        }
    }
    let mut hits = BTreeMap::new();
    for r in requirements.difference(&missing) {
        let id = selected
            .iter()
            .find(|id| covers[**id].contains(r))
            .ok_or("uncovered requirement")?;
        hits.insert(*r, *id);
    }
    Ok(response(
        "fixture_cover",
        "declared_requirements",
        json!({"type":"fixture_coverage","complete":missing.is_empty(),"minimum_certified":minimum,"size":selected.len(),"missing":missing}),
        json!({"fixtures":selected,"witnesses":hits}),
    ))
}
