//! Matrix storage comparators sharing the same fixed-width arithmetic and pivots.

use std::mem::{size_of, size_of_val};

use super::bareiss::Cells;
use super::integer::{Int, Word, MAX_WORDS};

#[derive(Default)]
pub struct StorageUse {
    pub reserved_bytes: usize,
    pub peak_payload_bytes: usize,
    pub moved_payload_words: usize,
}

pub struct Fixed<'a> {
    columns: usize,
    values: &'a mut [Int],
    live: usize,
    peak: usize,
}

impl<'a> Fixed<'a> {
    pub fn new(columns: usize, values: &'a mut [Int]) -> Self {
        let live = values.iter().map(|value| value.magnitude().len()).sum();
        Self {
            columns,
            values,
            live,
            peak: live,
        }
    }

    pub fn usage(&self) -> StorageUse {
        StorageUse {
            reserved_bytes: size_of_val(self.values),
            peak_payload_bytes: self.peak * size_of::<Word>(),
            moved_payload_words: 0,
        }
    }
}

impl Cells for Fixed<'_> {
    fn get(&self, row: usize, col: usize) -> Int {
        self.values[row * self.columns + col].clone()
    }

    fn set(&mut self, row: usize, col: usize, value: Int) -> Result<(), String> {
        let slot = &mut self.values[row * self.columns + col];
        self.live = self.live - slot.magnitude().len() + value.magnitude().len();
        self.peak = self.peak.max(self.live);
        *slot = value;
        Ok(())
    }
}

#[derive(Clone, Copy, Default)]
pub struct Descriptor {
    offset: usize,
    len: usize,
    negative: bool,
}

#[derive(Clone, Copy)]
pub enum Layout {
    Strided(usize),
    Packed,
}

pub struct Slab<'a> {
    columns: usize,
    layout: Layout,
    table: &'a mut [Descriptor],
    words: &'a mut [Word],
    live: usize,
    peak: usize,
    moved: usize,
}

impl<'a> Slab<'a> {
    pub fn new(
        rows: usize,
        columns: usize,
        layout: Layout,
        table: &'a mut [Descriptor],
        words: &'a mut [Word],
    ) -> Result<Self, String> {
        let count = rows.checked_mul(columns).ok_or("cell count overflow")?;
        if count != table.len() {
            return Err("descriptor count does not match the matrix".into());
        }
        if let Layout::Strided(stride) = layout {
            if !(1..=MAX_WORDS).contains(&stride) || count.checked_mul(stride) != Some(words.len())
            {
                return Err("invalid strided storage dimensions".into());
            }
        }
        for (index, descriptor) in table.iter_mut().enumerate() {
            *descriptor = Descriptor {
                offset: match layout {
                    Layout::Strided(stride) => index * stride,
                    Layout::Packed => 0,
                },
                ..Descriptor::default()
            };
        }
        Ok(Self {
            columns,
            layout,
            table,
            words,
            live: 0,
            peak: 0,
            moved: 0,
        })
    }

    pub fn usage(&self) -> StorageUse {
        StorageUse {
            reserved_bytes: size_of_val(self.table) + size_of_val(self.words),
            peak_payload_bytes: self.peak * size_of::<Word>(),
            moved_payload_words: self.moved,
        }
    }
}

impl Cells for Slab<'_> {
    fn get(&self, row: usize, col: usize) -> Int {
        let descriptor = self.table[row * self.columns + col];
        let words = &self.words[descriptor.offset..descriptor.offset + descriptor.len];
        // The private descriptor is created only from the magnitude of an Int.
        Int::from_magnitude(words, descriptor.negative).expect("valid cell descriptor")
    }

    fn set(&mut self, row: usize, col: usize, value: Int) -> Result<(), String> {
        let index = row * self.columns + col;
        let old = self.table[index];
        let words = value.magnitude();
        let live = self.live - old.len + words.len();
        let new_end = old.offset + words.len();
        match self.layout {
            Layout::Strided(stride) if words.len() > stride => {
                return Err(format!(
                    "cell storage needs {} limbs, cap is {stride}",
                    words.len()
                ));
            }
            Layout::Strided(_) => {}
            Layout::Packed if live > self.words.len() => {
                return Err(format!(
                    "packed storage needs {live} limbs, cap is {}",
                    self.words.len()
                ));
            }
            Layout::Packed if old.len != words.len() => {
                let old_end = old.offset + old.len;
                let moved = self.live - old_end;
                let cumulative = self
                    .moved
                    .checked_add(moved)
                    .ok_or("copy counter overflow")?;
                self.words.copy_within(old_end..self.live, new_end);
                for descriptor in &mut self.table[index + 1..] {
                    descriptor.offset = descriptor.offset - old_end + new_end;
                }
                self.moved = cumulative;
            }
            Layout::Packed => {}
        }
        self.words[old.offset..new_end].copy_from_slice(words);
        self.table[index] = Descriptor {
            offset: old.offset,
            len: words.len(),
            negative: value.is_negative(),
        };
        self.live = live;
        self.peak = self.peak.max(live);
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn packed_growth_and_shrink_preserve_neighbors_and_failed_write() {
        let mut table = [Descriptor::default(); 4];
        let mut words = [0; 4];
        let mut slab = Slab::new(1, 4, Layout::Packed, &mut table, &mut words).unwrap();
        let one = Int::one();
        let wide = Int::from_magnitude(&[3, 5], true).unwrap();
        slab.set(0, 3, one.clone()).unwrap();
        slab.set(0, 0, wide.clone()).unwrap();
        assert_eq!(slab.get(0, 3), one);
        slab.set(0, 2, one.clone()).unwrap();
        assert!(slab.set(0, 1, wide.clone()).is_err());
        assert_eq!(slab.get(0, 1), Int::zero());
        assert_eq!(slab.get(0, 0), wide);
        slab.set(0, 0, Int::zero()).unwrap();
        slab.set(0, 1, wide.clone()).unwrap();
        assert_eq!(slab.get(0, 1), wide);
        assert_eq!(slab.get(0, 2), one);
        assert_eq!(slab.get(0, 3), one);
    }

    #[test]
    fn strided_limits_are_per_cell() {
        let mut table = [Descriptor::default(); 2];
        let mut words = [0; 2];
        let mut slab = Slab::new(1, 2, Layout::Strided(1), &mut table, &mut words).unwrap();
        let one = Int::one();
        slab.set(0, 1, one.clone()).unwrap();
        let wide = Int::from_magnitude(&[0, 1], false).unwrap();
        assert!(slab.set(0, 1, wide).is_err());
        assert_eq!(slab.get(0, 1), one);
    }
}
