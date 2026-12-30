//! Standalone measurement consumer only. The distributed crates and timed
//! executables do not link this observer. It counts requested bytes, not RSS.
use num_bigint::BigInt as Z;
use riemann_encabulator_arbitrary_precision::secant::{action, review};
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};

#[global_allocator]
static COUNTING: Observer = Observer;
static ALLOCS: AtomicUsize = AtomicUsize::new(0);
static REALLOCS: AtomicUsize = AtomicUsize::new(0);
static BYTES: AtomicUsize = AtomicUsize::new(0);
static LARGEST: AtomicUsize = AtomicUsize::new(0);
static LIVE: AtomicUsize = AtomicUsize::new(0);
static PEAK: AtomicUsize = AtomicUsize::new(0);

struct Observer;

fn observe(new: usize, old: usize) {
    BYTES.fetch_add(new, Relaxed);
    LARGEST.fetch_max(new, Relaxed);
    let delta = new.wrapping_sub(old);
    let total = LIVE.fetch_add(delta, Relaxed).wrapping_add(delta);
    PEAK.fetch_max(total, Relaxed);
}

// SAFETY: this observer delegates the original pointers, layouts and sizes
// directly to System. It never dereferences caller memory. It neither allocates
// nor panics while updating statistics and leaves the old size live on failure.
unsafe impl GlobalAlloc for Observer {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        // SAFETY: the caller provided a non-zero valid layout.
        let ptr = unsafe { System.alloc(layout) };
        if !ptr.is_null() {
            ALLOCS.fetch_add(1, Relaxed);
            observe(layout.size(), 0);
        }
        ptr
    }

    unsafe fn alloc_zeroed(&self, layout: Layout) -> *mut u8 {
        // SAFETY: the same contract applies to the zeroed allocation.
        let ptr = unsafe { System.alloc_zeroed(layout) };
        if !ptr.is_null() {
            ALLOCS.fetch_add(1, Relaxed);
            observe(layout.size(), 0);
        }
        ptr
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        // SAFETY: this is the unchanged block from the system allocator.
        unsafe { System.dealloc(ptr, layout) };
        LIVE.fetch_sub(layout.size(), Relaxed);
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new: usize) -> *mut u8 {
        // SAFETY: forward the same block, its original layout and requested size.
        let ptr = unsafe { System.realloc(ptr, layout, new) };
        if !ptr.is_null() {
            REALLOCS.fetch_add(1, Relaxed);
            observe(new, layout.size());
        }
        ptr
    }
}

fn main() {
    // One foreground thread. Print the result only after reading every counter.
    for n in [257i64, 1025, 4097, 34423] {
        let xs = -(n / 2)..=n / 2;
        let v: Vec<_> = xs
            .clone()
            .map(|i| Z::from((37 * i * i + 17 * i + 1).rem_euclid(101) - 50))
            .collect();
        let d: Vec<_> = xs.clone().map(|i| Z::from(3 * i * i + 4)).collect();
        let p: Vec<_> = xs.clone().map(|i| Z::from(i.pow(3) + 3 * i)).collect();
        let initial = LIVE.load(Relaxed);
        for counter in [&ALLOCS, &REALLOCS, &LARGEST, &BYTES] {
            counter.store(0, Relaxed);
        }
        PEAK.store(initial, Relaxed);
        let r = action(&d, &p, &v, 128, 65536, 1_000_000_000).unwrap();
        let counts = [&ALLOCS, &REALLOCS, &BYTES, &LARGEST, &PEAK, &LIVE].map(|x| x.load(Relaxed));
        let [allocs, reallocs, requested, largest, peak, end] = counts;
        let bytes = peak.checked_sub(initial).unwrap();
        let output = end.checked_sub(initial).unwrap();
        assert!(bytes >= output && output > 0 && largest <= bytes && requested >= bytes);
        assert!(bytes < n as usize * 8192);
        review(&d, &p, &v, 128, 65536, 1_000_000_000, &r).unwrap();
        let power = |j| xs.clone().zip(&v).map(|(i, x)| i.pow(j) * x).sum::<Z>();
        let (a, b, c) = (power(0), power(1), power(2));
        for (j, i) in xs.enumerate() {
            let exact = (i * i + 3) * &a + i * &b + &c + &v[j];
            let diff = &r.center[j] - (exact << 128usize);
            assert!(diff <= r.radius[j] && -diff <= r.radius[j]);
        }
        println!(
            "{n} {allocs} {reallocs} {requested} {largest} {bytes} {output} {}",
            r.work
        );
    }
}
