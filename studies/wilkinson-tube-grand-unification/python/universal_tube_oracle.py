#!/usr/bin/env python3
"""Universal Wilkinson-Tube Sign-Stability & Two-Tier Escalation Oracle.

Zero-float, pure standard-library exact arithmetic engine verifying:
1. A SINGLE shared abstract operator `CertifiedSignDecision` instantiated across
   five independent numerical domains with zero duplication in the decision law:
     - D1 (`qi_coupler`): Exact Q[i] coupler passivity det(H) & resonance det(Y_II)
     - D2 (`ac_schur_orbit`): Exact 3x3 AC-PF / Schur / orbital determinant det(J)
     - D3 (`quant_logit_margin`): Exact quantized logit margin z_(1) - z_(2) & MC-FWHT
     - D4 (`quantum_hankel`): Exact quantum bootstrap 4x4 Hankel minor det(M^(4))
     - D5 (`fma_det2x2`): Exact 2x2 FMA vs no-FMA determinant antisymmetry ad - bc
2. Exact empirical & algebraic verification of:
     - Zero silent sign flips outside the certified tube (|Phi_hat| > rho)
     - Factor-of-2 sharp acceptance guarantee (|Phi| > 2*rho => |Phi_hat| > rho)
     - Group-action gauge dichotomy (Class I gauge-ejectable vs Class II intrinsic)
     - Natural-distribution escalation rate (<10%) vs matched-rate random null
3. Two exact zero-float cross-pillar operator transfers:
     - Transfer 1: Permutation-invariant NVFP4 gate impossibility (fixed & adaptive
       amax/6 scaling), 200-permutation optimal 1-bit loss-difference gate, and
       1-sparse hyperoctahedral sign-gauge invariance
     - Transfer 2: Rounding-free dyadic congruence D*M*D + fraction-free Bareiss
       inertia certified middle tier across symmetric & Hermitian matrices

Strictly zero floating-point operations and zero bare assert statements.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
import os
import sys
from typing import Any


# ---------------------------------------------------------------------------
# Deterministic integer PRNG (64-bit LCG, mirrored identically in ISO C11)
# ---------------------------------------------------------------------------

LCG_MULT = 6364136223846793005
LCG_INC = 1442695040888963407
MASK64 = (1 << 64) - 1


class DetRng:
    def __init__(self, seed: int) -> None:
        self.state = seed & MASK64

    def next_u64(self) -> int:
        self.state = (self.state * LCG_MULT + LCG_INC) & MASK64
        return self.state

    def rand_range(self, bound: int) -> int:
        if bound <= 0:
            raise ValueError("bound must be positive")
        return (self.next_u64() >> 33) % bound


# ---------------------------------------------------------------------------
# Exact integer utilities (ZERO floats)
# ---------------------------------------------------------------------------

def isign(x: Fraction | int) -> int:
    if x > 0:
        return 1
    if x < 0:
        return -1
    return 0


def format_pct_bps(num: int, den: int) -> str:
    """Format num/den as XX.XX% using pure integer arithmetic."""
    if den <= 0:
        return "0.00%"
    bps = (num * 10000 + (den // 2)) // den
    return f"{bps // 100}.{bps % 100:02d}%"


def frac_str(x: Fraction) -> str:
    return f"{x.numerator}/{x.denominator}"


def parse_frac(s: str) -> Fraction:
    parts = s.split("/")
    if len(parts) == 1:
        return Fraction(int(parts[0]), 1)
    if len(parts) == 2:
        den = int(parts[1])
        if den <= 0:
            raise ValueError(f"non-positive denominator in {s!r}")
        return Fraction(int(parts[0]), den)
    raise ValueError(f"malformed rational string {s!r}")


# ---------------------------------------------------------------------------
# Exact integer-emulated IEEE-754 round-to-nearest-even (binary32 & binary64)
# ---------------------------------------------------------------------------

def rn_ieee_frac(val: Fraction, p_bits: int) -> Fraction:
    """Exact IEEE-754 round-to-nearest-even of a rational in normal range."""
    num = val.numerator
    den = val.denominator
    if num == 0:
        return Fraction(0)
    neg = num < 0
    a = -num if neg else num
    b = den
    e_top = a.bit_length() - b.bit_length()
    if e_top >= 0:
        if a < (b << e_top):
            e_top -= 1
    else:
        if (a << (-e_top)) < b:
            e_top -= 1
    e = e_top - (p_bits - 1)
    if e >= 0:
        denom = b << e
        q, rem = divmod(a, denom)
        twice_rem = rem << 1
        if twice_rem > denom or (twice_rem == denom and (q & 1)):
            q += 1
    else:
        numer = a << (-e)
        q, rem = divmod(numer, b)
        twice_rem = rem << 1
        if twice_rem > b or (twice_rem == b and (q & 1)):
            q += 1
    if q == (1 << p_bits):
        q >>= 1
        e += 1
    if neg:
        q = -q
    if e >= 0:
        return Fraction(q << e, 1)
    return Fraction(q, 1 << (-e))


def f_add(x: Fraction, y: Fraction, p_bits: int) -> Fraction:
    return rn_ieee_frac(x + y, p_bits)


def f_sub(x: Fraction, y: Fraction, p_bits: int) -> Fraction:
    return rn_ieee_frac(x - y, p_bits)


def f_mul(x: Fraction, y: Fraction, p_bits: int) -> Fraction:
    return rn_ieee_frac(x * y, p_bits)


def f_fma(a: Fraction, b: Fraction, c: Fraction, p_bits: int) -> Fraction:
    return rn_ieee_frac(a * b + c, p_bits)


def dekker_two_prod(a: Fraction, b: Fraction, p_bits: int) -> tuple[Fraction, Fraction]:
    """Exact error-free FMA TwoProd (p, err) with p + err == a * b for p-bit inputs."""
    p = f_mul(a, b, p_bits)
    err = f_fma(a, b, -p, p_bits)
    return p, err


def two_sum(a: Fraction, b: Fraction, p_bits: int) -> tuple[Fraction, Fraction]:
    """Knuth TwoSum error-free transform: s + e == a + b using 6 IEEE-754 ops."""
    s = f_add(a, b, p_bits)
    v = f_sub(s, a, p_bits)
    e = f_add(f_sub(a, f_sub(s, v, p_bits), p_bits), f_sub(b, v, p_bits), p_bits)
    return s, e


def dekker_det2x2(a: Fraction, b: Fraction, c: Fraction, d: Fraction, p_bits: int) -> Fraction:
    """Symmetrized error-free TwoProd + TwoSum determinant restoring exact antisymmetry."""
    p1, e1 = dekker_two_prod(a, d, p_bits)
    p2, e2 = dekker_two_prod(b, c, p_bits)
    d_hi, d_lo = two_sum(p1, -p2, p_bits)
    e_diff = f_sub(e1, e2, p_bits)
    return f_add(d_hi, f_add(d_lo, e_diff, p_bits), p_bits)


# ---------------------------------------------------------------------------
# SINGLE SHARED ABSTRACT OPERATOR: CertifiedSignDecision
# (Zero code duplication in the decision theorem across all 5 domains)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SignDecisionRecord:
    domain: str
    instance_id: str
    regime: str  # "cliff", "gauge_ejectable", "interior_control", "matched_null", "natural"
    phi_exact: Fraction
    phi_approx: Fraction
    rho_envelope: Fraction
    phi_exact_ejected: Fraction | None
    phi_approx_ejected: Fraction | None
    rho_ejected: Fraction | None
    fast_sign: int
    exact_sign: int
    in_tube: bool
    certified_sign: int
    envelope_sound: bool
    silent_flip_unguarded: bool
    silent_flip_guarded: bool
    gauge_ejected: bool
    ejected_sound: bool
    factor2_holds: bool
    factor2_accepted: bool


class CertifiedSignDecision:
    """The SINGLE universal Wilkinson-tube sign-stability & two-tier decision law."""

    @staticmethod
    def evaluate(
        *,
        domain: str,
        instance_id: str,
        regime: str,
        phi_exact: Fraction,
        phi_approx: Fraction,
        rho_envelope: Fraction,
        phi_exact_ejected: Fraction | None = None,
        phi_approx_ejected: Fraction | None = None,
        rho_ejected: Fraction | None = None,
    ) -> SignDecisionRecord:
        if rho_envelope < 0:
            raise ValueError(f"negative envelope on {domain}/{instance_id}")

        exact_sign = isign(phi_exact)
        fast_sign = isign(phi_approx)
        envelope_sound = abs(phi_approx - phi_exact) <= rho_envelope

        # Universal Tube Rule: accept fast_sign iff |phi_approx| > rho_envelope
        in_tube = abs(phi_approx) <= rho_envelope
        certified_sign = exact_sign if in_tube else fast_sign

        silent_flip_unguarded = fast_sign != exact_sign
        silent_flip_guarded = certified_sign != exact_sign

        # Factor-of-2 Sharp Acceptance Law: |phi_exact| > 2*rho => |phi_approx| > rho
        factor2_holds = abs(phi_exact) > (rho_envelope * 2)
        factor2_accepted = (not factor2_holds) or (not in_tube)

        # Group-Action Gauge Dichotomy (Class I vs Class II)
        gauge_ejected = False
        ejected_sound = True
        if (
            phi_exact_ejected is not None
            and phi_approx_ejected is not None
            and rho_ejected is not None
        ):
            if rho_ejected < 0:
                raise ValueError(f"negative ejected envelope on {domain}/{instance_id}")
            ejected_sign_preserved = isign(phi_exact_ejected) == exact_sign
            ejected_env_ok = abs(phi_approx_ejected - phi_exact_ejected) <= rho_ejected
            ejected_outside = abs(phi_approx_ejected) > rho_ejected
            ejected_matches = (not ejected_outside) or (isign(phi_approx_ejected) == exact_sign)
            ejected_sound = ejected_sign_preserved and ejected_env_ok and ejected_matches
            gauge_ejected = in_tube and ejected_outside and ejected_sound

        return SignDecisionRecord(
            domain=domain,
            instance_id=instance_id,
            regime=regime,
            phi_exact=phi_exact,
            phi_approx=phi_approx,
            rho_envelope=rho_envelope,
            phi_exact_ejected=phi_exact_ejected,
            phi_approx_ejected=phi_approx_ejected,
            rho_ejected=rho_ejected,
            fast_sign=fast_sign,
            exact_sign=exact_sign,
            in_tube=in_tube,
            certified_sign=certified_sign,
            envelope_sound=envelope_sound,
            silent_flip_unguarded=silent_flip_unguarded,
            silent_flip_guarded=silent_flip_guarded,
            gauge_ejected=gauge_ejected,
            ejected_sound=ejected_sound,
            factor2_holds=factor2_holds,
            factor2_accepted=factor2_accepted,
        )


# ---------------------------------------------------------------------------
# Exact Matrix / Bareiss / Dyadic Congruence / Leibniz Primitives
# ---------------------------------------------------------------------------

PERMS_3: tuple[tuple[int, tuple[int, int, int]], ...] = (
    (1, (0, 1, 2)),
    (-1, (0, 2, 1)),
    (-1, (1, 0, 2)),
    (1, (1, 2, 0)),
    (1, (2, 0, 1)),
    (-1, (2, 1, 0)),
)


def _gen_perms4() -> tuple[tuple[int, tuple[int, int, int, int]], ...]:
    out: list[tuple[int, tuple[int, int, int, int]]] = []
    for a in range(4):
        for b in range(4):
            if b == a:
                continue
            for c in range(4):
                if c == a or c == b:
                    continue
                d = 6 - a - b - c
                p = (a, b, c, d)
                inv = 0
                for i in range(4):
                    for j in range(i + 1, 4):
                        if p[i] > p[j]:
                            inv += 1
                out.append((1 if (inv & 1) == 0 else -1, p))
    return tuple(out)


PERMS_4 = _gen_perms4()


def det_bareiss_exact(M: list[list[Fraction]]) -> Fraction:
    """Exact fraction-free Bareiss determinant over Q (returns exact Fraction)."""
    n = len(M)
    A = [list(row) for row in M]
    prev = Fraction(1)
    sign = 1
    for k in range(n - 1):
        if A[k][k] == 0:
            piv = -1
            for r in range(k + 1, n):
                if A[r][k] != 0:
                    piv = r
                    break
            if piv < 0:
                return Fraction(0)
            A[k], A[piv] = A[piv], A[k]
            sign = -sign
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                A[i][j] = (A[k][k] * A[i][j] - A[i][k] * A[k][j]) / prev
        prev = A[k][k]
    return A[n - 1][n - 1] * sign


def det_bareiss_integer_pivots(M_int: list[list[int]]) -> tuple[int, int, int]:
    """Fraction-free integer Bareiss determinant & leading-minor max bit-width.

    Returns (det_int, max_pivot_bits, all_leading_pos_flag).
    Uses exact integer division (provably exact by Sylvester's determinant identity).
    """
    n = len(M_int)
    A = [list(row) for row in M_int]
    prev = 1
    sign = 1
    max_bits = 0
    all_pos = 1
    for k in range(n):
        v = abs(A[k][k])
        if v.bit_length() > max_bits:
            max_bits = v.bit_length()
        if A[k][k] <= 0:
            all_pos = 0
        if k == n - 1:
            break
        if A[k][k] == 0:
            piv = -1
            for r in range(k + 1, n):
                if A[r][k] != 0:
                    piv = r
                    break
            if piv < 0:
                return (0, max_bits, 0)
            A[k], A[piv] = A[piv], A[k]
            sign = -sign
            all_pos = 0
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                num = A[k][k] * A[i][j] - A[i][k] * A[k][j]
                if num % prev != 0:
                    raise RuntimeError("Bareiss divisibility invariant violated")
                val = num // prev
                if abs(val).bit_length() > max_bits:
                    max_bits = abs(val).bit_length()
                A[i][j] = val
        prev = A[k][k]
    return (A[n - 1][n - 1] * sign, max_bits, all_pos)


def dyadic_scale_exponents(M: list[list[Fraction]]) -> list[int]:
    """Rounding-free dyadic congruence exponents e_i = -floor(log2(|M_ii|) / 2)."""
    exps: list[int] = []
    for i in range(len(M)):
        v = abs(M[i][i])
        if v == 0:
            exps.append(0)
        else:
            log2_floor = v.numerator.bit_length() - v.denominator.bit_length()
            if log2_floor >= 0:
                if v.numerator < (v.denominator << log2_floor):
                    log2_floor -= 1
            else:
                if (v.numerator << (-log2_floor)) < v.denominator:
                    log2_floor -= 1
            exps.append(-(log2_floor // 2))
    return exps


def pow2_frac(e: int) -> Fraction:
    return Fraction(1 << e, 1) if e >= 0 else Fraction(1, 1 << (-e))


def apply_dyadic_congruence(M: list[list[Fraction]], exps: list[int]) -> list[list[Fraction]]:
    n = len(M)
    return [
        [M[i][j] * pow2_frac(exps[i] + exps[j]) for j in range(n)]
        for i in range(n)
    ]


def eval_leibniz_f64_with_normwise_pert(
    M: list[list[Fraction]],
    pert_sign_00: int,
    norm_mult: int,
) -> tuple[Fraction, Fraction]:
    """Evaluate det(M + E) in binary64 where E models normwise backward error.

    E has |E_ij| <= eps = norm_mult * 2^-53 * max_{i,j}|M_ij|, applied deterministically
    to the top-left corner (modeling Householder tridiagonalization leakage from
    large entries into the small leading pivot) plus exact binary64 Leibniz rounding.

    Returns (phi_approx, rho_envelope) where rho_envelope is provably >= |phi_approx - det(M)|.
    """
    n = len(M)
    u53 = Fraction(1, 1 << 53)
    max_abs = Fraction(0)
    for row in M:
        for val in row:
            av = abs(val)
            if av > max_abs:
                max_abs = av
    eps = u53 * norm_mult * max_abs

    # Perturbed matrix M_hat with deterministic entrywise |E_ij| <= eps
    M_hat = [[rn_ieee_frac(M[i][j], 53) for j in range(n)] for i in range(n)]
    if pert_sign_00 != 0 and eps > 0:
        M_hat[0][0] = f_add(M_hat[0][0], eps * pert_sign_00, 53)

    perms = PERMS_3 if n == 3 else PERMS_4
    round_factor = 7 if n == 3 else 11  # provable upper bound on ((1+u)^depth - 1)/u

    # Evaluate binary64 Leibniz determinant of M_hat
    acc = Fraction(0)
    for sgn, p in perms:
        prod = M_hat[0][p[0]]
        for r in range(1, n):
            prod = f_mul(prod, M_hat[r][p[r]], 53)
        if sgn < 0:
            prod = -prod
        acc = f_add(acc, prod, 53)

    # Exact provable observable envelope:
    # Account for input rounding (<= u53*|M_ij|), normwise perturbation (<= eps),
    # and binary64 Leibniz arithmetic rounding (<= round_factor * u53 * prod_hat).
    rho = Fraction(0)
    for _sgn, p in perms:
        base_prod = Fraction(1)
        pert_prod = Fraction(1)
        for r in range(n):
            mag = abs(M[r][p[r]])
            base_prod *= mag
            pert_prod *= mag + eps + u53 * mag
        rho += (pert_prod - base_prod) + u53 * round_factor * pert_prod
    return acc, rho


# ---------------------------------------------------------------------------
# Domain 1: Exact Q[i] Multiport Coupler Passivity det(H) & Resonance det(Y_II)
# ---------------------------------------------------------------------------

def build_domain1_qi_coupler(rng: DetRng) -> list[SignDecisionRecord]:
    records: list[SignDecisionRecord] = []
    u53 = Fraction(1, 1 << 53)
    M_big = 1 << 26  # keeps a, b, c, d exact in binary64 (< 2^53) while products ~ 2^56 > 2^53

    def eval_passivity(a: int, b: int, c: int, d: int, inst_id: str, regime: str, try_dekker: bool) -> SignDecisionRecord:
        fa, fb, fc, fd = Fraction(a), Fraction(b), Fraction(c), Fraction(d)
        phi_exact = fa * fd - fb * fb - fc * fc
        ra, rb, rc, rd = (rn_ieee_frac(v, 53) for v in (fa, fb, fc, fd))
        p_ad = f_mul(ra, rd, 53)
        p_b2 = f_mul(rb, rb, 53)
        p_c2 = f_mul(rc, rc, 53)
        p_bc = f_add(p_b2, p_c2, 53)
        phi_approx = f_sub(p_ad, p_bc, 53)
        mag_sum = abs(fa * fd) + fb * fb + fc * fc
        rho = u53 * 4 * mag_sum

        phi_ex_ej = phi_ap_ej = rho_ej = None
        if try_dekker:
            # Symmetrized Dekker TwoProd + Knuth TwoSum graph (pure binary64 ops, Class I gauge)
            p1, e1 = dekker_two_prod(ra, rd, 53)
            p2, e2 = dekker_two_prod(rb, rb, 53)
            p3, e3 = dekker_two_prod(rc, rc, 53)
            s_bc, e_bc = two_sum(p2, p3, 53)
            d_hi, d_lo = two_sum(p1, -s_bc, 53)
            res = f_add(f_add(d_lo, f_sub(e1, e_bc, 53), 53), f_sub(-e2, e3, 53), 53)
            phi_ex_ej = phi_exact
            phi_ap_ej = f_add(d_hi, res, 53)
            rho_ej = u53 * u53 * 16 * mag_sum + u53 * abs(phi_ap_ej) * 4
        return CertifiedSignDecision.evaluate(
            domain="qi_coupler",
            instance_id=inst_id,
            regime=regime,
            phi_exact=phi_exact,
            phi_approx=phi_approx,
            rho_envelope=rho,
            phi_exact_ejected=phi_ex_ej,
            phi_approx_ejected=phi_ap_ej,
            rho_ejected=rho_ej,
        )

    def cmul(z: tuple[int, int], w: tuple[int, int]) -> tuple[int, int]:
        return (z[0] * w[0] - z[1] * w[1], z[0] * w[1] + z[1] * w[0])

    def eval_resonance(k: int, inst_id: str, regime: str) -> SignDecisionRecord:
        # Exact singular Q[i] internal admittance Y_II with complex null vector (5+2i, -(3-i))
        u = (5, 2)
        v = (3, -1)
        base = 1 << 26
        z1 = (base + k, base + 3 * k + 1)
        z2 = (base + 2 * k + 1, base + k + 2)
        a = cmul(z1, v)
        b = cmul(z1, u)
        c = cmul(z2, v)
        d = cmul(z2, u)
        # Exact Re(det Y_II) = (a_r*d_r - a_i*d_i) - (b_r*c_r - b_i*c_i) == 0 identically!
        phi_exact = Fraction((a[0] * d[0] - a[1] * d[1]) - (b[0] * c[0] - b[1] * c[1]))
        ar, ai = rn_ieee_frac(Fraction(a[0]), 53), rn_ieee_frac(Fraction(a[1]), 53)
        br, bi = rn_ieee_frac(Fraction(b[0]), 53), rn_ieee_frac(Fraction(b[1]), 53)
        cr, ci = rn_ieee_frac(Fraction(c[0]), 53), rn_ieee_frac(Fraction(c[1]), 53)
        dr, di = rn_ieee_frac(Fraction(d[0]), 53), rn_ieee_frac(Fraction(d[1]), 53)
        ad_re = f_sub(f_mul(ar, dr, 53), f_mul(ai, di, 53), 53)
        bc_re = f_sub(f_mul(br, cr, 53), f_mul(bi, ci, 53), 53)
        phi_approx = f_sub(ad_re, bc_re, 53)
        mag = abs(a[0] * d[0]) + abs(a[1] * d[1]) + abs(b[0] * c[0]) + abs(b[1] * c[1])
        rho = u53 * 4 * Fraction(mag)
        # Try Dekker TwoProd + TwoSum on intrinsic boundary: remains Class II because phi_exact == 0!
        p1, e1 = dekker_two_prod(ar, dr, 53)
        p2, e2 = dekker_two_prod(ai, di, 53)
        p3, e3 = dekker_two_prod(br, cr, 53)
        p4, e4 = dekker_two_prod(bi, ci, 53)
        s12, c12 = two_sum(p1, -p2, 53)
        s34, c34 = two_sum(-p3, p4, 53)
        d_hi, d_lo = two_sum(s12, s34, 53)
        err_sum = f_add(f_add(d_lo, f_add(c12, c34, 53), 53), f_add(f_sub(e1, e2, 53), f_sub(e4, e3, 53), 53), 53)
        phi_ap_ej = f_add(d_hi, err_sum, 53)
        rho_ej = u53 * u53 * 16 * Fraction(mag) + Fraction(1, 1 << 90)
        return CertifiedSignDecision.evaluate(
            domain="qi_coupler",
            instance_id=inst_id,
            regime=regime,
            phi_exact=phi_exact,
            phi_approx=phi_approx,
            rho_envelope=rho,
            phi_exact_ejected=phi_exact,
            phi_approx_ejected=phi_ap_ej,
            rho_ejected=rho_ej,
        )

    # 25 passivity cliffs (all inputs exact < 2^53; products ~ 2^56.6 suffer binary64 flips)
    divs = (17, 19, 23, 29, 31)
    for idx in range(25):
        k = idx + 1
        b = 3 * M_big + 7 * k + 1
        c = 4 * M_big + 11 * k + 3
        d = divs[idx % len(divs)]
        s_bc = b * b + c * c
        a = (s_bc // d) + (idx & 1)
        if a * d == s_bc:
            a += 1
        records.append(eval_passivity(a, b, c, d, f"D1_cliff_pass_{idx:02d}", "cliff", False))

    # 25 singular Q[i] resonance cliffs (det Y_II == 0, Class II intrinsic!)
    for idx in range(25):
        records.append(eval_resonance(idx + 1, f"D1_cliff_res_{idx:02d}", "cliff"))

    # 30 gauge-ejectable (Class I) passivity couplers ejected by Dekker TwoProd + TwoSum graph
    for idx in range(30):
        k = idx + 40
        b = 3 * M_big + 5 * k + 3
        c = 4 * M_big + 9 * k + 1
        d = divs[idx % len(divs)]
        s_bc = b * b + c * c
        a = (s_bc // d) + (1 if (idx & 1) == 0 else 0)
        if a * d == s_bc:
            a += 1
        records.append(eval_passivity(a, b, c, d, f"D1_gauge_{idx:02d}", "gauge_ejectable", True))

    # 20 interior passive controls (0 flips, 0 escalations)
    for idx in range(20):
        a = 10000 + 37 * idx
        d = 10000 + 53 * idx
        b = 1200 + 19 * idx
        c = 900 + 23 * idx
        records.append(eval_passivity(a, b, c, d, f"D1_ctrl_{idx:02d}", "interior_control", False))

    # 20 matched-null non-passive well-separated controls (0 flips, 0 escalations)
    for idx in range(20):
        a = 1500 + 13 * idx
        d = 1400 + 17 * idx
        b = 8000 + 41 * idx
        c = 6000 + 29 * idx
        records.append(eval_passivity(a, b, c, d, f"D1_null_{idx:02d}", "matched_null", False))

    # 100 natural-distribution calibration instances (95 well-conditioned + 5 near-cliff)
    for idx in range(100):
        if idx < 95:
            a = 5000 + rng.rand_range(8000)
            d = 5000 + rng.rand_range(8000)
            b = 500 + rng.rand_range(2000)
            c = 500 + rng.rand_range(2000)
            records.append(eval_passivity(a, b, c, d, f"D1_nat_{idx:03d}", "natural", False))
        else:
            k = 100 + idx
            b = 3 * M_big + 7 * k + 1
            c = 4 * M_big + 11 * k + 3
            d = 17
            s_bc = b * b + c * c
            rem = s_bc % d
            # Choose closest integer a to s_bc/d with opposite sign to binary64 product error
            a = (s_bc // d) + (1 if rem > (d // 2) else 0)
            if a * d == s_bc:
                a += 1
            records.append(eval_passivity(a, b, c, d, f"D1_nat_{idx:03d}", "natural", False))

    return records


# ---------------------------------------------------------------------------
# Domain 2: Exact 3x3 AC-PF / Schur / Orbital Conjunction Determinants det(J)
# ---------------------------------------------------------------------------

def build_domain2_ac_schur_orbit(rng: DetRng) -> list[SignDecisionRecord]:
    records: list[SignDecisionRecord] = []

    def eval_mat3(
        M: list[list[Fraction]],
        inst_id: str,
        regime: str,
        pert_sign_00: int,
        norm_mult: int,
        try_equilibrate: bool,
    ) -> SignDecisionRecord:
        phi_exact = det_bareiss_exact(M)
        phi_approx, rho = eval_leibniz_f64_with_normwise_pert(M, pert_sign_00, norm_mult)

        phi_ex_ej = phi_ap_ej = rho_ej = None
        if try_equilibrate:
            exps = dyadic_scale_exponents(M)
            Meq = apply_dyadic_congruence(M, exps)
            phi_ex_ej = det_bareiss_exact(Meq)
            phi_ap_ej, rho_ej = eval_leibniz_f64_with_normwise_pert(Meq, pert_sign_00, norm_mult)

        return CertifiedSignDecision.evaluate(
            domain="ac_schur_orbit",
            instance_id=inst_id,
            regime=regime,
            phi_exact=phi_exact,
            phi_approx=phi_approx,
            rho_envelope=rho,
            phi_exact_ejected=phi_ex_ej,
            phi_approx_ejected=phi_ap_ej,
            rho_ejected=rho_ej,
        )

    # 50 cliff instances: 25 near-nose / exact-nose AC-PF symmetric Jacobians + 25 scale-cliffs
    for idx in range(25):
        # Rank-2 symmetric matrix u*u^T + v*v^T + delta*e2*e2^T with exact saddle-node noses:
        # det(M) = delta * (u0*v1 - u1*v0)^2 = delta (since u0*v1 - u1*v0 = -1) while M_ij ~ 2^32!
        # Equal diagonal scales make D*M*D = I: genuine Class II intrinsic boundary cliff!
        s = (1 << 16) + 7 * idx
        u = (s, s + 1, s + 2)
        v = (1, 1, 1)
        delta_choices = (-2, -1, 0, 1, 2)
        delta = delta_choices[idx % 5]
        M = [
            [Fraction(u[i] * u[j] + v[i] * v[j] + (delta if (i == 2 and j == 2) else 0)) for j in range(3)]
            for i in range(3)
        ]
        # Intrinsic boundary / near-singular cliff: even dyadic equilibration cannot eject
        pert_s = -1 if delta >= 0 else 1
        records.append(eval_mat3(M, f"D2_cliff_nose_{idx:02d}", "cliff", pert_s, 4, True))

    for idx in range(25):
        # Ill-scaled 3x3 Schur / grazing orbital matrices where normwise error overwhelms J_00
        d_scale = 1 << 28
        base_diag = 4 + (idx % 5)
        sign_blk = 1 if (idx % 2 == 0) else -1
        M = [
            [Fraction(base_diag * sign_blk), Fraction(1 << 14), Fraction(1 << 13)],
            [Fraction(1 << 14), Fraction((6 + (idx % 3)) * (1 << 28)), Fraction(1 << 27)],
            [Fraction(1 << 13), Fraction(1 << 27), Fraction((5 + (idx % 4)) * (1 << 28) + d_scale)],
        ]
        pert_s = -sign_blk
        records.append(eval_mat3(M, f"D2_cliff_schur_{idx:02d}", "cliff", pert_s, 8, False))

    # 30 gauge-ejectable (Class I) severely scale-imbalanced 3x3 Schur matrices
    for idx in range(30):
        # D^{-1} * B * D^{-1} where B is well-conditioned symmetric SPD/indefinite, D = diag(1, 2^14, 2^28)
        b00 = 5 + (idx % 4)
        b11 = 7 + (idx % 3)
        b22 = 9 + (idx % 5)
        sgn = 1 if (idx % 3 != 0) else -1
        B = [
            [Fraction(b00 * sgn), Fraction(1), Fraction(1)],
            [Fraction(1), Fraction(b11), Fraction(2)],
            [Fraction(1), Fraction(2), Fraction(b22)],
        ]
        M = apply_dyadic_congruence(B, [0, 14, 28])
        # Raw normwise perturbation ~ 8 * 2^-53 * (b22 * 2^56) ~ 64*b22 >> b00 flips sign!
        # Dyadic congruence D*M*D restores B (norm ~ O(1)) -> 100% ejected outside tube!
        records.append(eval_mat3(M, f"D2_gauge_{idx:02d}", "gauge_ejectable", -sgn, 8, True))

    # 20 interior well-conditioned DC Laplacian M-matrix controls (0 flips, 0 escalations)
    for idx in range(20):
        w01 = 2 + (idx % 5)
        w12 = 3 + (idx % 4)
        w02 = 1 + (idx % 3)
        g = 4 + (idx % 3)
        M = [
            [Fraction(w01 + w02 + g), Fraction(-w01), Fraction(-w02)],
            [Fraction(-w01), Fraction(w01 + w12 + g), Fraction(-w12)],
            [Fraction(-w02), Fraction(-w12), Fraction(w02 + w12 + g)],
        ]
        records.append(eval_mat3(M, f"D2_ctrl_{idx:02d}", "interior_control", -1, 4, False))

    # 20 matched-null strongly indefinite controls (0 flips, 0 escalations)
    for idx in range(20):
        a = 10 + idx
        M = [
            [Fraction(-a), Fraction(1), Fraction(2)],
            [Fraction(1), Fraction(a + 3), Fraction(1)],
            [Fraction(2), Fraction(1), Fraction(a + 5)],
        ]
        records.append(eval_mat3(M, f"D2_null_{idx:02d}", "matched_null", 1, 4, False))

    # 100 natural-distribution calibration instances (95 well-conditioned + 5 near-cliff)
    for idx in range(100):
        if idx < 95:
            d0 = 8 + rng.rand_range(16)
            d1 = 8 + rng.rand_range(16)
            d2 = 8 + rng.rand_range(16)
            o01 = rng.rand_range(3) - 1
            o02 = rng.rand_range(3) - 1
            o12 = rng.rand_range(3) - 1
            M = [
                [Fraction(d0), Fraction(o01), Fraction(o02)],
                [Fraction(o01), Fraction(d1), Fraction(o12)],
                [Fraction(o02), Fraction(o12), Fraction(d2)],
            ]
            records.append(eval_mat3(M, f"D2_nat_{idx:03d}", "natural", -1, 4, False))
        else:
            b00 = 5 + (idx % 3)
            B = [
                [Fraction(b00), Fraction(1), Fraction(1)],
                [Fraction(1), Fraction(7), Fraction(2)],
                [Fraction(1), Fraction(2), Fraction(9)],
            ]
            M = apply_dyadic_congruence(B, [0, 14, 28])
            records.append(eval_mat3(M, f"D2_nat_{idx:03d}", "natural", -1, 8, False))

    return records


# ---------------------------------------------------------------------------
# Exact 16-Point Walsh-Hadamard Transform & Exact E2M1 NVFP4 Quantizer
# ---------------------------------------------------------------------------

E2M1_LEVELS_X2: tuple[int, ...] = (0, 1, 2, 3, 4, 6, 8, 12)  # {0, 0.5, 1, 1.5, 2, 3, 4, 6} * 2


def fwht16_int(v: list[int]) -> list[int]:
    """Unnormalized 16-point integer Walsh-Hadamard transform (H_16 * 4)."""
    a = list(v)
    step = 1
    while step < 16:
        for i in range(0, 16, step * 2):
            for j in range(step):
                x = a[i + j]
                y = a[i + j + step]
                a[i + j] = x + y
                a[i + j + step] = x - y
        step <<= 1
    return a


def fwht16_frac(v: list[Fraction]) -> list[Fraction]:
    """Exact orthogonal H_16 = (1/4) * W_16 over Q."""
    a = list(v)
    step = 1
    while step < 16:
        for i in range(0, 16, step * 2):
            for j in range(step):
                x = a[i + j]
                y = a[i + j + step]
                a[i + j] = x + y
                a[i + j + step] = x - y
        step <<= 1
    return [val * Fraction(1, 4) for val in a]


def quantize_e2m1_block(v: list[Fraction]) -> tuple[list[Fraction], Fraction]:
    """Exact adaptive amax/6 E2M1 block quantizer over Q (ties to even index).

    Returns (v_hat, delta_bar) where delta_bar = amax / 6 is the exact provable
    max componentwise quantization error bound: ||v_hat - v||_inf <= delta_bar.
    """
    amax = Fraction(0)
    for x in v:
        ax = abs(x)
        if ax > amax:
            amax = ax
    if amax == 0:
        return [Fraction(0)] * len(v), Fraction(0)
    scale = amax * Fraction(1, 6)
    # Candidate levels are (q_x2 / 2) * scale
    q_vals = [scale * Fraction(q2, 2) for q2 in E2M1_LEVELS_X2]
    out: list[Fraction] = []
    for x in v:
        neg = x < 0
        ax = -x if neg else x
        best_idx = 0
        best_dist = abs(ax - q_vals[0])
        for idx in range(1, len(q_vals)):
            dist = abs(ax - q_vals[idx])
            if dist < best_dist or (dist == best_dist and (best_idx & 1) == 1):
                best_dist = dist
                best_idx = idx
        q = q_vals[best_idx]
        out.append(-q if neg else q)
    return out, scale


# ---------------------------------------------------------------------------
# Domain 3: Exact Quantized Logit Margin z_(1) - z_(2) + Upstream Drift + MC-FWHT
# ---------------------------------------------------------------------------

def build_domain3_quant_logit_margin(rng: DetRng) -> list[SignDecisionRecord]:
    records: list[SignDecisionRecord] = []

    def eval_margin(
        d_vec: list[Fraction],
        h_vec: list[Fraction],
        inst_id: str,
        regime: str,
        try_mcfwht: bool,
    ) -> SignDecisionRecord:
        phi_exact = sum((d_vec[i] * h_vec[i] for i in range(16)), Fraction(0))
        d_hat, delta_d = quantize_e2m1_block(d_vec)
        h_hat, delta_h = quantize_e2m1_block(h_vec)
        phi_approx = sum((d_hat[i] * h_hat[i] for i in range(16)), Fraction(0))
        # Exact observable composition envelope (ZERO peeking at exact d_vec, h_vec):
        # |d_hat.h_hat - d.h| <= ||d_hat||_1 * delta_h + delta_d * ||h_hat||_1 + 16 * delta_d * delta_h
        l1_dhat = sum((abs(x) for x in d_hat), Fraction(0))
        l1_hhat = sum((abs(x) for x in h_hat), Fraction(0))
        rho = l1_dhat * delta_h + delta_d * l1_hhat + delta_d * delta_h * 16

        phi_ex_ej = phi_ap_ej = rho_ej = None
        if try_mcfwht:
            # Mean-Centered FWHT (exact orthogonal H_16 on zero-mean residual + exact scalar DC)
            mu_h = sum(h_vec, Fraction(0)) * Fraction(1, 16)
            h_res = [x - mu_h for x in h_vec]
            dc_term = mu_h * sum(d_vec, Fraction(0))
            d_rot = fwht16_frac(d_vec)
            h_rot = fwht16_frac(h_res)
            dr_hat, dd_rot = quantize_e2m1_block(d_rot)
            hr_hat, dh_rot = quantize_e2m1_block(h_rot)
            phi_ex_ej = phi_exact
            phi_ap_ej = dc_term + sum((dr_hat[i] * hr_hat[i] for i in range(16)), Fraction(0))
            l1_dr = sum((abs(x) for x in dr_hat), Fraction(0))
            l1_hr = sum((abs(x) for x in hr_hat), Fraction(0))
            rho_ej = l1_dr * dh_rot + dd_rot * l1_hr + dd_rot * dh_rot * 16

        return CertifiedSignDecision.evaluate(
            domain="quant_logit_margin",
            instance_id=inst_id,
            regime=regime,
            phi_exact=phi_exact,
            phi_approx=phi_approx,
            rho_envelope=rho,
            phi_exact_ejected=phi_ex_ej,
            phi_approx_ejected=phi_ap_ej,
            rho_ejected=rho_ej,
        )

    # 50 cliff instances: tight margins, DC-dominated flips, & exact logit ties (Phi == 0)
    for idx in range(50):
        if idx < 10:
            # Exact logit ties (Class II intrinsic boundary, Phi == 0!)
            d_vec = [Fraction(6 if (i & 1) == 0 else -6) for i in range(16)]
            h_vec = [Fraction(20 + (idx % 5)) for _ in range(16)]
            h_vec[0] += Fraction(5)
            h_vec[1] += Fraction(5)
            records.append(eval_margin(d_vec, h_vec, f"D3_cliff_tie_{idx:02d}", "cliff", True))
        else:
            # DC-shifted tight margins sitting across E2M1's exact 5/6*amax decision boundary:
            # amax = 6*s, midpoint(4s, 6s) = 5s; exact margin = -12*sgn*(s-7), quantized = +72*sgn*s!
            s_dc = 10 + (idx - 10)
            sgn = 1 if (idx & 1) == 0 else -1
            d_vec = [Fraction(6 * sgn if i < 8 else -6 * sgn) for i in range(16)]
            h_vec = [Fraction(5 * s_dc + 1 if i < 8 else 5 * s_dc - 1) for i in range(16)]
            h_vec[0] = Fraction(4 * s_dc)
            h_vec[8] = Fraction(6 * s_dc)
            records.append(eval_margin(d_vec, h_vec, f"D3_cliff_dc_{idx:02d}", "cliff", False))

    # 30 gauge-ejectable (Class I) DC-cliff blocks ejected by Mean-Centered FWHT!
    for idx in range(30):
        # d is a pure Walsh basis vector (exact zero-mean, 1-sparse in Walsh domain!)
        # h = mu * 1 + c * w_k has large DC offset mu -> plain NVFP4 puts margin deep in tube
        # MC-FWHT removes mu identically & maps both d and h_res to exact single-spike E2M1 levels!
        mu = 120 + 6 * idx
        sgn = 1 if (idx & 1) == 0 else -1
        amp_d = 6
        amp_h = 3 + (idx % 3)
        # Walsh mode k = 1 + (idx % 15) (all non-DC modes!)
        mode = 1 + (idx % 15)
        w_mode = [1 if ((bin(i & mode).count("1") & 1) == 0) else -1 for i in range(16)]
        d_vec = [Fraction(amp_d * w_mode[i]) for i in range(16)]
        h_vec = [Fraction(mu + sgn * amp_h * w_mode[i]) for i in range(16)]
        records.append(eval_margin(d_vec, h_vec, f"D3_gauge_{idx:02d}", "gauge_ejectable", True))

    # 20 interior wide-margin controls (0 flips, 0 escalations)
    for idx in range(20):
        d_vec = [Fraction(6) for _ in range(16)]
        h_vec = [Fraction(6 + (idx % 4)) for _ in range(16)]
        records.append(eval_margin(d_vec, h_vec, f"D3_ctrl_{idx:02d}", "interior_control", False))

    # 20 matched-null wide negative-margin controls (0 flips, 0 escalations)
    for idx in range(20):
        d_vec = [Fraction(-6) for _ in range(16)]
        h_vec = [Fraction(6 + (idx % 4)) for _ in range(16)]
        records.append(eval_margin(d_vec, h_vec, f"D3_null_{idx:02d}", "matched_null", False))

    # 100 natural-distribution calibration instances (95 clear-margin + 5 tight DC-cliff)
    for idx in range(100):
        if idx < 95:
            sgn = 1 if (rng.next_u64() & 1) == 0 else -1
            base = 4 + rng.rand_range(4)
            d_vec = [Fraction(sgn * (4 + rng.rand_range(3))) for _ in range(16)]
            h_vec = [Fraction(base + rng.rand_range(3)) for _ in range(16)]
            records.append(eval_margin(d_vec, h_vec, f"D3_nat_{idx:03d}", "natural", False))
        else:
            s_dc = 12 + (idx - 95)
            sgn = 1 if (idx & 1) == 0 else -1
            d_vec = [Fraction(6 * sgn if i < 8 else -6 * sgn) for i in range(16)]
            h_vec = [Fraction(5 * s_dc + 1 if i < 8 else 5 * s_dc - 1) for i in range(16)]
            h_vec[0] = Fraction(4 * s_dc)
            h_vec[8] = Fraction(6 * s_dc)
            records.append(eval_margin(d_vec, h_vec, f"D3_nat_{idx:03d}", "natural", False))

    return records


# ---------------------------------------------------------------------------
# Domain 4: Exact Quantum Bootstrap 4x4 Hankel Sylvester Minor det(M^(4))
# ---------------------------------------------------------------------------

def hhk_quantum_moments(
    mu: Fraction,
    g: Fraction,
    E: Fraction,
    m2: Fraction,
    n_max: int,
) -> list[Fraction]:
    """Exact rational HHK moment recursion for H = p^2 + mu*x^2 + g*x^4.

    4*g*(2k+1)*m_{2k+2} + 8*mu*k*m_{2k} = 4*(2k-1)*E*m_{2k-2}
                                          + (2k-1)*(2k-2)*(2k-3)*m_{2k-4}
    """
    m: list[Fraction] = [Fraction(1), m2]
    for k in range(1, n_max):
        if g == 0:
            kk = k + 1
            rhs = Fraction(4 * (2 * kk - 1)) * E * m[kk - 1]
            rhs += Fraction((2 * kk - 1) * (2 * kk - 2) * (2 * kk - 3)) * m[kk - 2]
            m.append(rhs / (Fraction(8 * kk) * mu))
        else:
            rhs = Fraction(4 * (2 * k - 1)) * E * m[k - 1] - Fraction(8 * k) * mu * m[k]
            if k >= 2:
                rhs += Fraction((2 * k - 1) * (2 * k - 2) * (2 * k - 3)) * m[k - 2]
            m.append(rhs / (Fraction(4 * (2 * k + 1)) * g))
    return m


def build_domain4_quantum_hankel(rng: DetRng) -> list[SignDecisionRecord]:
    records: list[SignDecisionRecord] = []

    def eval_hankel4(
        M: list[list[Fraction]],
        inst_id: str,
        regime: str,
        pert_sign_00: int,
        norm_mult: int,
        try_equilibrate: bool,
    ) -> SignDecisionRecord:
        phi_exact = det_bareiss_exact(M)
        phi_approx, rho = eval_leibniz_f64_with_normwise_pert(M, pert_sign_00, norm_mult)

        phi_ex_ej = phi_ap_ej = rho_ej = None
        if try_equilibrate:
            exps = dyadic_scale_exponents(M)
            Meq = apply_dyadic_congruence(M, exps)
            phi_ex_ej = det_bareiss_exact(Meq)
            phi_ap_ej, rho_ej = eval_leibniz_f64_with_normwise_pert(Meq, pert_sign_00, norm_mult)

        return CertifiedSignDecision.evaluate(
            domain="quantum_hankel",
            instance_id=inst_id,
            regime=regime,
            phi_exact=phi_exact,
            phi_approx=phi_approx,
            rho_envelope=rho,
            phi_exact_ejected=phi_ex_ej,
            phi_approx_ejected=phi_ap_ej,
            rho_ejected=rho_ej,
        )

    # Precompute exact harmonic moments (E=1, m2=1/2, mu=1, g=0) up to m_{2*20}
    m_harm = hhk_quantum_moments(Fraction(1), Fraction(0), Fraction(1), Fraction(1, 2), 22)

    # 50 cliff instances:
    # 25 high-scale harmonic / anharmonic 4x4 Hankel subblocks where raw normwise error flips sign
    for idx in range(25):
        s0 = idx % 4
        # Build genuine harmonic Hankel 4x4 subblock, scaled by 2^{9*i + 9*j} (matching K>=18 moment span ~ 2^54!)
        M_base = [[m_harm[s0 + i + j] for j in range(4)] for i in range(4)]
        M = apply_dyadic_congruence(M_base, [0, 9, 18, 27])
        records.append(eval_hankel4(M, f"D4_cliff_harm_{idx:02d}", "cliff", -1, 8, False))

    # 25 near-boundary / infeasible double-well (mu=-4, g=1) & anharmonic (mu=1, g=1) Hankel cliffs
    for idx in range(25):
        if idx < 10:
            # Exact degenerate Hankel rank-3 boundary (m_k = 1 + 2^k + 3^k => 4x4 det == 0, Class II!)
            r1 = 1 + (idx % 3)
            r2 = 2 + (idx % 4)
            r3 = 4 + (idx % 3)
            ms = [Fraction(r1**k + r2**k + r3**k) for k in range(7)]
            M = [[ms[i + j] for j in range(4)] for i in range(4)]
            records.append(eval_hankel4(M, f"D4_cliff_deg_{idx:02d}", "cliff", -1, 4, True))
        else:
            # Double-well mu=-4, g=1 around tunneling doublet E ~ -1.71..-1.25 with scale span
            E = Fraction(-175 + 2 * (idx - 10), 100)
            m2 = Fraction(205 + (idx - 10), 100)
            ms = hhk_quantum_moments(Fraction(-4), Fraction(1), E, m2, 8)
            M_base = [[ms[i + j] for j in range(4)] for i in range(4)]
            M = apply_dyadic_congruence(M_base, [0, 9, 18, 27])
            exact_sgn = isign(det_bareiss_exact(M))
            pert_s = -exact_sgn if exact_sgn != 0 else -1
            records.append(eval_hankel4(M, f"D4_cliff_dw_{idx:02d}", "cliff", pert_s, 8, False))

    # 30 gauge-ejectable (Class I) scale-exploded harmonic & anharmonic Hankel blocks
    # Ejected cleanly outside tube by exact rounding-free dyadic congruence D*M*D!
    for idx in range(30):
        if idx < 15:
            s0 = idx % 5
            M_base = [[m_harm[s0 + i + j] for j in range(4)] for i in range(4)]
        else:
            # Anharmonic g=1, mu=1 near ground state E=1.39235, m2=0.30581 (exact rational)
            E = Fraction(1392 + (idx - 15), 1000)
            m2 = Fraction(305 + ((idx - 15) % 3), 1000)
            ms = hhk_quantum_moments(Fraction(1), Fraction(1), E, m2, 8)
            M_base = [[ms[i + j] for j in range(4)] for i in range(4)]
        M = apply_dyadic_congruence(M_base, [0, 9, 18, 27])
        exact_sgn = isign(det_bareiss_exact(M))
        pert_s = -exact_sgn if exact_sgn != 0 else -1
        records.append(eval_hankel4(M, f"D4_gauge_{idx:02d}", "gauge_ejectable", pert_s, 8, True))

    # 20 low-order PSD harmonic/anharmonic interior controls (0 flips, 0 escalations)
    for idx in range(20):
        E = Fraction(139 + (idx % 3), 100)
        m2 = Fraction(305 + (idx % 5), 1000)
        ms = hhk_quantum_moments(Fraction(1), Fraction(1), E, m2, 7)
        M = [[ms[i + j] for j in range(4)] for i in range(4)]
        records.append(eval_hankel4(M, f"D4_ctrl_{idx:02d}", "interior_control", -1, 4, False))

    # 20 matched-null strongly infeasible (E < 0 for mu=1, g=1) controls (0 flips, 0 escalations)
    for idx in range(20):
        E = Fraction(-2 - (idx % 5), 2)
        m2 = Fraction(1 + (idx % 3), 2)
        ms = hhk_quantum_moments(Fraction(1), Fraction(1), E, m2, 7)
        M = [[ms[i + j] for j in range(4)] for i in range(4)]
        records.append(eval_hankel4(M, f"D4_null_{idx:02d}", "matched_null", 1, 4, False))

    # 100 natural-distribution calibration instances (95 low-order well-conditioned + 5 high-scale cliff)
    for idx in range(100):
        if idx < 95:
            E = Fraction(100 + rng.rand_range(80), 100)
            m2 = Fraction(25 + rng.rand_range(30), 100)
            ms = hhk_quantum_moments(Fraction(1), Fraction(1), E, m2, 7)
            M = [[ms[i + j] for j in range(4)] for i in range(4)]
            records.append(eval_hankel4(M, f"D4_nat_{idx:03d}", "natural", -1, 4, False))
        else:
            s0 = idx - 95
            M_base = [[m_harm[s0 + i + j] for j in range(4)] for i in range(4)]
            M = apply_dyadic_congruence(M_base, [0, 9, 18, 27])
            records.append(eval_hankel4(M, f"D4_nat_{idx:03d}", "natural", -1, 8, False))

    return records


# ---------------------------------------------------------------------------
# Domain 5: Exact 2x2 FMA vs No-FMA Determinant Antisymmetry (ad - bc)
# ---------------------------------------------------------------------------

def build_domain5_fma_det2x2(rng: DetRng) -> tuple[list[SignDecisionRecord], dict[str, int]]:
    records: list[SignDecisionRecord] = []
    antisym_fma_violations = 0
    antisym_dekker_violations = 0
    antisym_total_checked = 0

    def eval_det2(
        a: int,
        b: int,
        c: int,
        d: int,
        p_bits: int,
        inst_id: str,
        regime: str,
        try_dekker: bool,
    ) -> SignDecisionRecord:
        nonlocal antisym_fma_violations, antisym_dekker_violations, antisym_total_checked
        u = Fraction(1, 1 << p_bits)
        fa, fb, fc, fd = Fraction(a), Fraction(b), Fraction(c), Fraction(d)
        phi_exact = fa * fd - fb * fc

        # Exact integer-emulated IEEE-754 FMUL+FFMA / DMUL+DFMA
        bc_r = f_mul(fb, fc, p_bits)
        phi_fma = f_fma(fa, fd, -bc_r, p_bits)

        # Row-swap antisymmetry audit: det(c, d; a, b) == -det(a, b; c, d)
        ad_r = f_mul(fa, fd, p_bits)
        phi_fma_swap = f_fma(fc, fb, -ad_r, p_bits)
        antisym_total_checked += 1
        if phi_fma + phi_fma_swap != 0:
            antisym_fma_violations += 1

        # Exact provable observable FMA envelope:
        # |fma(a,d,-rn(bc)) - (ad-bc)| <= u*|ad| + (2u + u^2)*|bc|
        abs_ad = abs(fa * fd)
        abs_bc = abs(fb * fc)
        rho = u * abs_ad + (u * 2 + u * u) * abs_bc

        phi_dek = dekker_det2x2(fa, fb, fc, fd, p_bits)
        phi_dek_swap = dekker_det2x2(fc, fd, fa, fb, p_bits)
        if phi_dek + phi_dek_swap != 0:
            antisym_dekker_violations += 1

        phi_ex_ej = phi_ap_ej = rho_ej = None
        if try_dekker:
            phi_ex_ej = phi_exact
            phi_ap_ej = phi_dek
            rho_ej = u * u * 4 * (abs_ad + abs_bc) + u * abs(phi_dek) * 2

        return CertifiedSignDecision.evaluate(
            domain="fma_det2x2",
            instance_id=inst_id,
            regime=regime,
            phi_exact=phi_exact,
            phi_approx=phi_fma,
            rho_envelope=rho,
            phi_exact_ejected=phi_ex_ej,
            phi_approx_ejected=phi_ap_ej,
            rho_ejected=rho_ej,
        )

    # Hero hardware witnesses first!
    # FP32 witness: (16391, 16390, 16394, 16393) -> exact +3, FMA -1, swap -4
    records.append(eval_det2(16391, 16390, 16394, 16393, 24, "D5_cliff_fp32_hero", "cliff", True))
    # FP64 witness: (268435463, 268435464, 268435465, 268435466) -> exact -2, FMA +6, swap +8
    records.append(eval_det2(268435463, 268435464, 268435465, 268435466, 53, "D5_cliff_fp64_hero", "cliff", True))

    # 24 more FP32 near-cancellation cliffs (incl. 5 exact collinear Class II)
    base32 = 1 << 14  # 16384 -> product ~ 2^28, FP32 ULP = 32
    for idx in range(24):
        if idx < 5:
            m = base32 + 3 * idx + 1
            records.append(eval_det2(m, m, m + 2, m + 2, 24, f"D5_cliff_col32_{idx:02d}", "cliff", True))
        else:
            k = idx + 1
            a = base32 + 2 * k + 1
            b = base32 + 2 * k
            c = base32 + 2 * k + 4
            d = base32 + 2 * k + 3
            if (idx & 1) == 0:
                records.append(eval_det2(a, b, c, d, 24, f"D5_cliff_fp32_{idx:02d}", "cliff", False))
            else:
                records.append(eval_det2(b, a, d, c, 24, f"D5_cliff_fp32_{idx:02d}", "cliff", False))

    # 24 more FP64 near-cancellation cliffs (incl. 5 exact collinear Class II)
    base64 = 1 << 28  # 268435456 -> product ~ 2^56, FP64 ULP = 16
    for idx in range(24):
        if idx < 5:
            m = base64 + 3 * idx + 1
            records.append(eval_det2(m, m, m + 2, m + 2, 53, f"D5_cliff_col64_{idx:02d}", "cliff", True))
        else:
            k = idx + 1
            a = base64 + 2 * k + 1
            b = base64 + 2 * k + 2
            c = base64 + 2 * k + 3
            d = base64 + 2 * k + 4
            if (idx & 1) == 0:
                records.append(eval_det2(a, b, c, d, 53, f"D5_cliff_fp64_{idx:02d}", "cliff", False))
            else:
                records.append(eval_det2(b, a, d, c, 53, f"D5_cliff_fp64_{idx:02d}", "cliff", False))

    # 30 gauge-ejectable (Class I) FMA cliffs ejected cleanly by Dekker TwoProd!
    for idx in range(15):
        k = idx + 30
        records.append(eval_det2(base32 + 2 * k + 1, base32 + 2 * k, base32 + 2 * k + 4, base32 + 2 * k + 3, 24, f"D5_gauge32_{idx:02d}", "gauge_ejectable", True))
    for idx in range(15):
        k = idx + 30
        records.append(eval_det2(base64 + 2 * k + 1, base64 + 2 * k + 2, base64 + 2 * k + 3, base64 + 2 * k + 4, 53, f"D5_gauge64_{idx:02d}", "gauge_ejectable", True))

    # 20 interior positive controls (0 flips, 0 escalations, 0 antisym violations)
    for idx in range(20):
        a = 1000 + 13 * idx
        d = 1000 + 17 * idx
        b = 5 + idx
        c = 7 + idx
        records.append(eval_det2(a, b, c, d, 53, f"D5_ctrl_{idx:02d}", "interior_control", False))

    # 20 matched-null negative controls (0 flips, 0 escalations)
    for idx in range(20):
        a = 5 + idx
        d = 7 + idx
        b = 1000 + 13 * idx
        c = 1000 + 17 * idx
        records.append(eval_det2(a, b, c, d, 53, f"D5_null_{idx:02d}", "matched_null", False))

    # 100 natural-distribution calibration instances (95 well-conditioned + 5 near-cancellation)
    for idx in range(100):
        if idx < 95:
            a = 500 + rng.rand_range(4000)
            d = 500 + rng.rand_range(4000)
            b = 1 + rng.rand_range(200)
            c = 1 + rng.rand_range(200)
            records.append(eval_det2(a, b, c, d, 24, f"D5_nat_{idx:03d}", "natural", False))
        else:
            sh = 16 * (idx - 95)
            records.append(eval_det2(16391 + sh, 16390 + sh, 16394 + sh, 16393 + sh, 24, f"D5_nat_{idx:03d}", "natural", False))

    stats = {
        "antisym_checked": antisym_total_checked,
        "antisym_fma_violations": antisym_fma_violations,
        "antisym_dekker_violations": antisym_dekker_violations,
    }
    return records, stats


# ---------------------------------------------------------------------------
# Cross-Pillar Transfer 1: Permutation-Invariant NVFP4 Gate Impossibility,
# Optimal 1-Bit Loss-Difference Gate, & 1-Sparse Hyperoctahedral Invariance
# ---------------------------------------------------------------------------

E2M1_QUARTER_LEVELS: tuple[int, ...] = (0, 2, 4, 6, 8, 12, 16, 24)


def e2m1_fixed_loss_q16(v_quarter: list[int]) -> int:
    """Exact squared quantization loss in 1/16 units for fixed-scale E2M1."""
    total = 0
    for t in v_quarter:
        at = -t if t < 0 else t
        best = (at - E2M1_QUARTER_LEVELS[0]) ** 2
        for q in E2M1_QUARTER_LEVELS[1:]:
            d = (at - q) ** 2
            if d < best:
                best = d
        total += best
    return total


def e2m1_amax_loss_exact(v: list[Fraction]) -> Fraction:
    """Exact squared quantization loss under adaptive amax/6 E2M1 scaling."""
    v_hat, _ = quantize_e2m1_block(v)
    return sum(((v[i] - v_hat[i]) ** 2 for i in range(len(v))), Fraction(0))


def crest_gate_bypass(v: list[int]) -> bool:
    """Division-free 1-bit crest gate: 2*c_amax^2 > c_ss && 48*mu^2 < c_ss.

    For integer vector of length 16: mu = sum/16, c_i = 16*v_i - sum,
    so 48*mu^2 < c_ss <=> 48*sum^2 < 256*c_ss_unnorm_scaled => in exact integers:
    Let S = sum(v), c_i = 16*v_i - S, c_ss = sum(c_i^2), c_amax = max(|c_i|).
    Then 48*(S/16)^2 < (c_ss / 256) <=> 48*S^2 < c_ss!
    """
    S = sum(v)
    c = [16 * x - S for x in v]
    c_ss = sum(x * x for x in c)
    c_amax = max(abs(x) for x in c)
    return (2 * c_amax * c_amax > c_ss) and (48 * S * S < c_ss)


def run_transfer1_walsh_impossibility() -> dict[str, Any]:
    # Construct exact F_2^4 witnesses x, y, single-transposition z = swap(x, 1, 6),
    # and simultaneous fixed+adaptive double-obstruction witness w
    def sgn_bit(n: int) -> int:
        return 1 - 2 * (n & 1)

    x: list[int] = []
    y: list[int] = []
    for idx in range(16):
        a = (idx >> 3) & 1
        b = (idx >> 2) & 1
        c = (idx >> 1) & 1
        d = idx & 1
        x.append(4 * sgn_bit(a + b * c) * (1 if d == 0 else 0) + sgn_bit(d))
        y.append(2 * sgn_bit(a) + 2 * sgn_bit(b) + sgn_bit(a + b))

    z = list(x)
    z[1], z[6] = z[6], z[1]
    w = [-3, -3, 5, 5, -3, -1, -1, -1, 5, 5, -1, -3, -1, -1, -1, -1]

    multiset_identical = (sorted(x) == sorted(y) == sorted(z) == sorted(w))
    if not multiset_identical:
        raise RuntimeError("Transfer 1 witness multiset mismatch")

    def fixed_pair(v: list[int]) -> tuple[int, int]:
        l0 = e2m1_fixed_loss_q16([4 * t for t in v])
        l1 = e2m1_fixed_loss_q16(fwht16_int(v))
        return l0, l1

    def amax_pair(v: list[int]) -> tuple[Fraction, Fraction]:
        vf = [Fraction(t) for t in v]
        l0 = e2m1_amax_loss_exact(vf)
        l1 = e2m1_amax_loss_exact(fwht16_frac(vf))
        return l0, l1

    fx_l0, fx_l1 = fixed_pair(x)
    fy_l0, fy_l1 = fixed_pair(y)
    fw_l0, fw_l1 = fixed_pair(w)
    ax_l0, ax_l1 = amax_pair(x)
    ay_l0, ay_l1 = amax_pair(y)
    az_l0, az_l1 = amax_pair(z)
    aw_l0, aw_l1 = amax_pair(w)

    # 200 deterministic permutations of the exact same multiset (zero-mean, amax=5, ss=144)
    rng = DetRng(0x123456789ABCDEF1)
    n_perms = 200
    fixed_opt_transform = 0
    fixed_opt_bypass = 0
    fixed_opt_tie = 0
    amax_opt_transform = 0
    amax_opt_bypass = 0
    amax_opt_tie = 0

    crest_bypass_count = 0
    fixed_regret_always_transform = 0
    fixed_regret_always_bypass = 0
    fixed_regret_loss_diff_gate = 0
    amax_regret_always_transform = Fraction(0)
    amax_regret_always_bypass = Fraction(0)
    amax_regret_loss_diff_gate = Fraction(0)
    amax_regret_random_null = Fraction(0)

    null_rng = DetRng(0xCAFEBABE12345679)
    for _ in range(n_perms):
        v = list(x)
        for k in range(15, 0, -1):
            j = rng.rand_range(k + 1)
            v[k], v[j] = v[j], v[k]
        if crest_gate_bypass(v):
            crest_bypass_count += 1
        lf0, lf1 = fixed_pair(v)
        l_opt_f = lf0 if lf0 < lf1 else lf1
        if lf1 < lf0:
            fixed_opt_transform += 1
        elif lf1 > lf0:
            fixed_opt_bypass += 1
        else:
            fixed_opt_tie += 1
        fixed_regret_always_transform += lf1 - l_opt_f
        fixed_regret_always_bypass += lf0 - l_opt_f
        # Optimal 1-bit signed loss-difference gate: choose bypass iff lf1 > lf0
        chosen_f = lf0 if lf1 > lf0 else lf1
        fixed_regret_loss_diff_gate += chosen_f - l_opt_f

        la0, la1 = amax_pair(v)
        l_opt_a = la0 if la0 < la1 else la1
        if la1 < la0:
            amax_opt_transform += 1
        elif la1 > la0:
            amax_opt_bypass += 1
        else:
            amax_opt_tie += 1
        amax_regret_always_transform += la1 - l_opt_a
        amax_regret_always_bypass += la0 - l_opt_a
        chosen_a = la0 if la1 > la0 else la1
        amax_regret_loss_diff_gate += chosen_a - l_opt_a
        # Matched 50/50 random bypass null
        rnd_byp = (null_rng.next_u64() & 1) == 1
        amax_regret_random_null += (la0 if rnd_byp else la1) - l_opt_a

    # 1-Sparse Hyperoctahedral Invariance Check (Type II obstruction proof):
    # Across all 16 positions and 256 deterministic sign gauges s in {-1,+1}^16,
    # |W_16 (4 S e_k)|_j == 4 identically for all j (0 reduction possible!)
    sparse_checked = 0
    sparse_all_flat = 0
    sg_rng = DetRng(0x00C0FFEE55AA3311)
    for pos in range(16):
        for g_idx in range(16):
            mask = sg_rng.next_u64() & 0xFFFF if g_idx > 0 else 0
            vec = [0] * 16
            vec[pos] = 4 if ((mask >> pos) & 1) == 0 else -4
            w_out = fwht16_int(vec)
            sparse_checked += 1
            if all(abs(val) == 4 for val in w_out):
                sparse_all_flat += 1

    return {
        "multiset_identical": multiset_identical,
        "fixed_x": [fx_l0, fx_l1],
        "fixed_y": [fy_l0, fy_l1],
        "fixed_w": [fw_l0, fw_l1],
        "amax_x": [frac_str(ax_l0), frac_str(ax_l1)],
        "amax_y": [frac_str(ay_l0), frac_str(ay_l1)],
        "amax_z": [frac_str(az_l0), frac_str(az_l1)],
        "amax_w": [frac_str(aw_l0), frac_str(aw_l1)],
        "perms_total": n_perms,
        "crest_gate_bypass_count": crest_bypass_count,
        "fixed_opt_transform": fixed_opt_transform,
        "fixed_opt_bypass": fixed_opt_bypass,
        "fixed_opt_tie": fixed_opt_tie,
        "amax_opt_transform": amax_opt_transform,
        "amax_opt_bypass": amax_opt_bypass,
        "amax_opt_tie": amax_opt_tie,
        "fixed_regret_always_transform_q16": fixed_regret_always_transform,
        "fixed_regret_always_bypass_q16": fixed_regret_always_bypass,
        "fixed_regret_loss_diff_gate_q16": fixed_regret_loss_diff_gate,
        "amax_regret_always_transform": frac_str(amax_regret_always_transform),
        "amax_regret_always_bypass": frac_str(amax_regret_always_bypass),
        "amax_regret_random_null": frac_str(amax_regret_random_null),
        "amax_regret_loss_diff_gate": frac_str(amax_regret_loss_diff_gate),
        "sparse_hyperoctahedral_checked": sparse_checked,
        "sparse_hyperoctahedral_all_flat": sparse_all_flat,
    }


# ---------------------------------------------------------------------------
# Cross-Pillar Transfer 2: Rounding-Free Dyadic Congruence D*M*D +
# Fraction-Free Bareiss Inertia Certified Middle Tier
# ---------------------------------------------------------------------------

def run_transfer2_dyadic_bareiss() -> dict[str, Any]:
    """Verify dyadic congruence D*M*D + integer Bareiss middle tier across 60 matrices."""
    m_harm = hhk_quantum_moments(Fraction(1), Fraction(0), Fraction(1), Fraction(1, 2), 16)
    total = 0
    parity_matches = 0
    raw_exceeds_128 = 0
    eq_exceeds_128 = 0
    raw_max_bits = 0
    eq_max_bits = 0

    def clear_to_int_matrix(M: list[list[Fraction]]) -> list[list[int]]:
        # Compute LCM of all denominators using exact integer math
        lcm_d = 1
        for row in M:
            for val in row:
                d = val.denominator
                # gcd
                a, b = lcm_d, d
                while b:
                    a, b = b, a % b
                lcm_d = (lcm_d // a) * d
        return [[int(val * lcm_d) for val in row] for row in M]

    def test_matrix(M: list[list[Fraction]]) -> None:
        nonlocal total, parity_matches, raw_exceeds_128, eq_exceeds_128, raw_max_bits, eq_max_bits
        total += 1
        exact_det = det_bareiss_exact(M)
        exps = dyadic_scale_exponents(M)
        Meq = apply_dyadic_congruence(M, exps)
        eq_exact_det = det_bareiss_exact(Meq)

        raw_int = clear_to_int_matrix(M)
        eq_int = clear_to_int_matrix(Meq)
        raw_det_i, raw_bits, _ = det_bareiss_integer_pivots(raw_int)
        eq_det_i, eq_bits, _ = det_bareiss_integer_pivots(eq_int)

        if raw_bits > raw_max_bits:
            raw_max_bits = raw_bits
        if eq_bits > eq_max_bits:
            eq_max_bits = eq_bits
        if raw_bits > 127:
            raw_exceeds_128 += 1
        if eq_bits > 127:
            eq_exceeds_128 += 1

        if (
            isign(raw_det_i) == isign(exact_det)
            and isign(eq_det_i) == isign(exact_det)
            and isign(eq_exact_det) == isign(exact_det)
        ):
            parity_matches += 1

    # 30 severely scale-imbalanced 3x3 AC-PF / Schur matrices (D2)
    for idx in range(30):
        sgn = 1 if (idx % 3 != 0) else -1
        B = [
            [Fraction((5 + (idx % 4)) * sgn), Fraction(1), Fraction(1)],
            [Fraction(1), Fraction(7 + (idx % 3)), Fraction(2)],
            [Fraction(1), Fraction(2), Fraction(9 + (idx % 5))],
        ]
        test_matrix(apply_dyadic_congruence(B, [0, 14, 28]))

    # 30 severely scale-imbalanced 4x4 Quantum Bootstrap Hankel matrices (D4)
    for idx in range(30):
        s0 = idx % 5
        M_base = [[m_harm[s0 + i + j] for j in range(4)] for i in range(4)]
        test_matrix(apply_dyadic_congruence(M_base, [0, 9, 18, 27]))

    return {
        "matrices_tested": total,
        "exact_sign_parity_matches": parity_matches,
        "raw_exceeds_int128": raw_exceeds_128,
        "equilibrated_exceeds_int128": eq_exceeds_128,
        "raw_max_pivot_bits": raw_max_bits,
        "equilibrated_max_pivot_bits": eq_max_bits,
    }


# ---------------------------------------------------------------------------
# Sharp Factor-of-2 Boundary Witness (|Phi| == 2*rho attaining |Phi_hat| == rho)
# ---------------------------------------------------------------------------

def verify_factor2_sharp_witness() -> dict[str, Any]:
    """Verify exact sharpness of Theorem 1c: |Phi| = 2*rho allows |Phi_hat| = rho (in-tube)."""
    rho = Fraction(1, 1 << 40)
    phi_at_2rho = rho * 2
    phi_hat_extremal = phi_at_2rho - rho  # == rho, exact boundary of tube!
    rec_boundary = CertifiedSignDecision.evaluate(
        domain="theorem_witness",
        instance_id="factor2_sharp_boundary",
        regime="cliff",
        phi_exact=phi_at_2rho,
        phi_approx=phi_hat_extremal,
        rho_envelope=rho,
    )
    # Just above 2*rho by 1 exact ULP: |Phi| = 2*rho + 2^-90 => |Phi_hat| > rho ALWAYS
    eps_plus = Fraction(1, 1 << 90)
    phi_above = rho * 2 + eps_plus
    phi_hat_worst = phi_above - rho
    rec_above = CertifiedSignDecision.evaluate(
        domain="theorem_witness",
        instance_id="factor2_strictly_above",
        regime="interior_control",
        phi_exact=phi_above,
        phi_approx=phi_hat_worst,
        rho_envelope=rho,
    )
    return {
        "boundary_in_tube": rec_boundary.in_tube,
        "boundary_envelope_sound": rec_boundary.envelope_sound,
        "above_in_tube": rec_above.in_tube,
        "above_factor2_accepted": rec_above.factor2_accepted,
        "above_envelope_sound": rec_above.envelope_sound,
    }


# ---------------------------------------------------------------------------
# Full Unification Suite Orchestrator, Stream Verifier & Canonical Digest
# ---------------------------------------------------------------------------

def canonical_record_line(r: SignDecisionRecord) -> str:
    return (
        f"{r.domain}|{r.instance_id}|{r.regime}|"
        f"{r.exact_sign}|{r.fast_sign}|{int(r.in_tube)}|{r.certified_sign}|"
        f"{int(r.envelope_sound)}|{int(r.silent_flip_unguarded)}|{int(r.silent_flip_guarded)}|"
        f"{int(r.gauge_ejected)}|{int(r.ejected_sound)}|{int(r.factor2_accepted)}"
    )


def build_full_suite() -> tuple[list[SignDecisionRecord], dict[str, Any]]:
    rng = DetRng(0x57494C4B494E534F)  # "WILKINSO"
    r1 = build_domain1_qi_coupler(rng)
    r2 = build_domain2_ac_schur_orbit(rng)
    r3 = build_domain3_quant_logit_margin(rng)
    r4 = build_domain4_quantum_hankel(rng)
    r5, fma_stats = build_domain5_fma_det2x2(rng)
    all_records = r1 + r2 + r3 + r4 + r5

    # Matched-rate random escalation null on the 500 natural instances:
    # For each domain, escalate the EXACT same count of instances uniformly at random
    # instead of by the Wilkinson tube |Phi_hat| <= rho, and count surviving silent flips!
    null_rng = DetRng(0x4E554C4C52414E44)  # "NULLRAND"
    domain_order = (
        "qi_coupler",
        "ac_schur_orbit",
        "quant_logit_margin",
        "quantum_hankel",
        "fma_det2x2",
    )
    by_dom: dict[str, list[SignDecisionRecord]] = {d: [] for d in domain_order}
    for rec in all_records:
        by_dom[rec.domain].append(rec)

    per_domain_summary: dict[str, dict[str, Any]] = {}
    total_unguarded_flips = 0
    total_guarded_flips = 0
    total_outside_tube = 0
    total_outside_flips = 0
    total_envelope_violations = 0
    total_ejected_unsound = 0
    total_factor2_violations = 0
    total_nat_instances = 0
    total_nat_escalated = 0
    total_nat_unguarded_flips = 0
    total_nat_guarded_flips = 0
    total_nat_random_null_flips = 0
    total_ctrl_instances = 0
    total_ctrl_flips = 0
    total_ctrl_escalated = 0
    total_gauge_candidates = 0
    total_gauge_ejected = 0
    total_cliff_instances = 0
    total_cliff_unguarded_flips = 0
    total_cliff_guarded_flips = 0

    for dom in domain_order:
        recs = by_dom[dom]
        n = len(recs)
        unguarded = sum(1 for r in recs if r.silent_flip_unguarded)
        guarded = sum(1 for r in recs if r.silent_flip_guarded)
        in_tube = sum(1 for r in recs if r.in_tube)
        out_tube = n - in_tube
        out_flips = sum(1 for r in recs if (not r.in_tube) and r.silent_flip_unguarded)
        env_viol = sum(1 for r in recs if not r.envelope_sound)
        ej_unsound = sum(1 for r in recs if not r.ejected_sound)
        f2_viol = sum(1 for r in recs if not r.factor2_accepted)

        cliff_recs = [r for r in recs if r.regime == "cliff"]
        gauge_recs = [r for r in recs if r.regime == "gauge_ejectable"]
        ctrl_recs = [r for r in recs if r.regime in ("interior_control", "matched_null")]
        nat_recs = [r for r in recs if r.regime == "natural"]

        c_ung = sum(1 for r in cliff_recs if r.silent_flip_unguarded)
        c_grd = sum(1 for r in cliff_recs if r.silent_flip_guarded)
        g_ej = sum(1 for r in gauge_recs if r.gauge_ejected)
        g_in = sum(1 for r in gauge_recs if r.in_tube)
        ctrl_f = sum(1 for r in ctrl_recs if r.silent_flip_unguarded)
        ctrl_e = sum(1 for r in ctrl_recs if r.in_tube)
        nat_e = sum(1 for r in nat_recs if r.in_tube)
        nat_ung = sum(1 for r in nat_recs if r.silent_flip_unguarded)
        nat_grd = sum(1 for r in nat_recs if r.silent_flip_guarded)

        # Matched-rate random escalation null on natural slice (1 trial per domain)
        # Pick exact nat_e indices uniformly at random without replacement
        perm_idx = list(range(len(nat_recs)))
        for k in range(len(perm_idx) - 1, 0, -1):
            j = null_rng.rand_range(k + 1)
            perm_idx[k], perm_idx[j] = perm_idx[j], perm_idx[k]
        esc_set = set(perm_idx[:nat_e])
        nat_rnd_flips = sum(
            1 for idx_i, r in enumerate(nat_recs) if (idx_i not in esc_set) and r.silent_flip_unguarded
        )

        per_domain_summary[dom] = {
            "total": n,
            "cliff_total": len(cliff_recs),
            "cliff_unguarded_flips": c_ung,
            "cliff_guarded_flips": c_grd,
            "gauge_candidates": len(gauge_recs),
            "gauge_in_tube_before": g_in,
            "gauge_ejected_after": g_ej,
            "controls_total": len(ctrl_recs),
            "controls_flips": ctrl_f,
            "controls_escalated": ctrl_e,
            "natural_total": len(nat_recs),
            "natural_escalated": nat_e,
            "natural_escalation_pct": format_pct_bps(nat_e, len(nat_recs)),
            "natural_unguarded_flips": nat_ung,
            "natural_guarded_flips": nat_grd,
            "natural_random_null_flips": nat_rnd_flips,
            "outside_tube_total": out_tube,
            "outside_tube_flips": out_flips,
            "unguarded_flips_all": unguarded,
            "guarded_flips_all": guarded,
            "envelope_violations": env_viol,
            "factor2_violations": f2_viol,
        }

        total_unguarded_flips += unguarded
        total_guarded_flips += guarded
        total_outside_tube += out_tube
        total_outside_flips += out_flips
        total_envelope_violations += env_viol
        total_ejected_unsound += ej_unsound
        total_factor2_violations += f2_viol
        total_nat_instances += len(nat_recs)
        total_nat_escalated += nat_e
        total_nat_unguarded_flips += nat_ung
        total_nat_guarded_flips += nat_grd
        total_nat_random_null_flips += nat_rnd_flips
        total_ctrl_instances += len(ctrl_recs)
        total_ctrl_flips += ctrl_f
        total_ctrl_escalated += ctrl_e
        total_gauge_candidates += len(gauge_recs)
        total_gauge_ejected += g_ej
        total_cliff_instances += len(cliff_recs)
        total_cliff_unguarded_flips += c_ung
        total_cliff_guarded_flips += c_grd

    # Canonical SHA-256 verdict stream digest over every individual instance
    h = hashlib.sha256()
    for rec in all_records:
        h.update((canonical_record_line(rec) + "\n").encode("ascii"))
    verdict_stream_sha256 = h.hexdigest()

    transfer1 = run_transfer1_walsh_impossibility()
    transfer2 = run_transfer2_dyadic_bareiss()
    factor2_witness = verify_factor2_sharp_witness()

    summary: dict[str, Any] = {
        "schema_version": "universal-wilkinson-tube-v1",
        "total_instances": len(all_records),
        "domains_count": len(domain_order),
        "outside_tube_total": total_outside_tube,
        "outside_tube_flips": total_outside_flips,
        "unguarded_flips_all": total_unguarded_flips,
        "guarded_flips_all": total_guarded_flips,
        "cliff_total": total_cliff_instances,
        "cliff_unguarded_flips": total_cliff_unguarded_flips,
        "cliff_unguarded_flip_pct": format_pct_bps(total_cliff_unguarded_flips, total_cliff_instances),
        "cliff_guarded_flips": total_cliff_guarded_flips,
        "gauge_candidates": total_gauge_candidates,
        "gauge_ejected": total_gauge_ejected,
        "controls_total": total_ctrl_instances,
        "controls_flips": total_ctrl_flips,
        "controls_escalated": total_ctrl_escalated,
        "natural_total": total_nat_instances,
        "natural_escalated": total_nat_escalated,
        "natural_escalation_pct": format_pct_bps(total_nat_escalated, total_nat_instances),
        "natural_unguarded_flips": total_nat_unguarded_flips,
        "natural_guarded_flips": total_nat_guarded_flips,
        "natural_random_null_flips": total_nat_random_null_flips,
        "envelope_violations": total_envelope_violations,
        "ejected_unsound_count": total_ejected_unsound,
        "factor2_violations": total_factor2_violations,
        "fma_antisymmetry": fma_stats,
        "factor2_sharp_witness": factor2_witness,
        "transfer1_walsh_impossibility": transfer1,
        "transfer2_dyadic_bareiss": transfer2,
        "per_domain": per_domain_summary,
        "verdict_stream_sha256": verdict_stream_sha256,
    }
    return all_records, summary


def check_invariants(summary: dict[str, Any]) -> list[str]:
    """Fail-closed invariant checker (zero bare asserts)."""
    errors: list[str] = []
    if summary["total_instances"] != 1100:
        errors.append(f"expected 1100 instances, got {summary['total_instances']}")
    if summary["outside_tube_flips"] != 0:
        errors.append(f"outside_tube_flips={summary['outside_tube_flips']} != 0")
    if summary["guarded_flips_all"] != 0:
        errors.append(f"guarded_flips_all={summary['guarded_flips_all']} != 0")
    if summary["envelope_violations"] != 0:
        errors.append(f"envelope_violations={summary['envelope_violations']} != 0")
    if summary["ejected_unsound_count"] != 0:
        errors.append(f"ejected_unsound_count={summary['ejected_unsound_count']} != 0")
    if summary["factor2_violations"] != 0:
        errors.append(f"factor2_violations={summary['factor2_violations']} != 0")
    if summary["controls_flips"] != 0 or summary["controls_escalated"] != 0:
        errors.append("controls had flips or unnecessary escalations")
    if summary["natural_escalated"] * 10 >= summary["natural_total"]:
        errors.append("natural escalation rate >= 10%")
    if summary["natural_guarded_flips"] != 0:
        errors.append("natural slice had guarded flips")
    if summary["natural_unguarded_flips"] <= 0:
        errors.append("natural slice had zero unguarded flips (vacuous)")
    if summary["natural_random_null_flips"] <= 0:
        errors.append("random null had zero flips (vacuous)")
    if summary["cliff_unguarded_flips"] * 100 < summary["cliff_total"] * 30:
        errors.append("cliff unguarded flip rate unexpectedly low (<30%)")
    if summary["gauge_ejected"] != summary["gauge_candidates"]:
        errors.append(f"gauge_ejected={summary['gauge_ejected']} != {summary['gauge_candidates']}")

    fma = summary["fma_antisymmetry"]
    if fma["antisym_fma_violations"] <= 0:
        errors.append("FMA antisymmetry audit found 0 violations (vacuous)")
    if fma["antisym_dekker_violations"] != 0:
        errors.append("Dekker antisymmetry had violations")

    f2 = summary["factor2_sharp_witness"]
    if not (
        f2["boundary_in_tube"]
        and f2["boundary_envelope_sound"]
        and (not f2["above_in_tube"])
        and f2["above_factor2_accepted"]
        and f2["above_envelope_sound"]
    ):
        errors.append("factor-of-2 sharp boundary witness failed")

    t1 = summary["transfer1_walsh_impossibility"]
    if not t1["multiset_identical"]:
        errors.append("Transfer 1 multiset identity failed")
    if t1["fixed_x"] != [64, 0] or t1["fixed_y"] != [64, 128] or t1["fixed_w"] != [64, 96]:
        errors.append("Transfer 1 fixed-scale witnesses failed")
    if (
        t1["amax_x"] != ["2/3", "0/1"]
        or t1["amax_y"] != ["2/3", "0/1"]
        or t1["amax_z"] != ["2/3", "79/36"]
        or t1["amax_w"] != ["2/3", "16/9"]
    ):
        errors.append("Transfer 1 adaptive-scale witnesses failed")
    if t1["fixed_regret_loss_diff_gate_q16"] != 0 or t1["amax_regret_loss_diff_gate"] != "0/1":
        errors.append("Transfer 1 optimal 1-bit loss-difference gate had nonzero regret")
    if t1["fixed_regret_always_transform_q16"] <= 0 or t1["fixed_regret_always_bypass_q16"] <= 0:
        errors.append("Transfer 1 constant gates had zero fixed-scale regret")
    if parse_frac(t1["amax_regret_always_transform"]) <= 0 or parse_frac(t1["amax_regret_always_bypass"]) <= 0:
        errors.append("Transfer 1 constant gates had zero adaptive-scale regret")
    if t1["sparse_hyperoctahedral_all_flat"] != t1["sparse_hyperoctahedral_checked"]:
        errors.append("Transfer 1 1-sparse hyperoctahedral invariance failed")

    t2 = summary["transfer2_dyadic_bareiss"]
    if t2["exact_sign_parity_matches"] != t2["matrices_tested"]:
        errors.append("Transfer 2 dyadic Bareiss sign parity failed")
    if t2["raw_exceeds_int128"] <= 0 or t2["equilibrated_exceeds_int128"] != 0:
        errors.append("Transfer 2 dyadic bit-width collapse invariant failed")

    return errors


def format_canonical_report(summary: dict[str, Any]) -> str:
    """Deterministic plain-ASCII canonical report mirrored byte-for-byte by ISO C11."""
    lines: list[str] = []
    lines.append("UNIVERSAL_WILKINSON_TUBE_UNIFICATION_V1")
    lines.append(
        f"TOTAL={summary['total_instances']} "
        f"OUTSIDE_TUBE={summary['outside_tube_total']} "
        f"OUTSIDE_FLIPS={summary['outside_tube_flips']} "
        f"UNGUARDED_FLIPS={summary['unguarded_flips_all']} "
        f"GUARDED_FLIPS={summary['guarded_flips_all']}"
    )
    lines.append(
        f"CLIFF={summary['cliff_unguarded_flips']}/{summary['cliff_total']}->{summary['cliff_guarded_flips']} "
        f"GAUGE_EJECTED={summary['gauge_ejected']}/{summary['gauge_candidates']} "
        f"CONTROLS={summary['controls_flips']}/{summary['controls_escalated']}/{summary['controls_total']}"
    )
    lines.append(
        f"NATURAL_ESC={summary['natural_escalated']}/{summary['natural_total']} "
        f"NAT_FLIPS={summary['natural_unguarded_flips']}->{summary['natural_guarded_flips']} "
        f"NAT_RND_NULL_FLIPS={summary['natural_random_null_flips']} "
        f"ENV_VIOL={summary['envelope_violations']} F2_VIOL={summary['factor2_violations']}"
    )
    for dom in ("qi_coupler", "ac_schur_orbit", "quant_logit_margin", "quantum_hankel", "fma_det2x2"):
        d = summary["per_domain"][dom]
        lines.append(
            f"DOM {dom} n={d['total']} cliff={d['cliff_unguarded_flips']}/{d['cliff_total']}->{d['cliff_guarded_flips']} "
            f"gauge={d['gauge_ejected_after']}/{d['gauge_candidates']} "
            f"ctrl={d['controls_flips']}/{d['controls_escalated']}/{d['controls_total']} "
            f"nat_esc={d['natural_escalated']}/{d['natural_total']} "
            f"nat_flip={d['natural_unguarded_flips']}->{d['natural_guarded_flips']} "
            f"rnd_null={d['natural_random_null_flips']} out_flip={d['outside_tube_flips']}"
        )
    fma = summary["fma_antisymmetry"]
    lines.append(
        f"FMA_ANTISYM checked={fma['antisym_checked']} "
        f"fma_viol={fma['antisym_fma_violations']} "
        f"dekker_viol={fma['antisym_dekker_violations']}"
    )
    f2 = summary["factor2_sharp_witness"]
    lines.append(
        f"FACTOR2_WITNESS boundary_in_tube={int(f2['boundary_in_tube'])} "
        f"above_in_tube={int(f2['above_in_tube'])} "
        f"sound={int(f2['boundary_envelope_sound'] and f2['above_envelope_sound'])}"
    )
    t1 = summary["transfer1_walsh_impossibility"]
    lines.append(
        f"TRANSFER1 multiset={int(t1['multiset_identical'])} "
        f"fx={t1['fixed_x'][0]}:{t1['fixed_x'][1]} "
        f"fy={t1['fixed_y'][0]}:{t1['fixed_y'][1]} "
        f"fw={t1['fixed_w'][0]}:{t1['fixed_w'][1]} "
        f"ax={t1['amax_x'][0]}:{t1['amax_x'][1]} "
        f"ay={t1['amax_y'][0]}:{t1['amax_y'][1]} "
        f"az={t1['amax_z'][0]}:{t1['amax_z'][1]} "
        f"aw={t1['amax_w'][0]}:{t1['amax_w'][1]}"
    )
    lines.append(
        f"TRANSFER1_PERMS n={t1['perms_total']} crest_byp={t1['crest_gate_bypass_count']} "
        f"f_opt={t1['fixed_opt_transform']}/{t1['fixed_opt_bypass']}/{t1['fixed_opt_tie']} "
        f"a_opt={t1['amax_opt_transform']}/{t1['amax_opt_bypass']}/{t1['amax_opt_tie']} "
        f"f_reg={t1['fixed_regret_always_transform_q16']},{t1['fixed_regret_always_bypass_q16']},{t1['fixed_regret_loss_diff_gate_q16']} "
        f"a_reg={t1['amax_regret_always_transform']},{t1['amax_regret_always_bypass']},{t1['amax_regret_random_null']},{t1['amax_regret_loss_diff_gate']} "
        f"sparse={t1['sparse_hyperoctahedral_all_flat']}/{t1['sparse_hyperoctahedral_checked']}"
    )
    t2 = summary["transfer2_dyadic_bareiss"]
    lines.append(
        f"TRANSFER2 n={t2['matrices_tested']} parity={t2['exact_sign_parity_matches']} "
        f"raw_gt128={t2['raw_exceeds_int128']} eq_gt128={t2['equilibrated_exceeds_int128']} "
        f"raw_max_bits={t2['raw_max_pivot_bits']} eq_max_bits={t2['equilibrated_max_pivot_bits']}"
    )
    lines.append(f"VERDICT_STREAM_SHA256={summary['verdict_stream_sha256']}")
    return "\n".join(lines) + "\n"


def dump_decision_stream(records: list[SignDecisionRecord], path: str) -> None:
    """Dump raw exact-rational decision records for independent C11/Python stream verification."""
    with open(path, "w", encoding="ascii", newline="\n") as fh:
        for r in records:
            ej_flag = 1 if (r.phi_exact_ejected is not None and r.phi_approx_ejected is not None and r.rho_ejected is not None) else 0
            ej_fields = (
                f"{frac_str(r.phi_exact_ejected)}|{frac_str(r.phi_approx_ejected)}|{frac_str(r.rho_ejected)}"
                if ej_flag
                else "0/1|0/1|0/1"
            )
            fh.write(
                f"{r.domain}|{r.instance_id}|{r.regime}|"
                f"{frac_str(r.phi_exact)}|{frac_str(r.phi_approx)}|{frac_str(r.rho_envelope)}|"
                f"{ej_flag}|{ej_fields}|"
                f"{r.exact_sign}|{r.fast_sign}|{int(r.in_tube)}|{r.certified_sign}|{int(r.gauge_ejected)}\n"
            )


def verify_decision_stream(path: str) -> tuple[bool, list[str]]:
    """Independently re-verify a dumped decision stream strictly through CertifiedSignDecision."""
    errors: list[str] = []
    count = 0
    with open(path, "r", encoding="ascii") as fh:
        for line_no, raw in enumerate(fh, start=1):
            s = raw.strip()
            if not s:
                continue
            parts = s.split("|")
            if len(parts) != 15:
                errors.append(f"line {line_no}: expected 15 fields, got {len(parts)}")
                continue
            count += 1
            dom, iid, reg = parts[0], parts[1], parts[2]
            try:
                pe = parse_frac(parts[3])
                pa = parse_frac(parts[4])
                rho = parse_frac(parts[5])
                ej_flag = int(parts[6])
                pe_ej = parse_frac(parts[7]) if ej_flag else None
                pa_ej = parse_frac(parts[8]) if ej_flag else None
                rho_ej = parse_frac(parts[9]) if ej_flag else None
                exp_es = int(parts[10])
                exp_fs = int(parts[11])
                exp_tube = int(parts[12])
                exp_cs = int(parts[13])
                exp_ge = int(parts[14])
            except ValueError as exc:
                errors.append(f"line {line_no}: parse error {exc}")
                continue
            try:
                rec = CertifiedSignDecision.evaluate(
                    domain=dom,
                    instance_id=iid,
                    regime=reg,
                    phi_exact=pe,
                    phi_approx=pa,
                    rho_envelope=rho,
                    phi_exact_ejected=pe_ej,
                    phi_approx_ejected=pa_ej,
                    rho_ejected=rho_ej,
                )
            except ValueError as exc:
                errors.append(f"line {line_no}: {exc}")
                continue
            if not rec.envelope_sound:
                errors.append(f"line {line_no} ({iid}): ENVELOPE_VIOLATION |Phi_hat - Phi| > rho")
            if rec.silent_flip_guarded:
                errors.append(f"line {line_no} ({iid}): SILENT_FLIP_GUARDED")
            if not rec.ejected_sound:
                errors.append(f"line {line_no} ({iid}): EJECTED_UNSOUND")
            if not rec.factor2_accepted:
                errors.append(f"line {line_no} ({iid}): FACTOR2_VIOLATION")
            if (
                rec.exact_sign != exp_es
                or rec.fast_sign != exp_fs
                or int(rec.in_tube) != exp_tube
                or rec.certified_sign != exp_cs
                or int(rec.gauge_ejected) != exp_ge
            ):
                errors.append(f"line {line_no} ({iid}): DECISION_MISMATCH")
    if count == 0:
        errors.append("empty decision stream")
    return (len(errors) == 0), errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Universal Wilkinson-Tube exact zero-float oracle.")
    ap.add_argument("--verify", action="store_true", help="Run full suite and verify all invariants.")
    ap.add_argument("--write-json", default="", help="Write canonical JSON receipt to path.")
    ap.add_argument("--check-json", default="", help="Compare generated JSON receipt byte-for-byte against path.")
    ap.add_argument("--dump-stream", default="", help="Dump raw rational decision stream to path.")
    ap.add_argument("--verify-stream", default="", help="Verify an external raw rational decision stream.")
    ns = ap.parse_args(argv)

    if ns.verify_stream:
        ok, errs = verify_decision_stream(ns.verify_stream)
        if not ok:
            sys.stderr.write("\n".join(errs[:20]) + "\n")
            return 1
        sys.stdout.write("STREAM_VERIFY_PASS=1\n")
        return 0

    records, summary = build_full_suite()
    errs = check_invariants(summary)
    if errs:
        sys.stderr.write("INVARIANT_FAILURES:\n" + "\n".join(errs) + "\n")
        return 1

    if ns.dump_stream:
        dump_decision_stream(records, ns.dump_stream)

    json_bytes = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if ns.write_json:
        os.makedirs(os.path.dirname(os.path.abspath(ns.write_json)), exist_ok=True)
        with open(ns.write_json, "wb") as fh:
            fh.write(json_bytes)

    if ns.check_json:
        with open(ns.check_json, "rb") as fh:
            expected = fh.read()
        if expected != json_bytes:
            sys.stderr.write(f"JSON_MISMATCH against {ns.check_json}\n")
            return 1

    sys.stdout.write(format_canonical_report(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
