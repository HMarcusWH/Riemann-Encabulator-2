# Signed orbit kernels on the full matrix boxes

[Beilinson–Soulé PR 28](https://github.com/HMarcusWH/beilinson-soule-encabulator/pull/28) · [Pinned argument, sections 2–4](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f2783e612fbe20cf46b6fd7fb1beca17d8cd96a6/roadmap/MATRIX-BOX.md#2-single-label-identifications) · [Reference calculation](https://github.com/HMarcusWH/beilinson-soule-encabulator/blob/f2783e612fbe20cf46b6fd7fb1beca17d8cd96a6/roadmap/matrix_loops.py) · [RE2 coverage checker](../../../../verification/check_relative_image.py)

Run from the RE2 root with Python 3.12. The [reproduction](signed_box.py) uses the standard library and the local B9 checker. It needs no upstream checkout.

```sh
d=qa/integration/beilinson-soule/matrix-box
python3 -IB "$d/signed_box.py"
python3 -IB "$d/test_signed_box.py"
python3 -IBOO "$d/test_signed_box.py"
```

| Directions | Edges | Squares | Ordinary cycle rank | Translation patterns | Minimum kernel cycle rank | Maximum |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 12 | 4 | 4 | 5 | 3 | 4 |
| 3 | 54 | 36 | 28 | 131 | 17 | 28 |

Every row of the sweep requires zero missing dimensions in the ordinary box and in every pattern. Each factor has three vertices and two unit edges. After removing diagonal translations, the code enumerates one-dimensional subgroups and triangular lattice bases up to the determinant bound 16 in dimension two. It retains distinct intersections with the spread-four window. It compares actual cells pairwise by translation and inversion, carrying sign $(-1)^{j+1}$ in degree $j$. A negative stabilizer kills a cell over the rationals.

## Reuse the calculation

Supply sparse column dictionaries $D$ and $E$ for consecutive boundaries, including every zero column. Use integer or `Fraction` coefficients and comparable identifiers within each basis. Specify a signed projection on **each** basis element by `None` for zero, otherwise `(label, sign)` with sign $1$ or $-1$.

- `kernel_columns(D, p)` returns each source vector with its boundary. A killed column contributes its unit vector. For an orbit with first member $i$, each later member $j$ contributes $e_j-s_js_i e_i$. These vectors are independent by their unique nonpivot coordinates and span the kernel by eliminating those coordinates.
- `replay(D, p, E, q)` verifies $ED=0$, then uses B9 to check $D(\ker p)\subseteq\ker(E,q)$ and report `wanted`, `covered` and `missing`. A second calculation checks the covered dimension as $\operatorname{rank}(D,p)-\operatorname{rank}p$ by stacking the original maps vertically.

The [tests](test_signed_box.py) reject a wrong reflection sign and reversed incidence. Removing one ordinary square in two directions leaves exactly one dimension missing. These are finite statements conditional on the supplied orbits. The geometric identification of the boxes, the elliptic jet calculations and coverage of arbitrary matrix pairs remain outside this replay.
