//! Budgeted adapter for the public signed-prefix implementation.
use combinatorics::mobius::SignedPrefixPlan;
use std::io::{self, Write};

fn invalid(detail: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidInput, detail)
}

fn build(h: usize, work_cap: u64, byte_cap: u64) -> io::Result<(Vec<i64>, usize, u64, u64)> {
    let plan = SignedPrefixPlan::new(h, 9, 8)
        .map_err(|_| invalid("expected a power of two in 4..=4096"))?;
    let (end, work, bytes) = (plan.sieve_len(), plan.work_bound(), plan.payload_bytes());
    if work > work_cap || bytes > byte_cap {
        return Err(invalid("source budget exceeded"));
    }
    let mut mu = vec![0i8; end];
    let mut cells = vec![0i64; h];
    plan.fill(&mut mu, &mut cells)
        .map_err(|_| invalid("invalid cell buffers"))?;
    Ok((cells, end, work, bytes))
}

pub(super) fn run(args: &[String], mut out: impl Write) -> io::Result<()> {
    let [height, work, bytes] = args else {
        return Err(invalid("usage: --signed-prefix-v1 H WORK_CAP BYTE_CAP"));
    };
    let (cells, end, charged, storage) = build(
        height.parse().map_err(|_| invalid("invalid H"))?,
        work.parse().map_err(|_| invalid("invalid work cap"))?,
        bytes.parse().map_err(|_| invalid("invalid storage cap"))?,
    )?;
    writeln!(
        out,
        "{{\"cells\":{cells:?},\"endpoint\":{end},\"payloadBytes\":{storage},\"workBound\":{charged}}}"
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use encabulator::mobius::mobius_sieve_into;
    #[test]
    fn exact_endpoints_and_budgets() {
        let (cells, end, cost, size) = build(128, u64::MAX, u64::MAX).unwrap();
        let mut mu = vec![0i8; end];
        mobius_sieve_into(&mut mu);
        for (k, cell) in cells.iter().enumerate().skip(1) {
            let direct: i64 = mu[k * k..(9 * k * k - 1) / 8]
                .iter()
                .map(|x| i64::from(*x))
                .sum();
            assert_eq!(direct, *cell);
        }
        assert!(build(128, cost, size).is_ok());
        assert!(build(128, cost - 1, size).is_err());
        assert!(build(128, cost, size - 1).is_err());
        for h in [0, 3, 5, 8192, usize::MAX] {
            assert!(build(h, u64::MAX, u64::MAX).is_err());
        }
    }
}
