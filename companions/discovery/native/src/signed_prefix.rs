//! Optional finite-source adapter. No change to the line-oriented solve protocol.
//! Count one sieve-cell access per update (bounded by two harmonic sums),
//! plus one scan and both ordered endpoint streams. The host hashes stdout.
use encabulator::mobius::mobius_sieve_into;
use std::io::{self, Write};

const MAX_H: usize = 4096;

fn invalid(detail: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidInput, detail)
}

fn upper(k: usize) -> usize {
    // All products below fit u32 once H is admitted.
    (9 * k * k - 1) / 8
}

fn build(h: usize, work_cap: u64, byte_cap: u64) -> io::Result<(Vec<i64>, usize, u64, u64)> {
    if !(4..=MAX_H).contains(&h) || !h.is_power_of_two() {
        return Err(invalid("expected a power of two in 4..=4096"));
    }
    let end = upper(h - 1);
    let bytes = end as u64 + (h * std::mem::size_of::<i64>()) as u64;
    let work = (4 + 2 * u64::from(end.ilog2())) * end as u64 + 2 * h as u64;
    if work > work_cap || bytes > byte_cap {
        return Err(invalid("source budget exceeded"));
    }
    let mut mu = vec![0i8; end];
    mobius_sieve_into(&mut mu);
    let mut cells = vec![0i64; h];
    let (mut lo, mut hi, mut sum) = (1, 1, 0i64);
    for (index, value) in mu.iter().enumerate() {
        let v = index + 1;
        sum += i64::from(*value);
        // Both sequences are strictly increasing. Empty cells cancel at one event.
        if lo < h && v == lo * lo {
            cells[lo] -= sum;
            lo += 1;
        }
        if hi < h && v == upper(hi) {
            cells[hi] += sum;
            hi += 1;
        }
    }
    if (lo, hi) != (h, h) {
        return Err(invalid("incomplete cell sweep"));
    }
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
    #[test]
    fn exact_endpoints_and_budgets() {
        let (cells, end, cost, size) = build(128, u64::MAX, u64::MAX).unwrap();
        let mut mu = vec![0i8; end];
        mobius_sieve_into(&mut mu);
        for (k, cell) in cells.iter().enumerate().skip(1) {
            let direct: i64 = mu[k * k..upper(k)].iter().map(|x| i64::from(*x)).sum();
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
