use riemann_encabulator_solver::client::{Question, Reviewer, Search};
use std::path::Path;
fn main() -> Result<(), String> {
    let args: Vec<_> = std::env::args().collect();
    let reviewer = Reviewer {
        python: Path::new(&args[1]),
        lean: Path::new(&args[2]),
    };
    let q = Question::parse(include_bytes!("F2.request.json"))?;
    assert!(!q.plan()?.alternatives().is_empty());
    let Search::Constructed(c) = q.solve()? else {
        return Err("unresolved F2".into());
    };
    let checked = q.check(c.evidence())?;
    assert!(checked.requires_lean());
    assert_eq!(checked.receipt()["formal"], false);
    let mut broken = c.evidence().clone();
    broken["nodes"][1]["parents"][0]["role"] = "schedule".into();
    assert!(q.check(&broken).is_err());
    let result = reviewer.certify(&q, &c)?;
    assert!(result.objective_met());
    let fresh = reviewer.replay(&q, result.proof())?;
    assert_eq!(result.receipt(), fresh.receipt());
    assert!(Question::parse(br#"{"format":1,"format":2}"#).is_err());
    println!("External Rust application verified F2 in Lean and replayed the same receipt.");
    Ok(())
}
