# Screening and full exact recovery on new families

Use the [driver](fresh_routes.py) to compare a full native Hankel fit, rational Berlekamp–Massey (BM), screening alone and screening followed by the full native fit on an eligible miss. This is a new controlled experiment. The [archived learning study](learning/README.md) and its two earlier follow-ups remain frozen.

Each method receives only 32 exact samples of a scalar output from one initial state, with a known upper bound of 16 on the order. The first 1,000 models are the original 20 training batches. The driver requires all four sets of predicted records and all 21 retrained snapshots to match the archive. Every batch freezes all proposals before scoring. A successful answer requires an exact model check, a nonsingular leading Hankel block and agreement with the reference polynomial. Proofs must agree across successful methods and with archived proofs where available. Altered determinants and changed problem IDs must fail.

Two further panels use the same fixed generation-20 state without training on either panel. Seed 20261227 generates 100 models in each of four families, with 20 apiece at dimensions 8, 10, 12, 14 and 16. The driver checks that all 400 prefixes and minimal laws are distinct from each other and from those of the 1,400 archived and 130 original models. Digests pin the new draws for regression testing. They are public synthetic inputs.

| Panel | Family | Transition and reference | Screened | Recovered |
| --- | --- | --- | ---: | ---: |
| A | Signed moments | Diagonal with distinct nonzero integer roots and positive weights | 60 | 40 |
| A | Even exchanges | Two-state blocks with distinct nonsquare gains q and factors $z^2-q$ | 80 | 20 |
| B | Shifted cycles | $bI+wP$ for cyclic shift P, with polynomial $(z-b)^n-w^n$ | 60 | 40 |
| B | Oscillators | Two-state blocks with distinct quadratic factors $z^2-pz+q$ of negative discriminant | 62 | 38 |

Every screening miss in the three panels was eligible for fallback. The full pass ran on exactly those rows and verified all of them. A resource failure still stops the screened policy. The direct full routes also recovered every minimal law. The [short-prefix comparison](short/README.md) covers a different setting where the 2d samples needed to identify an arbitrary order-d law are unavailable.

## Measured outcomes

The table gives median elapsed seconds across [four alpha.9 rotations](../../verification/measurements/alpha9/samples/recurrence.json) on a shared Linux host. Each pass reproduced the same 5,600 arm outcomes. The full methods and screening with fallback all reached 100% verified coverage. The primary screened policy spent a median 0.480 seconds on updates, included in its total. The [earlier rotations](../../verification/measurements/2026-12-27-followup/recurrence.json) retain the original timings.

| Panel | Screened | Fallback recoveries | Screening alone | Screening with fallback | Full Hankel | Rational BM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Primary | 909/1,000 | 91 | 10.174 | 12.800 | 8.118 | 7.955 |
| A | 140/200 | 60 | 6.067 | 6.885 | 2.431 | 1.917 |
| B | 122/200 | 78 | 5.062 | 6.573 | 2.863 | 2.465 |

Both direct methods cost less than screening with recovery on all three panels. Their relative order can depend on the machine and implementations. Compare methods within this run. The older learning experiment used a different mix of arms and host conditions.

## Reproduce

Follow the [environment setup](README.md#check-the-records-locally) with the locked release worker, Python 3.12.16 and SymPy 1.14.0. From the repository root with the virtual environment active and `ACC_BIN` set, choose an available logical CPU.

```bash
out=$(mktemp -d)
python -IB research/recurrence-benchmarks/test_fresh_routes.py -v
python -IB qa/integration/test_screened.py -v
for i in 1 2 3 0
do
  taskset -c 4 python -IB research/recurrence-benchmarks/fresh_routes.py \
    --rotation "$i" --rows "$out/attempts-$i.csv" > "$out/run-$i.json"
done
```

Each pass uses one persistent worker and rotates the starting method per batch. For each panel and arm take the median of `total_ns` across the four runs. Each total sums search, proof construction, independent replay and any state updates. Only the screened policy with fallback updates state on the primary panel. The screening-only diagnostic borrows that history. It incurs no separate maintenance charge and performs no proof work on a miss. Startup, fixture preparation, comparison with stored outputs, negative controls and report writing are outside the timed sections. The two full methods use no stored state.
