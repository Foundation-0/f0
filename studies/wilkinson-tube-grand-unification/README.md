# Universal Wilkinson-Tube Sign-Stability & Two-Tier Escalation

Five seemingly unrelated numerical failures — passive multiport $\mathbb{Q}[i]$ couplers losing passivity or masking internal resonances, AC power-flow and grazing orbital determinants flipping sign near singular noses, 4-bit quantised language-model logit margins reversing argmax under DC offsets, quantum bootstrap Hankel matrices producing false spectral exclusions at $K \ge 18$, and hardware FMA $2\times 2$ determinants breaking row-swap antisymmetry — are instances of a single geometric obstruction.

In every one of these settings, a downstream discrete verdict depends on the sign of a real scalar functional $\Phi(x)$ evaluated through a finite-precision or quantised surrogate $\widehat{\Phi}(o)$. Whenever the observable magnitude $|\widehat{\Phi}(o)|$ falls inside the certified worst-case perturbation radius $\rho_\varepsilon(o)$, the low-precision surrogate no longer determines $\operatorname{sgn}(\Phi(x))$ and silent sign flips occur. Outside that tube, no silent sign flip is algebraically possible.

This study strips away domain vocabulary to state the coordinate-free sign-stability, gauge-ejection, and optimal two-tier escalation laws, and verifies them through a single zero-float abstract operator (`CertifiedSignDecision`) instantiated across all five domains in dual independent implementations (isolated Python over $\mathbb{Q}$ and standalone ISO C11 with zero floating-point types, zero `<math.h>`, and zero explicit dynamic allocation in study code).

---

## 1. Exact Mathematical Framework

Let $\Phi : X \to \mathbb{R}$ be an exact scalar functional whose sign $\operatorname{sgn}(\Phi(x)) \in \{-1, 0, +1\}$ governs a discrete decision (passivity, stability, argmax selection, semidefinite feasibility, or orientation). Suppose an observable record $o$ yields a fast approximate value $\widehat{\Phi} = \widehat{\Phi}(o)$ together with a certified compatible uncertainty set $\mathcal{U}_\varepsilon(o) \ni x$. Define the exact error set and observable tube radius:
$$\mathcal{E}_\varepsilon(o) := \{\Phi(y) - \widehat{\Phi}(o) : y \in \mathcal{U}_\varepsilon(o)\}, \qquad \rho_\varepsilon(o) := \sup_{e \in \mathcal{E}_\varepsilon(o)} |e|.$$

### Theorem 1 — Universal Wilkinson-Tube Sign-Stability & Sharp Acceptance

1. **Zero-Flip Soundness.** If $|\widehat{\Phi}(o)| > \rho_\varepsilon(o)$, then $\operatorname{sgn}(\widehat{\Phi}(o)) = \operatorname{sgn}(\Phi(x))$ identically. Zero silent sign flips can occur outside the closed tube $\mathcal{T}_\varepsilon := \{o : |\widehat{\Phi}(o)| \le \rho_\varepsilon(o)\}$.
2. **Necessity / Sharpness.** A universally sound sign verdict from $o$ alone exists if and only if $|\{\operatorname{sgn}(\Phi(y)) : y \in \mathcal{U}_\varepsilon(o)\}| = 1$. Whenever the compatible set crosses zero ($\inf \Phi < 0 < \sup \Phi$ or touches $\Phi = 0$ with opposing sign), no purely local rounding-level heuristic can certify the sign without escalating to a tighter oracle.
3. **Sharp Factor-of-2 Acceptance Law.** If the true value satisfies $|\Phi(x)| > 2\rho_\varepsilon(o)$ and $|\widehat{\Phi}(o) - \Phi(x)| \le \rho_\varepsilon(o)$, then the observable guard strictly accepts: $|\widehat{\Phi}(o)| \ge |\Phi(x)| - \rho_\varepsilon(o) > \rho_\varepsilon(o)$. The factor $2$ is exact: at $|\Phi(x)| = 2\rho_\varepsilon(o)$, the admissible perturbation $\widehat{\Phi}(o) = \Phi(x) - \rho_\varepsilon(o) = \rho_\varepsilon(o)$ lands directly on the tube boundary and forces escalation.
4. **Exact Compositional Upstream-Drift Decomposition.** For a two-stage pipeline $F = B \circ A$ producing a perturbed intermediate representation $\widehat{h} = h + \delta h$ and approximate readout $\widehat{B}(\widehat{h})$, the total error splits identically as
   $$\widehat{B}(\widehat{h}) - B(h) = \underbrace{\big[\widehat{B}(\widehat{h}) - B(\widehat{h})\big]}_{\text{local readout error } \delta_{\mathrm{down}}} \;+\; \underbrace{\big[B(\widehat{h}) - B(h)\big]}_{\text{upstream state drift } \delta_{\mathrm{up}}}.$$
   Consequently, $\rho_{\mathrm{tot}} \ge \rho_{\mathrm{up}}^{\mathrm{proj}} - \rho_{\mathrm{down}}$: keeping a downstream head or router in exact precision zeroes $\delta_{\mathrm{down}}$ but cannot remove flips driven by upstream drift $\delta h$ (or crossing a piecewise boundary $\partial C$ when $\|\delta h\| \ge \operatorname{dist}(h, \partial C)$).

### Theorem 2 — Group-Action Representation Dichotomy (Class I vs Class II)

Let a transformation group $G$ act on representations $r$ of the input such that $\Phi$ is positively relatively invariant:
$$\Phi(g \cdot r) = a(g, r)\,\Phi(r), \qquad a(g, r) > 0,$$
while the finite-precision envelope $\rho_\varepsilon(g \cdot r)$ is *not* $G$-invariant. Define the orbit-minimal relative radius:
$$\eta_*(r) := \begin{cases} \inf_{g \in G} \dfrac{\rho_\varepsilon(g \cdot r)}{|\Phi(g \cdot r)|}, & \Phi(r) \neq 0, \\[6pt] +\infty, & \Phi(r) = 0. \end{cases}$$

- **Class I — Gauge-Ejectable / Conditioning-Fixable Cliffs ($\eta_*(r) < 1$):** The instance sits inside the raw tube ($|\widehat{\Phi}(r)| \le \rho_\varepsilon(r)$), yet a sign-preserving representation transform $g \in G$ ejects it strictly outside the transformed tube ($|\widehat{\Phi}(g \cdot r)| > \rho_\varepsilon(g \cdot r)$) without altering the underlying mathematical problem. Examples verified here: exact rounding-free dyadic congruence $M \mapsto D M D$ ($a = (\det D)^2 > 0$) on scale-exploded Schur and Hankel matrices; Mean-Centered Walsh-Hadamard rotation on DC-shifted activation blocks; and Dekker error-free `TwoProd` + Knuth `TwoSum` evaluation graphs restoring exact $2\times 2$ row-swap antisymmetry.
- **Class II — Intrinsic Boundary / Orbit-Invariant Obstructions ($\eta_*(r) \ge 1$):** No $g \in G$ can eject the instance. This includes exact discriminant boundaries $\Phi(r) = 0$ (singular internal admittances $\det Y_{II} = 0$, saddle-node voltage-collapse noses $\det J = 0$, rank-deficient Hankel boundaries, collinear $2\times 2$ rows, exact logit ties $z_{(1)} = z_{(2)}$), 1-sparse spikes invariant under the hyperoctahedral Walsh gauge, and irreducible upstream-drift floors. Class II cliffs intrinsically require precision escalation or an exact rational oracle.

### Theorem 3 — Optimal Two-Tier Escalation Law

Let $C_f$ be the fast-path cost, $C_g$ the tube-guard cost, $C_e$ the escalated exact-oracle cost, and $C_X$ the cost of running the exact oracle unconditionally. Under a certified zero-flip constraint, the optimal deterministic policy accepts the fast sign whenever $|\widehat{\Phi}(o)| > \rho_\varepsilon(o)$ and escalates if and only if $|\widehat{\Phi}(o)| \le \rho_\varepsilon(o)$. Its expected cost is
$$\mathbb{E}[C_{\mathrm{opt}}] = C_f + C_g + C_e \Pr\!\big(|\widehat{\Phi}(o)| \le \rho_\varepsilon(o)\big),$$
which strictly beats always-exact evaluation whenever $\Pr(|\widehat{\Phi}(o)| \le \rho_\varepsilon(o)) < (C_X - C_f - C_g) / C_e$. In probabilistic regimes where a soft misclassification loss $L$ replaces a hard zero-flip requirement, Bayes-optimal escalation triggers iff $L\,\Pr(\text{flip} \mid o) > C_e(o)$.

---

## 2. Five-Domain Unification Results (Exact Zero-Float Suite)

A single abstract decision routine — `CertifiedSignDecision.evaluate` in [python/universal_tube_oracle.py](python/universal_tube_oracle.py) and `certified_sign_decision` in [c/universal_tube_check.c](c/universal_tube_check.c) — evaluates all `1,100` cross-domain instances (`220` per domain: `50` cliff, `30` Class I gauge-ejectable, `40` interior & matched-null controls, `100` natural-distribution calibration with `5%` near-cliff rate). Every normal-range IEEE-754 binary32/binary64 rounding, FMA contraction, Dekker `TwoProd`, Knuth `TwoSum`, E2M1 block quantisation, and Bareiss determinant is emulated in exact rational integer arithmetic with zero floating-point operations.

| Domain | Exact Functional $\Phi$ | Class I Gauge $G$ | Cliff Flips (`ung -> grd`) | Class I Ejected | Controls (`flip/esc/n`) | Natural Esc (`%`) | Natural Flips (`ung -> grd`) | Matched Random Null Flips | Outside-Tube Flips |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **D1 `qi_coupler`** | $\det H = ad - b^2 - c^2$, $\operatorname{Re}\det Y_{II}$ | Dekker `TwoProd`+`TwoSum` | `21/50 -> 0` | `30/30` | `0/0/40` | `5/100` (`5.00%`) | `1 -> 0` | `1` | `0` |
| **D2 `ac_schur_orbit`** | $3\times 3$ Schur / nose $\det J$ | Dyadic congruence $D M D$ | `20/50 -> 0` | `30/30` | `0/0/40` | `5/100` (`5.00%`) | `5 -> 0` | `5` | `0` |
| **D3 `quant_logit_margin`** | $z_{(1)}-z_{(2)} = d^\top h$ (`E2M1 amax/6`) | Mean-Centered FWHT | `40/50 -> 0` | `30/30` | `0/0/40` | `5/100` (`5.00%`) | `5 -> 0` | `4` | `0` |
| **D4 `quantum_hankel`** | $4\times 4$ HHK Hankel $\det M^{(4)}$ | Dyadic congruence $D M D$ | `48/50 -> 0` | `30/30` | `0/0/40` | `5/100` (`5.00%`) | `5 -> 0` | `5` | `0` |
| **D5 `fma_det2x2`** | $2\times 2$ FMA $ad - bc$ (FP32/FP64) | Dekker `TwoProd`+`TwoSum` | `33/50 -> 0` | `30/30` | `0/0/40` | `5/100` (`5.00%`) | `5 -> 0` | `4` | `0` |
| **All 5 Domains Unified** | **Single `CertifiedSignDecision`** | **Domain-specific $G$** | **`162/250 -> 0`** (`64.8% -> 0%`) | **`150/150`** (`100%`) | **`0/0/200`** | **`25/500`** (`5.00%`) | **`21 -> 0`** | **`19`** (`90.5%` survive) | **`0 / 700`** |

Key exact invariants confirmed across all `1,100` instances:
- **Zero outside-tube flips:** `0 / 700` (`100.0%` exactness outside $|\widehat{\Phi}| \le \rho_\varepsilon$): `135` outside-tube instances in each of D1, D3, D4, and D5, plus `160` in D2 because the `25` `D2_cliff_schur` cases lie in the well-conditioned outside-tube control tail (`0` flips).
- **Total silent sign-flip elimination:** `298 -> 0` across the full `1,100`-instance suite (`0` envelope violations, `0` Factor-of-2 violations, `0` unsound gauge ejections).
- **Matched-rate random escalation null:** Escalating the exact same `25 / 500` (`5.00%`) budget uniformly at random leaves `19 / 21` (`90.5%`) natural silent flips unmitigated, whereas the Wilkinson tube eliminates all `21 / 21` (`100.0%`).
- **Bit-exact hardware FMA antisymmetry witnesses:** Across `220` D5 instances, fused `FMUL+FFMA` / `DMUL+DFMA` breaks $\det(c, d; a, b) = -\det(a, b; c, d)$ on `85 / 220` pairs — including the exact FP32 witness `(16391, 16390, 16394, 16393)` (`exact = +3`, `FMA = -1`, `swapped FMA = -4`, antisymmetry defect `-5`) and exact FP64 witness `(268435463, 268435464, 268435465, 268435466)` (`exact = -2`, `FMA = +6`, `swapped FMA = +8`, defect `+14`). Symmetrised Dekker `TwoProd` + `TwoSum` restores `0 / 220` antisymmetry violations across every D5 instance.
- **Factor-of-2 boundary sharpness:** At $\rho = 2^{-40}$ and $\Phi = 2\rho$, $\widehat{\Phi} = \rho$ lands strictly in the tube (`in_tube = 1`); increasing $\Phi$ by $2^{-90}$ (`1` exact ULP above $2\rho$) forces $|\widehat{\Phi}| > \rho$ (`in_tube = 0`) for every admissible perturbation.

---

## 3. Exact Cross-Pillar Transfers

### Transfer 1 — Impossibility of Permutation-Invariant NVFP4 Transform Gates & Optimal 1-Bit Loss-Difference Gate

Any gate that decides whether to apply or bypass a 16-point Walsh-Hadamard transform $H_{16}$ before E2M1 quantisation using only permutation-invariant block statistics (such as mean, variance, $\ell_2$ energy, $\max_i |v_i|$, or crest factor `2*c_amax^2 > c_ss && 48*mu^2 < c_ss`) is provably suboptimal under **both** fixed unit scaling and adaptive `amax/6` NVFP4 scaling.

On $\mathbb{F}_2^4$, consider four exact integer blocks that share the **identical sorted multiset** $\{-3^4, -1^8, 5^4\}$ (hence identical mean `0`, identical `amax = 5`, identical sum of squares `144`, and identical crest ratio):
- $x(a,b,c,d) = 4(-1)^{a+bc}\mathbf{1}_{d=0} + (-1)^d$
- $y(a,b,c,d) = 2(-1)^a + 2(-1)^b + (-1)^{a+b}$
- $z = \operatorname{swap}(x, 1, 6)$ (a single coordinate transposition of $x$)
- $w = [-3, -3, 5, 5, -3, -1, -1, -1, 5, 5, -1, -3, -1, -1, -1, -1]$

| Witness | Same Multiset | Fixed-Scale Loss `(L0, L1)` (`1/16` units) | Fixed Winner | Adaptive `amax/6` Loss `(L0, L1)` (exact $\mathbb{Q}$) | Adaptive Winner |
| :--- | :---: | :---: | :---: | :---: | :---: |
| $x$ | `{-3^4, -1^8, 5^4}` | `(64, 0)` | **Transform** (`-64`) | `(2/3, 0)` | **Transform** (`-2/3`) |
| $y$ | `{-3^4, -1^8, 5^4}` | `(64, 128)` | **Bypass** (`+64`) | `(2/3, 0)` | Transform |
| $z = \operatorname{swap}(x, 1, 6)$ | `{-3^4, -1^8, 5^4}` | — | — | `(2/3, 79/36)` | **Bypass** (`3.29x` worse if transformed) |
| $w$ | `{-3^4, -1^8, 5^4}` | `(64, 96)` | **Bypass** (`+32`) | `(2/3, 16/9)` | **Bypass** (defeats *both* scales simultaneously) |

Across `200` deterministic permutations of this exact multiset:
- The division-free crest gate produces `0/200` bypasses (because every permutation has identical `(mu, amax, ss)`).
- Under fixed scale, `166` permutations prefer transform, `9` prefer bypass, and `25` tie; always-transform incurs `224` (`1/16` units) regret and always-bypass incurs `7072`.
- Under adaptive `amax/6` scaling, `21` prefer transform and `179` prefer bypass; always-transform incurs exact regret `22915/144` (`~159.13`), always-bypass incurs `14`, a 50/50 random null incurs `1535/18` (`~85.28`), while the **1-bit exact signed loss-difference gate** (`sign(L1 - L0)`, same `0.0625 bpw` metadata overhead) achieves **`0` regret**.
- **Class II Complement (1-Sparse Hyperoctahedral Invariance):** Across `256/256` coordinate and diagonal sign-gauge trials on scaled 1-sparse spikes $4 S e_k$ (covering all `32` distinct signed spikes $\pm 4 e_k$), every unnormalised Walsh entry satisfies $|W_{16}(4 S e_k)_j| = 4$ identically (equivalently $|H_{16}(S e_k)_j| = 1/4$ under the orthonormal transform), confirming that 1-sparse spikes cannot be softened by any diagonal sign gauge before FWHT and genuinely require bypass.

### Transfer 2 — Dyadic Congruence + Fraction-Free Integer Bareiss Certified Middle Tier

Rounding-free dyadic congruence $M \mapsto D M D$ ($D_{ii} = 2^{e_i}$, $e_i = -\lfloor \lfloor \log_2 |M_{ii}| \rfloor / 2 \rfloor$) preserves Sylvester inertia identically while collapsing the dynamic range of intermediate Bareiss pivots before full arbitrary-precision rational arithmetic is ever needed. Across `60` severely scale-imbalanced $3\times 3$ Schur and $4\times 4$ quantum bootstrap Hankel matrices (`35` unique matrices: `30` distinct $3\times 3$ Schur matrices plus `5` distinct $4\times 4$ Hankel matrices repeated `6` times each across `s0 = idx mod 5`):
- Exact sign parity matches `60 / 60` (`raw_bareiss == eq_bareiss == exact_Q`).
- Raw un-equilibrated integer Bareiss overflows signed `int128` on `18 / 60` matrices (`3` unique overflowing Hankel matrices × `6`; peak pivot width `153` bits).
- After dyadic congruence $D M D$, peak pivot width drops to `103` bits with **`0 / 60`** matrices exceeding `int128`, enabling a fast fixed-width integer middle tier between IEEE-754 hardware and arbitrary-precision escalation.

---

## 4. Scope, Limitations & Next-Wave Falsifiable Predictions

**Scope & honest limits (`exact` vs `sampled`):**
- All `1,100` decision records, Transfer 1 witnesses/permutations, and Transfer 2 matrix checks are verified by exact zero-float rational oracles in both Python and ISO C11 (`exact` oracle).
- The `5%` natural-slice cliff rate is a controlled calibration benchmark illustrating Theorem 3's cost crossover and matched-null separation (`sampled` regime); live escalation rates depend on each workload's empirical near-boundary density.
- Theorem 1d highlights a genuine structural limit: local readout guards cannot eliminate sign flips caused by unmodelled upstream state drift $\delta h$ unless an explicit Lipschitz or correlated-Gram drift radius $\hat{L}\|\delta h\|$ is folded into $\rho_\varepsilon$.

**Testable next-wave predictions & kill gates:**
1. **Moving Affine Schur Exclusion Witnesses (Quantum Bootstrap):** Replacing frozen-point interval certification with linearised affine Schur complements around a base point $t_0$ should shrink conservative remainder width from $O(\|t - t_0\|^2)$ to $O(\|t - t_0\|^4)$ on certified Hankel exclusions. *Kill gate:* must reduce box-subdivision count by $\ge 2\times$ at zero false exclusions over exact $\mathbb{Q}$ Bareiss verification.
2. **Equivariant Dekker Two-Tier GPU Determinant & Fused 1-Bit `L1 - L0` NVFP4 Kernels:** Replacing naive FMA $2\times 2$ determinants with tube-guarded Dekker `TwoProd`+`TwoSum` should drop antisymmetry violations to `0` at $\le 10\%$ throughput overhead; replacing the permutation-invariant crest gate with the fused 1-bit signed `L1 - L0` selector at the same `0.0625 bpw` footprint should achieve zero block-selection regret at $\le 3\%$ kernel latency overhead. *Kill gate:* SASS audit confirming zero register spills plus bit-exact parity against the exact rational oracle.
3. **Drift-Aware Correlated-Gram Logit/Router Guards:** Augmenting diagonal output-head error envelopes with correlated activation covariance $\rho_{ij}^2 = d_{ij} C C^* d_{ij}^*$ and an upstream drift term $\hat{L}\|\delta h\|$ should cut false-safe rates in quantised mixture-of-experts routing relative to diagonal-only guards at matched escalation budget. *Kill gate:* must achieve $\ge 20\%$ fewer escalations at equal false-safe rate (or $\ge 2\times$ lower false-safe rate at equal escalation budget) against a matched-rate random and diagonal-only null.

---

## 5. Reproducibility & Dual-Oracle Verification

Run the complete self-contained verification suite (zero external dependencies beyond `gcc`, `python3`, and `sha256sum`):

```bash
bash studies/wilkinson-tube-grand-unification/check.sh
```

`check.sh` enforces seven fail-closed gates:
1. Strict ISO C11 compilation under both `-std=c11 -O2 -Wall -Wextra -Werror -pedantic-errors` and `-fsanitize=address,undefined` (zero `-lm`).
2. Static C11 purity check (`0` `float`/`double`, `0` `<math.h>`, `0` explicit dynamic allocation in study code) and Python AST purity check (`0` bare `assert`s, `0` float literals/calls, `0` float-library imports).
3. **5-way byte-identical parity** across `python3 -I -B`, `python3 -I -O -B`, `python3 -I -B -W error`, C11 `-O2`, and C11 ASan/UBSan, matching [results/unification_summary.json](results/unification_summary.json) and canonical stream digest `VERDICT_STREAM_SHA256=a8f220a4205e31dc39753fd88b28178e2396ebe850040b4b00bf301f4daea9f3`.
4. Independent raw rational decision-stream re-verification (`--verify-stream`) in both Python and C11.
5. **20/20 adversarial mutation kills** ([tests/test_universal_tube_mutations.py](tests/test_universal_tube_mutations.py)) verified across all three Python isolation modes and both compiled C11 binaries.
6. Zero `__pycache__` / `.pyc` residue check.
7. `sha256sum -c SHA256SUMS` manifest verification.
