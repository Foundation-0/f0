# Asymmetric Compute Moonshots: Full-Depth Five-Vector Research Preregistration

**Programme identifier:** `asymmetric-compute-moonshots-2026-12-14`  
**Preregistration date (UTC):** `2026-12-14`  
**Pre-execution claim status:** `CLAIMED` (Active Vectors 2–5); `OPEN` / `SHELVED` (Vector 1); `OPEN` / `RESERVE_GATED` (Optional Wild-Card Queue, Vectors 6–8)  
**Total sealed compute envelope:** `$600.73` (`60,073` exact integer cents across six heterogeneous compute pools; `$0.00` allocated to Vector 1; `$123.55` / `20.57%` held in gated reserve)

---

## 0. Unifying Thesis: The Certificate Layer of Science

An independent research programme holding `$600.73` of heterogeneous, time-bounded cloud compute is structurally dominated on any axis that rewards sheer training scale. If that budget is spent as a scaled-down copy of an industrial training lab—fine-tuning checkpoints for benchmark tables, running unstructured hyperparameter sweeps, or sampling unverified numerical approximations—every dollar buys an artifact that is obsolete on arrival.

The asymmetric unit of value sits one layer beneath fluency: **exact, independently recheckable verdicts**. Across quantum error correction, finite mathematics, numerical scientific computing, and low-bit hardware execution, production pipelines still rely on floating-point approximations whose soundness is assumed rather than proved. When a solver emits an uncertified bound, a zero-warning stability flag, or a roofline claim without hardware counters, the result remains a conjecture regardless of how much compute produced it.

Every active vector in this programme therefore shares a single operational pipeline:

$$\text{search / heuristic seed} \;\longrightarrow\; \text{dyadic or rational rounding } (D = 2^k) \;\longrightarrow\; \text{exact defect repair (Farkas / Sturm–Habicht)} \;\longrightarrow\; \text{zero-float certificate} \;\longrightarrow\; \text{finite Lean reflection}$$

Two architectural constraints enforce this discipline across all active spending:

1. **Stateless producer–verifier separation.** No certificate, counterexample, or numerical disagreement witness produced inside a stateful compute sandbox (`Daytona` or a GPU worker) counts as valid until an independent, stateless sub-second microVM (`Baseten`, cold start `~0.45 s`) reproduces the verdict from scratch using zero-float arithmetic (`int`, `fractions.Fraction`, zero-float ISO C11, or `leanchecker --fresh` with empty axiom footprint `[]`).
2. **Formalise the finite checker, never the analytic superstructure.** In formal verification, proving real spectral theory or semidefinite duality before any concrete witness exists absorbs weeks without generating a mathematical artifact. Formalisation is restricted to compact finite rational checkers verified via reflection in pure-`Init` Lean `4.36.0`; the verified rational certificate *is* the theorem.

### Hard Spending Exclusions

Six anti-patterns are banned before a single cloud cent is spent:

1. **No leaderboard fine-tuning.** Zero GPU-hours spent chasing generic benchmark rankings on small budgets; training runs are permitted only when testing a falsifiable mechanistic hypothesis against matched controls on top of an established specialist checkpoint.
2. **No float-only discovery.** Zero GPU-hours unless a downstream rationalisation path or exact hardware-truth oracle exists for the output.
3. **No symmetry-free brute force.** CPU sandboxes never sweep unstructured astronomical search spaces without exact symmetry breaking and sub-second candidate verification.
4. **No stochastic fuzzing on sub-second microVMs.** Stateless microVMs are pointed exclusively at deterministic exact oracles (certificate replay, polynomial-identity checks, flip-graph walks, compiler differential tests), never at noisy sampling loops.
5. **No analytic formalisation sinkholes.** Every Lean development targets a finite algebraic or rational verifier whose execution terminates on concrete witnesses.
6. **No sunk-cost urgency.** Expiring credits never justify negative-expected-value runs; all active allocations remain locked behind Hour-12 matched nulls and Hour-48 kill gates, with `20.57%` (`$123.55`) held in reserve and unspent funds returned unused if no arm clears its gate.

---

## 1. Vector 1 — Structural Biology & Protein Allosteric Mechanics

- **Execution status:** **`SHELVED / DEFERRED`**
- **Policy boundary:** **Zero cloud execution (`$0.00`, `0` cents across all six pools; `allow_cloud_execution = false`).** Cloud model providers actively discourage biological and protein-engineering workloads; out of strict respect for provider boundaries, this vector will not invoke cloud compute, cloud model endpoints, or automated biological execution.
- **Reason for full registration:** The underlying mathematical operator—exact boundary–interior Kron Schur-complement reduction of a weighted geometric spring Laplacian, coupled with Sturm–Habicht spectral inertia and $O(Nd^2)$ Faddeev–LeVerrier moment pushforwards—is the exact same operator family that governs electrical admittance networks in Vector 2 and coupled dynamical Jacobians in Vector 4. Recording the specification in full mathematical depth preserves the cross-domain operator correspondence without crossing any execution boundary.

### 1.1 Exact Bare Operators (Archived Specification)

Let a residue contact graph $G = (V, E)$ have $N = |V|$ coordinates $r_i \in \mathbb{R}^3$, unit displacement vectors $u_{ij} = (r_i - r_j)/\|r_i - r_j\|_2 \in S^2$, and positive spring stiffnesses $k_{ij} \in \mathbb{Q}_{>0}$ on $(i, j) \in E$. The anisotropic elastic-network weighted spring Laplacian (Hessian) $L \in \mathbb{Q}^{3N \times 3N}$ is

$$L \;=\; \sum_{(i,j)\in E} k_{ij}\, (e_i - e_j)(e_i - e_j)^\top \otimes u_{ij} u_{ij}^\top \;\succeq\; 0,$$

whose kernel on a rigid connected assembly is the six-dimensional space of global translations and infinitesimal rotations. Partitioning the vertex set into distinguished boundary sites $B$ (orthosteric and candidate allosteric pockets) and bulk scaffold sites $I = V \setminus B$ yields the block decomposition

$$L \;=\; \begin{pmatrix} L_{BB} & L_{BI} \\ L_{IB} & L_{II} \end{pmatrix}.$$

Eliminating the interior degrees of freedom on the orthogonal complement of the six rigid-body zero modes (or under exact rational Tikhonov regularisation $L_{II} + \epsilon I$ with $\epsilon \in \mathbb{Q}_{>0}$) gives the exact **Kron Schur-complement effective stiffness operator** on $B$:

$$\Lambda_{\mathrm{eff}} \;=\; L_{BB} - L_{BI}\, L_{II}^{-1}\, L_{IB} \;\in\; \mathbb{Q}^{3|B| \times 3|B|}.$$

Three exact algebraic quantities follow without floating-point diagonalisation:

1. **Sturm–Habicht spectral inertia:** For any rational threshold $\mu \in \mathbb{Q}$ and rank-$r$ local perturbation $\Delta L$, the exact inertia triple $\operatorname{In}(\Lambda_{\mathrm{eff}} - \mu I) = (n_+, n_0, n_-)$ is determined over $\mathbb{Q}$ by exact $LDL^\top$ / Sturm–Habicht sign changes, certifying allosteric stiffness shifts without eigensolver roundoff.
2. **Additivity of inertia under Schur elimination:** Whenever $L_{II}$ is nonsingular, Haynsworth's formula $\operatorname{In}(L) = \operatorname{In}(L_{II}) + \operatorname{In}(\Lambda_{\mathrm{eff}})$ links full-network stability directly to the reduced boundary operator.
3. **Index-to-continuum $O(Nd^2)$ Faddeev–LeVerrier resolvent pushforward:** Rather than summing $O(N^3)$ pairwise-triple contact determinants $\det G_{ijk}$ over local neighbourhoods, form the weighted directional covariance $S = \sum_{j} w_j u_j u_j^\top \in \mathbb{Q}^{d \times d}$ ($d = 3$). Then the elementary symmetric volume sums obey

$$\frac{1}{p!} \sum_{i_1, \dots, i_p} w_{i_1}\cdots w_{i_p} \det G_{i_1\dots i_p} \;=\; e_p(S) \;=\; [\lambda^p]\det(I_d + \lambda S),$$

and the directional resolvent expands exactly via the Faddeev–LeVerrier adjugate polynomials $B_m(S)$ in $O(N d^2)$ time:

$$\det(I_d + \lambda S)\, u^\top (I_d + \lambda S)^{-1} u \;=\; \sum_{m=0}^{d-1} \lambda^m\, u^\top B_m(S) u.$$

### 1.2 Archived Benchmarks, Matched Nulls & Kill Gates (Non-Executing)

Had this vector been active, evaluation would have targeted strictly held-out AlloBench allosteric-site ranking splits and ProTherm $\Delta\Delta G$ mutation-stability splits, tested against two matched nulls: (a) degree- and distance-distribution-matched random spring rewirings preserving contact count, and (b) isotropic uniform-stiffness Gaussian network baselines. It would have failed closed if exact $\Lambda_{\mathrm{eff}}$ response failed to separate from both matched nulls under Holm–Bonferroni correction or if rationalisation overhead prevented exact inertia certification on standard benchmark sizes. **Because Vector 1 is `SHELVED / DEFERRED`, none of these runs will execute; its hard machine-enforced budget cap is `$0.00`.**

---

## 2. Vector 2 — Finite-Length Quantum Error Correction (`qLDPC`) & Exact $\mathbb{Q}[i]$ Coupler-Crosstalk Certifiers

- **Execution status:** **`ACTIVE — PRIORITY 1`**
- **Allocation:** **`$94.00`** (`Daytona $60.00`, `Baseten $15.00`, `Nebius Token Factory $15.00`, `Hugging Face Cloud $4.00`, `Nebius B300 $0.00`, `Brev $0.00`)
- **Claim status:** `CLAIMED`

Finite-length quantum low-density parity-check (`qLDPC`) discovery suffers from two compounding numerical blind spots. First, candidate codes in the physically relevant regime ($n \in [36, 200]$, check weight $w \le 8$) are frequently reported with heuristic distance *upper bounds* from Monte-Carlo or BP-OSD searches rather than exact certified minimum distances, leaving undetected low-weight logical operators and error-floor traps. Second, the superconducting coupler lattices that realise non-local `qLDPC` checks are simulated in `float64` microwave circuits where near-degenerate parasitic modes and lossy terminations can mask passivity violations or shift resonance crossings silently.

### 2.1 Exact Bare Operators

1. **Group-algebra CSS orthogonality over $\mathbb{F}_2$:** For bivariate-bicycle, generalised-bicycle, and lifted-product parity-check matrices $H_X \in \mathbb{F}_2^{m_X \times n}$ and $H_Z \in \mathbb{F}_2^{m_Z \times n}$ generated from finite group rings $\mathbb{F}_2[G]$ with maximum row and column check weight $w \le 8$, exact CSS commutation requires

$$H_X H_Z^\top \;=\; 0 \pmod{2}.$$

2. **Exact dimension, Tanner girth, and certified minimum distance:** Exact logical qubit count follows from $\mathbb{F}_2$ row echelon rank:

$$k \;=\; n - \operatorname{rank}_{\mathbb{F}_2}(H_X) - \operatorname{rank}_{\mathbb{F}_2}(H_Z).$$

Tanner-graph girth $g$ and short-cycle multiplicities ($4$-cycles, $6$-cycles, elementary trapping sets) are enumerated exactly. Minimum distance $d = \min(d_X, d_Z)$, where

$$d_X \;=\; \min\bigl\{\operatorname{wt}(v) : v \in \mathbb{F}_2^n,\; H_Z v = 0,\; v \notin \operatorname{rowspan}_{\mathbb{F}_2}(H_X)\bigr\}$$

(and symmetrically for $d_Z$), is **certified** rather than merely upper-bounded: fast flip-graph / local-walk bursts find low-weight logical witnesses (upper bounds), while symmetry-broken $\mathbb{F}_2$ SAT cube-and-conquer and exact rational Farkas-pruned branch-and-bound emit exact UNSAT / infeasibility proofs certifying that no non-trivial logical operator of weight $< d$ exists.

3. **Exact Gaussian-rational $\mathbb{Q}[i]$ coupler-network Schur-admittance & passivity certifier:** Model a multi-port superconducting coupler lattice at rational angular frequency $\omega \in \mathbb{Q}_{>0}$ with rational element values ($C, L, G \in \mathbb{Q}_{>0}$) so the nodal admittance matrix lies exactly in $\mathsf{Y}(\omega) \in \mathbb{Q}[i]^{|V| \times |V|}$. Partitioning external qubit ports $P$ from internal coupler/parasitic nodes $I$ gives the exact Schur-complement reduced admittance matrix

$$\mathsf{Y}_{\mathrm{eff}}(\omega) \;=\; \mathsf{Y}_{PP}(\omega) - \mathsf{Y}_{PI}(\omega)\,\mathsf{Y}_{II}(\omega)^{-1}\,\mathsf{Y}_{IP}(\omega) \;\in\; \mathbb{Q}[i]^{|P| \times |P|}.$$

Passing to dimensionless normalised admittance $\tilde{\mathsf{Y}} = Z_0^{1/2}\mathsf{Y}_{\mathrm{eff}}Z_0^{1/2}$ (with rational port impedances) yields the exact scattering matrix $S = (I - \tilde{\mathsf{Y}})(I + \tilde{\mathsf{Y}})^{-1}$ (equivalently $S = (\tilde{\mathsf{Z}} - I)(\tilde{\mathsf{Z}} + I)^{-1}$) and the exact **Cayley passivity identity**

$$I - S^\dagger S \;=\; 2\,(I + \tilde{\mathsf{Y}}^\dagger)^{-1}\bigl(\tilde{\mathsf{Y}} + \tilde{\mathsf{Y}}^\dagger\bigr)(I + \tilde{\mathsf{Y}})^{-1}.$$

Consequently, exact physical passivity $I - S^\dagger S \succeq 0$ reduces without a single floating-point operation to checking Hermitian positive semidefiniteness of $\tilde{\mathsf{Y}} + \tilde{\mathsf{Y}}^\dagger \in \mathbb{Q}[i]^{|P|\times |P|}$ (embedded as a real $2|P|\times 2|P|$ symmetric matrix over $\mathbb{Q}$) via exact Sturm–Habicht / $LDL^\top$ inertia, alongside exact Foster residue positivity $\sum (-2i)\operatorname{Res}\mathsf{Z} = C^{-1}$ for lossless reactance synthesis and exact resonance-obstruction certificates across rational parasitic detuning grids.

### 2.2 Target Baselines & Benchmarks

- **Published qLDPC anchor:** `Gross [[144, 12, 12]]` bivariate-bicycle code ($w = 6$, rate $k/n = 1/12$, encoding efficiency $k d^2 / n = 12$).
- **Finite-length frontier:** Error Correction Zoo published Pareto envelope across $n \in [36, 200]$ and check weight $w \le 8$, targeting codes with exact certified $(n, k, d, w, g)$ matching or improving $k d^2 / n$ or short-cycle trapping-set resistance at fixed weight.
- **Coupler-crosstalk testbed:** Planar superconducting coupler graphs (tunable-coupler lattices, `0–\pi` and multi-mode parasitic ladders) compared directly against standard `float64` `SciPy` / SPICE nodal admittance solves.

### 2.3 Compute Plan (`$94.00`)

- **`Daytona` (`$60.00`):** Embarrassingly parallel group-algebra enumeration over $\mathbb{F}_2[G]$, symmetry-broken $\mathbb{F}_2$ SAT cube-and-conquer distance lower-bound certification, rational Farkas infeasibility pruning, and exact $\mathbb{Q}[i]$ Schur-admittance parameter sweeps.
- **`Baseten` (`$15.00`):** Stateless `0.45 s` microVM independent re-verification of every claimed $[[n, k, d]]$ SAT/UNSAT certificate and $\mathbb{Q}[i]$ passivity certificate, plus high-fan-out deterministic local-walk / trapping-set falsification bursts to kill fragile candidates early.
- **`Nebius Token Factory` (`$15.00`):** Candidate group-algebra polynomial ansätze and symmetry-breaking predicates routed strictly into exact $\mathbb{F}_2$ checkers (never accepted without exact verification).
- **`Hugging Face Cloud` (`$4.00`):** Short, controlled BP-OSD decoder benchmarks strictly on exact-certified codes to verify that certified distance and girth improvements translate to lower logical error rates under depolarising noise.

### 2.4 Matched Nulls & Kill Gates

- **Hour-12 matched null (`<= $5.00`):** (a) Certify exact $k$ and exact minimum distance $d$ on known small CSS anchors (`[[7, 1, 3]]` Steane and small bivariate/toric codes) with `100%` producer–microVM agreement; (b) Verify exact Cayley passivity $I - S^\dagger S \succeq 0$ and Foster residue sum over $\mathbb{Q}[i]$ on an analytical two-port reciprocal coupler network with `0` rational residual.
- **Matched random-code null:** Every candidate Pareto code is compared against degree-matched random quasi-cyclic / regular CSS lifts of identical $(n, w)$ under the exact same certified-distance and Tanner-girth pipeline.
- **Hard kill gates:**
  1. **Zero uncertified distance claims:** No $[[n, k, d]]$ code enters the results table without an exact UNSAT / branch-and-bound lower-bound certificate matching its logical-operator upper bound.
  2. **Pareto or structural separation:** Halt a code-construction family by Hour 48 if exact certified candidates fail to match or improve the Error Correction Zoo frontier at $n \in [36, 200], w \le 8$ (on $k d^2 / n$ or girth/trapping-set cleanliness at matched $(n, k, d, w)$) AND fail to beat the degree-matched random CSS null.
  3. **Coupler-crosstalk falsifier:** Halt the $\mathbb{Q}[i]$ coupler-discrepancy sub-branch if realistic parasitic parameter boxes show zero passivity or resonance-classification disagreements between exact $\mathbb{Q}[i]$ Schur inertia and `float64` solvers (record the robustness result honestly).
  4. **Strict replay parity:** Any single mismatch (`< 100%` parity) between a `Daytona` certificate and its fresh stateless `Baseten` microVM re-check halts downstream spend until diagnosed.

---

## 3. Vector 3 — Autonomous Frontier-Math Counterexample & Formal-Conjecture Certification Engine

- **Execution status:** **`ACTIVE — PRIORITY 1`**
- **Allocation:** **`$159.00`** (`Daytona $90.00`, `Nebius Token Factory $35.00`, `Baseten $20.00`, `Hugging Face Cloud $14.00`, `Nebius B300 $0.00`, `Brev $0.00`)
- **Claim status:** `CLAIMED`

Purely heuristic mathematical search burns compute on conjectures that cannot close; purely manual formalisation burns months on scaffolding before testing a single open problem. Vector 3 follows a **"guaranteed-floor plus unbounded-ceiling"** design: every search branch pairs an ambitious open-frontier strike with a rigorous, publishable certified table that finishes cleanly even if a decades-old record holds.

### 3.1 Exact Bare Operators

1. **Exact rational Farkas / Fourier–Motzkin infeasibility subtree pruner:** In combinatorial branch-and-bound and integer linear search, a subproblem $\{x : A x \le b,\; C x = d\}$ ($A, C, b, d$ rational) is pruned *if and only if* the solver emits explicit rational multipliers $(z, w) \in \mathbb{Q}_{\ge 0}^m \times \mathbb{Q}^r$ satisfying

$$z^\top A + w^\top C \;=\; 0, \qquad z^\top b + w^\top d \;<\; 0.$$

Every prune certificate is verified in exact integer arithmetic (clearing denominators cleanly) with zero floating-point tolerance, guaranteeing soundness by the Farkas lemma.

2. **Exact bilinear tensor-rank certification & symmetry-broken $\mathbb{F}_2$ SAT:** For matrix multiplication tensors $\langle m, n, p \rangle$, bilinear rank $R$ holds iff exact factor triples $(U, V, W)$ satisfy $\sum_{r=1}^{R} u_{r,ij} v_{r,jk} w_{r,ki} = \delta$ over $\mathbb{F}_2$ or $\mathbb{Z}$. Anchored on the exact Strassen null $\phi(\mathrm{mm}_{222}) \le 7$, the engine combines:
   - deterministic flip-graph local walks over $\langle 3, 3, 3 \rangle$ (stateless microVMs),
   - symmetry-broken $\mathbb{F}_2$ SAT cube-and-conquer modulo $(GL_4(\mathbb{F}_2))^3 \rtimes S_3$ targeting $\langle 4, 4, 4 \rangle \le 47$ (with the honest asymptotic caveat that an $\mathbb{F}_2$ rank improvement bounds $\omega$ over characteristic $2$ unless lifted to $\mathbb{Z}$), and
   - **guaranteed floor:** an exact certified bilinear lower-bound atlas for small rectangular formats ($\langle 2, 2, 3 \rangle$, $\langle 2, 3, 3 \rangle$) checked by finite Lean reflection.

3. **First Certified Kissing-Number Bracket Table ($d = 5 \ldots 16$):** Convert floating-point Delsarte and Bachoc–Vallentin semidefinite bounds into zero-float theorems via dyadic rounding ($D = 2^k$), exact rational projection onto linear constraints, Farkas-guided defect repair of residual negative eigenvalues, and exact Markov–Lukács / Sturm–Habicht weighted sum-of-squares positivity certificates—targeting certified upper bounds ($\tau_5 \le 44$, $\tau_6 \le 78$, $\tau_7 \le 134$, and through $d = 16$) paired with exact algebraic Gram / Krawczyk lower bounds for $\Lambda_9$, $BW_{16}$, and related packings. Even if no classical record falls, a complete machine-checked rational bracket table across $d = 5 \ldots 16$ is a permanent mathematical artifact.

4. **Finite-checker Pure-`Init` Lean `4.36.0` reflection & `SiliGoedel` batch synthesis:** Every finite certificate (counterexample witness, bilinear identity, Farkas UNSAT tree, rational Delsarte Gram matrix) is checked by a small kernel-verified Lean `4.36.0` reflection checker with `leanchecker --fresh` axiom footprint strictly equal to `[]`. For open conjecture proofs and lemma decompositions across the Erdős open-problem database and `formal-conjectures`, batch formal synthesis runs `Pass@64`–`Pass@128` using our open-weight prover checkpoints (`SiliGoedel-V3.2` / `V3.3`), with every candidate adjudicated exclusively by `leanchecker --fresh []`.

### 3.2 Target Benchmarks & Frontiers

- **Erdős open problems** (finite-witness combinatorial, graph-theoretic, and elementary number-theoretic targets amenable to exact SAT/ILP counterexample hunting or finite algebraic proofs).
- **`formal-conjectures` corpus** (formalised open statements suitable for exact counterexample synthesis or `SiliGoedel-V3.2`/`V3.3` `Pass@64`–`Pass@128` proof search).
- **Kissing-number & sphere-covering bounds** ($d = 5 \ldots 16$, anchored on exact $\tau_8 \le 240$ null).
- **Bilinear matrix-multiplication rank** ($\phi(\mathrm{mm}_{222}) \le 7$ null, $\langle 3, 3, 3 \rangle$ flip-graph, $\langle 4, 4, 4 \rangle \le 47$ cube-and-conquer, $\langle 2, 2, 3 \rangle$ / $\langle 2, 3, 3 \rangle$ certified floor).

### 3.3 Compute Plan (`$159.00`)

- **`Daytona` (`$90.00`):** Parallel symmetry-broken $\mathbb{F}_2$ SAT cube-and-conquer workers, exact rational Farkas branch-and-bound falsifiers, SDP dyadic rounding and defect-repair workers for kissing brackets, and `leanchecker --fresh` verification.
- **`Nebius Token Factory` (`$35.00`):** High-volume synthesis of symmetry-breaking predicates, combinatorial counterexample ansätze, and candidate formal proof outlines routed strictly into exact rational or Lean adjudicators.
- **`Baseten` (`$20.00`):** Sub-second `0.45 s` stateless microVM independent certificate replay, deterministic flip-graph local-search bursts on $\langle 3, 3, 3 \rangle$ / $\langle 4, 4, 4 \rangle$, and random-audit verification of Farkas prune certificates.
- **`Hugging Face Cloud` (`$14.00`):** Short `H200` / `A100` bursts for high-precision SDP warm-start seeds (prior to CPU rationalisation) and `SiliGoedel-V3.2`/`V3.3` `Pass@64`–`Pass@128` formal proof batches.

### 3.4 Matched Nulls & Kill Gates

- **Hour-12 matched nulls (`<= $5.00`):**
  1. Certify Strassen's exact $\phi(\mathrm{mm}_{222}) \le 7$ identity over $\mathbb{Z}$ and $\mathbb{F}_2$ in Lean `4.36.0` (`leanchecker --fresh []`).
  2. Certify the exact rational Delsarte kissing bound $\tau_8 \le 240$ with zero floats and `100%` stateless microVM replay.
  3. Audit the exact rational Farkas pruner across `1,000` known-feasible LPs and confirm **zero false prunes**.
- **Hard kill gates:**
  1. **Absolute zero-false-prune lock:** A single false prune on any known-feasible instance halts the Farkas pruner immediately; moreover, to justify continued compute on search benchmarks, it must deliver `>= 5x` branch-and-bound node reduction against an unpruned exact baseline on matched problems.
  2. **Guaranteed-floor pivot at Hour 48:** If $\langle 4, 4, 4 \rangle \le 47$ SAT cube-and-conquer shows no credible closure rate by Hour 48, halt the speculative SAT expansion and complete the certified rectangular bilinear lower-bound floor ($\langle 2, 2, 3 \rangle$, $\langle 2, 3, 3 \rangle$) plus the full $d = 5 \ldots 16$ certified kissing-number bracket table.
  3. **Zero unverified claims:** No conjecture proof or counterexample is reported unless verified by `leanchecker --fresh []` or a stateless microVM zero-float checker; any formalisation task whose reflection checker exceeds `500` lines of pure-`Init` Lean is halted before becoming an analytic sinkhole.

---

## 4. Vector 4 — The "Silent Binary64 Cliff" Atlas Across Production Open-Source Scientific Simulators

- **Execution status:** **`ACTIVE — PRIORITY 1`**
- **Allocation:** **`$136.00`** (`Daytona $90.00`, `Baseten $30.00`, `Nebius Token Factory $10.00`, `Hugging Face Cloud $6.00`, `Nebius B300 $0.00`, `Brev $0.00`)
- **Claim status:** `CLAIMED`

Production scientific software treats IEEE-754 `binary64` convergence flags (`info == 0`, positive minimum eigenvalue, non-intersecting collision ellipsoid) as ground truth. Near stability boundaries, saddle-node bifurcations, or near-degenerate eigenspaces, rounding error can invert a critical sign *silently*—returning `SAFE` or `STABLE` with zero warnings while the exact mathematical system is already unstable or intersecting. Vector 4 constructs a reproducible, exact-certified public Atlas of such silent `binary64` cliffs across five production scientific domains.

### 4.1 Exact Bare Operators

1. **Exact rational / dyadic Krawczyk interval-Newton certification:** To prove existence, uniqueness, and exact box enclosure of a nonlinear fixed point or equilibrium $F(x) = 0$ inside a rational box $X = [\underline{x}, \overline{x}] \subset \mathbb{Q}^n$ over parameter box $p \in [p^-, p^+]$, evaluate the Krawczyk operator strictly in exact rational or directed-rounding dyadic arithmetic:

$$K(X) \;=\; x_0 - Y F(x_0) + \bigl(I - Y F'(X)\bigr)(X - x_0),$$

where $x_0 \in \mathbb{Q}^n$ and $Y \in \mathbb{Q}^{n \times n}$ is an approximate inverse Jacobian. Whenever $K(X) \subsetneq \operatorname{int}(X)$, Banach contraction certifies a unique exact solution $x^* \in K(X)$ with zero floating-point assumptions.

2. **Sparse Kron Schur reduction + exact Sturm–Habicht / Sylvester inertia:** Given a symmetric Jacobian, Hessian, or linearised stability matrix $M(p)$ over parameter box $p \in [p^-, p^+]$ (reduced via sparse rational Kron elimination $S(p) = A_{11}(p) - A_{12}(p) A_{22}(p)^{-1} A_{21}(p)$ where interior degrees of freedom are strictly definite), exact Sturm–Habicht polynomial sign changes and exact $LDL^\top$ Sylvester inertia certify the exact triple $\operatorname{In}(M) = (n_+, n_0, n_-)$ over $\mathbb{Q}$.

   *Structural steelman note (power grids):* Linearised DC admittance matrices on connected power grids are symmetric positive-semidefinite M-matrices and therefore **cannot** suffer an indefinite sign-flip cliff. Genuine silent stability cliffs in power grids live in **nonlinear AC power-flow voltage-collapse Jacobians** (near saddle-node voltage collapse under $N-1$ and $N-2$ line contingencies) and **Kuramoto / swing-equation coupled-oscillator damping Hessians**, where Krawczyk certifies the exact operating-point angle/voltage equilibrium and Sturm–Habicht certifies the exact inertia of the evaluated Jacobian.

3. **Standalone zero-float ISO C11 verification oracles:** Every reported cliff witness ships with a minimal, dependency-free ISO C11 (and Python `fractions.Fraction`) zero-float verifier that checks the rational witness independently of `SciPy` / `LAPACK`, compiled under strict sanitisation and re-executed inside fresh stateless `Baseten` microVMs.

### 4.2 Target Production Simulators & Five Domain Classes

1. **Core numerical linear algebra:** `SciPy` / `LAPACK` (`dsyevd`, `dsyevr`, `scipy.linalg`, `scipy.optimize.root`) on ill-conditioned symmetric pencils, Schur complements, and near-degenerate spectra.
2. **AC power-grid voltage-collapse & swing stability:** Nonlinear AC power-flow Jacobians and Kuramoto swing-equation Hessians across standard IEEE `14`-, `30`-, `57`-, `118`-, and `300`-bus topologies under stressed loading and $N-1$ / $N-2$ contingencies.
3. **Orbital conjunction closest-approach certification:** Quadratic covariance-ellipsoid intersection and miss-distance sign certification (whether two uncertainty ellipsoids overlap at closest approach, certified via exact rational characteristic-pencil inertia and Krawczyk closest-point enclosure).
4. **Structural finite-element buckling:** Tangent-stiffness stability $K_T(\lambda) = K_0 + \lambda K_G$ across slender frame and truss assemblies near first critical buckling load $\lambda_{\mathrm{cr}}$.
5. **Stiff non-biological chemical ignition:** Low-dimensional stiff combustion / thermal-ignition ODE Jacobians (purely inorganic / hydrocarbon-free toy or standard thermal-explosion models such as Frank-Kamenetskii / Semenov stiff equilibria, zero biological pathways) near ignition blowup thresholds.

### 4.3 Compute Plan (`$136.00`)

- **`Daytona` (`$90.00`):** Parallel differential sweeps comparing production `float64` solvers against exact rational Krawczyk + Sturm–Habicht certificates across parameter boxes in all five domains, writing self-contained witness files.
- **`Baseten` (`$30.00`):** Stateless `0.45 s` microVM independent re-verification of `100%` of candidate witnesses (running both the production `float64` invocation to verify zero warnings / `SAFE` output AND the zero-float oracle to verify exact `UNSAFE` / sign flip).
- **`Nebius Token Factory` (`$10.00`):** Synthesis of stressed contingency scenarios and boundary harness templates strictly checked by exact oracles.
- **`Hugging Face Cloud` (`$6.00`):** Short batched `float64` solver sweeps where vectorised screening accelerates boundary localisation prior to CPU rational certification.

### 4.4 Matched Nulls, Strict Witness Classification & Kill Gates

- **Hour-12 planted-cliff matched null (`<= $5.00`):** Construct coupled parameterised systems with analytically known exact spectral margin $\delta \in \{10^{-12}, 10^{-14}, 10^{-16}\}$ against well-conditioned control boxes ($\delta \ge 10^{-4}$). Require `>= 5%` silent sign-flip detection at the planted near-boundary regime (confirming the cliff phenomenon is real and measurable under the test harness), `>= 95%` recovery on analytically planted flips, and strictly **`0%` false positives** on the well-conditioned $\delta \ge 10^{-4}$ null.
- **Strict witness taxonomy (honest scope boundary):** Every discrepancy is logged under one of two mutually exclusive categories:
  - **Category A (Headline Atlas Witness — Silent Cliff):** The production solver returns normal success (`info == 0` / converged / `STABLE` / `SAFE`) with **zero runtime warnings**, while the exact rational Krawczyk + Sturm–Habicht certificate proves the opposite sign or collision.
  - **Category B (Warned Ill-Conditioning):** The solver raises a convergence failure, condition-number warning, or non-zero status flag. Category B is archived for transparency and **never** counted as a silent cliff.
- **Hard kill gates:**
  1. **Domain-level falsification:** If `>= 10,000` near-boundary parameter boxes in any simulator domain yield `0` Category A witnesses, close that domain honestly and publish the verified `binary64` robustness certificate rather than loosening Category A.
  2. **100% stateless replay:** Any witness that fails to reproduce identically (exact zero-warning `float64` verdict AND exact zero-float refutation) inside a fresh `Baseten` microVM is discarded.
  3. **Zero null leakage:** Any single false positive on the well-conditioned $\delta \ge 10^{-4}$ null halts the oracle immediately for bug diagnosis.

---

## 5. Vector 5 — Cross-Organism Sleep-Phase Spectral Consolidation, Anti-Catastrophic Continual Learning & Blackwell Hardware Ground Truth

- **Execution status:** **`ACTIVE — PRIORITY 1`**
- **Allocation:** **`$88.18`** (`Nebius B300 $25.00`, `Hugging Face Cloud $16.00`, `Daytona $15.00`, `Brev $14.18`, `Baseten $10.00`, `Nebius Token Factory $8.00`)
- **Claim status:** `CLAIMED`

Continual learning in specialist neural models fails because sequential gradient updates overwrite orthogonal subspaces encoded by prior tasks, while post-training low-bit quantisation further distorts poorly conditioned weight directions. Meanwhile, claims about low-bit Blackwell (`sm_100` / `sm_120`) FP4/FP8 kernel speedups routinely omit the transform overhead of rotation/Hadamard pre-conditioning and rarely compare achieved throughput against an honest hardware roofline with root profiler counters. Vector 5 couples mechanistic sleep-phase consolidation on top of our existing open-weight specialist checkpoints with exact Blackwell hardware ground-truth measurement.

### 5.1 Exact Bare Operators

1. **Sleep-phase spectral damping (`WT-NREM`) vs generative replay (`REM`) vs unihemispheric split-weight consolidation (`USWS`):** Given a task update $\Delta W = U \Sigma V^\top$ on a linear layer or low-rank adapter, smooth spectral damping maps singular values $\sigma_i \mapsto f_\gamma(\sigma_i)$ (attenuating high-rank noise tails while preserving dominant principal singular directions), contrasted explicitly against:
   - `REM`: replay-regularised consolidation over past exact-verified trajectories, and
   - `USWS` (unihemispheric slow-wave consolidation): partitioning network parameters into an attention/routing hemisphere and a dense MLP hemisphere so consolidation operates on one hemisphere while the complementary hemisphere absorbs online plasticity, testing whether functional separation reduces catastrophic interference.

2. **Mean-Centered Fast Walsh–Hadamard Transform (`MC-FWHT`) + Damped Hessian Lattice Re-Snapping (`PC-WSC+DRQ`):** Prior to low-bit rounding, apply exact channel DC-centring followed by orthogonal blockwise `FWHT` to eliminate outlier spikes, then quantise under damped second-order curvature $H_a = H + a I$ ($a > 0$, removing the $a = 0$ singularity blowup) with exact lattice re-snapping.
   - *Explicit empirical safeguard:* Prior controlled ablations established that stacking pre-quantisation `WT-NREM` spectral damping directly in front of `PC-WSC+DRQ` double-counts $(H + a I)^{-1}$ curvature shrinkage and degrades perplexity. Every continual-learning + quantisation schedule therefore enforces a clean phase boundary (or an explicit cancellation control) and never naively composes both damping operators back-to-back.

3. **Strict assistant-token loss masking:** All sequential supervised and formal-proof fine-tuning runs compute cross-entropy strictly on assistant-output tokens (`labels = -100` on prompts/system prefixes) so continual forgetting reflects task-competence drift rather than prompt-template drift.

4. **Exact Blackwell hardware roofline & transform-tax operator (`sm_100` / `sm_120`):** Compare measured kernel latency $T_{\mathrm{achieved}}$ directly against the analytical hardware roofline

$$T_{\mathrm{roofline}} \;=\; \max\!\left(\frac{\text{FLOPs}}{\Pi_{\mathrm{peak}}},\; \frac{\text{bytes}}{BW_{\mathrm{mem}}}\right),$$

isolating (a) the exact achieved `MC-FWHT` transform tax in microseconds and fraction of matrix-multiply runtime, (b) root `ncu` warp-stall attribution on `sm_120`, and (c) numerical parity across FP16/BF16/FP8/FP4 reductions on `sm_100` (`B300`) and `sm_120` (`Brev`) against `H200` / `A100` controls.

### 5.2 Ancestry Floors, Target Checkpoints & Benchmarks

- **Ancestry-first stacking (no cold-start waste):** Build directly on our verified open-weight specialist line:
  - **`SiliGoedel-V3.2` $\to$ `SiliGoedel-V3.3`:** Established exact Lean ancestry floor of **`37/80` `Pass@4`** and **`73/320` verified Lean proofs**; every continual-learning or consolidation iteration is gated against non-regression on this exact floor.
  - **`SiliQwen4` & `SiliInkling`:** Secondary specialist targets testing cross-architecture transfer of `USWS` and `MC-FWHT` + `PC-WSC+DRQ` re-snapping across differing width/depth and attention/MLP ratios.
- **Sequential continual-learning benchmark:** A three-stage deterministic-verifier sequence (`Task 1`: formal Lean proof synthesis $\to$ `Task 2`: exact algebraic/symbolic problem solving $\to$ `Task 3`: deterministic code/kernel verification), evaluating backward transfer (retention of Task 1 after Tasks 2–3), forward transfer, and post-quantisation exact-verifier retention against Elastic Weight Consolidation (`EWC`) and fixed-budget experience replay.
- **Hardware ground-truth matrix:** Matched `MC-FWHT` + FP4/FP8 linear kernels profiled across `sm_120` (`Brev` root `ncu`/SASS), `sm_100` (`Nebius B300`), and `H200` / `A100` (`Hugging Face Cloud`).

### 5.3 Compute Plan (`$88.18` — Scarce Silicon Executed FIRST)

- **`Brev` (`$14.18`, execute FIRST in Hours 0–12):** Privileged root `ncu` stall attribution and `sm_120` SASS extraction on pre-registered `MC-FWHT` + FP4/FP8 kernels (zero exploratory profiling without a pre-registered hypothesis).
- **`Nebius B300` (`$25.00`, execute FIRST once service-account access is active):** Matched `sm_100` Blackwell FP4/FP8 roofline measurement, `MC-FWHT` transform-tax parity, and fast continual-consolidation throughput check.
- **`Hugging Face Cloud` (`$16.00`):** Targeted `H200` / `A100` sleep-phase consolidation experiments (`SiliGoedel-V3.2 -> V3.3`, `WT-NREM` vs `USWS` vs `EWC` vs Frobenius null) and `H200` roofline controls.
- **`Daytona` (`$15.00`):** Deterministic `leanchecker --fresh` and exact symbolic/code evaluation harnesses scoring every sequential checkpoint without stochastic grading.
- **`Baseten` (`$10.00`):** Stateless differential numerical-parity bursts comparing FP4/FP8 kernel outputs against exact reference reductions and independent Lean replay.
- **`Nebius Token Factory` (`$8.00`):** Controlled continual-task problem generation strictly filtered by deterministic verifiers.

### 5.4 Matched Nulls & Kill Gates

- **Matched Frobenius-norm null control (mandatory):** Every `WT-NREM` spectral-damping and `USWS` consolidation step MUST be tested against an isotropic Frobenius-norm-matched weight-decay / random-orthogonal-perturbation null of identical $\|\Delta W\|_F$ budget (in addition to `EWC` and replay). Any retention gain that vanishes against the Frobenius-matched null is falsified as trivial shrinkage.
- **Hard kill gates:**
  1. **Ancestry non-regression lock:** Any `SiliGoedel-V3.3` candidate scoring below `37/80` `Pass@4` or `73/320` Lean-verified proofs on the frozen anchor evaluation is rejected immediately.
  2. **Continual-learning separation gate:** Halt sleep-phase consolidation claims if neither `WT-NREM` nor `USWS` beats both the Frobenius-norm-matched null and `EWC` on backward-transfer exact-verifier retention across `>= 3` sequential tasks at matched compute, OR if `PC-WSC+DRQ` lattice re-snapping drops exact-verifier pass rate by `>= 1.0` percentage point relative to the consolidated `bf16` checkpoint.
  3. **Blackwell roofline & profiler gate:** Close the kernel-optimisation branch cleanly if achieved `sm_100`/`sm_120` throughput already lies within `5%` of the analytical roofline (no hidden kernel slack to exploit), OR if repeated `ncu` runs show `> 10%` stall-attribution variance, OR if measured `MC-FWHT` overhead exceeds the FP4 matmul speedup at target batch/sequence shapes.

---

## 6. Asymmetric Compute Allocation Matrix & Stage-Gated Governance

All budget figures are locked in **exact integer cents** (zero floating-point rounding). The `Hugging Face Cloud` pool is anchored conservatively at `$44.00` (`4,400` cents), within the `$40.33–$46.78` active approval envelope.

### 6.1 Exact-Cent Allocation Matrix

| EV Scarcity Rank | Compute Pool | Pool Total | Vector 1 *(SHELVED)* | Vector 2 *(qLDPC & $\mathbb{Q}[i]$)* | Vector 3 *(Math & Lean)* | Vector 4 *(Binary64 Atlas)* | Vector 5 *(Sleep CL & Blackwell)* | Gated Reserve *(20.57%)* | Strict "Do Not Spend If" Rule |
| :---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **1** | **Brev** *(`sm_120` root `ncu`/SASS)* | `$14.18` | `$0.00` | `$0.00` | `$0.00` | `$0.00` | **`$14.18`** | `$0.00` | Zero exploratory profiling without a pre-registered roofline or SASS hypothesis. |
| **2** | **Nebius B300** *(`sm_100` FP4)* | `$25.00` | `$0.00` | `$0.00` | `$0.00` | `$0.00` | **`$25.00`** | `$0.00` | Zero generic training; strictly matched `sm_100` FP4 + `MC-FWHT` ground truth once access is live. |
| **3** | **Daytona** *(parallel CPU sandboxes)* | `$299.60` | `$0.00` | `$60.00` | `$90.00` | `$90.00` | `$15.00` | `$44.60` | Zero unstructured grids; every sandbox must emit a rational certificate, SAT proof, or exact witness. |
| **4** | **Baseten** *(0.45 s stateless microVMs)* | `$99.99` | `$0.00` | `$15.00` | `$20.00` | `$30.00` | `$10.00` | `$24.99` | Zero stochastic fuzzing; strictly stateless independent verification, flip-graph walks & differential bursts. |
| **5** | **Hugging Face Cloud** *(H200/A100)* | `$44.00` | `$0.00` | `$4.00` | `$14.00` | `$6.00` | `$16.00` | `$4.00` | Zero leaderboard marathons; short SDP seeds, specialist consolidation & `H200` controls only. |
| **6** | **Nebius Token Factory** *(high-volume tokens)* | `$117.96` | `$0.00` | `$15.00` | `$35.00` | `$10.00` | `$8.00` | `$49.96` | Spend only where large candidate volume feeds a deterministic exact adjudicator. |
| — | **Column Total (USD)** | **`$600.73`** | **`$0.00`** | **`$94.00`** | **`$159.00`** | **`$136.00`** | **`$88.18`** | **`$123.55`** | **Reserve fraction: `12,355 / 60,073 = 20.57%` (`> 1/5` hard floor).** |
| — | **Column Total (Exact Cents)** | **`60,073`** | **`0`** | **`9,400`** | **`15,900`** | **`13,600`** | **`8,818`** | **`12,355`** | **Exact row & column conservation verified in `verify_preregistration.py`.** |

### 6.2 Three-Phase Zero-Waste Execution Timeline

1. **Phase 0 — Hours 0–12 (Scarce Silicon + Universal Matched-Null Gate; combined cap `<= $59.18`):**
   - **Time-critical scarce silicon (`$39.18` cap):** Execute `Brev` (`$14.18`, `sm_120` `ncu`/SASS) immediately and `Nebius B300` (`$25.00`, `sm_100`) as soon as service-account credentials are live, locking in cross-generation Blackwell hardware ground truth before credit expiry.
   - **Universal matched-null gate (`<= $20.00` total, `<= $5.00` per active vector):** Run all four Hour-12 matched nulls in parallel across `Daytona` and `Baseten` (Vector 2 exact small CSS distance & 2-port $\mathbb{Q}[i]$ passivity; Vector 3 exact Strassen-7, exact rational $\tau_8 \le 240$, and 1,000-LP zero-false-prune audit; Vector 4 planted $\delta \in \{10^{-12}, 10^{-14}, 10^{-16}\}$ sign-flip vs $\delta \ge 10^{-4}$ zero-FP null; Vector 5 `SiliGoedel-V3.2` anchor replay & Frobenius-null pipeline check). Any vector failing its matched null freezes immediately at `$0` further spend.
2. **Phase 1 — Hours 12–48 (Certified Production):**
   - Unlock active Vector 2–5 allocations strictly for Phase-0 passers. Every produced certificate or witness must pass `100%` stateless microVM re-verification before counting toward progress.
3. **Phase 2 — Hour 48+ (Hard Kill Gates & `$123.55` Reserve Redeployment):**
   - Apply every vector's quantitative kill gate ruthlessly. Shut down any dry branch and redeploy the `$123.55` (`20.57%`) reserve strictly to either (a) the highest verified-verdicts-per-dollar active vector, OR (b) one non-biological frontier wild card from Section 7 after it clears its own `<= $5.00` Hour-12 matched null. If no arm merits further spend, leave the reserve unspent.

---

## 7. Optional Frontier Wild-Card Queue (Vectors 6–8, Cloud-Safe & Reserve-Gated)

Three independent strategic analyses converged on the exact certificate-layer framework above and surfaced three strictly non-biological, cloud-provider-safe frontier candidates. None may draw cloud spend before Phase 2 reserve release (or explicit reallocation from a killed active arm) AND completion of its own `<= $5.00` 12-hour matched null.

### 7.1 Vector 6 (Priority Reserve #1) — Rigorous Quantum & Conformal Bootstrap Engine

- **Exact bottleneck & bare operators:** Numerical quantum and conformal bootstrap bounds decide moment-matrix positivity $M_d(y) \succeq 0$ in floating point, leaving published bounds as numerical conjectures rather than theorems. An exact energy lower bound $E_0 \ge \lambda$ becomes a theorem if and only if $H - \lambda = \sum_i q_i^\dagger q_i$ via an exact rational positive-semidefinite Gram matrix $Q \in \mathbb{Q}^{n \times n}$ certified with zero floats (exact rational $LDL^\top$ + Sturm–Habicht inertia `(n_+, 0, 0)` + Farkas-guided repair of residual negative eigenvalues + Schwartz–Zippel polynomial-identity falsification on stateless `Baseten` microVMs), paired with rational Rayleigh upper bounds $\langle\psi|H|\psi\rangle / \langle\psi|\psi\rangle$ and finite Lean reflection.
- **12-hour matched null & progression:** Hours 0–12 certify the exact harmonic-oscillator ground state $E_0 = 1$ for $H = p^2 + x^2$ (`[x, p] = i`) with zero floats; Hours 12–48 certify two-sided rational brackets for the quartic anharmonic oscillator $H = p^2 + x^2 + g x^4$ ($g \in \{0.1, 1, 10, 100\}$), double-well $H = p^2 + (x^2 - a^2)^2$, and fixed-cutoff two-matrix quantum mechanics, building an open rationalisation engine aimed directly at converting 3D Ising conformal bootstrap islands into exact theorems.
- **Kill gate:** Abort any coupling where exact gap-closure $\rho = (E_{\mathrm{cert}} - E_{\mathrm{triv}}) / (E_{\mathrm{float}} - E_{\mathrm{triv}}) < 0.5$ or certificate representation exceeds $10^7$ bits.

### 7.2 Vector 7 (Priority Reserve #2) — Verified GPU Compiler SASS Equivalence & Miscompilation Hunter

- **Exact bottleneck & bare operators:** Production GPU compilers (`NVCC -use_fast_math`, `Triton`, `TVM`) apply tiling, fusion, and floating-point reassociation passes checked by spot tests rather than formal proof or adversarial differential certification. Pairing Vector 5's privileged `sm_120` SASS capture (`Brev`) with finite Lean 4 algebraic equivalence proofs on safe regimes and `10,000` deterministic stateless `Baseten` differential fuzzing bursts targets concrete pass-induced divergences across FP16/BF16/FP8/FP4 reductions and matmul tiling orders.
- **Matched null & kill gate:** Validate the differential harness on known exact-equivalence identities (`0` false divergences) and planted reassociation divergences (`100%` recall). Close cleanly if `10,000` deterministic differential tests uncover zero out-of-bound miscompilations AND Lean certifies algebraic equivalence across the safe subset.

### 7.3 Vector 8 (Priority Reserve #3) — The Popper Machine: Automated Falsification Court for Machine-Generated Mathematics

- **Exact bottleneck & bare operators:** Automated mathematics benchmarks reward positive `Pass@k` rates while leaving unmeasured the dominant hazard of high-throughput mathematical generation: confident false conjectures and brittle proof sketches. Using `Nebius Token Factory` to generate `>= 20,000` candidate claims across four strictly exact-decidable families—rational polynomial inequalities, Krawczyk nonlinear root claims, rational Fourier–Motzkin/Farkas feasibility, and finite Lean lemma statements—`Daytona` runs parallel exact falsifiers, `Hugging Face Cloud` runs our `SiliGoedel` prover on surviving claims, and stateless `Baseten` microVMs independently re-verify every refutation witness (`leanchecker --fresh []` or exact rational witness; zero stochastic model-as-judge grading).
- **Matched null & kill gate:** Compare exact adjudication accuracy against generator majority-vote self-consistency on a frozen held-out slice, measuring **verified falsehoods killed per dollar**. Halt if exact falsifiers refute `< 2%` of high-confidence generated claims, OR `< 90%` of refutations reproduce identically on fresh stateless microVMs (target: `100%`), OR generator self-consistency matches exact adjudication accuracy, OR adjudication throughput drops below `1,000` candidates/hour.

### 7.4 Operator-Bridge Note & Explicitly Deferred Biological Proposals

- **Non-biological cryptographic bridge (deferred to follow-on queue):** Exact `fplll`/BKZ Gram–Schmidt floating-point drift detection and exact Faddeev–LeVerrier / Sturm / Delsarte distance bounds on classical $q$-ary lattices and LDPC codes directly share $\mathbb{F}_2$/$\mathbb{Q}$ operators with Vector 2 and Vector 4, and remain eligible for future non-bio follow-on work.
- **Held-out biological / bio-adjacent proposals (`SHELVED`, `$0.00`):** Exact-certified RNA/protein folding energy landscapes and biochemical reaction-network (MAPK / synthetic-biology) persistence proposals are explicitly held out at `$0.00` under the exact same zero-cloud-bio policy lock as Vector 1.

---

## 8. Pre-Execution Cryptographic Seal & Claim Discipline

All five deliverables in this directory (`PREREGISTRATION.md`, `README.md`, `preregistration_manifest.json`, `verify_preregistration.py`, `test_preregistration_mutations.py`) are sealed in `SHA256SUMS` prior to cloud execution. Any subsequent amendment to hypotheses, kill gates, budget ceilings, or Vector 1's `SHELVED` policy lock must be recorded as a dated, versioned addendum rather than silently editing the sealed pre-execution record. Every scientific outcome—positive certificate, tight minimal obstruction, or honest kill-gate closure—will be reported under the exact criteria locked above.
