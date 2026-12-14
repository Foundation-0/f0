# Cross-domain exact operators and failure boundaries

Investigations across linear algebra, coding theory, quantisation geometry, structural mechanics, classical astronomy, and spectral certification keep landing on the same handful of algebraic operators under different names. Stripping the domain labels down to exact rational and integer arithmetic reveals why these correspondences recur and, more usefully, where each one breaks.

This note collects those recurring operators, pairs every positive identity with an exact counterexample at its regime boundary, traces the shared structure down to mathematical and physical limits, and packages a zero-dependency verification oracle (`verify_operators.py`) with a 20-case mutation suite (`test_mutations.py`).

## Epistemic scope and evidentiary asymmetry

Labels below follow the shared draft glossary in [`org/claims/GLOSSARY-PROPOSED.md`](../../../org/claims/GLOSSARY-PROPOSED.md).

- `VERIFIED`: settled by exact rational or integer computation in `verify_operators.py`, passing identically under `python3 -I -B`, `python3 -I -O -B`, and `python3 -I -B -W error`, with every check tested against deliberate mathematical perturbations in `test_mutations.py`.
- `KNOWN`: classical textbook theorems (Sylvester's law of inertia, Strassen's rank-7 bilinear product, Faddeev-LeVerrier, Krawczyk's fixed-point criterion, uniform spherical moments).
- `OPEN`: downstream empirical transfers, physical interpretations, or audits of external codebases not executed by this standalone package.

Checking an algebraic identity on exact rational witnesses establishes the identity and its failure boundary. It does not by itself audit floating-point implementations in other repositories, and a computational correspondence between two domains does not establish physical equivalence in the reverse direction. Where a correspondence runs both ways (for example, between a mechanical stiffness Hessian and a network conductance Laplacian), the algebraic check settles the shared elimination identity, while any physical claim remains subject to the measurements and assumptions of that field.

## Recurring exact operators and sharp boundaries

### 1. Cleared-ring congruence, Schur elimination, and resolvent composition

A symmetric block matrix `M = [[A, B], [B^T, D]]` with invertible pivot block `A` eliminates the off-diagonal coupling through the unimodular congruence `P^T M P = block_diag(A, S)`, where `S = D - B^T A^{-1} B` is the Schur complement (the reduced operator left after eliminating one set of variables). Clearing denominators on a binary quadratic form exposes the same completion of squares inside the integer ring:

```text
d * (a x^2 + 2 b x y + d y^2) = (a d - b^2) x^2 + (b x + d y)^2
```

Because congruence preserves the triple of positive, negative, and zero eigenvalues, Sylvester's inertia satisfies Haynsworth's additivity rule (`KNOWN`; witnesses `VERIFIED` in `G1` and `G8`):

```text
In(M) = In(A) + In(S),     det(M) = det(A) * det(S)
```

Throughout this package, inertia tuples are pinned to `(n_pos, n_neg, n_zero)`. Mixing tuple orders silently swaps degenerate positive semidefinite Hessians `(1, 0, 1)` with hyperbolic indefinite saddles `(1, 1, 0)`, so `G8` checks both `[[1, 1], [1, 1]] -> (1, 0, 1)` and `diag(2, 1, -1) -> (2, 1, 0)` explicitly.

The same block elimination governs boundary reduction on grounded conductance networks (`L_BB - L_BI L_II^{-1} L_IB`), homogenised stiffness tensors (`A - B D^{-1} B^T` on the `4x4` witness `G8`, giving `S_D = [[33/19, 20/19], [20/19, 53/19]]`, `det(S_D) = 71/19`, `det(M) = 71`, `In(M) = (4, 0, 0)`), and damped resolvents `(H + a I)^{-1} = (1/a)(I + H/a)^{-1}`. Stacking two commuting resolvent filters `(I - (1 - gamma) a (H + a I)^{-1})` and `(H + a' I)(H + a I)^{-1}` produces a double-resolvent denominator `(H + a' I)(H + gamma a I)(H + a I)^{-2}` rather than a single inverse power (`VERIFIED` in `G1`).

Failure boundaries (`VERIFIED` in `G1`):

- **Singular pivot block.** When `A = [[0]]` in `M = [[0, 1], [1, 0]]`, the inverse `A^{-1}` does not exist even though `M` is nonsingular with exact hyperbolic inertia `(1, 1, 0)`. Elimination requires a `2x2` hyperbolic pivot rather than a `1x1` diagonal step. When only one diagonal block vanishes, as in `[[1, 1], [1, 0]]`, elimination order matters: `D = [[0]]` blocks `D`-side reduction, while `A = [[1]]` yields `S = [[-1]]` and `(1, 0, 0) + (0, 1, 0) = (1, 1, 0)`.
- **Non-commuting rank-1 perturbations.** For `H_a = H + a I` and a rank-1 projection update `I - eps V V^T`, the commutator `[H_a, I - eps V V^T] = -eps [H, V V^T]` vanishes if and only if `V` is an eigenvector of `H` (and the stronger fixed-eigenvalue condition `H_a V = a V` holds if and only if `V` lies in `ker(H)`). At `H = diag(4, 1)`, `a = 2`, `eps = 1/3`, the mixed vector `V = (3/5, 4/5)` gives exact commutator `[[0, -12/25], [12/25, 0]] != 0`, whereas the eigenvector `V = (1, 0)` gives `0`.

### 2. The characteristic-2 wall (permanent vs determinant, CSS complexes, Rule 150, bent Walsh rows)

Over the integers, the determinant weights each permutation by its sign `sgn(sigma) in {+1, -1}` while the permanent sums every permutation with weight `+1`. Reducing modulo 2 sends `-1` to `+1`, collapsing both functionals onto the same map (`KNOWN`; witnesses `VERIFIED` in `G2`):

```text
per(M) - det(M) in 2 Z,     per(M) = det(M) (mod 2)
```

The same ring homomorphism `Z -> F_2` (sending the ideal `2 Z` to `0`) connects the witnesses checked in `G2`:

- **Permanent and determinant separation over `Z`.** On `M = [[1, 1, 1], [1, 1, 0], [0, 1, 1]]`, `det(M) = 1` and `per(M) = 3`, so `per(M) - det(M) = 2` is nonzero over `Z` yet vanishes modulo 2.
- **Calderbank-Shor-Steane (CSS) parity checks.** Given commuting integer blocks `A = [[1, 1], [0, 1]]` and `B = [[1, 2], [0, 1]]`, the block pair `H_X = [A | B]` and `H_Z = [B^T | A^T]` yields `H_X H_Z^T = A B + B A = 2 A B = [[2, 6], [0, 2]]`, which is nonzero over `Z` and identically zero modulo 2 (the chain-complex orthogonality condition needed for quantum error-correcting codes).
- **Rule 150 cellular automaton Frobenius collapse.** Stepping the linear operator `J = I + S + S^{-1}` 16 times from a single unit impulse on a 65-site ring produces total integer L1 mass `3^{16} = 43,046,721`. Modulo 2, the Frobenius endomorphism collapses `(I + S + S^{-1})^{16}` to `I + S^{16} + S^{-16}`, leaving weight 3 on support `{0, 16, 49}`.
- **Bent-function Walsh spectrum.** The quadratic Boolean function `q(x) = x_0 x_1 + x_2 x_3` on `F_2^4` has unnormalised Walsh sums in `{+4, -4}` across all 16 characters (`+4` at `(1, 0, 0, 0)`, `-4` at `(1, 1, 0, 0)`). Every entry is even, so reduction modulo 2 erases the entire sign pattern.

Failure boundary (`VERIFIED` in `G2`): lifting an `F_2` sparsity or orthogonality certificate back to characteristic 0 fails across the ideal `2 Z`. In Rule 150, characteristic-0 L1 norms grow exponentially (`43,046,721`) while the `F_2` Hamming weight stays at `3`; in CSS complexes, breaking `A B = B A` destroys `H_X H_Z^T = 0 (mod 2)` immediately.

### 3. Centered and grouped Hadamard DC separation and the `A = D` barrier

An unnormalised Sylvester-Walsh Hadamard matrix `H_K` satisfies `H_K H_K^T = K I_K` and maps the all-ones vector `1` onto coordinate 0, the direct-current (DC) channel. For a vector `x` in `Q^K` with mean `mu`, the normalised DC entry is `sqrt(K) * mu`. Applying the mean-centering projection `P = I - (1/K) 1 1^T` before `H_K` zeroes coordinate 0 identically (`(H_K P x)_0 = 0`). Restricting the transform to blocks of width 64 reduces an equal-mean DC peak by the exact factor `sqrt(K / 64)`: at `K = 256` and `x = 1 + e_0`, the uncentered normalised DC is `257/16`, the centered DC is `0`, and equal-mean `H_64` grouping cuts the peak from `16` to `8`, a factor of `2` (`VERIFIED` in `G3`).

Decomposing `H_8 = [[H_4, H_4], [H_4, -H_4]]` on a block-diagonal operator `diag(A, D)` exposes the dyadic mixing barrier:

```text
H_8 diag(A, D) H_8^T = [[H_4 (A + D) H_4^T,  H_4 (A - D) H_4^T],
                        [H_4 (A - D) H_4^T,  H_4 (A + D) H_4^T]]
```

Because `H_4` is invertible, the off-diagonal mixing block `H_4 (A - D) H_4^T` vanishes if and only if `A = D`. At `A = D = diag(1, 2, 3, 4)`, the cross-block is identically zero; changing a single diagonal entry to `D = diag(1, 2, 3, 5)` immediately produces the rank-1 matrix `[[-1, 1, 1, -1], [1, -1, -1, 1], [1, -1, -1, 1], [-1, 1, 1, -1]]` (`VERIFIED` in `G3`). Similarly, for a single diagonal block `A`, `[H_4, A] = 0` holds if and only if `A` is a scalar multiple of the identity. Downstream claims about quantisation distortion on sparse or non-zero-mean activations remain `OPEN` here, because the rational check establishes only the exact linear-algebraic DC and block-mixing identities.

### 4. Exact classical invariants, interval contraction, and root counting

Classical geometric recurrences and modern interval certifiers share the same algebraic behaviour: an invariant holds exactly in rational arithmetic until a parameter crosses a sharp boundary or floating-point rounding hides its sign (`VERIFIED` in `G4`).

- **Al-Bīrūnī's two-shadow involution and stereographic reflection.** For gnomon height `h`, horizontal shadow `s = h cot(theta)` and vertical shadow `s' = h tan(theta)` satisfy `s s' = h^2` (`20/3 * 15/4 = 25` at `h = 5`, `tan(theta) = 3/4`). In the 3D stereographic chart `Phi_h(u, v) = (2 h u / (h^2 + R), 2 h v / (h^2 + R), (h^2 - R) / (h^2 + R))` with squared radius `R = u^2 + v^2`, the point lies exactly on the unit sphere `S^2`, and the shadow inversion `(u', v') = (h^2 u / R, h^2 v / R)` preserves the horizontal coordinates while negating the vertical normal `n_z` (`n_z(3/5) = 1/4` and `n_z(5/3) = -1/4` at `h = 1`).
- **Al-Battānī's chord recurrence and the hyperbolic break.** The second-order recurrence `s_{n+1} = 2 c s_n - s_{n-1}` preserves the quadratic form `s_n^2 - 2 c s_n s_{n-1} + s_{n-1}^2` at every step. When `|2 c| < 2` (elliptic regime, checked at `c = 3/5`, `s_0 = 0`, `s_1 = 4/5`, yielding `s_2 = 24/25`, `s_3 = 44/125`, invariant `16/25`), the orbit stays bounded on a circle. Crossing `|2 c| > 2` (hyperbolic regime, checked at `c = 2`, `s_0 = 0`, `s_1 = 1`) preserves the formal algebraic invariant `1` while the iterates `[0, 1, 4, 15, 56]` grow exponentially. A conserved quadratic form therefore does not by itself imply boundedness.
- **Exact rational Krawczyk contraction.** The Krawczyk operator `K(X) = m - Y F(m) + (I - Y DF(X))(X - m)` certifies existence and uniqueness of a root in an interval box `X` when `K(X)` lies strictly inside `X` with contraction factor `q = max |1 - Y DF(X)| < 1` (`KNOWN`). On the non-affine cubic `F(x) = x^3 - x - 1` over `X = [1, 3/2]`, exact rational evaluation gives `K(X) = [281/236, 347/236]` strictly inside `(1, 3/2)` with `q = 33/59 < 1`. On the 2D system `F(x, y) = (x^2 - 4, y^2 - 1)` over `[3/2, 5/2] x [1/2, 3/2]`, `K(X) = [15/8, 17/8] x [3/4, 5/4]` with `q = 1/2 < 1`. Widening the 1D box to `[1, 5/2]` breaks contraction (`q >= 1`).
- **Exact Sturm remainder chain.** For `p(t) = t^3 - 6 t^2 + 10 t - 4` (the characteristic polynomial of the `3x3` matrix in `G1` and `G6`), the rational Sturm sequence has sign-variation difference `V(0) - V(4) = 3`, certifying 3 distinct real roots in `(0, 4)` without floating-point arithmetic. Supplying a polynomial with a repeated root such as `(t - 2)^3` makes the remainder sequence hit zero early, failing the square-free guard.

### 5. Spherical designs, subcubic multiplication, Faddeev-LeVerrier amortisation, Gowers `U^3`, and binary64 blind spots

Several higher-order algebraic certificates separate cleanly once exact rational arithmetic replaces heuristic or floating-point proxies (`VERIFIED` in `G5`, `G6`, and `G7`).

- **Leech lattice 11-design moments (`G5`).** Uniform even moments on `S^{23}` (`d = 24`) satisfy `(d + 2k - 2) M_{2k} = (2k - 1) M_{2k-2}`, giving `M_2..M_{10} = [1/24, 1/208, 5/5824, 1/4992, 3/53248]`. Multiplying by `L = 1,118,208` clears every denominator to exact integers `[46592, 5376, 960, 224, 63]`. Alongside the Type-3 integer identity `4 * 24^2 * 2 = 4608 = 3 * 48 * 32` and the Golay `[24, 12, 8]` codeword sum `1 + 759 + 2576 + 759 + 1 = 4096`, the squared covering-radius window satisfies the strict rational separation `1 < 3/2 < 2` (`t_cov^2 <= 3/2 < 2 = t_deep^2`, where `t_deep = sqrt(2)` rather than `t_deep^2 = sqrt(2)`).
- **Strassen bound and Faddeev-LeVerrier amortisation (`G6`).** The integer inequality `7^3 = 343 < 512 = 8^3` certifies `log_2(7) < 3` without transcendental evaluation. On `S = [[2, 1, 0], [1, 2, 1], [0, 1, 2]]`, the exact Faddeev-LeVerrier recurrence `B_0 = I`, `e_k = tr(S B_{k-1}) / k`, `B_k = e_k I - S B_{k-1}` gives elementary symmetric invariants `e = [6, 10, 4]`, adjugate `B_2 = [[3, -2, 1], [-2, 4, -2], [1, -2, 3]]`, exact Cayley-Hamilton residual `B_3 = 0`, and exact inverse `S^{-1} = B_2 / 4`. In the multiplication-count model comparing one Faddeev-LeVerrier pass (`d^4`) against `n_lam` independent Cholesky factorisations (`n_lam * d^3 / 3`), Faddeev-LeVerrier never wins on a single solve and wins strictly only when `n_lam > 3 d` (`n_lam = 9` ties at `81 = 81` for `d = 3`; `n_lam >= 10` wins). Flipping the recurrence sign to `S B_{k-1} + e_k I` breaks the invariants immediately.
- **Gowers `U^3` versus 8th Walsh moment (`G7`).** For a quadratic phase function `f(x) = (-1)^{q(x)}` on `F_2^d`, every third discrete derivative of `q` vanishes, so the Gowers uniformity norm satisfies `||f||_{U^3}^8 = 1` identically. By contrast, under the `2^{-d}` Walsh normalisation (`f_hat(s) = 2^{-d} sum_x f(x) (-1)^{s . x}`), a bent function has `|f_hat(s)| = 2^{-d/2}` on all `2^d` characters, so the 8th Walsh moment is `2^d * (2^{-d/2})^8 = 2^{-3d}` (`1/64` at `d = 2` and `1/4096` at `d = 4`; under `2^{-d/2}` normalisation the sum is `2^d`, giving `4` and `16`). Conflating `||f||_{U^3}^8` with `sum_s |f_hat(s)|^8` or writing `2^{-(3d-4)}` is `CONTRADICTED` by direct rational summation in `G7`.
- **IEEE-754 binary64 sign blind spot (`G7`).** Take `m = 1 + 2^{-27}` and `H = 1 + 2^{-25} + 3 * 2^{-53} + 2^{-200}`. In exact rational arithmetic, `m^4 - H = (2^{121} + 2^{92} - 1) / 2^{200} > 0`. In IEEE-754 binary64 (round to nearest, ties to even), `fl(m^2) = 1 + 2^{-26}` discards `2^{-54}`, giving `fl(fl(m^2)^2) = 1 + 2^{-25} + 2^{-52}`, while `fl(H)` rounds upward past the half-ULP boundary to `1 + 2^{-25} + 2^{-51}`. The floating-point difference is `-2^{-52} < 0`, returning the exact opposite sign.

## Descent to mathematical and physical bedrock

Asking why these algebraic operators keep reappearing across separate fields peels back layer by layer until it reaches terminal limits:

1. **Shared normal forms.** Elimination, orthogonal rotation, two-term recurrence, and moment matching reduce disparate models to the same algebraic skeletons: symmetric congruence `P^T M P`, determinant versus permanent, orthogonal Gram identities `H H^T = K I`, second-order linear recurrences, and uniform moment sequences.
2. **Coordinate-free symmetry and invariants.** Once coordinates are stripped, each normal form records an orbit invariant under a group action: congruence preserves Sylvester inertia; the sign character separates determinant from permanent over `Z` and collapses modulo 2; orthogonal transformations preserve Euclidean norms while centering quotients out the trivial character; inversion flips the stereographic pole.
3. **Obstruction propagation across coupled operators.** Structure transfers between domains through maps that preserve those invariants, and every sharp break marks where a map ceases to be invertible or faithful: singular pivots stop `1x1` Schur reduction, the ideal `2 Z` erases characteristic-0 growth and bent signs, `A = D` nullifies dyadic cross-block mixing, `|2 c| > 2` turns bounded rotations into exponential growth, and quadratic phases separate `U^3` from plain Walsh moments.
4. **Finite-wordlength and representation barriers.** Exact arithmetic stays cheap only while bit lengths and matrix dimensions stay controlled. Fixed-precision encodings introduce representation failures that belong to the encoding itself, as the `m^4 - H` binary64 sign flip demonstrates at the `2^{-53}` half-ULP boundary.
5. **Terminal mathematical and physical limits.** Below representation sit settled theorems: `Z` is the initial commutative ring and `F_2` its characteristic-2 quotient; Sylvester's law fixes the signature of a real quadratic form; sphere-packing and covering bounds constrain lattice geometry; Shannon's rate-distortion limit bounds quantisation; Landauer's `k_B T ln 2` bounds irreversible bit erasure; and Gödel-Lawvere and Rice bound self-certification. Pushing "why" further crosses from checkable structure into metaphysics, so the descent stops here.

## Verification ledger

| Anchor | Checked structure | Exact witness summary | Status |
| :--- | :--- | :--- | :--- |
| `G1` | Cleared-ring identity, `3x3` Schur-Haynsworth, singular-pivot breaks, double resolvent, rank-1 commutator | `det(M) = 4`, `In(M) = (3, 0, 0)`, `In([[0, 1], [1, 0]]) = (1, 1, 0)`, mixed commutator `[[0, -12/25], [12/25, 0]]` vs `0` at `(1, 0)` | `VERIFIED` |
| `G2` | Characteristic-2 wall (`per = det mod 2`, Rule 150, CSS, bent-4 Walsh) | `det = 1`, `per = 3`, Rule 150 char-0 L1 `43,046,721` vs `F_2` support `{0, 16, 49}`, `H_X H_Z^T = [[2, 6], [0, 2]]`, bent-4 Walsh `{+4, -4}` | `VERIFIED` |
| `G3` | Centered/grouped Hadamard DC separation and `A = D` barrier | Uncentered DC `257/16`, centered `0`, grouped `H_64` ratio `2`, `H_4(A - D)H_4^T = 0` at `A = D` vs rank-1 matrix at `D_33 = 5` | `VERIFIED` |
| `G4` | Al-Bīrūnī stereographic flip, Al-Battānī chord vs hyperbolic break, 1D/2D Krawczyk, Sturm count | `s s' = 25`, `n_z(3/5) = 1/4 = -n_z(5/3)`, `s_3 = 44/125`, hyperbolic `s_4 = 56`, `K_1D = [281/236, 347/236]` (`q = 33/59`), `K_2D` `q = 1/2`, Sturm `3` roots in `(0, 4)` | `VERIFIED` |
| `G5` | Leech 11-design `S^{23}` moments, Type-3 witness, covering window | `L * M_{2k} = [46592, 5376, 960, 224, 63]`, `4 * 24^2 * 2 = 4608 = 3 * 48 * 32`, Golay sum `4096`, `1 < 3/2 < 2` | `VERIFIED` |
| `G6` | Strassen `7^3 < 8^3` and `3x3` Faddeev-LeVerrier amortisation | `343 < 512`, `e = [6, 10, 4]`, `B_3 = 0`, `S * (B_2 / 4) = I_3`, strict crossover `n_lam > 3 d` (`10` at `d = 3`) | `VERIFIED` |
| `G7` | Gowers `U^3` vs 8th Walsh moment and binary64 sign blind spot | `||f||_{U^3}^8 = 1` vs `2^{-3d}` (`1/64` at `d = 2`, `1/4096` at `d = 4`), exact `m^4 - H > 0` vs binary64 `-2^{-52}` | `VERIFIED` |
| `G8` | `4x4` homogenised Schur stiffness and inertia tuple order | `S_D = [[33/19, 20/19], [20/19, 53/19]]`, `det(M) = 71`, `In(M) = (4, 0, 0)`, rank-1 PSD `(1, 0, 1)`, indefinite `(2, 1, 0)` | `VERIFIED` |

## Reproduction

Run from the repository root with standard-library Python 3 only (no network, no third-party packages):

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -I -B deep-fields/scouting/cross-domain-operator-synthesis/verify_operators.py
PYTHONDONTWRITEBYTECODE=1 python3 -I -O -B deep-fields/scouting/cross-domain-operator-synthesis/verify_operators.py
PYTHONDONTWRITEBYTECODE=1 python3 -I -B -W error deep-fields/scouting/cross-domain-operator-synthesis/verify_operators.py
PYTHONDONTWRITEBYTECODE=1 python3 -I -O -B deep-fields/scouting/cross-domain-operator-synthesis/test_mutations.py
(cd deep-fields/scouting/cross-domain-operator-synthesis && sha256sum -c SHA256SUMS)
```

All three invocations of `verify_operators.py` emit byte-identical JSON with zero bytes on stderr, `test_mutations.py` kills all 20 mutants (`20/20`) under `-O`, and `SHA256SUMS` pins every file in this folder.
