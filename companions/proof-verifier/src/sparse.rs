//! Opt-in sparse linear wire. The dense verifier and its policies do not dispatch here.
use crate::arithmetic::{Arithmetic, Scalar};
use crate::wire::{array, fields, index, parse, string, Limits, MAX_LINEAR_DIMENSION};
use crate::{canonical_bytes, digest, require, verifier_digest, Result, Status};
use num_traits::{Signed, Zero};
use serde_json::{json, Value};

const TYPES: [&str; 4] = [
    "linearProgramInfeasible",
    "linearProgramOptimal",
    "linearProgramUnbounded",
    "linearSystemInconsistent",
];
const MAX_NNZ: usize = 10_000;
const POLICY: &str = "encabulator/sparse-linear-policy-v1";

/// Emit the separate opt-in policy for all four sparse statements.
pub fn sparse_policy() -> Value {
    json!({"format":POLICY, "allowedTypes":TYPES})
}

struct Products<'a> {
    left: Option<&'a [Scalar]>,
    point: Option<&'a [Scalar]>,
    ray: Option<&'a [Scalar]>,
}

fn accumulate(sum: &mut Scalar, a: &Scalar, b: &Scalar, work: &mut Arithmetic) -> Result<()> {
    let product = work.mul(a, b)?;
    *sum = work.add(sum, &product)?;
    Ok(())
}

impl Products<'_> {
    /// Traverse the triplets once. Allocate at most m+n accumulators per product.
    fn apply(
        &self,
        entries: &Value,
        rhs: &[Scalar],
        n: usize,
        work: &mut Arithmetic,
    ) -> Result<Vec<Scalar>> {
        let entries = array(entries)?;
        require(
            entries.len() <= MAX_NNZ,
            Status::ResourceLimit,
            "sparse entry limit",
        )?;
        let m = rhs.len();
        work.charge_skipped(m + n)?;
        let mut transpose = vec![Scalar::zero(); n];
        let mut applied = vec![Scalar::zero(); m];
        let mut direction = vec![Scalar::zero(); m];
        let mut last = None;
        for entry in entries {
            work.tick()?;
            let triple = array(entry)?;
            require(
                triple.len() == 3,
                Status::InvalidInput,
                "expected sparse triplet",
            )?;
            let (i, j) = (index(&triple[0])?, index(&triple[1])?);
            require(
                i < m && j < n && last.is_none_or(|old| old < (i, j)),
                Status::InvalidInput,
                "unordered or invalid coordinate",
            )?;
            last = Some((i, j));
            let x = work.parse_scalar(&triple[2])?;
            require(!x.is_zero(), Status::InvalidInput, "explicit sparse zero")?;
            if let Some(left) = self.left {
                accumulate(&mut transpose[j], &x, &left[i], work)?;
            }
            if let Some(point) = self.point {
                accumulate(&mut applied[i], &x, &point[j], work)?;
            }
            if let Some(ray) = self.ray {
                accumulate(&mut direction[i], &x, &ray[j], work)?;
            }
        }
        require(
            self.point.is_none() || applied == rhs,
            Status::Rejected,
            "infeasible point",
        )?;
        require(
            direction.iter().all(Zero::is_zero),
            Status::Rejected,
            "direction outside kernel",
        )?;
        Ok(transpose)
    }
}

fn replay<'a>(s: &'a Value, w: &Value, kind: &str, work: &mut Arithmetic) -> Result<&'a Value> {
    let (problem, matrix, b, cols, cost) = if kind == TYPES[3] {
        let [_, p] = fields(s, ["type", "system"])?;
        let [cols, a, b] = fields(p, ["variables", "matrix", "rhs"])?;
        (p, a, b, work.explicit_dimension(cols)?, Vec::new())
    } else {
        let p = if kind == TYPES[1] {
            fields(s, ["type", "problem", "point", "value"])?[1]
        } else {
            fields(s, ["type", "problem"])?[1]
        };
        let [c, a, b] = fields(p, ["objective", "constraints", "rhs"])?;
        let cols = work.dimension(c, 1)?;
        (p, a, b, cols, work.vector(c, cols)?)
    };
    let [rows, columns, entries] = fields(matrix, ["rows", "columns", "entries"])?;
    let (m, n) = (
        work.explicit_dimension(rows)?,
        work.explicit_dimension(columns)?,
    );
    require(n == cols, Status::InvalidInput, "column mismatch")?;
    let rhs = work.vector(b, m)?;
    let mut products = Products {
        left: None,
        point: None,
        ray: None,
    };
    let (left, point, ray);
    if kind == TYPES[3] || kind == TYPES[0] {
        let raw = if kind == TYPES[3] {
            fields(w, ["left"])?[0]
        } else {
            let [tag, dual] = fields(w, ["kind", "dual"])?;
            require(
                tag == "infeasible",
                Status::InvalidInput,
                "wrong witness kind",
            )?;
            dual
        };
        left = work.vector(raw, m)?;
        products.left = Some(&left);
        let transpose = products.apply(entries, &rhs, n, work)?;
        let pairing = work.dot(&left, &rhs)?;
        let valid = if kind == TYPES[3] {
            transpose.iter().all(Zero::is_zero) && !pairing.is_zero()
        } else {
            transpose.iter().all(|v| !v.is_negative()) && pairing.is_negative()
        };
        require(valid, Status::Rejected, "invalid separating multiplier")?;
    } else {
        let optimal = kind == TYPES[1];
        let [tag, primal, aux] =
            fields(w, ["kind", "primal", if optimal { "dual" } else { "ray" }])?;
        point = work.vector(primal, n)?;
        require(
            point.iter().all(|x| !x.is_negative()),
            Status::Rejected,
            "negative point",
        )?;
        products.point = Some(&point);
        if optimal {
            require(
                tag == "optimal" && *primal == s["point"],
                Status::Rejected,
                "wrong optimum or point",
            )?;
            left = work.vector(aux, m)?;
            products.left = Some(&left);
            let value = work.parse_scalar(&s["value"])?;
            require(
                value == work.dot(&point, &cost)?,
                Status::Rejected,
                "wrong objective value",
            )?;
            let transpose = products.apply(entries, &rhs, n, work)?;
            for ((x, c), t) in point.iter().zip(&cost).zip(&transpose) {
                let slack = work.sub(c, t)?;
                require(
                    !slack.is_negative() && (x.is_zero() || slack.is_zero()),
                    Status::Rejected,
                    "invalid dual or complementarity",
                )?;
            }
        } else {
            require(
                tag == "unbounded",
                Status::InvalidInput,
                "wrong witness kind",
            )?;
            ray = work.vector(aux, n)?;
            require(
                ray.iter().all(|x| !x.is_negative()) && work.dot(&ray, &cost)?.is_negative(),
                Status::Rejected,
                "invalid ray",
            )?;
            products.ray = Some(&ray);
            products.apply(entries, &rhs, n, work)?;
        }
    }
    Ok(problem)
}

/// Replay an independently specified sparse statement. The receipt binds the three inputs.
pub fn verify_sparse(proof: &[u8], goal: &[u8], policy: &[u8]) -> Result<Value> {
    let limits = Limits {
        dimension: MAX_LINEAR_DIMENSION,
        ..Limits::DEFAULT
    };
    let p = parse(policy, limits).map_err(|e| e.in_phase("policy"))?;
    let [format, allowed] = fields(&p, ["format", "allowedTypes"])?;
    let types = array(allowed)?
        .iter()
        .map(string)
        .collect::<Result<Vec<_>>>()?;
    require(
        format == POLICY
            && types.iter().all(|k| TYPES.contains(k))
            && types.windows(2).all(|pair| pair[0] < pair[1]),
        Status::InvalidInput,
        "invalid sparse policy",
    )?;
    let expected = parse(goal, limits).map_err(|e| e.in_phase("goal"))?;
    let [gf, target] = fields(&expected, ["format", "statement"])?;
    let doc = parse(proof, limits).map_err(|e| e.in_phase("proof"))?;
    let [pf, s, w] = fields(&doc, ["format", "statement", "witness"])?;
    require(
        gf == "encabulator/sparse-linear-goal-v1" && pf == "encabulator/sparse-linear-proof-v1",
        Status::Unsupported,
        "wrong sparse format",
    )?;
    let kind = string(&s["type"])?;
    require(
        types.contains(&kind),
        Status::Rejected,
        "statement not allowed",
    )?;
    let mut work = Arithmetic::new(limits);
    let problem = replay(s, w, kind, &mut work)?;
    require(s == target, Status::Rejected, "independent goal mismatch")?;
    Ok(
        json!({"format":"encabulator/sparse-linear-receipt-v1","status":"established",
        "work":work.used(),"proofSha256":digest(proof),"goalSha256":digest(goal),
        "policySha256":digest(policy),"problemSha256":digest(&canonical_bytes(problem)?),
        "registrySha256":digest(&canonical_bytes(&sparse_policy())?),
        "verifierSourceSha256":verifier_digest()}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn bounded_sparse_wire_checks_the_whole_equation() {
        let policy = canonical_bytes(&sparse_policy()).unwrap();
        let statement = json!({"type":"linearSystemInconsistent","system":{
            "variables":1,"matrix":{"rows":3,"columns":1,"entries":[[0,0,"1"],[1,0,"1"]]},
            "rhs":["1","2","0"]}});
        let goal = canonical_bytes(
            &json!({"format":"encabulator/sparse-linear-goal-v1","statement":statement}),
        )
        .unwrap();
        let mut candidate = json!({"format":"encabulator/sparse-linear-proof-v1","statement":statement,"witness":{"left":["1","-1","0"]}});
        let proof = canonical_bytes(&candidate).unwrap();
        let receipt = verify_sparse(&proof, &goal, &policy).unwrap();
        assert_eq!(receipt["work"], 24);
        assert!(crate::verify(&proof, &goal, &policy).is_err());
        assert!(verify_sparse(&proof, &proof, &policy).is_err());
        candidate["witness"]["left"][1] = json!("-2");
        assert!(verify_sparse(&canonical_bytes(&candidate).unwrap(), &goal, &policy).is_err());
    }
}
