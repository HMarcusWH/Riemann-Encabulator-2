//! Block quotients: when summing coordinates within blocks preserves ker J / im S,
//! and certified minimum supports of a class.
//!
//! Each slot i lies in one block b(i) with a nonzero weight aᵢ, and B sends eᵢ to
//! aᵢ e_{b(i)}. Choosing one section slot per block gives E with BE = I and the
//! compressed boundary W = JE. If J = WB on every column, BS = 0 on every move and
//! the moves span ker B, then B induces ker J / im S ≅ ker W. The coset of a cycle
//! v is then exactly {x : Bx = Bv}, so a block with nonzero total needs a nonzero
//! slot, and the minimum number of charged nonzero slots is the number of active
//! blocks whose slots are all charged.

use super::gap::{check_part, product_is_zero, GapPart};
use super::matrix::SparseMatrix;
use super::rank::{
    certify_kernel, certify_rank, check_rank, solve, RankCertificate, SolveCertificate,
};
use super::{Budget, LinearError};
use num_rational::BigRational;
use num_traits::{One, Zero};

/// Slots grouped into nonempty blocks with nonzero rational weights.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct BlockPartition {
    count: usize,
    block_of: Vec<usize>,
    weights: Vec<BigRational>,
}

impl BlockPartition {
    /// Validate a partition. Block ids must lie in `[0, count)` with no empty
    /// block, and there are no blocks exactly when there are no slots.
    pub fn new(
        count: usize,
        block_of: Vec<usize>,
        weights: Vec<BigRational>,
    ) -> Result<Self, LinearError> {
        if block_of.len() != weights.len() {
            return Err(LinearError::InvalidMatrix(
                "block_of and weights need one entry per slot",
            ));
        }
        if count > block_of.len() || (count == 0) != block_of.is_empty() {
            return Err(LinearError::InvalidMatrix("every block needs a slot"));
        }
        let mut seen = vec![false; count];
        for &b in &block_of {
            if b >= count {
                return Err(LinearError::InvalidMatrix("block ids must be below count"));
            }
            seen[b] = true;
        }
        if seen.iter().any(|s| !s) {
            return Err(LinearError::InvalidMatrix("every block needs a slot"));
        }
        if weights.iter().any(Zero::is_zero) {
            return Err(LinearError::InvalidMatrix("weights must be nonzero"));
        }
        Ok(Self {
            count,
            block_of,
            weights,
        })
    }

    pub fn count(&self) -> usize {
        self.count
    }

    pub fn slots(&self) -> usize {
        self.block_of.len()
    }

    pub fn block_of(&self) -> &[usize] {
        &self.block_of
    }

    pub fn weights(&self) -> &[BigRational] {
        &self.weights
    }

    /// The weighted block totals Bv.
    pub fn totals(&self, v: &[BigRational]) -> Vec<BigRational> {
        let mut w = vec![BigRational::zero(); self.count];
        for ((x, &b), a) in v.iter().zip(&self.block_of).zip(&self.weights) {
            if !x.is_zero() {
                w[b] += x * a;
            }
        }
        w
    }

    /// The first slot of every block, the deterministic section.
    pub fn first_slots(&self) -> Vec<usize> {
        let mut first = vec![usize::MAX; self.count];
        for (i, &b) in self.block_of.iter().enumerate().rev() {
            first[b] = i;
        }
        first
    }

    fn members(&self) -> Vec<Vec<usize>> {
        let mut m = vec![Vec::new(); self.count];
        for (i, &b) in self.block_of.iter().enumerate() {
            m[b].push(i);
        }
        m
    }
}

/// Why the moves span ker B: an exact rank, or explicit move coefficients for
/// every difference eᵢ − (aᵢ / a_σ) e_σ of a non-section slot i and the section
/// slot σ of its block, in increasing order of i.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum SpanProof {
    Rank(RankCertificate),
    AllDifferences(Vec<Vec<BigRational>>),
}

/// A sparsest representative of one class, for the charged slots.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ClassMinimum {
    /// The block totals of the class: Bv for a fixed class, the kernel vector
    /// of W for the nonzero-class optimum.
    pub totals: Vec<BigRational>,
    pub active_blocks: Vec<usize>,
    /// Active blocks whose slots are all charged. Each costs at least one.
    pub forced_charged_blocks: Vec<usize>,
    pub solution: Vec<BigRational>,
    pub support: usize,
    pub charged_support: usize,
    pub objective: usize,
    pub lower_bound: usize,
}

/// The class of a supplied cycle v, with the moves z that reach it: Sz = v − x.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct FixedClass {
    pub minimum: ClassMinimum,
    pub move_coefficients: Vec<BigRational>,
    pub is_zero_class: bool,
}

/// The minimum over all nonzero classes. It is proved only when the quotient
/// has dimension one, where every nonzero class has the same active blocks.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum NonzeroClass {
    NoNonzeroClass,
    Optimal(ClassMinimum),
    Open(String),
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct BlockQuotientCertificate {
    pub section_indices: Vec<usize>,
    pub span_proof: SpanProof,
    /// Rank of W with its complete kernel basis.
    pub w_rank: RankCertificate,
    pub quotient: GapPart,
    pub fixed_class: Option<FixedClass>,
    pub nonzero_class: NonzeroClass,
}

/// A certificate, or the first structural condition that fails. A declined
/// optimization says nothing about the gap.
#[derive(Clone, Debug, Eq, PartialEq)]
pub enum BlockQuotientOutcome {
    Certified(Box<BlockQuotientCertificate>),
    NotApplicable(String),
}

/// What a replay established.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct BlockQuotientReplay {
    pub rank_j: usize,
    pub rank_s: usize,
    pub blocks: usize,
    pub rank_w: usize,
    pub gap: usize,
    /// Charged minimum and total support of the fixed class, and whether it is zero.
    pub fixed: Option<(usize, usize, bool)>,
    /// `no_nonzero_class`, `optimal` or `open`.
    pub nonzero_status: &'static str,
    /// Charged minimum and total support over all nonzero classes, when optimal.
    pub nonzero: Option<(usize, usize)>,
}

fn columns_of(a: &SparseMatrix) -> Vec<Vec<(usize, BigRational)>> {
    let mut c = vec![Vec::new(); a.columns()];
    for (i, j, v) in a.entries() {
        c[*j].push((*i, v.clone()));
    }
    c
}

fn validate(
    j: &SparseMatrix,
    s: &SparseMatrix,
    p: &BlockPartition,
    representative: Option<&[BigRational]>,
    charged: &[usize],
    budget: &mut Budget,
) -> Result<(), LinearError> {
    let n = j.columns();
    if s.rows() != n || p.slots() != n {
        return Err(LinearError::InvalidMatrix(
            "J columns, S rows and the partition must all count the same slots",
        ));
    }
    if charged.windows(2).any(|w| w[0] >= w[1]) || charged.last().is_some_and(|&c| c >= n) {
        return Err(LinearError::InvalidMatrix(
            "charged columns must be sorted, distinct and inside the slots",
        ));
    }
    if let Some(v) = representative {
        if v.len() != n {
            return Err(LinearError::InvalidMatrix(
                "the representative needs one entry per column of J",
            ));
        }
        budget.charge(j.nonzeros() as u64 + 1)?;
        if j.apply(v).iter().any(|x| !x.is_zero()) {
            return Err(LinearError::InvalidMatrix(
                "the representative is not in the kernel of J",
            ));
        }
    }
    Ok(())
}

/// The compressed boundary W = JE: column k is column `section[k]` of J divided
/// by its weight. It does not check J = WB; `check_block_quotient` does.
pub fn compressed_boundary(
    j: &SparseMatrix,
    p: &BlockPartition,
    section: &[usize],
) -> Result<SparseMatrix, LinearError> {
    if p.slots() != j.columns()
        || section.len() != p.count()
        || section
            .iter()
            .enumerate()
            .any(|(k, &i)| i >= p.slots() || p.block_of[i] != k)
    {
        return Err(LinearError::InvalidMatrix(
            "each section index must be a slot of its block",
        ));
    }
    let cols = columns_of(j);
    let mut entries = Vec::new();
    for (k, &i) in section.iter().enumerate() {
        for (r, v) in &cols[i] {
            entries.push((*r, k, v / &p.weights[i]));
        }
    }
    entries.sort_unstable_by_key(|e| (e.0, e.1));
    SparseMatrix::new(j.rows(), p.count(), entries)
}

/// W = JE for the section, or the first failed condition of J = WB, BS = 0, JS = 0.
fn structure(
    j: &SparseMatrix,
    s: &SparseMatrix,
    p: &BlockPartition,
    section: &[usize],
    budget: &mut Budget,
) -> Result<Result<SparseMatrix, String>, LinearError> {
    let n = j.columns();
    if section.len() != p.count()
        || section
            .iter()
            .enumerate()
            .any(|(k, &i)| i >= n || p.block_of[i] != k)
    {
        return Ok(Err("each section index must be a slot of its block".into()));
    }
    budget.charge(2 * (j.nonzeros() + s.nonzeros()) as u64 + (n + p.count()) as u64)?;
    let cols = columns_of(j);
    let w = compressed_boundary(j, p, section)?;
    let w_cols = columns_of(&w);
    for i in 0..n {
        let b = p.block_of[i];
        let a = &p.weights[i];
        let expected: Vec<(usize, BigRational)> =
            w_cols[b].iter().map(|(r, v)| (*r, v * a)).collect();
        if cols[i] != expected {
            return Ok(Err(format!(
                "column {i} of J is not its weight times column {b} of W = JE"
            )));
        }
    }
    for (c, column) in columns_of(s).iter().enumerate() {
        let mut total: Vec<BigRational> = Vec::new();
        let mut touched = Vec::new();
        for (i, v) in column {
            let b = p.block_of[*i];
            if total.len() <= b {
                total.resize(b + 1, BigRational::zero());
            }
            if total[b].is_zero() {
                touched.push(b);
            }
            total[b] += v * &p.weights[*i];
        }
        if let Some(b) = touched.iter().find(|&&b| !total[b].is_zero()) {
            return Ok(Err(format!("move {c} has a nonzero total in block {b}")));
        }
    }
    if !product_is_zero(j, s, budget)? {
        return Ok(Err("J S is not zero".into()));
    }
    Ok(Ok(w))
}

fn minimum(
    p: &BlockPartition,
    members: &[Vec<usize>],
    charged: &[bool],
    totals: Vec<BigRational>,
) -> ClassMinimum {
    let mut solution = vec![BigRational::zero(); p.slots()];
    let (mut active, mut forced) = (Vec::new(), Vec::new());
    for (k, w) in totals.iter().enumerate() {
        if w.is_zero() {
            continue;
        }
        active.push(k);
        let slot = members[k]
            .iter()
            .copied()
            .find(|&i| !charged[i])
            .unwrap_or_else(|| {
                forced.push(k);
                members[k][0]
            });
        solution[slot] = w / &p.weights[slot];
    }
    let support = solution.iter().filter(|x| !x.is_zero()).count();
    let charged_support = solution
        .iter()
        .zip(charged)
        .filter(|(x, &c)| c && !x.is_zero())
        .count();
    ClassMinimum {
        totals,
        active_blocks: active,
        lower_bound: forced.len(),
        forced_charged_blocks: forced,
        solution,
        support,
        charged_support,
        objective: charged_support,
    }
}

fn check_minimum(
    p: &BlockPartition,
    members: &[Vec<usize>],
    charged: &[bool],
    c: &ClassMinimum,
    totals: &[BigRational],
) -> Result<(), LinearError> {
    let reject = |why: &str| Err(LinearError::Rejected(why.to_owned()));
    if c.totals != totals {
        return reject("the block totals differ from B v");
    }
    if c.solution.len() != p.slots() || p.totals(&c.solution) != totals {
        return reject("the solution does not have the block totals of the class");
    }
    let active: Vec<usize> = (0..p.count()).filter(|&k| !totals[k].is_zero()).collect();
    let forced: Vec<usize> = active
        .iter()
        .copied()
        .filter(|&k| members[k].iter().all(|&i| charged[i]))
        .collect();
    if c.active_blocks != active || c.forced_charged_blocks != forced {
        return reject("the active or forced charged blocks are wrong");
    }
    let support = c.solution.iter().filter(|x| !x.is_zero()).count();
    let charged_support = c
        .solution
        .iter()
        .zip(charged)
        .filter(|(x, &ch)| ch && !x.is_zero())
        .count();
    if c.support != support || c.charged_support != charged_support {
        return reject("the support counts differ from the solution");
    }
    if c.objective != charged_support || c.lower_bound != forced.len() {
        return reject("the objective or lower bound is miscounted");
    }
    if c.objective != c.lower_bound {
        return reject("the objective does not attain the lower bound");
    }
    Ok(())
}

fn kernel_vectors(c: &RankCertificate) -> Vec<Vec<BigRational>> {
    c.kernel
        .as_ref()
        .map(|k| k.vectors.clone())
        .unwrap_or_default()
}

fn lift(p: &BlockPartition, section: &[usize], u: &[BigRational]) -> Vec<BigRational> {
    let mut x = vec![BigRational::zero(); p.slots()];
    for (k, &i) in section.iter().enumerate() {
        if !u[k].is_zero() {
            x[i] = &u[k] / &p.weights[i];
        }
    }
    x
}

/// Certify the block quotient of (J, S). With a representative cycle v, also a
/// sparsest representative of its class for the charged slots (sorted, distinct)
/// and the moves that reach it. Declines with the first failed structural
/// condition instead of guessing.
pub fn certify_block_quotient(
    j: &SparseMatrix,
    s: &SparseMatrix,
    p: &BlockPartition,
    representative: Option<&[BigRational]>,
    charged: &[usize],
    budget: &mut Budget,
) -> Result<BlockQuotientOutcome, LinearError> {
    validate(j, s, p, representative, charged, budget)?;
    let (n, b) = (j.columns(), p.count());
    let section = p.first_slots();
    let w = match structure(j, s, p, &section, budget)? {
        Ok(w) => w,
        Err(reason) => return Ok(BlockQuotientOutcome::NotApplicable(reason)),
    };
    let s_rank = certify_rank(s, false, budget)?;
    if s_rank.rank != n - b {
        return Ok(BlockQuotientOutcome::NotApplicable(format!(
            "the moves have rank {}, not the {} needed to span every difference inside the blocks",
            s_rank.rank,
            n - b
        )));
    }
    let w_rank = certify_kernel(&w, budget)?;
    let kernel = kernel_vectors(&w_rank);
    let free = w_rank
        .kernel
        .as_ref()
        .map(|k| k.free_columns.clone())
        .unwrap_or_default();
    let quotient = GapPart {
        representatives: kernel.iter().map(|u| lift(p, &section, u)).collect(),
        functionals: free
            .iter()
            .map(|&f| {
                (0..n)
                    .map(|i| {
                        if p.block_of[i] == f {
                            p.weights[i].clone()
                        } else {
                            BigRational::zero()
                        }
                    })
                    .collect()
            })
            .collect(),
    };
    let members = p.members();
    let mut is_charged = vec![false; n];
    for &c in charged {
        is_charged[c] = true;
    }
    let fixed_class = match representative {
        None => None,
        Some(v) => {
            let totals = p.totals(v);
            let is_zero_class = totals.iter().all(Zero::is_zero);
            let minimum = minimum(p, &members, &is_charged, totals);
            let rest: Vec<BigRational> = v
                .iter()
                .zip(&minimum.solution)
                .map(|(a, x)| a - x)
                .collect();
            let move_coefficients = match solve(s, &rest, budget)? {
                SolveCertificate::Solution(z) => z,
                SolveCertificate::Inconsistent(_) => {
                    return Err(LinearError::Rejected(
                        "the moves do not reach v − x although they span ker B".into(),
                    ))
                }
            };
            Some(FixedClass {
                minimum,
                move_coefficients,
                is_zero_class,
            })
        }
    };
    let gap = kernel.len();
    let nonzero_class = match gap {
        0 => NonzeroClass::NoNonzeroClass,
        1 => NonzeroClass::Optimal(minimum(p, &members, &is_charged, kernel[0].clone())),
        g => NonzeroClass::Open(format!(
            "the quotient has dimension {g}; one basis vector does not bound every nonzero class"
        )),
    };
    let certificate = BlockQuotientCertificate {
        section_indices: section,
        span_proof: SpanProof::Rank(s_rank),
        w_rank,
        quotient,
        fixed_class,
        nonzero_class,
    };
    check_block_quotient(j, s, p, representative, charged, &certificate, budget)?;
    Ok(BlockQuotientOutcome::Certified(Box::new(certificate)))
}

/// Replay a block-quotient certificate against J, S, the partition, the optional
/// representative and the charged slots, all supplied by the caller.
pub fn check_block_quotient(
    j: &SparseMatrix,
    s: &SparseMatrix,
    p: &BlockPartition,
    representative: Option<&[BigRational]>,
    charged: &[usize],
    c: &BlockQuotientCertificate,
    budget: &mut Budget,
) -> Result<BlockQuotientReplay, LinearError> {
    let reject = |why: String| Err(LinearError::Rejected(why));
    validate(j, s, p, representative, charged, budget)?;
    let (n, b) = (j.columns(), p.count());
    if c.section_indices != p.first_slots() {
        return reject("the section must use the first slot of each block".into());
    }
    let w = match structure(j, s, p, &c.section_indices, budget)? {
        Ok(w) => w,
        Err(reason) => return reject(reason),
    };
    let rank_s = match &c.span_proof {
        SpanProof::Rank(r) => check_rank(s, r, budget)?,
        SpanProof::AllDifferences(z) => {
            let mut is_section = vec![false; n];
            for &i in &c.section_indices {
                is_section[i] = true;
            }
            let others: Vec<usize> = (0..n).filter(|&i| !is_section[i]).collect();
            if z.len() != others.len() {
                return reject("one difference is needed for every non-section slot".into());
            }
            for (zi, &i) in z.iter().zip(&others) {
                budget.charge(s.nonzeros() as u64 + n as u64)?;
                if zi.len() != s.columns() {
                    return reject("a difference has the wrong number of move coefficients".into());
                }
                let sigma = c.section_indices[p.block_of[i]];
                let mut want = vec![BigRational::zero(); n];
                want[i] = BigRational::one();
                want[sigma] = -(&p.weights[i] / &p.weights[sigma]);
                if s.apply(zi) != want {
                    return reject(format!("the moves do not give the difference at slot {i}"));
                }
            }
            n - b
        }
    };
    if rank_s != n - b {
        return reject(format!(
            "the moves have rank {rank_s}, so they do not span the {} differences inside the blocks",
            n - b
        ));
    }
    let rank_w = check_rank(&w, &c.w_rank, budget)?;
    if b > 0 && c.w_rank.kernel.is_none() {
        return reject("the rank of W needs its complete kernel basis".into());
    }
    let kernel = kernel_vectors(&c.w_rank);
    let gap = b - rank_w;
    if kernel.len() != gap || c.quotient.representatives.len() != gap {
        return reject("the quotient needs one representative per kernel vector of W".into());
    }
    check_part(j, s, &c.quotient, &[], budget)?;
    let members = p.members();
    let mut is_charged = vec![false; n];
    for &ch in charged {
        is_charged[ch] = true;
    }
    let fixed = match (representative, &c.fixed_class) {
        (None, None) => None,
        (Some(v), Some(f)) => {
            let totals = p.totals(v);
            check_minimum(p, &members, &is_charged, &f.minimum, &totals)?;
            let zero = totals.iter().all(Zero::is_zero);
            if f.is_zero_class != zero {
                return reject("the zero-class flag is wrong".into());
            }
            if zero && f.minimum.solution.iter().any(|x| !x.is_zero()) {
                return reject("a zero class needs the zero representative".into());
            }
            budget.charge(s.nonzeros() as u64 + n as u64)?;
            let rest: Vec<BigRational> = v
                .iter()
                .zip(&f.minimum.solution)
                .map(|(a, x)| a - x)
                .collect();
            if f.move_coefficients.len() != s.columns() || s.apply(&f.move_coefficients) != rest {
                return reject("S z differs from v − x".into());
            }
            Some((f.minimum.objective, f.minimum.support, zero))
        }
        (None, Some(_)) => {
            return reject("a fixed class was claimed without a representative".into())
        }
        (Some(_), None) => {
            return reject("the fixed class of the representative is missing".into())
        }
    };
    let (nonzero_status, nonzero) = match (&c.nonzero_class, gap) {
        (NonzeroClass::NoNonzeroClass, 0) => ("no_nonzero_class", None),
        (NonzeroClass::Optimal(m), 1) => {
            if m.totals.len() != b || m.totals.iter().all(Zero::is_zero) {
                return reject("the nonzero class needs a nonzero kernel vector of W".into());
            }
            budget.charge(w.nonzeros() as u64 + 1)?;
            if w.apply(&m.totals).iter().any(|x| !x.is_zero()) {
                return reject("the nonzero-class vector is not in the kernel of W".into());
            }
            check_minimum(p, &members, &is_charged, m, &m.totals)?;
            ("optimal", Some((m.objective, m.support)))
        }
        (NonzeroClass::Open(_), g) if g >= 1 => ("open", None),
        _ => {
            return reject("the nonzero-class status does not match the quotient dimension".into())
        }
    };
    Ok(BlockQuotientReplay {
        rank_j: rank_w,
        rank_s,
        blocks: b,
        rank_w,
        gap,
        fixed,
        nonzero_status,
        nonzero,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use num_bigint::BigInt;

    fn q(n: i64) -> BigRational {
        BigRational::from_integer(BigInt::from(n))
    }

    fn dense(rows: &[&[i64]]) -> SparseMatrix {
        SparseMatrix::from_dense(
            &rows
                .iter()
                .map(|r| r.iter().map(|&x| q(x)).collect())
                .collect::<Vec<_>>(),
        )
        .unwrap()
    }

    fn vector(v: &[i64]) -> Vec<BigRational> {
        v.iter().map(|&x| q(x)).collect()
    }

    fn partition(block_of: &[usize], weights: &[i64]) -> BlockPartition {
        let count = block_of.iter().max().map_or(0, |m| m + 1);
        BlockPartition::new(count, block_of.to_vec(), vector(weights)).unwrap()
    }

    fn certified(o: BlockQuotientOutcome) -> BlockQuotientCertificate {
        match o {
            BlockQuotientOutcome::Certified(c) => *c,
            BlockQuotientOutcome::NotApplicable(r) => panic!("declined: {r}"),
        }
    }

    // The issue's first example: W = [1, -1], gap 1, both minima 2.
    fn example() -> (SparseMatrix, SparseMatrix, BlockPartition) {
        let j = dense(&[&[1, 1, -1, -1]]);
        let s = dense(&[&[1, 0], &[-1, 0], &[0, 1], &[0, -1]]);
        (j, s, partition(&[0, 0, 1, 1], &[1, 1, 1, 1]))
    }

    #[test]
    fn first_example_fixed_and_nonzero_classes() {
        let (j, s, p) = example();
        let mut budget = Budget::new(1 << 30);
        let v = vector(&[2, -1, 0, 1]);
        let all = [0, 1, 2, 3];
        let c = certified(certify_block_quotient(&j, &s, &p, Some(&v), &all, &mut budget).unwrap());
        let r = check_block_quotient(&j, &s, &p, Some(&v), &all, &c, &mut budget).unwrap();
        assert_eq!((r.rank_w, r.gap, r.rank_s), (1, 1, 2));
        assert_eq!(r.fixed, Some((2, 2, false)));
        assert_eq!((r.nonzero_status, r.nonzero), ("optimal", Some((2, 2))));
        let f = c.fixed_class.as_ref().unwrap();
        assert_eq!(f.minimum.totals, vector(&[1, 1]));
        assert_eq!(f.minimum.solution, vector(&[1, 0, 1, 0]));
        assert_eq!(f.move_coefficients, vector(&[1, -1]));
        // Charges [0, 1, 2]: the free slot 3 serves block 1.
        let c = certified(
            certify_block_quotient(&j, &s, &p, Some(&v), &[0, 1, 2], &mut budget).unwrap(),
        );
        let f = c.fixed_class.unwrap();
        assert_eq!(f.minimum.solution, vector(&[1, 0, 0, 1]));
        assert_eq!((f.minimum.objective, f.minimum.support), (1, 2));
        // No charges: the charged minimum is zero.
        let c = certified(certify_block_quotient(&j, &s, &p, Some(&v), &[], &mut budget).unwrap());
        assert_eq!(c.fixed_class.unwrap().minimum.objective, 0);
        // A zero class has minimum zero; the nonzero-class minimum stays two.
        let zero = vector(&[1, -1, 0, 0]);
        let c =
            certified(certify_block_quotient(&j, &s, &p, Some(&zero), &all, &mut budget).unwrap());
        let r = check_block_quotient(&j, &s, &p, Some(&zero), &all, &c, &mut budget).unwrap();
        assert_eq!(r.fixed, Some((0, 0, true)));
        assert_eq!(r.nonzero, Some((2, 2)));
    }

    #[test]
    fn zero_boundary_gives_gap_two_and_an_open_optimum() {
        let (_, s, p) = example();
        let j = SparseMatrix::new(1, 4, vec![]).unwrap();
        let mut budget = Budget::new(1 << 30);
        let v = vector(&[2, -1, 0, 1]);
        let c = certified(
            certify_block_quotient(&j, &s, &p, Some(&v), &[0, 1, 2, 3], &mut budget).unwrap(),
        );
        let r = check_block_quotient(&j, &s, &p, Some(&v), &[0, 1, 2, 3], &c, &mut budget).unwrap();
        assert_eq!(
            (r.gap, r.nonzero_status, r.fixed),
            (2, "open", Some((2, 2, false)))
        );
        let mut forged = c.clone();
        forged.nonzero_class = NonzeroClass::Optimal(c.fixed_class.unwrap().minimum);
        assert!(
            check_block_quotient(&j, &s, &p, Some(&v), &[0, 1, 2, 3], &forged, &mut budget)
                .is_err()
        );
    }

    #[test]
    fn signed_weights() {
        let j = dense(&[&[1, -2, -1, -1]]);
        let s = dense(&[&[2, 0], &[1, 0], &[0, 1], &[0, -1]]);
        let p = partition(&[0, 0, 1, 1], &[1, -2, 1, 1]);
        let v = vector(&[3, 1, 1, 0]);
        let mut budget = Budget::new(1 << 30);
        let c = certified(
            certify_block_quotient(&j, &s, &p, Some(&v), &[0, 1, 2, 3], &mut budget).unwrap(),
        );
        let f = c.fixed_class.as_ref().unwrap();
        assert_eq!(f.minimum.totals, vector(&[1, 1]));
        assert_eq!(f.minimum.objective, 2);
    }

    #[test]
    fn incomplete_or_dependent_moves_are_declined() {
        let (j, s, p) = example();
        let mut budget = Budget::new(1 << 30);
        let one = s.select_columns(&[0]).unwrap();
        let twice = dense(&[&[1, 2], &[-1, -2], &[0, 0], &[0, 0]]);
        for moves in [one, twice] {
            match certify_block_quotient(&j, &moves, &p, None, &[0, 1, 2, 3], &mut budget).unwrap()
            {
                BlockQuotientOutcome::NotApplicable(r) => assert!(r.contains("rank"), "{r}"),
                other => panic!("{other:?}"),
            }
        }
        // A zero column of J grouped with a nonzero one.
        let j = dense(&[&[1, 0, -1, -1]]);
        let s = dense(&[&[0, 0], &[0, 0], &[0, 1], &[0, -1]]);
        match certify_block_quotient(&j, &s, &p, None, &[], &mut budget).unwrap() {
            BlockQuotientOutcome::NotApplicable(r) => assert!(r.contains("column 1"), "{r}"),
            other => panic!("{other:?}"),
        }
    }

    #[test]
    fn mutations_are_rejected() {
        let (j, s, p) = example();
        let v = vector(&[2, -1, 0, 1]);
        let all = [0, 1, 2, 3];
        let mut budget = Budget::new(1 << 30);
        let c = certified(certify_block_quotient(&j, &s, &p, Some(&v), &all, &mut budget).unwrap());
        type Mutation = Box<dyn Fn(&mut BlockQuotientCertificate)>;
        let mutants: Vec<Mutation> = vec![
            Box::new(|c| c.section_indices[1] = 0),
            // Another valid anchor gives the same W here, but the section is canonical.
            Box::new(|c| c.section_indices = vec![1, 3]),
            Box::new(|c| {
                if let Some(f) = &mut c.fixed_class {
                    f.minimum.objective = 1;
                    f.minimum.lower_bound = 1;
                }
            }),
            Box::new(|c| {
                if let Some(f) = &mut c.fixed_class {
                    f.move_coefficients[0] = q(2);
                }
            }),
            Box::new(|c| {
                if let Some(f) = &mut c.fixed_class {
                    f.minimum.solution = vector(&[0, 1, 1, 0]);
                }
            }),
            Box::new(|c| c.quotient.functionals[0][0] = q(2)),
            Box::new(|c| c.fixed_class = None),
            Box::new(|c| c.nonzero_class = NonzeroClass::NoNonzeroClass),
            Box::new(|c| {
                if let NonzeroClass::Optimal(m) = &mut c.nonzero_class {
                    m.forced_charged_blocks.clear();
                    m.lower_bound = 0;
                }
            }),
            Box::new(|c| c.span_proof = SpanProof::AllDifferences(vec![vector(&[1, 0])])),
        ];
        for (k, mutate) in mutants.iter().enumerate() {
            let mut bad = c.clone();
            mutate(&mut bad);
            assert!(
                check_block_quotient(&j, &s, &p, Some(&v), &all, &bad, &mut budget).is_err(),
                "mutant {k}"
            );
        }
        // The certificate does not transfer to other inputs.
        let other = vector(&[2, -1, 1, 0]);
        assert!(check_block_quotient(&j, &s, &p, Some(&other), &all, &c, &mut budget).is_err());
        assert!(check_block_quotient(&j, &s, &p, Some(&v), &[0, 1], &c, &mut budget).is_err());
        let weights = partition(&[0, 0, 1, 1], &[1, 1, 1, -1]);
        assert!(check_block_quotient(&j, &s, &weights, Some(&v), &all, &c, &mut budget).is_err());
    }

    #[test]
    fn explicit_differences_prove_the_span() {
        let (j, s, p) = example();
        let mut budget = Budget::new(1 << 30);
        let mut c = certified(
            certify_block_quotient(&j, &s, &p, None, &[0, 1, 2, 3], &mut budget).unwrap(),
        );
        // e1 - e0 = -S[:,0] and e3 - e2 = -S[:,1].
        c.span_proof = SpanProof::AllDifferences(vec![vector(&[-1, 0]), vector(&[0, -1])]);
        let r = check_block_quotient(&j, &s, &p, None, &[0, 1, 2, 3], &c, &mut budget).unwrap();
        assert_eq!(r.rank_s, 2);
        c.span_proof = SpanProof::AllDifferences(vec![vector(&[1, 0]), vector(&[0, -1])]);
        assert!(check_block_quotient(&j, &s, &p, None, &[0, 1, 2, 3], &c, &mut budget).is_err());
    }

    #[test]
    fn invalid_inputs_and_empty_shapes() {
        assert!(BlockPartition::new(2, vec![0, 0], vector(&[1, 1])).is_err());
        assert!(BlockPartition::new(1, vec![0, 1], vector(&[1, 1])).is_err());
        assert!(BlockPartition::new(1, vec![0], vector(&[0])).is_err());
        assert!(BlockPartition::new(1, vec![], vec![]).is_err());
        assert!(BlockPartition::new(usize::MAX, vec![0], vector(&[1])).is_err());
        let (j, s, p) = example();
        let mut budget = Budget::new(1 << 30);
        let noncycle = vector(&[1, 0, 0, 0]);
        assert!(certify_block_quotient(&j, &s, &p, Some(&noncycle), &[], &mut budget).is_err());
        assert!(certify_block_quotient(&j, &s, &p, None, &[1, 0], &mut budget).is_err());
        let empty = BlockPartition::new(0, vec![], vec![]).unwrap();
        let j0 = SparseMatrix::new(2, 0, vec![]).unwrap();
        let s0 = SparseMatrix::new(0, 0, vec![]).unwrap();
        let c = certified(
            certify_block_quotient(&j0, &s0, &empty, Some(&[]), &[], &mut budget).unwrap(),
        );
        let r = check_block_quotient(&j0, &s0, &empty, Some(&[]), &[], &c, &mut budget).unwrap();
        assert_eq!(
            (r.gap, r.nonzero_status, r.fixed),
            (0, "no_nonzero_class", Some((0, 0, true)))
        );
        // A tight budget refuses instead of answering.
        let mut tight = Budget::new(10);
        assert!(matches!(
            certify_block_quotient(&j, &s, &p, None, &[], &mut tight),
            Err(LinearError::WorkLimit)
        ));
    }

    #[test]
    fn agrees_with_the_uncompressed_gap() {
        // Seeded differential against certify_gap on random block systems.
        let mut seed: u64 = 52;
        let mut next = |m: u64| {
            seed = seed
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            (seed >> 33) % m
        };
        for _ in 0..60 {
            let blocks = 1 + next(4) as usize;
            let sizes: Vec<usize> = (0..blocks).map(|_| 1 + next(3) as usize).collect();
            let block_of: Vec<usize> = sizes
                .iter()
                .enumerate()
                .flat_map(|(k, &n)| vec![k; n])
                .collect();
            let weights: Vec<i64> = block_of
                .iter()
                .map(|_| [1, -1, 2, 3][next(4) as usize])
                .collect();
            let p = partition(&block_of, &weights);
            let rows = 1 + next(3) as usize;
            let wd: Vec<Vec<i64>> = (0..rows)
                .map(|_| (0..blocks).map(|_| next(5) as i64 - 2).collect())
                .collect();
            let n = block_of.len();
            let j: Vec<Vec<i64>> = wd
                .iter()
                .map(|r| (0..n).map(|i| r[block_of[i]] * weights[i]).collect())
                .collect();
            // Moves: the differences inside each block, in a random order and scale.
            let first = p.first_slots();
            let mut moves: Vec<Vec<i64>> = Vec::new();
            for i in 0..n {
                let sigma = first[block_of[i]];
                if i != sigma {
                    let mut col = vec![0; n];
                    col[i] = weights[sigma];
                    col[sigma] = -weights[i];
                    moves.push(col);
                }
            }
            let jm = dense(&j.iter().map(Vec::as_slice).collect::<Vec<_>>());
            let sm = SparseMatrix::from_columns(
                n,
                &moves
                    .iter()
                    .map(|c| c.iter().map(|&x| q(x)).collect())
                    .collect::<Vec<_>>(),
            )
            .unwrap();
            let mut budget = Budget::new(1 << 32);
            let c =
                certified(certify_block_quotient(&jm, &sm, &p, None, &[], &mut budget).unwrap());
            let r = check_block_quotient(&jm, &sm, &p, None, &[], &c, &mut budget).unwrap();
            let g = super::super::certify_gap(&jm, &sm, None, &mut budget).unwrap();
            assert_eq!(r.gap, g.gap);
        }
    }
}
