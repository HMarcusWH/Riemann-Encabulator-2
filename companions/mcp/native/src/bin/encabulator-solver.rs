//! File interface. A case directory contains no executable instructions.
#![forbid(unsafe_code)]
use enc_solver::{catalogue, digest, wire, Checker, Request, Solver};
use serde_json::{json, Value};
use std::{
    env,
    fs::{self, File},
    io::{Read, Write},
    path::Path,
};
const MAX: usize = 64 << 20;
const HELP: &str = concat!(
    "encabulator-solver (integral-solve|integral-prefix) --request DOCUMENT.json | ",
    "encabulator-solver (compose-plan|compose-solve|compose-adaptive|compose-continue|compose-check) --request DOCUMENT.json | ",
    "encabulator-solver catalogue | capabilities | (plan|expect|solve) --request REQUEST.json [--out NEW] | ",
    "check --case DIR --expect ORIGINAL_REQUEST.json | ",
    "resume --case DIR --receipt OPEN.json --request REVISED_REQUEST.json --out NEW"
);
fn read(path: &Path) -> Result<Value, String> {
    let mut data = Vec::new();
    File::open(path)
        .and_then(|f| f.take((MAX + 1) as u64).read_to_end(&mut data))
        .map_err(|e| e.to_string())?;
    if data.len() > MAX {
        return Err("file exceeds 64 MiB".into());
    }
    wire::validate_bytes(&data)?;
    serde_json::from_slice(&data).map_err(|e| e.to_string())
}
fn encode(v: &Value) -> Result<Vec<u8>, String> {
    let mut b = serde_json::to_vec(v).map_err(|e| e.to_string())?;
    b.push(b'\n');
    if b.len() > MAX {
        return Err("encoded case exceeds 64 MiB".into());
    }
    Ok(b)
}
fn replay(req: &Request, result: &Value) -> Value {
    let g = req.goal();
    json!({"nodes":[{"id":"root","adapter":g["kind"].as_str().unwrap().replace('.',"_"),"adapter_version":1,
 "goal":g,"evidence":result["evidence"],"expected_goal_sha256":digest(g),"expected_parents":[],"parents":[],
 "objective":req.objective(),"allowed_assumptions":[]}],"requested":["root"],"max_work":req.as_json()["limits"]["replay_work"]})
}
// A single-root request has no independently checked children at an open
// stop. Retain the full question and the recorded stop, never a partial proof.
fn checkpoint(req: &Request, stop: &Value) -> Value {
    json!({
        "format": "encabulator/solver-checkpoint-v1",
        "cli_version": env!("CARGO_PKG_VERSION"),
        "catalogue_sha256": digest(catalogue()),
        "request_sha256": digest(req.as_json()),
        "stop": stop
    })
}

fn publish(dir: &Path, files: [(&str, Vec<u8>); 2]) -> Result<(), String> {
    // Both documents have already passed the size limit. Return a receipt
    // only after both writes. A partial directory never authorizes a retry.
    fs::create_dir(dir).map_err(|e| e.to_string())?;
    for (name, data) in files {
        File::create_new(dir.join(name))
            .and_then(|mut file| file.write_all(&data))
            .map_err(|e| e.to_string())?;
    }
    Ok(())
}

fn solve(req: &Request, out: &Path) -> Result<Value, String> {
    let mut result = Solver::solve_checked(req)?;
    if result["status"] == "open" {
        let record = checkpoint(req, &result);
        publish(
            out,
            [
                ("request.json", encode(req.as_json())?),
                ("checkpoint.json", encode(&record)?),
            ],
        )?;
        result["checkpoint_sha256"] = json!(digest(&record));
        return Ok(result);
    }
    publish(
        out,
        [
            ("answer.json", encode(&result)?),
            ("replay.json", encode(&replay(req, &result))?),
        ],
    )?;
    Ok(json!({
        "status":"checked", "objective_met":result["objective_met"],
        "conclusion":result["conclusion"], "answer_sha256":digest(&result)
    }))
}

fn resume(dir: &Path, receipt: &Path, revised: &Path, out: &Path) -> Result<Value, String> {
    let old = Request::parse(read(&dir.join("request.json"))?)?;
    let saved = read(&dir.join("checkpoint.json"))?;
    let mut stop = read(receipt)?;
    let pin = stop
        .as_object_mut()
        .and_then(|o| o.remove("checkpoint_sha256"))
        .ok_or("supply the independent open receipt")?;
    if stop["status"] != "open"
        || stop["objective_met"] != false
        || stop["goal_sha256"] != digest(old.goal())
        || stop["objective_sha256"] != digest(old.objective())
        || stop["scope"] != old.objective()["scope"]
        || pin != digest(&saved)
        || saved != checkpoint(&old, &stop)
    {
        return Err("changed checkpoint, request, provider catalogue or open receipt".into());
    }
    let req = Request::parse(read(revised)?)?;
    // Ignore any budget in the checkpoint. Only the caller's validated
    // request authorizes work, including any increase in allowed attempts.
    let mut expected = old.as_json().clone();
    expected["limits"] = req.as_json()["limits"].clone();
    if &expected != req.as_json() {
        return Err("only limits may change on resume".into());
    }
    let parent = out
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let source = dir.canonicalize().map_err(|e| e.to_string())?;
    if parent
        .canonicalize()
        .map_err(|e| e.to_string())?
        .starts_with(source)
    {
        return Err("resume needs a new directory outside the checkpoint".into());
    }
    solve(&req, out)
}

fn execute(a: &[String]) -> Result<Value, String> {
    if a == ["capabilities"] {
        return enc_solver::run("capabilities", &json!({}));
    }
    if a == ["catalogue"] {
        return Ok(catalogue().clone());
    }
    if a.len() == 9
        && a[0] == "resume"
        && a[1] == "--case"
        && a[3] == "--receipt"
        && a[5] == "--request"
        && a[7] == "--out"
    {
        return resume(
            Path::new(&a[2]),
            Path::new(&a[4]),
            Path::new(&a[6]),
            Path::new(&a[8]),
        );
    }
    if a.len() == 5 && a[0] == "check" && a[1] == "--case" && a[3] == "--expect" {
        let p = Path::new(&a[2]);
        let req = Request::parse(read(Path::new(&a[4]))?)?;
        let result = read(&p.join("answer.json"))?;
        Checker::check(&req, &result)?;
        if replay(&req, &result) != read(&p.join("replay.json"))? {
            return Err("replay file changed".into());
        }
        return Ok(
            json!({"verified":true,"objective_met":result["objective_met"],"conclusion":result["conclusion"]}),
        );
    }
    if !(a.len() == 3 || a.len() == 5 && a[0] == "solve" && a[3] == "--out") || a[1] != "--request"
    {
        return Err(HELP.into());
    }
    if a[0] == "integral-solve" {
        return enc_solver::ic::solve(&read(Path::new(&a[2]))?);
    }
    if a[0] == "integral-prefix" {
        let q = read(Path::new(&a[2]))?;
        if q.as_object().map(|m| m.len()) != Some(2) {
            return Err(HELP.into());
        }
        let levels = q["levels"].as_u64().filter(|k| *k <= 64).ok_or("levels")?;
        return enc_solver::ic::truncation(&q["subject"], levels as usize);
    }
    if let Some(op) = a[0].strip_prefix("compose-") {
        return enc_solver::composition::run(op, &read(Path::new(&a[2]))?);
    }
    let req = Request::parse(read(Path::new(&a[2]))?)?;
    match a[0].as_str() {
        "plan" => Solver::plan(&req),
        "expect" => Ok(
            json!({"format":"encabulator/research-case-expected-v1","requested":["root"],
        "nodes":{"root":{"adapter":req.goal()["kind"].as_str().unwrap().replace('.',"_"),
        "parents":[],"allowed_assumptions":[],"goal_sha256":digest(req.goal()),"objective":req.objective()}},
        "max_work":req.as_json()["limits"]["replay_work"]}),
        ),
        "solve" if a.len() == 5 => solve(&req, Path::new(&a[4])),
        "solve" => Solver::solve_checked(&req),
        _ => Err(HELP.into()),
    }
}
fn main() {
    match execute(&env::args().skip(1).collect::<Vec<_>>()) {
        Ok(v) => println!("{v}"),
        Err(e) => {
            let diagnostic = enc_solver::homological::size_limit_diagnostic(&e)
                .unwrap_or_else(|| json!({"error":e}));
            eprintln!("{diagnostic}");
            std::process::exit(2)
        }
    }
}
