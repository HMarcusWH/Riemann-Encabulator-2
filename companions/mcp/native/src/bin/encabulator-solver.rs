//! File interface. A case directory contains no executable instructions.
#![forbid(unsafe_code)]
use enc_solver::{catalogue, digest, wire, Checker, Request, Solver};
use serde_json::{json, Value};
use std::{
    env,
    fs::{self, File},
    io::Read,
    path::Path,
};
const MAX: usize = 64 << 20;
const HELP:&str="encabulator-solver catalogue | (plan|expect|solve) --request REQUEST.json [--out NEW] | check --case DIR --expect ORIGINAL_REQUEST.json";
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
fn execute(a: &[String]) -> Result<Value, String> {
    if a == ["catalogue"] {
        return Ok(catalogue().clone());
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
    let req = Request::parse(read(Path::new(&a[2]))?)?;
    match a[0].as_str() {
        "plan" => Solver::plan(&req),
        "expect" => Ok(
            json!({"format":"encabulator/research-case-expected-v1","requested":["root"],
        "nodes":{"root":{"adapter":req.goal()["kind"].as_str().unwrap().replace('.',"_"),
        "parents":[],"allowed_assumptions":[],"goal_sha256":digest(req.goal()),"objective":req.objective()}},
        "max_work":req.as_json()["limits"]["replay_work"]}),
        ),
        "solve" => {
            let result = Solver::solve_checked(&req)?;
            if a.len() == 3 || result["status"] != "checked" {
                return Ok(result);
            }
            let p = Path::new(&a[4]);
            let data = encode(&result)?;
            let inputs = encode(&replay(&req, &result))?;
            fs::create_dir(p).map_err(|e| e.to_string())?;
            fs::write(p.join("answer.json"), data)
                .and_then(|_| fs::write(p.join("replay.json"), inputs))
                .map_err(|e| e.to_string())?;
            Ok(
                json!({"status":"checked","objective_met":result["objective_met"],"conclusion":result["conclusion"],"answer_sha256":digest(&result)}),
            )
        }
        _ => Err(HELP.into()),
    }
}
fn main() {
    match execute(&env::args().skip(1).collect::<Vec<_>>()) {
        Ok(v) => println!("{v}"),
        Err(e) => {
            eprintln!("{}", json!({"error":e}));
            std::process::exit(2)
        }
    }
}
