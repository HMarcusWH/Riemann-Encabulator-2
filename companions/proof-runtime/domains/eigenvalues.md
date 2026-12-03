# Exact symmetric eigenvalues

The optional companion exports `symmetricCharacteristicPolynomial(matrix)` and `isolateSymmetricEigenvalues(matrix, splits?)` from `@riemann-encabulator/proof-runtime/domains/eigenvalues`. The input is a symmetric square matrix of canonical rational strings with order at most 8.

The characteristic function returns the monic coefficients of `det(zI − A)` in ascending degree order. The isolation function returns those same `coefficients` and an `eigenvalues` array of `{ root, multiplicity }` records ordered by increasing real eigenvalue. Each `root` uses the existing defining polynomial and exact open interval representation. Multiplicity is the order of the first derivative that is nonzero at that root, checked with exact polynomial sign tests. The multiplicities must account for the full matrix order. An empty matrix has characteristic polynomial one and no eigenvalues.

The construction uses exact rational matrix operations, Sturm isolation, and exact rational endpoint checks. It defaults to 256 subdivisions per isolation or derivative sign check and accepts a subdivision budget up to 4096. Shared rational capacity and output limits apply. Invalid inputs throw `INVALID_PROOF`, and computations that exceed a resource limit throw `RESOURCE_LIMIT`.
