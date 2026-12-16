# Stability signs near singularity in binary64

Vector 4 of the [asymmetric compute programme](https://github.com/Foundation-0/f0/pull/89) asked whether there is a universal cliff, a gap of order $u\kappa$ below which any near-singular stability operator loses its critical sign once it is stored and solved in double precision. There is not. The AC power-flow benchmarks kept their sign throughout the requested range, while signed swing Hessians and conjunction covariances did lose it, at offsets that depend on rotation, bus order and how the matrix was assembled rather than on condition number alone. So the hypothesis is falsified as a universal law and survives only as a local, family-specific effect, which is the more useful thing to know because it tells you where a sign test has to abstain instead of answer.

Every count below is a fraction of deterministic grid points packed near singularities, not a failure rate in the field. The full derivations and tables are in [FINDINGS.md](FINDINGS.md); the comparison plan, fixed before any count was inspected, is in [DESIGN.md](DESIGN.md).

## What happened

**AC power flow, IEEE 14 and 30 bus.** Uniform constant-power load scaling up to the first local maximum (load factors 4.004502008320617 and 2.952491605289819), checked against a 152-digit fold oracle. In the requested range, gaps from $10^{-6}$ down to $10^{-16}$ below the nose, LU and eigenvalue verdicts lost the critical sign on 0/22 states per system. Errors did appear, on 5 and 6 of 52 states, but only at sampled gaps of $10^{-31}$ and smaller, because the fold makes the load scale quadratic in the mode error and that pushes the cliff far past where $u\kappa$ predicts it. Two traps sit beside this and are not rounding at all: lower-triangle Cholesky on the nonsymmetric Jacobian, and explicit symmetrization, each disagreed with the critical mode on 11/22 requested states while agreeing with their own exact inertia, since each quietly changes the operator.

**Swing (Kuramoto) Hessians.** Here the sign is lost. On 456 indefinite Hessians the trigonometric binary64 route was called positive definite by `dsyevd` 160 times, `dpotrf` 159 and `slogdet` 211; casting each exact entry once gave 109, 136 and 113. The matched positive-weight controls had 0/936 wrong calls per method. Exact inertia of the stored dyadic matrix separates what assembly broke from what the solver broke, and the two overlap rather than add.

**Orbital conjunction ellipsoids.** 5 of 240 rotated anisotropic covariances stopped being positive definite on storage, and pivoted `dgesv` returned 106 negative squared Mahalanobis distances out of 2,796. Collision probabilities from subtracted velocities were off by more than 10% on 1,236 of 2,705 returned Cholesky values, because the relative direction is lost before any covariance is touched. Two storage boundaries are exact: $\kappa = 2^{54}$ for a 45-degree block, and a separation angle of $7.5791225147744018 \times 10^{-17}$ rad for velocity subtraction.

## What can be trusted instead

A certificate that is allowed to abstain. Bound the stored matrix's distance from the model exactly, test positivity of the shifted stored matrix in exact arithmetic, and only answer when the bound is decisive; otherwise escalate to exact inertia. Over 1,248 swing probes it gave 0 incorrect decisive verdicts. Adding a shift is not a repair, as it changes the question being asked, and even a mathematically sufficient shift still left one binary64 Cholesky rejection. For conjunctions, keeping the covariance factors and relative direction before rounding brought the largest relative probability error below $6.854 \times 10^{-16}$, checked against rational enclosures narrower than $1.07 \times 10^{-22}$. These hold on the tested grids and are not claimed beyond them.

## Why it came out this way

[PEEL.md](PEEL.md) takes each result down to a classical fact. The AC and swing contrast comes from grid placement relative to one drift ball, pulled back through the fold's square root in one case and a straight line in the other. Storage loses positive definiteness when both entries of a cancelling pair round to the same float, which gives $\kappa^*\in(2^{53},2^{54}]$, exactly $2^{54}$ at powers of two. Velocity subtraction collapses at $\phi^*=\min_i g_i/(2|n_i|)$, which is $2^{-41}/6000$ here. A shift cannot recover a sign because inertia is a congruence invariant and a shift is not a congruence. The certificate's abstention band $\lambda_{\min}(B)\in(-\rho,\rho]$ is the narrowest any sound rule can have, but a binary64 solver needs the band widened by its own backward error: 25 recorded solver errors fell outside the storage-only band. [`verify_peel.py`](verify_peel.py) checks all of it exactly with the standard library and rebuilds [`PEEL_CERT.json`](PEEL_CERT.json). Open directions are in [FUTURE_BACK_UNLOCKS.md](FUTURE_BACK_UNLOCKS.md).

```
python3 -I -B verify_peel.py
```

## Reproduce

CPU only, needs NumPy, SciPy and mpmath (results recorded with CPython 3.12.16, NumPy 2.5.5, SciPy 1.18.1, mpmath 1.3.0).

```
CUDA_VISIBLE_DEVICES="" PYTHONDONTWRITEBYTECODE=1 python3 -I -B run_all.py
```

`run_all.py` runs a self-test and each experiment under `-I -B`, `-I -O -B` and `-I -B -W error`, compares the three outputs byte for byte and writes `RESULTS.json`. The recorded run is `results/RESULTS.json`. Byte identity is established for this software stack; a different BLAS can move individual binary64 verdicts.

```
python3 -I -B check_cert.py --mutations
sha256sum -c SHA256SUMS
```

`check_cert.py` uses the standard library only. It splits the recorded results back into the three experiment outputs, checks each against its three replica digests and the source files beside it, reads the headline counts and rebuilds `VECTOR4_WILKINSON_CERT.json` byte for byte, then confirms that a flipped results byte and two altered counts are rejected.

The IEEE tables in `ieee_data.py` are transcribed from the MATPOWER 8.1 `case14` and `case_ieee30` files, with each source file's SHA-256 recorded.
