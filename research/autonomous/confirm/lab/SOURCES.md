# Scientific models and data provenance

All numbers below are generated from definitions. The publications supply the mathematical context. The finite dimensions, integer normalizations, initialization, measurements, and two fixed words were chosen for this experiment. The bank contains no downloaded benchmark answers or measurements. Sources are keyed to the `source` field of the separate science answer file. Each group of two is a domain, and each individual item is one case.

## Statistical mechanics

- **S1.** [M. Peskin, Solution of the 2-Dimensional Ising Model](https://s3df.slac.stanford.edu/people/mpeskin/Physics212/Ising2d.pdf). Four binary spins in a periodic row. Count aligned neighboring pairs within the arriving row plus aligned pairs across the join. Give each match weight two and each mismatch weight one. This is the zero-field ferromagnetic transfer rule up to a common scalar per row. Start at the all-zero boundary and sum over final rows.
- **S2.** [N. Calkin and H. Wilf, The Number of Independent Sets in a Grid Graph](https://doi.org/10.1137/S089548019528993X). The state is an independent subset of six sites in a path. Adjacent columns must be disjoint. Begin with the empty subset and count all final states.

## Quantum-system simulation

- **Q1.** [Introduction to Spin Chains, ETH Zürich](https://edu.itp.phys.ethz.ch/fs14/spingauge/Lectures-Reffert.pdf). The periodic spin-half XXX Hamiltonian uses the Pauli convention, summing 2P−I over five adjacent swaps P. Measure a diagonal matrix-power entry at the binary basis state with index three. The output is a Hamiltonian moment.
- **Q2.** [A. Childs, Continuous-time quantum walk](https://www.cs.umd.edu/~amchilds/teaching/w13/l10.pdf). For the adjacency H of the four-cube, the real and imaginary coordinates of the Schrödinger generator −iH give block rows (0,H) and (−H,0). Observe both components at the starting vertex. Powers give derivatives at zero time. They do not compute a finite-time propagator.

## Network reliability

- **R1.** [NIST, all-terminal network reliability](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=902705). The states are partitions of four vertices into connected components. One available operator per unordered pair adds the identity for an absent edge to the component merger for a present edge. Divide each step by two to model independent fair edges. The output is the connected partition. A word can repeat an edge, giving independent parallel copies.
- **R2.** [D. Shier, Approaches for calculating network reliability](https://doi.org/10.1093/oso/9780198533863.003.0002). A finite directed example uses four sites per layer. Each site has a straight edge and an edge one position to the right modulo four. Enumerate all 256 subsets of these eight fair edges and propagate the reachable frontier. A perfect terminal bus accepts any nonempty frontier. Divide by 256 per step for probabilities.

## Graph theory

- **G1.** [Arrigo et al., Definition 11, Hashimoto matrix](https://acris.aalto.fi/ws/portalfiles/portal/94285424/SCI_Arrigo_etal_Linear_Algebra_and_its_Applicationcs_2022.pdf#page=20). Directed edges of the complete bipartite graph K(3,3) may be followed by any compatible edge except the immediate reversal. The first directed edge is the origin and measurement.
- **G2.** [Johnson graph](https://mathworld.wolfram.com/JohnsonGraph.html). On the three-element subsets of a seven-element set, adjacency means intersection size two. The chosen diagonal entry counts walks returning to the first subset.

## Dynamical systems

Both entries use the exact Jacobian coefficient representation of [CLUE, Ovchinnikov et al.](https://arxiv.org/abs/2004.11961). The hidden answer records the original field so its formal polynomial derivative can be checked.

- **D1.** [Open finite Toda lattice in Flaschka variables, section 7](https://londmathsoc.onlinelibrary.wiley.com/doi/full/10.1112/jlms.70410). Use five diagonal coordinates u and four bonds v, with outside bonds zero. The equations are duᵢ/dt = 2(vᵢ²−vᵢ₋₁²), dvᵢ/dt = vᵢ(uᵢ₊₁−uᵢ). Observe the sum of the diagonal entries. The field is quadratic and the sum is conserved.
- **D2.** [Fermi–Pasta–Ulam–Tsingou models, equation 1](https://pmc.ncbi.nlm.nih.gov/articles/PMC10048702/). Take five periodic particles, unit masses, α = 0 and β = 1. Neighbor displacement r contributes force r + r³ at one endpoint and its opposite at the other. Observe the displacement difference of the first pair.

## Combinatorial mathematics

- **C1.** [Domino tilings and transfer matrices](https://www.symmetricfunctions.com/transfer-matrix.htm). In a strip of width four, incoming and outgoing masks must be disjoint and leave even runs of free cells for internal dominoes. Empty boundaries give a rectangle count.
- **C2.** [I. Gessel, paths in Young’s lattice](https://people.brandeis.edu/~gessel/homepage/papers/Young.pdf). Restrict integer partitions to weight at most six. Transitions add or remove one square. Count walks starting and ending at the empty partition. The upper boundary truncates unrestricted walks.

## Spectral theory

- **P1.** [MIT 18.330, finite differences and sine eigenmodes](https://math.mit.edu/icg/resources/teaching/18.330/18.330-Apr-2014.pdf#page=61). Use 31 interior points and homogeneous Dirichlet boundaries. The tridiagonal entries are −1, 2, −1 with the uniform grid factor removed. Measure the central diagonal moment.
- **P2.** [Almost Eigenvalues and Eigenvectors of Almost Mathieu Operators](https://arxiv.org/abs/1501.06001). Use a 28-site ring with unit nearest-neighbor hopping and potential 2 cos(2πj/4), whose period is 2, 0, −2, 0. The moment is taken at site zero.

## Number theory

- **N1.** [P. P. Vaidyanathan, Ramanujan Sums in the Context of Signal Processing](https://ieeexplore.ieee.org/document/6839014/). The integer circulant uses the period-30 Ramanujan sum c(t) = Σ d μ(30/d), with d dividing both t and 30. The generator checks the exact identity R² = 30R. Observe the diagonal entry at zero.
- **N2.** [Möbius inversion formula](https://mathworld.wolfram.com/MoebiusInversionFormula.html). The ordered set is 1 through 48 with divisibility. Supply the divisor summation operator and its signed Möbius inverse, verified in both product orders. Apply them to the constant function and observe the last entry.
