# Kernel projection for a delayed map

## Projection identities

Let \(D\) have \(m\) rows and \(n\) columns, \(P\) be square of size \(n\), and \(B\) have \(n\) rows and \(m\) columns. The bounded rational checker verifies
\[
  DP=0,\qquad P+BD=I_n .
\]
The first identity places every value of \(P\) in \(\ker D\). For any \(x\) in the kernel the second gives \(Px=x-BDx=x\), hence \(P(Px)=Px\). Both identities are required. On the zero differential only the identity projection qualifies.

For \(D=(2,4)\), take \(P(x,y)=(-2y,y)\) and \(B(z)=(z/2,0)\). Here the projection is integral and the auxiliary factor uses a denominator. The checker accepts rational coordinates and makes no integrality claim. The solver independently constructs integral kernel coordinates from a unimodular Smith basis. The Lean instance proves the mapping and fixing properties over the integers directly.

The function `kernel_projection::verify` uses borrowed row-major views. It rejects bad shapes, returns false on a failed equality and propagates checked arithmetic errors. The test with a zero projection checks the second equality separately. The identity projection on a nonzero differential checks the first. The exact reference evaluates the equations on the two generators and on a kernel vector.

This contract covers the matrix check. Stream delay, convergence, termination and discovery of a suitable witness require their own evidence.
