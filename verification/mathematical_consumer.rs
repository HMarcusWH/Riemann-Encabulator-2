// Compiled against local crates, staged archives and the registry smoke consumer.
// cases() is supplied from the frozen bank by replay_mathematical_companions.py.
use riemann_encabulator_accumulation::{convolve, filter, support, Memory};
use riemann_encabulator_discovery::{discover, samples};
use riemann_encabulator_theorems::{conjecture, conjecture_on_support, verify_minimal};

struct Case {
    id: &'static str,
    matrix: Vec<Vec<i128>>,
    output: Vec<i128>,
    initial: Vec<i128>,
    train: Vec<i128>,
    reference: Vec<i128>,
}

impl Case {
    fn new(
        id: &'static str,
        matrix: Vec<Vec<i128>>,
        output: Vec<i128>,
        initial: Vec<i128>,
        train: Vec<i128>,
        reference: Vec<i128>,
    ) -> Self {
        let generated = samples(&matrix, &output, &initial, train.len()).unwrap();
        assert_eq!(generated, train);
        Self {
            id,
            matrix,
            output,
            initial,
            train,
            reference,
        }
    }

    fn accepts(&self, law: &[i128]) -> bool {
        verify_minimal(&self.matrix, &self.output, &self.initial, law).unwrap_or(false)
    }
}

pub fn replay() {
    let [g7, g8, held] = cases();
    let check = |id: &str, law: &[i128]| {
        [&g7, &g8, &held]
            .iter()
            .any(|case| case.id == id && case.accepts(law))
    };

    // Recover the filter from the model. The recorded answer is only an oracle.
    let reduction = discover(&g7.matrix, &g7.output).unwrap();
    reduction.verify(&g7.matrix, &g7.output).unwrap();
    assert_eq!(reduction.rank(), 12);
    assert_eq!(reduction.taps(), g7.reference);
    assert_eq!(reduction.samples(&g7.initial, 32).unwrap(), g7.train);
    let mut memory = Memory::new();
    assert!(memory.admit(g7.id, reduction.taps(), check).unwrap());
    assert!(memory.admit(g8.id, reduction.taps(), check).is_err());

    // Restore with the original models. No later result is trusted on load.
    let bytes = memory.to_bytes();
    drop(memory);
    assert!(Memory::from_bytes(&bytes, |_, _| false).is_err());
    let mut memory = Memory::from_bytes(&bytes, check).unwrap();
    use riemann_encabulator_theorems::{screened_conjecture, Route};
    let saved = memory.iter().map(|(_, taps)| taps);
    let screened = screened_conjecture(&g7.train, saved, 2, 16)
        .unwrap()
        .unwrap();
    assert_eq!(screened.route, Route::Stored(0));
    assert!(g7.accepts(&screened.taps));
    let first = memory.get(g7.id).unwrap();
    let residual = filter(&g8.train, first).unwrap();
    let factor = conjecture(&residual, 2).unwrap().unwrap();
    let extended = screened_conjecture(&residual, [], 1, 2).unwrap().unwrap();
    assert_eq!(extended.route, Route::Fallback);
    assert_eq!(extended.taps, factor);
    assert_eq!(factor, [-1, 0, 1]);
    let second = convolve(first, &factor).unwrap();
    assert_eq!(second, g8.reference);
    assert!(memory.admit(g8.id, &second, check).unwrap());

    // Transfer only the nonzero powers. Fit fresh coefficients on the held-out input.
    let powers = support(memory.get(g8.id).unwrap()).unwrap();
    let mut third = conjecture_on_support(&held.train, &powers)
        .unwrap()
        .unwrap();
    assert_ne!(third, second);
    assert_eq!(third, held.reference);
    assert!(memory.admit(held.id, &third, check).unwrap());
    third[0] += 1;
    assert!(!held.accepts(&third));
    assert_eq!(
        Memory::from_bytes(&memory.to_bytes(), check).unwrap(),
        memory
    );
}
