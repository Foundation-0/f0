# Why the cliff moved, why a shift cannot repair it, and where the lattice ends

This is a second pass over the [findings](FINDINGS.md), asking why each result came out the way it did until the answer is a classical fact. Every step below is checked by [`verify_peel.py`](verify_peel.py), which uses the standard library only, imports nothing else from this study and reads just the numerical payload of `results/RESULTS.json`. It makes 6,271 exact checks and rebuilds [`PEEL_CERT.json`](PEEL_CERT.json), SHA-256 `5e4153245a0d9f2b7757d616775a58183e626d4e9e17953d0207d9e63da5482e`, byte for byte under `-I -B`, `-I -O -B` and `-I -B -W error`.

```
python3 -I -B verify_peel.py
```

Short version: none of the mechanisms is new. The separator, the two storage boundaries, the failure of a shift and the optimal abstention band all reduce to the binary64 rounding lattice, Sylvester's law of inertia and Weyl's inequality. What the pass adds is exact formulas for the two boundaries, a proof that the certificate's abstention band cannot be narrowed, and one measured gap, solver error outside the storage-only band, that tells you how to widen it.

## 1. Why the same $u\kappa$ intuition gave 0/22, 160/456 and 5/240

Rounding perturbs the operator, not the physical coordinate in which the hypothesis measured distance to singularity. For a symmetric operator Weyl gives $|\lambda_i(S+\Delta S)-\lambda_i(S)|\le\|\Delta S\|_2$, and for a simple nonsymmetric mode the first-order version carries $K_\mu=\|w\|\|v\|/|w^*v|$, so a sign error needs $|\mu|\le K_\mu\|\Delta S\|$. In the recorded AC runs this already holds with $K_\mu=1$ and the Frobenius drift: all 11 erring states (5 on IEEE 14, 6 on IEEE 30) have $|\mu|<\|\Delta S\|_F$, while 24 correct states below that line show it is necessary and not sufficient.

The cliff in a path coordinate $p$ is then the preimage of the drift ball under $\mu(p)$:

$$
\mu\approx\mu' p:\ \ |p|\lesssim K_\mu\eta/|\mu'|,\qquad\qquad \mu\approx b\sqrt g\ \text{(fold)}:\ \ g\lesssim (K_\mu\eta/b)^2 .
$$

The AC families sit on a fold. With the recorded $\min|\mu|/\sqrt g$ of 7.2532 and 0.69163 and largest drifts $4.69\cdot10^{-14}$ and $7.14\cdot10^{-14}$, the cliff sits below a load gap of $4.18\cdot10^{-29}$ for IEEE 14 and $1.07\cdot10^{-26}$ for IEEE 30. The requested range ended at $10^{-16}$, where the smallest ratio of mode to drift was still $2.98\cdot10^{6}$ and $1.92\cdot10^{5}$, and every sampled error sat at $10^{-31}$ or below. The swing paths enter the margin linearly, and 16 of the 19 distinct nonzero offsets on that grid lie at or below $2^{-44}$, the largest erring one at $2^{-46}$. So the contrast is where each grid was placed relative to one and the same drift ball, pulled back through a square root in one family and a line in the other. The universal law fails in physical coordinates only. In mode coordinates it is the classical perturbation bound.

Storage is different again, because it is a projection onto a lattice rather than a small continuous perturbation. When the decision boundary is a cancellation between stored numbers, as in $\det\begin{psmallmatrix}1+\delta&1-\delta\\1-\delta&1+\delta\end{psmallmatrix}=4\delta$, the sign disappears exactly when both entries round to the same float. When the boundary is a stored number itself, a factor entry or a retained pivot, monotone rounding keeps its sign down to underflow. Summing the two conjunction covariances only adds storage errors. The condition number is squared when a Gram matrix $FF^\top$ is formed from a factor, since $\kappa(FF^\top)=\kappa(F)^2$.

## 2. The exact storage boundary

Take a binary64 value $a>0$ with $e=\lfloor\log_2 a\rfloor$ and the block $\begin{psmallmatrix}a+\delta&a-\delta\\a-\delta&a+\delta\end{psmallmatrix}$, eigenvalues $2a$ and $2\delta$, so $\kappa=a/\delta$. Rounding is monotone, so the stored block stops being positive definite exactly when both entries round to $a$:

$$
\delta^*(a)=\begin{cases}2^{e-54} & a=2^e,\ \text{boundary included}\\ 2^{e-53} & \text{otherwise, included iff the significand of $a$ is even}\end{cases}
\qquad
\kappa^*(a)=\frac{a}{\delta^*}\in(2^{53},2^{54}] .
$$

The float spacing just below a power of two is half the spacing above it, so $\kappa^*=2^{54}$ exactly at powers of two, which is the study's $a=1$, and strictly less everywhere else. The verifier checks both sides and the tie on 73 values, 60 of them random 53-bit significands, and confirms the study block with third variance $1/100$ through exact inertia at $2^{-54}$, $2^{-54}\pm2^{-120}$ and $2^{-53}$. Its integer rounding routine agrees with correctly rounded integer division on 4,000 random rationals and 234 exact ties, subnormals included.

## 3. The exact collapse angle

Rotate a stored velocity $v$ by $\phi=2\arctan t$ toward $n\perp v$ with $|n|=|v|$. Component $i$ is $c_i(t)=((1-t^2)v_i+2tn_i)/(1+t^2)$ and reaches its rounding midpoint at the smallest positive root of

$$
(2s_iv_i+g_i/2)\,t^2-2|n_i|\,t+g_i/2=0,\qquad s_i=\operatorname{sgn} n_i ,
$$

where $g_i$ is the float gap from $v_i$ in the direction it moves, the smaller gap when it moves down from a power of two. Subtraction returns zero iff $t$ is at or below the smallest of these roots, and to relative order $\phi$

$$
\phi^*=\min_i \frac{g_i}{2|n_i|}.
$$

For $v=(4500,6000,0)$ rotating toward $(-6000,4500,0)$ both gaps are $2^{-40}$, the first component binds, and

$$
\phi^*\approx\frac{2^{-41}}{6000}=u\cdot\frac{4096}{6000}=2^{-53.5507}.
$$

The exact root of $(9000-h)t^2+12000t-h=0$, $h=2^{-41}$, bracketed within $2^{-380}$, gives an angle that rounds to $7.5791225147744018\cdot10^{-17}$ and matches the recorded 86-digit value to 85 decimals. At the root the first component lands exactly on the midpoint $4500-h$, and since 4500 has an even significand the boundary is included. A sweep of ten vectors confirms the minimum formula with either direction binding. For $(4096,3072)$ it is 3072 moving up, for $(1,1)$ the 1 moving down through the half-size gap, both at $2^{-54}$.

## 4. Why a shift cannot recover the sign

**Congruence versus shift.** Sylvester's law gives $\operatorname{In}(P^\top HP)=\operatorname{In}(H)$ for every nonsingular $P$, so permutations, bus orderings and orthogonal changes of frame never change the answer. A shift does: $\operatorname{In}(H+aI)$ counts eigenvalues against $-a$ instead of $0$. For every $a>0$ the map $H\mapsto\operatorname{In}(H+aI)$ is constant on $\{\lambda_{\min}(H)>-a\}$, a set holding both positive definite matrices and those with $\lambda_{\min}\in(-a,0]$, so no function of the shifted inertia can recover $\operatorname{sgn}\lambda_{\min}(H)$. A shift changes the verdict exactly when $a>-\lambda_{\min}(H)$, so any shift that matters is at least as large as the quantity whose sign was asked.

The verifier builds exact rational covariance ellipsoids $QDQ^\top$ in dimensions 3 to 5. Here $Q$ is a product of Pythagorean Givens rotations, so $Q^\top Q=I$ holds exactly. It computes inertia twice, by symmetric congruence elimination and by Descartes' rule on the real-rooted characteristic polynomial, and the two always agree. Results:

- 63 random rational congruences preserved inertia every time.
- All 105 shift tests flipped exactly when $a>-\lambda_{\min}$.
- 15 shifted inertias were shared by a positive definite and a non-positive-definite original.

On swing Hessians $A+wbb^\top$ for rings of 4 to 10 buses and 3×3 and 4×4 meshes, $\operatorname{sgn}\lambda_{\min}=\operatorname{sgn}(G+w)$ held exactly in all 42 cases, with $G=1/(b^\top A^{-1}b)$. Reordering buses changed nothing, and a shift of $2^{-40}$ turned exactly the offsets $0$, $-2^{-50}$ and $-2^{-100}$ positive definite on every graph, never $-2^{-10}$.

**Factor versus Gram matrix.** $F=\begin{psmallmatrix}1&s\\1&-s\end{psmallmatrix}$ gives $FF^\top=\begin{psmallmatrix}1+s^2&1-s^2\\1-s^2&1+s^2\end{psmallmatrix}$. With $s=2^{-k}$ the factor is stored exactly for every $k$, while the stored Gram matrix is singular exactly from $k=27$, that is $\kappa=2^{54}$ as in section 2. With $s=2^{-k}/3$ the rounded factor keeps the sign of its determinant through $k=1072$ and loses it only by underflow. Through the factor, the binary64 quadratic form had worst relative error $0.889u$ up to $\kappa\approx9\cdot2^{120}$. The same form evaluated exactly on the stored Gram matrix was already off by $1.7\cdot10^{-4}$ at $k=20$ and by 11% at $k=24$, before it went singular. This is why the retained-factor repair works.

## 5. The abstention band cannot be narrowed

Let $B$ be the stored matrix and $\mathcal U_\rho(B)=\{H=H^\top:\|H-B\|_2\le\rho\}$. A rule is sound when each decisive verdict holds for every $H$ in that set. The rule

$$
\text{PD}\iff B-\rho I\succ0,\qquad \text{not PD}\iff B+\rho I\not\succ0,\qquad \text{otherwise abstain}
$$

is sound by Weyl. It abstains exactly when $\lambda_{\min}(B)\in(-\rho,\rho]$. Every sound rule must abstain there too, because $B+\rho I$ (positive definite) and $B-\rho I$ (not) both lie in $\mathcal U_\rho(B)$. So this is the sound rule with the largest decisive coverage, and its band has width $2\rho$ in $\lambda_{\min}$, or $2\rho/s$ along a path where $\lambda_{\min}$ moves at rate $s$. Deciding needs two exact eliminations of dyadic matrices and no eigenvalue.

The study's radius bounds the Frobenius norm, a smaller set. There the sharp rule is to answer positive definite iff $\lambda_{\min}(B)>\rho$ and not positive definite iff $\|B_-\|_F\ge\rho$, where $B_-$ is the negative part. The reason is that the Frobenius distance to the semidefinite cone is $\|B_-\|_F$ and the nearest point is singular. The two rules coincide when $B$ has at most one negative eigenvalue, as in the swing models. With two, they part: the spectrum $(-\tfrac34\rho,-\tfrac34\rho,1)$ has $\|B_-\|_F^2=\tfrac98\rho^2$ and is decided by the Frobenius rule, where the spectral rule must abstain.

At $\rho=2^{-40}$ on 13 planted spectra, including $\pm\rho\pm2^{-90}$, the verifier tested 260 perturbations inside the ball: rank-one $\pm\rho vv^\top$, $\pm\rho I$, and random symmetric matrices scaled below $\rho$ in Frobenius norm. It found no false decisive verdict. Eight abstentions were each forced by the two witnesses, and abstention fell exactly on $(-\rho,\rho]$.

**Solver error is a separate term.** The certificate bounds storage, not a binary64 factorization of the stored matrix. In the recorded swing runs, 25 of the 1,418 erring solver calls happened where the exact certificate was decisive: 23 cast-route `dsyevd`, 1 cast-route `dpotrf` and 1 trigonometric `dsyevd`. None contradicted a certificate. A floating-point verdict therefore needs the band $\rho+\beta$, with $\beta$ a backward-error bound for the factorization actually used. The theorem above then applies with $\rho$ replaced by $\rho+\beta$.

## What this does not claim

No mechanism here is new. The formulas in sections 2 and 3 are elementary consequences of round-to-nearest-even, checked exactly for these families and the listed sweeps. The separator in section 1 explains the recorded data without predicting an exact onset, because $K_\mu$ was not measured. The solver count is a measurement on this software stack. Next steps are in [FUTURE_BACK_UNLOCKS.md](FUTURE_BACK_UNLOCKS.md).
