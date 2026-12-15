use riemann_encabulator_accumulation::{support, Memory};
use riemann_encabulator_theorems::{
    conjecture, conjecture_on_support, verify, verify_minimal, Error,
};
use std::io::{self, BufRead};
use std::time::Instant;
type Mat = Vec<Vec<i128>>;
struct Model {
    a: Mat,
    row: Vec<i128>,
    x: Vec<i128>,
    obs: Vec<i128>,
}

fn number(it: &mut std::str::SplitWhitespace) -> i128 {
    it.next().unwrap().parse().unwrap()
}
fn read(it: &mut std::str::SplitWhitespace) -> Model {
    let n = number(it) as usize;
    let mut take = |len: usize| -> Vec<i128> { (0..len).map(|_| number(it)).collect() };
    let a = (0..n).map(|_| take(n)).collect();
    let row = take(n);
    let x = take(n);
    let obs = take(2 * n);
    Model { a, row, x, obs }
}
impl Model {
    fn check(&self, p: &[i128]) -> Result<bool, Error> {
        verify_minimal(&self.a, &self.row, &self.x, p)
    }
}
// Diagnostic comparator built around the packaged support fitter. No law in memory.
// Assume at most three non-leading coefficients. Try every eligible such support.
fn sparse(m: &Model, short: usize, degree: Option<usize>) -> Result<(String, Vec<i128>), Error> {
    for d in 1..short {
        if degree.is_some_and(|known| known != d) {
            continue;
        }
        for mask in 1u32..(1u32 << d) {
            let count = mask.count_ones() as usize;
            if count > 3 || d + count > short {
                continue;
            }
            let mut powers = (0..d)
                .filter(|i| (mask & (1u32 << i)) != 0)
                .collect::<Vec<_>>();
            powers.push(d);
            if let Some(p) = conjecture_on_support(&m.obs[..short], &powers)? {
                if m.check(&p)? {
                    return Ok(("proved".into(), p));
                }
            }
        }
    }
    Ok(("unresolved".into(), vec![]))
}

// Generate a longer prefix via the supplied orbit. The fitted recurrence
// itself receives no side-information. All costs are included in these arms.
fn extend(m: &Model, short: usize, total: usize) -> Vec<i128> {
    let mut x = m.x.clone();
    let mut y = m.obs[..short].to_vec();
    let mut next = vec![0; x.len()];
    for j in 1..total {
        for (row, v) in m.a.iter().zip(next.iter_mut()) {
            *v = row.iter().zip(&x).map(|(a, b)| a * b).sum()
        }
        std::mem::swap(&mut x, &mut next);
        if j >= short {
            y.push(m.row.iter().zip(&x).map(|(a, b)| a * b).sum())
        }
    }
    y
}
fn det(m: [[i128; 3]; 3]) -> i128 {
    let [[a, b, c], [d, e, f], [g, h, i]] = m;
    a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
}
// Ordinary sparse Hankel equations. Exactly three free coefficients.
fn projected(y: &[i128], powers: &[usize]) -> Option<Vec<i128>> {
    assert_eq!(powers.len(), 4);
    let d = powers[3];
    assert_eq!(y.len(), d + 3);
    let a = std::array::from_fn(|i| std::array::from_fn(|j| y[i + powers[j]]));
    let denominator = det(a);
    if denominator == 0 {
        return None;
    }
    let mut law = vec![0; d + 1];
    law[d] = 1;
    for col in 0..3 {
        let mut b = a;
        for i in 0..3 {
            b[i][col] = -y[i + d];
        }
        let num = det(b);
        if num % denominator != 0 {
            return None;
        }
        law[powers[col]] = num / denominator;
    }
    Some(law)
}
fn run(m: &Model, saved: &[i128], short: usize, arm: usize) -> Result<(String, Vec<i128>), Error> {
    let d = saved.len() - 1;
    let n = m.x.len();
    let y = &m.obs[..short];
    let law = match arm {
        0 => conjecture(y, n)?,
        1 => conjecture_on_support(y, &support(saved).unwrap())?,
        2 => projected(y, &support(saved).unwrap()),
        3 => return sparse(m, short, Some(d)),
        4 => conjecture(&m.obs, n)?,
        5 => conjecture(&extend(m, short, 2 * n), n)?,
        6 => {
            if let Some(p) = conjecture(&extend(m, short, 2 * d), n)? {
                if m.check(&p)? {
                    return Ok(("proved".into(), p));
                }
            }
            conjecture(&extend(m, short, 2 * n), n)?
        }
        7 => {
            if let Some(p) = conjecture_on_support(y, &support(saved).unwrap())? {
                if m.check(&p)? {
                    return Ok(("proved".into(), p));
                }
            }
            conjecture(&extend(m, short, 2 * n), n)?
        }
        _ => unreachable!(),
    };
    let Some(p) = law else {
        return Ok(("no_fit".into(), vec![]));
    };
    let status = if m.check(&p)? {
        "proved"
    } else if verify(&m.a, &m.row, &m.x, &p)? {
        "nonminimal"
    } else {
        "false"
    };
    Ok((status.into(), p))
}
fn txt(p: &[i128]) -> String {
    p.iter()
        .map(|n| n.to_string())
        .collect::<Vec<_>>()
        .join(":")
}
fn main() {
    for line in io::stdin().lock().lines() {
        let s = line.unwrap();
        let mut it = s.split_whitespace();
        let source = read(&mut it);
        let start = Instant::now();
        let taps = conjecture(&source.obs, source.x.len()).unwrap().unwrap();
        let valid = |id: &str, law: &[i128]| id == "tiling" && source.check(law) == Ok(true);
        let mut mem = Memory::new();
        assert!(mem.admit("tiling", &taps, valid).unwrap());
        let snapshot = mem.to_bytes();
        let restored = Memory::from_bytes(&snapshot, valid).unwrap();
        let saved = restored.get("tiling").unwrap();
        let short = saved.len() - 1 + support(saved).unwrap().len() - 1;
        let training_ns = start.elapsed().as_nanos();
        let targets = (0..4).map(|_| read(&mut it)).collect::<Vec<_>>();
        assert!(it.next().is_none());
        for (idx, m) in targets.iter().enumerate() {
            assert_eq!(extend(m, short, 2 * m.x.len()), m.obs);
            let mut samples = [const { Vec::new() }; 8];
            let mut answers = [const { String::new() }; 8];
            for k in 0..17 {
                for i in 0..8 {
                    let arm = (idx + i + k) % 8;
                    let t = Instant::now();
                    let answer = run(m, saved, short, arm);
                    let elapsed = t.elapsed().as_nanos();
                    if k > 0 {
                        samples[arm].push(elapsed)
                    }
                    let v = match answer {
                        Ok((status, p)) => format!(
                            "{} {}",
                            status,
                            if p.is_empty() {
                                "-".to_string()
                            } else {
                                txt(&p)
                            }
                        ),
                        Err(e) => format!("{:?} -", e),
                    };
                    if k > 0 {
                        assert_eq!(answers[arm], v)
                    }
                    answers[arm] = v;
                }
            }
            print!(
                "{} {} {} {}",
                txt(saved),
                snapshot.len(),
                short,
                training_ns
            );
            for (i, s) in samples.iter().enumerate() {
                print!(
                    " {} {}",
                    answers[i],
                    s.iter()
                        .map(|n| n.to_string())
                        .collect::<Vec<_>>()
                        .join(":")
                );
            }
            println!();
        }
    }
}
