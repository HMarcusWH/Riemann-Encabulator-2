use crate::wide::{Rational128 as Q, WideError};

pub(crate) fn coalesce<T: Copy>(
    atoms: &[T],
    out: &mut [T],
    fields: impl Fn(&T) -> (Q, Q),
    atom: impl Fn(Q, Q) -> T,
    keep_zero: bool,
) -> Result<usize, WideError> {
    out.copy_from_slice(atoms);
    out.sort_unstable_by_key(&fields);
    let mut start = 0;
    let mut written = 0;
    while start < out.len() {
        let coordinate = fields(&out[start]).0;
        let count = out[start..]
            .iter()
            .take_while(|entry| fields(entry).0 == coordinate)
            .count();
        let end = start + count;
        let mut group = &out[start..end];
        let mut mass = Q::ZERO;
        // The two ends give opposite signs whenever the group still has
        // both. Cancel large terms before taking additional same-sign sums.
        while let Some((first, rest)) = group.split_first() {
            let (entry, remaining) = if mass < Q::ZERO {
                let last = group.len() - 1;
                (&group[last], &group[..last])
            } else {
                (first, rest)
            };
            mass = mass.checked_add(fields(entry).1)?;
            group = remaining;
        }
        if keep_zero || mass != Q::ZERO {
            out[written] = atom(coordinate, mass);
            written += 1;
        }
        start = end;
    }
    Ok(written)
}
