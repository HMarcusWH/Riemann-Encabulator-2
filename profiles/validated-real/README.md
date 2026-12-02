# Riemann Encabulator validated real linear systems

This opt-in C22b alpha companion checks a preconditioned enclosure for an exact rational interval box. The default finite core has its own dependency and package boundaries.

Supply a square interval matrix `A`, an interval right-hand side `b`, a fixed exact preconditioner `R`, an exact trial `x0`, and one scratch interval per row. An optional positive vector `u` selects the weighted infinity norm `max_i |x_i| / u_i`. The default is `u_i = 1`.

Exact interval products enclose each entry of `F = I - R A` and of `d = R (b - A x0)`. With an entrywise enclosure `E` of `|F|`, the maximum of `(E u)_i / u_i` bounds the induced norm by `q`. Dividing each absolute enclosure of `d_i` by `u_i` bounds its weighted norm by `r`. When `q < 1`, the geometric inverse series gives `||(I - F)^-1|| <= 1 / (1 - q)`. Because `R A = I - F` is square and invertible, `A` is invertible. Every solution in the input box satisfies `|x_i - x0_i| <= u_i r / (1 - q)`.

The companion uses the bounded `Rational128` arithmetic of the finite core. Arithmetic capacity errors remain distinct from an inconclusive contraction. The proof covers the complete interval box, including uncertain off-diagonal entries. The companion implements the exact real-box solve slice of C22b. Directed transcendental enclosures and the remaining C22b/C22c contracts have separate requirements.

Run the companion's tests with `cargo test --manifest-path profiles/validated-real/Cargo.toml --offline --locked`.
