# Wilkinson tubes and stability sign errors in binary64

**The universal cliff hypothesis failed.** Neither AC benchmark lost the critical sign at a known state in the prescribed load range. Signed swing networks did lose it, even against the exact matrix of stored binary64 numbers. For conjunctions, rotation and the method of forming the relative velocity changed the outcome at the same condition number. A verified sign test can abstain and escalate. Adding a shift cannot recover an original sign or a lost direction.

Counts are fractions of deterministic grid points, deliberately concentrated near singularities. PD means positive definite. Permutations, branches and angles are paired measurements. These are not field failure probabilities. A width below is the **largest sampled absolute offset with an error**. An empty set is recorded as null. No interval between probes is presumed safe or monotone.

## What scales with unit roundoff

Write $u=2^{-53}$ and $S=D-CA^{-1}B$. To first order,

$$
dS=dD-dC\,X+CA^{-1}dA\,X-CA^{-1}dB,\qquad X=A^{-1}B .
$$

For blockwise relative perturbations at most $u$ in spectral norm, a first-order assembly scale is $uL$, with

$$
 L=\|D\|+\|C\|\|X\|+\|CA^{-1}\|(\|A\|\|X\|+\|B\|).
$$

Solves and products add backward errors. For a simple real mode $\mu$ with left and right vectors $w,v$, write $K_\mu=\|w\|\|v\|/|w^*v|$. A transverse dimensionless coordinate $t$ gives the **conditional** scale

$$
 \delta_t\ \sim\ u\,\kappa_{\rm Schur},\qquad
 \kappa_{\rm Schur}=K_\mu L/|\partial_t\mu| .
$$

This estimates susceptibility when errors have a component along the sensitive direction. It gives no matching lower bound. An extremely ill-conditioned positive diagonal can retain all its signs. The sufficient exclusion for a determinant change along $S+sE,\ 0\le s\le1$, is $\|E\|_2<\sigma_{\min}(S)$. For symmetric inputs Weyl gives the analogous eigenvalue bound. Neither statement includes later solver error unless that error is also bounded.

At a simple fold parameterized by $t$, $\lambda_*-\lambda\sim c t^2$ and $\mu\sim b t$. A fixed-state mode error of size $\eta$ corresponds to a **quadratic** load scale $c(\eta/b)^2$. Rounding the load or stopping on a residual can overwhelm this scale. A universal two-sided law $\delta_{\rm cliff}\asymp u\kappa_{\rm Schur}$ in the original physical coordinates is untenable.

## AC voltage collapse

The [14-bus](https://raw.githubusercontent.com/MATPOWER/matpower/8.1/data/case14.m) and [30-bus](https://raw.githubusercontent.com/MATPOWER/matpower/8.1/data/case_ieee30.m) data are the IEEE archive conversions in MATPOWER 8.1. The latter is distinct from the modified 30-bus OPF case. The offline tables retain the power-flow inputs. Both components of each admittance are rational. The [branch convention](https://matpower.org/docs/ref/matpower7.1/lib/makeYbus.html) uses $y=1/(r+jx)$, real tap $a$ with zero interpreted as unity, diagonal terms $(y+jb_c/2)/a^2,\ y+jb_c/2$, off-diagonal $-y/a$ and bus shunt $(G_s+jB_s)/100$.

All constant $P,Q$ demands scale by $\lambda$, including signed entries. Bus 1 balances active power. Other active generation and generator voltage setpoints stay fixed, without reactive limits, tap control or switching. The results concern the first local nose reached from the published base case. They do not establish a global solvability limit, an operating limit or dynamic stability.

A rectangular pseudo-arclength predictor and bordered Newton corrector cross a turning point. A 152-decimal-digit solve parameterizes the curve by one rectangular component, differentiates the tangent and locates zero load slope with negative second derivative and a nonsingular bordered matrix. Starting with the quadratic expansion on each sheet, independent multiprecision Newton solves target the same load. The oracle recomputes polar derivatives, reduces $J_R=J_{QV}-J_{Q\theta}J_{P\theta}^{-1}J_{PV}$ and checks the full determinant identity.

Bordered eigenpair refinement starts with a binary64 seed, then checks the residual and the sign of an independently computed determinant. Multiprecision symmetric elimination gives lower bounds 1.6 and 0.25 on the sums of the two lowest eigenvalues of the respective symmetric parts. By the trace on a two-dimensional invariant subspace, no pair of eigenvalues can have a smaller sum of real parts. The refined real root lies below half that bound, excluding a competing lower real part. Maximum absolute power-balance and eigenpair residuals were below $5.3\,10^{-130}$ and $6.0\,10^{-152}$. This is a high-precision numerical oracle without an interval proof of the nonlinear roots.

| Measurement | IEEE 14 | IEEE 30 |
|---|---:|---:|
| Local maximum load factor | 4.004502008320617159174 | 2.952491605289819167895 |
| Continuation points including base | 72 | 54 |
| Critical sign errors, either LU or eigenvalues, requested range | 0/22 | 0/22 |
| Largest $\kappa_2(J_{P\theta})$ there | 142.757 | 616.145 |
| Largest $\kappa_2(J_R)$ there | $6.00469\,10^8$ | $1.42210\,10^{10}$ |
| Largest Schur drift, Frobenius norm | $4.33100\,10^{-14}$ | $4.71827\,10^{-14}$ |
| Largest elimination-only drift | $2.01013\,10^{-14}$ | $1.42867\,10^{-14}$ |
| Range of absolute critical mode divided by square root of gap | 7.4391–7.4811 | 0.69699–0.69819 |
| Largest sampled wrong sign gap, eigenvalues | $10^{-32}$ | $10^{-31}$ |
| Largest sampled wrong sign gap, LU | $10^{-32}$ | $10^{-32}$ |

The fixed-state test rounds oracle angles and magnitudes, reassembles the polar Jacobian in binary64 and uses `dgesv`, SciPy LU and `eigvals`. Each sheet has a matched $10^{-4}$ gap control, eleven decades $10^{-6}$ through $10^{-16}$, then exponents 18, 20, 22, 24, 26, 28–34, 36 and 38. All four controls and 44 requested probes passed. Tiny exploratory gaps represent distinct high-precision states even where the binary64 load is identical.

On all 52 states per system, either solver erred on 5 and 6, respectively. Each had five positive verdicts on the negative sheet. IEEE 30 also had one false negative mode. Exact integer determinant signs of the assembled binary64 matrices agreed with LU throughout. Replacing the whole assembly by rounding the oracle Schur matrix once moved the largest eigenvalue-error gaps to $10^{-31}$ and $10^{-28}$.

Thresholding $u\kappa_2(J_R)$ at one caught all 5 and 6 errors but raised 7 and 12 additional alarms. Thresholding measured $\|J_{R,64}-J_R\|_F/\sigma_{\min}(J_R)$ at one caught the same errors with 11 and 13 additional alarms. The latter requires the oracle. Neither pinpointed onset. The least singular scale uses multiprecision inverse iteration, with the largest singular value estimated on the once-rounded oracle.

**Two separate traps.** Lower-triangle Cholesky on a nonsymmetric Jacobian implicitly mirrors one triangle. Explicit symmetrization also changes the problem. Both PD verdicts disagreed with the critical mode in 11/22 requested states per system, yet agreed with their own multiprecision inertia throughout.

Newton was warm-started separately on each sheet from the preceding larger gap. With infinity-norm residual tolerance $10^{-13}$ there were no wrong branch signs. Starting on the positive sheet at a gap of $10^{-6}$, each system nevertheless accepted all four probes $10^{-13}$ through $10^{-16}$ **above** its local maximum. The rounded loads were also above the maximum. Of eleven above-fold probes per network, tolerance $10^{-8}$ accepted nine, while $10^{-15}$ accepted none. A residual acceptance beyond the local fold does not certify a root. Track a bordered tangent and a load margin as well as the residual.

## Synchronization loss

The graphs are a four-cycle, six-cycle, equal-arm diamond with a Braess link, and the two IEEE topologies. These are equilibrium families for a swing model, with injections chosen as $\sum_j K_{ij}\sin(\theta_i-\theta_j)$. The tests concern local stiffness, without a claim of a fixed-injection Braess paradox. Base couplings are unity on the small graphs and $1/(xa)$ on the IEEE lines. Grounding bus 1 removes the rotation mode. The distinguished edges are 1–4, 1–6, 2–4, 2–4 and 2–6 respectively.

Give the two endpoints phases $\pm\phi$, all others zero, with $\phi=2\arctan t$. At $t=1/2$, $\cos\phi=3/5$ and $\cos 2\phi=-7/25$. Delete the distinguished edge and call the grounded positive Laplacian $A$, its endpoint incidence vector $b$ and $G=1/(b^TA^{-1}b)$. Congruence by $A^{-1/2}$ leaves an identity plus one rank-one term. Thus

$$
 H=A+wbb^T,\qquad \operatorname{sign}\lambda_{\min}(H)=\operatorname{sign}(G+w).
$$

This [effective resistance criterion](https://arxiv.org/abs/1408.2187) uses one solve with a positive network. Exact rational elimination and a separate fraction-free symmetric inertia computation agreed for every model. A negative edge alone is insufficient to imply instability.

The coupling path sets $K=K_0(1+\delta)$, $K_0=25G/7$ at the center. A second path on the three small graphs fixes $K_0$, varies $t=1/2+\delta$ and recomputes $G$. Each uses both signs of $2^{-p}$ for $p=10,30,40,44,46,48\ldots58,60,64,80$ and a separate exact zero. Three simultaneous row and column orderings test sensitivity without changing inertia. The paired null keeps the same phase calculation and replaces $w$ by $|w|$, keeping the other weights and the graph. It can be realized by equal endpoint phases and adjusted coupling. The production path evaluates trigonometry and assembles in binary64. The control casts each exact matrix entry once.

| Path and test | False PD on 456 indefinite | Rejected on 456 PD | Wrong PD / 912 | Largest sampled $\lvert\delta\rvert$ |
|---|---:|---:|---:|---:|
| Trigonometric, `dsyevd` | 160 | 100 | 260 | $2^{-46}$ |
| Trigonometric, `dpotrf` | 159 | 69 | 228 | $2^{-50}$ |
| Trigonometric, positive `slogdet` | 211 | 11 | 222 | $2^{-51}$ |
| Cast, `dsyevd` | 109 | 118 | 227 | $2^{-48}$ |
| Cast, `dpotrf` | 136 | 66 | 202 | $2^{-49}$ |
| Cast, positive `slogdet` | 113 | 68 | 181 | $2^{-50}$ |

The offsets parameterize different perturbations on the two paths. The largest trigonometric eigenvalue error offset on the phase path alone was $2^{-53}$. The determinant proxy is justified here only because at most one model eigenvalue can be negative. Trigonometric `slogdet` had 222 strict reversals and 5 zero outputs, the cast route 148 and 73. A zero output counts as a rejection in the table. At exact singularity, Cholesky returned success on 17/24 tests for each route. The corresponding spectral counts were 16/24 and 11/24. Each positive-weight control had **0/936** wrong calls per method.

On nonsingular trigonometric probes, the spectral and Cholesky PD verdicts disagreed 180/912 times. The counts by graph in the order above were 44/228, 45/228, 0/228, 34/114 and 57/114. The diamond's agreement hides 54 shared errors. The cast route had 183/912 disagreements.

**Where the sign changed.** Exact inertia of the stored dyadics separates assembly from solving. In the trigonometric path the determinant sign had already changed or become zero on 228/912 inputs. Against stored inertia alone, Cholesky accepted 21 indefinite cases and rejected 90 PD cases. The eigensolver made 173 wrong PD calls. These counts overlap the model errors and cannot be added to them.

For the four-cycle at $\delta=+2^{-51}$ the exact margin is $-3/29273397577908224$. Both model and stored inertia have one negative direction. Ordering the remaining buses as 3, 4, 2 gives Cholesky success and a lowest computed eigenvalue of $-3.16587\,10^{-16}$. For $-2^{-51}$ both matrices are PD, but reversed order fails at pivot 3 while the eigenvalue is $+1.51021\,10^{-16}$.

### What the certificate guarantees

Let $B$ be the exact stored matrix and $\rho$ an upward dyadic bound on $\|B-H\|_F$ obtained by integer square root. Exact positivity of $B-\rho I$ proves $H\succ0$. Failure of exact positivity for $B+\rho I$ proves $H$ nonpositive in at least one direction. Otherwise evaluate the rational margin or exact inertia. Among 304 nonsingular matrices before permutations, the trigonometric route certified 69 positive and 60 nonpositive, leaving 175 unresolved. The cast route certified 76 and 74, leaving 154. There were no incorrect decisive certificates. Exact fallback resolved every remaining sign for these families.

A separate shift search doubles $a$ until $B+(a-\rho)I\succ0$ exactly, which suffices for $H+aI\succ0$. The search gives a sufficient shift, without a minimality claim. It changes the target. Even a mathematically sufficient shift left one binary64 Cholesky rejection on the cast diamond phase path at $+2^{-56}$. The largest trigonometric assembly radius was $1.637\,10^{-14}$. A storage bound alone cannot certify a solver. One spectral call disagreed with a decisive trigonometric certificate.

## Exact discriminant and orientation

A simple zero and a repeated eigenvalue are independent events. The spectra $(0,2)$ and $(1,1)$ have respectively $(\det,\Delta)=(0,4),(1,0)$. For a real symmetric two-by-two matrix the exact discriminant is $(A_{11}-A_{22})^2+4A_{12}^2$. Repetition forces both terms to vanish, generically two constraints in this matrix space.

Two grounded paths used diagonals $1\pm ct$, off-diagonal $-d|t|$ and $(c,d)=(1,0),(7/25,24/25)$. Both have $\Delta=4t^2$. The test scores squared overlap with the exact lower-mode projector, invariant to the arbitrary sign of an eigenvector. Among 48 distinct-spectrum probes, 18 computed gaps vanished and 9 returned vectors were closer to the other mode. All 9 were ties. **No resolved mode swap and no PD loss** occurred. The two true repeats are unscored for orientation. A scalar shift leaves the discriminant and exact eigenspaces unchanged. At a tie, report the cluster subspace.

## Orbital conjunctions

**The scale matters.** A 5 m radial standard deviation and 1,000–5,000 m along-track standard deviation imply covariance condition numbers $4\,10^4$–$10^6$ for aligned axes with 50 m cross-track error. Higher ratios require additional thinning. The model uses two independent, co-oriented ellipsoids. Combined variances in radial, along-track and normal order are $2(r^2,L^2,50^2)$ in square metres, split by fractions $(0.4,0.6,0.45)$ and their complements. Stress cases fix $L=5000$ m and shrink $r$ down to $5\,10^{-6}$ m. The hard-body radius $r/5$ shrinks too. The extreme cases are numerical probes. These are synthetic closest approaches, without orbit propagation or event data.

Fifteen axis ratios, sixteen seeded random rational quaternion rotations, an aligned control and twelve angles are crossed with an isotropic null using the same miss, radius and velocities and variance $2L^2$ on each axis. Both speed magnitudes are 7,500 m/s. Write $\alpha=4\arctan(1/d)$ for the separation angle. The first velocity points along-track, the second rotates toward the normal. The exact encounter basis consists of the radial axis and the velocity bisector. The miss coordinates $(2r,L/3)$ are exactly perpendicular to relative velocity.

The [short-encounter probability model](https://www.nasa.gov/wp-content/uploads/2020/03/spaceflight_safety_handbook_for_operators_v1.5_aug201.pdf#page=48) integrates the projected Gaussian over a disk. It assumes a straight-line encounter and fixed covariance. Near-zero relative speeds here deliberately stress projection. The resulting probabilities test that mathematical model only and have no operational interpretation for long encounters.

The binary64 path rounds each Cartesian covariance separately, adds them, builds a plane by cross products, projects and explicitly symmetrizes. One path receives the relative direction directly. The other subtracts separately rounded velocities. Cholesky whitening, spectral whitening and pivoted `dgesv` evaluate $d_M^2$ and the disk integral with ten radial Gauss–Legendre nodes and 24 azimuths. Rejections, zero relative vectors and unavailable probabilities stay outside returned-value denominators.

### Where the errors appeared

* **3D signs.** Of 240 distinct randomly rotated anisotropic covariances, 5 lost PD on storage. Cholesky rejected 11, first sampled at $\kappa=2.25\,10^{16}$, and the eigensolver rejected 26, first at $10^{16}$. They disagreed on 29. Compared with exact stored inertia, Cholesky accepted one non-PD matrix and rejected seven PD matrices. Across 2,880 miss tests, `dgesv` returned 106 negative squared distances among 2,796 solutions, including 54 on exactly PD stored inputs. The first negative appeared at $2.25\,10^{16}$. All physical references were positive.
* **Through $10^{12}$.** For 960 randomized direct-direction probes, no 3D or projected sign failures and no probability errors above 10% occurred. The maximum relative Cholesky errors were $5.144\,10^{-5}$ in 3D squared distance and $1.052\,10^{-4}$ in probability. On the 384 physical-scale probes the maximum probability error was $8.465\,10^{-11}$.
* **Direct-direction stress.** All three probability methods first crossed 10% at sampled 3D $\kappa=2.5\,10^{15}$. Cholesky had 14/192 large errors there, with no PD rejections. At $d=5$, two rotations gave 11.123% and 2.252% error at that identical condition number and angle. The preceding tested $\kappa=9\,10^{14}$ had at most 8.099% Cholesky error. Projected Cholesky first rejected at $4.9\,10^{15}$, the spectral method at $10^{16}$. These are grid extrema, not unique thresholds.
* **Velocity subtraction.** Through $10^{12}$, 20 planes vanished and each method exceeded 10% on 164/940 returned probabilities despite zero PD rejections. The largest sampled angle with such an error was $4\arctan(10^{-13})$ radians. On the physical-scale subset the corresponding figures were 8 vanished, 30/376 and $4\arctan(10^{-16})$. Direction error can grow like $u/\alpha$ before any covariance solve.
* **Controls.** Aligned axes produced zero large errors on both paths, even at $10^{18}$. The isotropic null gave zero large errors in 3,060 direct and 3,000 subtraction returns per method. Sixty isotropic subtraction cases still lost the plane.

| Random anisotropic grid | Cholesky errors / returns | Spectral errors / returns | LU errors / returns | Projected PD disagreements |
|---|---:|---:|---:|---:|
| Direct relative direction | 447/2614 | 427/2653 | 500/2657 | 121/2880 |
| Subtracted velocities | 1236/2705 | 1220/2715 | 1261/2725 | 58/2820 |

Errors in the table mean strict relative probability error above 10%. The condition numbers label the original 3D covariance. Each exact projected condition number is recorded separately.

### Two exact storage boundaries

1. A fixed 45-degree principal frame has a block with diagonal $1+\delta$, off-diagonal $1-\delta$ and a third variance $1/100$. Near zero the true condition number is $1/\delta$. For $0<\delta\le2^{-54}$ both entries round to one, including the tie. Immediately above this boundary, the off-diagonal becomes $1-2^{-53}$. The two sides and tie were checked with offsets $0,\pm2^{-120}$. Cholesky switches at **$2^{54}$** in this normalization.
2. Rotate the velocity $(4500,6000,0)$ by $2\arctan t$ in its plane. With $h=2^{-41}$, the first component reaches its rounding midpoint at $(9000-h)t^2+12000t-h=0$. The other component still rounds back. The positive root yields an angle of $7.5791225147744018\,10^{-17}$ radians. Subtraction loses the entire direction at and immediately below this angle. Exact rational probes bracket the root within $2^{-190}$ in $t$.

### A repair with a checkable error bound

Keep the covariance factors and relative direction before rounding. In this family the exact basis gives projected diagonal $D$ directly. Two scalar divisions evaluate the projected quadratic form. Rational Schur recursion independently checks the 3D and 2D forms. The characteristic cubic discriminant of every exact covariance agrees with the squared product of its three pairwise eigenvalue gaps. The isotropic null has zero discriminant and remains PD. On 193/255 anisotropic matrices including aligned controls the exact assembly radius was smaller than the minimum variance. For all 255, adding that radius to the stored matrix in exact arithmetic sufficed for PD. That fact alone gives no probability accuracy guarantee.

For disk radius $R$, miss $x$ and unit disk coordinates $z$, factor out $R^2\exp(-q/2)/(2\sqrt{\det D})$, with $q=x^TD^{-1}x$. The remaining uniform-disk expectation is of
$\exp(\sum_i h_i z_i+k_i z_i^2)$, where $h_i=Rx_i/D_i$ and $k_i=-R^2/(2D_i)$. Odd monomials vanish. The even moments are

$$
 E[z_1^{2i}z_2^{2j}]=\frac{(2i)!(2j)!}{4^{i+j}i!j!(i+j+1)!}.
$$

The 112-decimal-digit reference keeps degree 144. A centered isotropic case also checks the independently known value $1-\exp(-R^2/(2\sigma^2))$ for isotropic variance $\sigma^2$. A second rational computation keeps degree 28. With $M=\sum_i(|h_i|+|k_i|)<1$, every omitted monomial comes from exponent powers at least 15. Their absolute sum is bounded by $M^{15}/[15!(1-M/16)]$. Integer square root and a positive exponential series with geometric tail enclose the remaining factors. The largest relative enclosure width was below $1.069\,10^{-22}$. All 10% decisions were separated from the threshold by rational comparisons.

The retained-factor calculation reuses a two-axis diagonal solve and the same binary64 quadrature. The maximum rational upper bound on its relative probability error across the three methods and 360 distinct parameter combinations was **below $6.854\,10^{-16}$**. Exact projection identities were checked for all 6,120 rotated pairs including controls. This repair requires the uncollapsed inputs and the specified geometry. If only a singular rounded matrix or two identical rounded velocities survive, flag the input and request better data.

## Reproduction and limits

From the experiment directory, set `PYTHON` to the absolute executable name of the study virtual environment. Run the following command.

```bash
CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 "$PYTHON" -I -B run_all.py
```

The runner pins numerical libraries to one thread, checks the source syntax tree, exercises known-inertia congruences and a centered Gaussian disk, and compares the complete outputs of three isolated interpreter modes byte for byte. All matched. The combined peak memory estimate was 144,752,640 bytes. Different LAPACK builds, rounding paths or operation orders may move measured extrema.

`RESULTS.json` contains the complete probe records, oracle checks, exact rational bounds, traces, denominators, source hashes and mode digests. Inertia triples are ordered negative, zero, positive. Angle denominators $d$ identify $\alpha=4\arctan(1/d)$. Each orbital reference key combines axis ratio, isotropic flag and $d$. `DESIGN.md` records the comparison plan. The reusable decisions are to test the original operator, protect geometry before subtraction, and escalate unresolved signs to a calculation that still has the original inputs.

