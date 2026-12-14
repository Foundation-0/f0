# Asymmetric Compute Moonshots: Five-Vector Preregistration

A small, time-bounded pool of heterogeneous cloud compute—`$600.73` across ephemeral CPU sandboxes, sub-second stateless microVMs, targeted GPU bursts, high-throughput token generation, and scarce root-profiling silicon—cannot win by imitating a billion-dollar training run, because any undifferentiated scaling curve favours the larger wallet. What it *can* produce is an asymmetric unit of scientific value that large labs routinely leave unbuilt: **exact, independently recheckable verdicts**—zero-float rational certificates, machine-checked finite counterexamples, silent numerical failure witnesses, and measured hardware ground truth anchored to an honest roofline.

This directory seals a five-vector research programme cryptographically prior to cloud execution.

## Vector Roster & Execution Status

| Vector | Domain & Core Operator | Execution Status | Allocation (USD) | Primary Output |
| :--- | :--- | :--- | ---: | :--- |
| **Vector 1** | Structural Biology & Protein Allosteric Mechanics *(weighted elastic Laplacian $L \in \mathbb{R}^{3N \times 3N}$, Kron Schur complement $\Lambda_{\mathrm{eff}}$, Sturm–Habicht inertia, $O(Nd^2)$ Faddeev–LeVerrier resolvent)* | **`SHELVED / DEFERRED`** *(zero cloud execution; discouraged by cloud model providers)* | `$0.00` | Archived theoretical specification only |
| **Vector 2** | Finite-Length `qLDPC` Codes & Exact $\mathbb{Q}[i]$ Coupler-Crosstalk Certifiers *(CSS $H_X H_Z^\top = 0$, exact $k, d$, girth, $\mathbb{Q}[i]$ Schur admittance $\mathsf{Y}_{\mathrm{eff}}$, passivity $I - S^\dagger S \succeq 0$)* | **`ACTIVE — PRIORITY 1`** | `$94.00` | Exact certified $[[n, k, d]]$ codes & $\mathbb{Q}[i]$ crosstalk certificates |
| **Vector 3** | Autonomous Frontier-Math Counterexample, Certification & Popper-Court Engine *(Farkas subtree pruning, $\mathbb{F}_2$ SAT bilinear rank, rational Delsarte kissing brackets, Pure-`Init` Lean `4.36.0` reflection, `SiliGoedel-V3.2`/`V3.3`)* | **`ACTIVE — PRIORITY 1`** | `$159.00` | Certified kissing/bilinear tables, exact refutations & formal proofs |
| **Vector 4** | The "Silent Binary64 Cliff" Atlas Across Production Open-Source Simulators *(rational/dyadic Krawczyk enclosure, Kron Schur + Sturm–Habicht inertia, ISO C11 zero-float oracles)* | **`ACTIVE — PRIORITY 1`** | `$136.00` | Reproducible zero-warning false-`SAFE` / false-`STABLE` witnesses |
| **Vector 5** | Cross-Organism Sleep-Phase Spectral Consolidation, Anti-Catastrophic Continual Learning & Blackwell Hardware Ground Truth *(`WT-NREM`, `USWS`, `MC-FWHT`, `PC-WSC+DRQ`, `SiliGoedel-V3.2 -> V3.3`, `sm_100`/`sm_120` `ncu`/SASS)* | **`ACTIVE — PRIORITY 1`** | `$88.18` | Continual-learning separation vs Frobenius/EWC nulls & FP4 roofline ground truth |
| **Reserve** | Gated Falsification & Optional Frontier Wild-Card Queue *(20.57% held back until Hour-48 kill gates; cloud-safe Vectors 6–8: Quantum Bootstrap, GPU SASS Equivalence, Popper Machine)* | **`GATED RESERVE`** | `$123.55` | Redeployment to highest certificate density or reserve-gated Vectors 6–8 |
| **Total** | Six heterogeneous compute pools (`60,073` exact integer cents) | **Pre-Execution Seal (`CLAIMED`)** | **`$600.73`** | Cryptographically locked in `SHA256SUMS` |

## Package Contents

- [`PREREGISTRATION.md`](PREREGISTRATION.md) — Full mathematical specification of all five vectors, exact bare operators, matched nulls, hard kill gates, the exact-cent compute allocation matrix, spending exclusions, and the reserve-gated non-biological wild-card addendum.
- [`preregistration_manifest.json`](preregistration_manifest.json) — Machine-readable schema locking every vector status, `$0.00` Vector 1 execution lock, exact integer-cent pool sums, Phase-0 caps, kill gates, and non-biological wild-card constraints.
- [`verify_preregistration.py`](verify_preregistration.py) — Zero-dependency, zero-float, zero-bare-`assert` validator verifying schema consistency, exact rational budget conservation, Vector 1's `SHELVED` lock, public hygiene, and `SHA256SUMS`.
- [`test_preregistration_mutations.py`](test_preregistration_mutations.py) — Adversarial negative-control suite confirming that 14 independent corruptions (activating Vector 1, leaking a cent across pools, dropping a kill gate, injecting a bio wild card, tampering a sealed byte, or tripping public hygiene) fail closed under `-I -B`, `-I -O -B`, and `-I -B -W error`.
- [`SHA256SUMS`](SHA256SUMS) — Pre-execution cryptographic digest sealing the specification, manifest, validator, and mutation suite before any cloud dollar is spent.

## Independent Verification

Every script runs offline with Python's standard library alone, emits deterministic JSON with zero stderr, and preserves byte-identical output across normal, optimised (`-O`), and strict-warning (`-W error`) execution:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -I -B programs/asymmetric-compute-moonshots/verify_preregistration.py --check-sums
PYTHONDONTWRITEBYTECODE=1 python3 -I -O -B programs/asymmetric-compute-moonshots/verify_preregistration.py --check-sums
PYTHONDONTWRITEBYTECODE=1 python3 -I -B -W error programs/asymmetric-compute-moonshots/verify_preregistration.py --check-sums
PYTHONDONTWRITEBYTECODE=1 python3 -I -B -W error programs/asymmetric-compute-moonshots/test_preregistration_mutations.py
(cd programs/asymmetric-compute-moonshots && sha256sum -c SHA256SUMS)
```

## Claim Discipline

Under the `Foundation-0` claim vocabulary, every empirical hypothesis and target frontier inside `PREREGISTRATION.md` is **`CLAIMED`** (or **`OPEN`** for Vector 1, which does not execute), because no cloud results exist at the moment of sealing. Only the mechanical consistency of the manifest, exact integer-cent budget conservation, Vector 1's `$0.00` lock, mutation rejection, and `SHA256SUMS` integrity are **`VERIFIED`** by the local checker.
