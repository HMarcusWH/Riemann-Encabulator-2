# CLUE on the six polynomial fields

This optional comparison ran the original [CLUE package at revision 0576e9b8477bc511e3fea29a3c296c5d30b688aa](https://github.com/clue-developers/CLUE/tree/0576e9b8477bc511e3fea29a3c296c5d30b688aa). It takes polynomial differential equations, prescribed linear observables and initial conditions. The package returned a minimum linear map and the corresponding reduced differential equations for every case. All six ranks match the original common-invariant-row calculations. Those calculations start with Jacobian coefficient matrices, whereas CLUE here starts with fields and also constructs reduced fields. Comparing their execution times directly would mix distinct tasks.

## Results

Each entry in a timing column gives the median milliseconds in pass 1 and pass 2, with five measurements per pass. The lumping column times the package method. The total column starts at ring and field construction and ends with exporting the reduced equations, linear forms and initial values as rational data.

| System and requested observable | Original → minimum | Reduced field | Lumping, ms | Total, ms |
|---|---:|---|---:|---:|
| Quadratic ring, sum | 4 → 1 | Zero | 0.594 / 0.524 | 1.043 / 0.839 |
| Quadratic ring, first component | 6 → 6 | Full | 0.784 / 0.993 | 1.802 / 1.923 |
| Quadratic ring, sum | 8 → 1 | y′ = 2y | 0.962 / 1.107 | 1.658 / 1.821 |
| Quadratic ring, first component | 10 → 10 | Full | 1.318 / 1.407 | 3.860 / 3.467 |
| Open Toda lattice, sum of first five coordinates | 9 → 1 | Zero | 0.673 / 0.741 | 1.102 / 1.252 |
| Periodic β-FPUT chain, first position difference | 10 → 8 | Nonzero | 2.562 / 2.608 | 4.642 / 4.825 |

Toda's 9 → 1 result measures one conserved quantity. The FPUT result preserves nonconstant dynamics. For the eight-dimensional ring the data give y(0) = −8 with derivative 2y. The two full-rank rings show that a single requested scalar may require every state dimension. These are exact statements about linear observables and polynomial closure over the rationals. They place no lower bound on nonlinear coordinate maps. No trajectory integration or numerical error tolerance enters this test.

## Recheck without CLUE

Use Python with SymPy, tested with Python 3.12.16 and SymPy 1.14.0. From this directory run

```sh
python -IB check.py evidence
```

The checker verifies commitments and both frozen result files, including repetition counts and the timing phase sums. It reconstructs f from integer triples and differentiates f in SymPy, independently collecting the constant matrices Aₘ in its Jacobian. It starts from the row space of C and takes the exact RREF basis of the current rows and all their products with each Aₘ until stable. Any linear lump L retaining C must contain this space. Indeed differentiating L f(x) = g(L x) forces every L Aₘ to lie in the row span of L. Equality of this lower bound and the full-row-rank CLUE map proves minimality once the field identity is verified.

The checker recovers L from the actual CLUE linear forms, constructs a right inverse H from pivot columns and verifies C H L = C. It checks both L f(x) = g(L x) and g(y) = L f(H y) by expansion of every polynomial coefficient. It verifies the reported initial state L x₀. Perturbing one reduced component by a constant and changing one initial coordinate each fail their corresponding checks in all six cases. This gives twelve rejected changes. Both passes returned identical exact records. The checker uses separate algorithms but shares SymPy as an arithmetic dependency with CLUE.

## Optional timing rerun

Supply a clean, local Git checkout of the pinned CLUE revision and the dependencies listed by that checkout. The scripts perform no installation, download or checkout. The last argument is optional and allows locally installed dependencies outside the interpreter's default search path. Choose a new output directory.

```sh
python -IB experiment.py /tmp/ode-rerun /path/to/CLUE /path/to/extra-packages
python -IB check.py /tmp/ode-rerun --save
```

Only the worker imports CLUE. It calls `FODESystem.lumping` with `method="polynomial"` and exact initial conditions, starting with a fresh SymPy polynomial ring interface over QQ and new system objects each call. It explicitly clears CLUE's process-wide common-subspace cache before each measurement. The cache contained one entry afterward on every measured trial. General interpreter and algebra caches can remain warm. Two separate processes used opposite case orders with one untimed warmup per case. OpenBLAS, MKL and OpenMP worker counts were set to one. Total times exclude startup, imports, JSON file I/O and the independent checker. They include the package's ordinary warnings for unreduced systems. Process peak RSS including imports was 125,500 and 125,724 KiB on Linux x86-64. These peaks are shared across the six cases. One attempt at pass 2 received SIGKILL before producing outputs. The cause was unconfirmed. Pass 1 was preserved and the full second pass retried with the same worker and settings. See `evidence/incident.txt`.

## Provenance and limits

This supplement was designed after bank disclosure. The original files had already been released with answers. A projection step joins opaque IDs from each bank and its answer file and extracts just the field terms, x and C. The worker receives only this projection and order information, with no ranks, model names or prepared matrices. This limits accidental leakage. No claim of independent prospective blinding is made. The local hashes record reproducible content and are not third-party timestamps.

- `PROTOCOL.sha256` records the premeasurement protocol hash. `evidence/commit.json` binds that protocol, the two original banks and answer files, projected inputs, adapter source and external revision. `evidence/freeze.json` binds both raw passes and the commitment before scoring.
- In `inputs.json`, each triple gives component, integer coefficient and a list of variable indices repeated for powers. In `pass1.json` and `pass2.json`, each term in a linear form or reduced field gives a full exponent vector and a rational coefficient string. An empty list is the zero polynomial. `init` follows the returned reduced variable order. Timings are in nanoseconds. Library versions and process peaks appear in each pass file.
- `summary.json` gives each minimum rank, dimension sequence during independent closure, observable recovery matrix C H, identity checks and phase medians. Medians of phases need not sum to the median total. These six small fixed systems support neither an asymptotic timing conclusion nor a general preference between implementations.
