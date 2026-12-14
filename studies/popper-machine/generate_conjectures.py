#!/usr/bin/env python3
"""Structured Conjecture Corpus Generator for The Popper Machine.

Assembles a deterministic, strictly AST-validated conjecture corpus spanning
four orthogonal mathematical families (14 exact domains):
  1. Validated live external-LLM conjectures (anonymized as external_llm_a,
     external_llm_b; loaded from corpus/external_llm_conjectures.json when
     present) preserving generator confidence scores for calibration analysis.
  2. Systematic grammar-guided symbolic conjecture enumerator (>= 2,100
     distinct typed inequalities sweeping exact rational constants across
     sharp thresholds in spectral/Schur/Kuramoto, FWHT/4-bit quantization,
     number theory/ABC/Sidon, and F2/CSS qLDPC coding).
  3. Exactly 50 planted false-claim sanity traps balanced across all four
     families to verify a mandatory 100% (50/50) falsification kill rate.

Zero eval(), zero floats in mathematical expressions, zero bare asserts.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Dict, List, Optional, Sequence, Tuple

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import popper_falsifier as pf


def _require(cond: bool, code: str, msg: str) -> None:
    if not cond:
        raise pf.PopperError(f"[{code}] {msg}")


def _rat_mul_expr(num: int, den: int, expr: str) -> str:
    if num == 0:
        return "0"
    if den == 1:
        if num == 1:
            return expr
        return f"({num}) * ({expr})" if (" " in expr or "+" in expr or "-" in expr) else f"{num} * {expr}"
    wrapped = f"({expr})" if (" " in expr or "+" in expr or "-" in expr or "/" in expr) else expr
    return f"({num} * {wrapped}) / {den}"


def _rat_const(num: int, den: int) -> str:
    return str(num) if den == 1 else f"{num} / {den}"


def _build_planted_traps() -> List[Dict[str, object]]:
    """50 mathematically plausible but strictly FALSE sanity traps (12-13 per family)."""
    raw_traps: List[Tuple[str, str, str, str, str, str]] = [
        # --- Family A: Spectral / Schur / M-Matrix / Kuramoto (13 traps) ---
        ("A_spectral_schur", "sym2_pd", "Reversed Hadamard on 2x2 PD", "det", ">=", "diag_min * diag_max"),
        ("A_spectral_schur", "sym2_pd", "Over-tight trace-det ratio on 2x2 PD", "tr^2", ">=", "5 * det"),
        ("A_spectral_schur", "sym2_pd", "Gershgorin lower bound positive on 2x2 PD", "gersh_min", ">", "0"),
        ("A_spectral_schur", "sym2_pd", "Schur complement exceeds diag_min", "schur", ">=", "diag_min"),
        ("A_spectral_schur", "sym3_pd", "Gershgorin minimum positive on 3x3 PD", "gersh_min", ">", "0"),
        ("A_spectral_schur", "sym3_pd", "Over-tight Newton-Maclaurin on 3x3 PD", "tr^2", ">=", "4 * e2"),
        ("A_spectral_schur", "sym3_pd", "Over-tight AM-GM on 3x3 PD", "tr^3", ">=", "28 * det"),
        ("A_spectral_schur", "sym3_pd", "Reversed Fischer bound on 3x3 PD", "det", ">=", "diag_prod"),
        ("A_spectral_schur", "m_matrix_3x3", "Over-tight M-matrix inverse bound", "row_margin_min * tr_inv", "<=", "2"),
        ("A_spectral_schur", "m_matrix_3x3", "Reversed M-matrix Hadamard bound", "det", ">=", "diag_prod"),
        ("A_spectral_schur", "kuramoto_3cycle_pos", "Over-tight Kuramoto Kirchhoff bound", "lred_tr^2", ">=", "5 * lred_det"),
        ("A_spectral_schur", "kuramoto_3cycle_indef", "Negative edge implies negative eigenvalue", "neg_count", ">=", "1 - m_matrix_flag"),
        ("A_spectral_schur", "kuramoto_3cycle_indef", "Indefinite Kuramoto always PSD", "lred_det", ">=", "0"),

        # --- Family B: FWHT / 4-bit Quantization / Norm Concentration (13 traps) ---
        ("B_fwht_quant", "fwht_h4", "Naive crest product uncertainty on H4 (bent trap)", "crest_x_sq * crest_y_sq", ">=", "n"),
        ("B_fwht_quant", "fwht_h8", "Naive crest product uncertainty on H8", "crest_x_sq * crest_y_sq", ">=", "n"),
        ("B_fwht_quant", "fwht_h16", "Naive crest product uncertainty on H16 (bent trap)", "crest_x_sq * crest_y_sq", ">=", "n"),
        ("B_fwht_quant", "fwht_h4", "FWHT always lowers 4-bit MSE on H4", "q4_rel_mse_y", "<=", "q4_rel_mse_x"),
        ("B_fwht_quant", "fwht_h8", "FWHT always lowers 4-bit MSE on H8", "q4_rel_mse_y", "<=", "q4_rel_mse_x"),
        ("B_fwht_quant", "fwht_h16", "FWHT always lowers 4-bit MSE on H16", "q4_rel_mse_y", "<=", "q4_rel_mse_x"),
        ("B_fwht_quant", "fwht_h16_mc", "MC-FWHT always lowers 4-bit MSE", "q4_rel_mse_y", "<=", "q4_rel_mse_x"),
        ("B_fwht_quant", "fwht_h16_mc", "Over-tight input crest cap on MC-H16", "crest_x_sq", "<=", "14"),
        ("B_fwht_quant", "fwht_h16_mc", "Over-tight Walsh crest cap on MC-H16", "crest_y_sq", "<=", "15"),
        ("B_fwht_quant", "fwht_h8", "Over-tight Donoho-Stark support product on H8", "nnz_prod", ">=", "2 * n"),
        ("B_fwht_quant", "fwht_h16", "FWHT always reduces kurtosis on H16", "kurt_y", "<=", "kurt_x"),
        ("B_fwht_quant", "fwht_h4", "Over-tight L1 spread lower bound on H4", "y_l1", ">=", "2 * x_l1"),
        ("B_fwht_quant", "fwht_h16", "Over-tight 4-bit quantization MSE cap", "q4_rel_mse_x", "<=", "1 / 1000"),

        # --- Family C: Number Theory & Additive Combinatorics (12 traps) ---
        ("C_number_theory", "nat_ge_2", "Abundant-number divisor violation", "sigma", "<=", "2 * n"),
        ("C_number_theory", "nat_ge_2", "Over-tight Mertens bound M(n)^2 <= n/5", "mertens^2", "<=", "n / 5"),
        ("C_number_theory", "nat_ge_2", "Over-tight Erdos-Straus minimal x bound", "4 * es_min_x", "<=", "n + 4"),
        ("C_number_theory", "nat_ge_2", "Divisor count bounded by twice distinct primes", "tau", "<=", "2 * omega"),
        ("C_number_theory", "nat_ge_2", "Totient-divisor product lower trap", "phi * sigma", ">=", "n^2 - n"),
        ("C_number_theory", "nat_ge_2", "Naive prime counting upper bound pi(n) <= n/3", "3 * pi_n", "<=", "n"),
        ("C_number_theory", "nat_pair_coprime", "Naive ABC bound c <= rad(abc) (1+8=9 trap)", "c", "<=", "rad_abc"),
        ("C_number_theory", "nat_pair_coprime", "Naive ABC bound c <= 2*rad(abc) (1+80=81 trap)", "c", "<=", "2 * rad_abc"),
        ("C_number_theory", "nat_pair_coprime", "Naive ABC bound c <= 10*rad(abc) (1+4374 trap)", "c", "<=", "10 * rad_abc"),
        ("C_number_theory", "nat_pair_coprime", "Totient superadditivity trap", "phi_a + phi_b", ">=", "phi_c"),
        ("C_number_theory", "sidon_set", "Over-tight Sidon span >= k^2", "span", ">=", "k^2"),
        ("C_number_theory", "sidon_set", "Over-tight Sidon span >= k*(k-1) (Golomb trap)", "span", ">=", "k * (k - 1)"),

        # --- Family D: Binary F2 Linear & Quantum CSS Codes (12 traps) ---
        ("D_f2_coding", "f2_linear_code", "All-zero column sum_wt trap", "sum_wt", "==", "n * two_pow_m"),
        ("D_f2_coding", "f2_linear_code", "Minimum distance equals generator min row weight", "d", ">=", "w_row_min"),
        ("D_f2_coding", "f2_linear_code", "Naive Plotkin 2d <= n (repetition code trap)", "2 * d", "<=", "n"),
        ("D_f2_coding", "f2_linear_code", "Naive dual distance sum d + d_dual <= n", "d + d_dual", "<=", "n"),
        ("D_f2_coding", "f2_linear_code", "Over-tight Singleton k + 2*d <= n", "k + 2 * d", "<=", "n"),
        ("D_f2_coding", "f2_linear_code", "Over-tight dual weight cap h_row_max <= d", "h_row_max", "<=", "d"),
        ("D_f2_coding", "f2_css_code", "Non-degenerate CSS stabilizer bound (Shor trap)", "d", "<=", "dx_stab_min"),
        ("D_f2_coding", "f2_css_code", "All CSS codes non-degenerate (Shor trap)", "degen_flag", "==", "0"),
        ("D_f2_coding", "f2_css_code", "Symmetric CSS distances dx == dz (RM-15 trap)", "dx", "==", "dz"),
        ("D_f2_coding", "f2_css_code", "Over-tight quantum Singleton k + 2*d <= n ([[4,2,2]] trap)", "k + 2 * d", "<=", "n"),
        ("D_f2_coding", "f2_css_code", "Tanner girth >= 6 for all CSS codes", "girth", ">=", "6"),
        ("D_f2_coding", "f2_css_code", "CSS distance bounded by half max stabilizer weight", "2 * d", "<=", "w_max"),
    ]
    _require(len(raw_traps) == 50, "TRAP_COUNT", f"Expected 50 planted traps, got {len(raw_traps)}")
    traps: List[Dict[str, object]] = []
    for idx, (fam, dom, title, lhs, op, rhs) in enumerate(raw_traps, 1):
        spec: Dict[str, object] = {
            "id": f"trap_{idx:03d}",
            "family": fam,
            "domain": dom,
            "title": title,
            "lhs_expr": lhs,
            "op": op,
            "rhs_expr": rhs,
            "source": "planted_false_trap",
            "confidence": 0.90,
            "novelty_tag": "N0",
        }
        pf.validate_conjecture_spec(spec)
        traps.append(spec)
    return traps


def _build_symbolic_conjectures() -> List[Dict[str, object]]:
    """Systematic grammar-guided symbolic sweep (>= 2,100 distinct conjectures across 4 families)."""
    out: List[Dict[str, object]] = []
    seen = set()

    def add(fam: str, dom: str, title: str, lhs: str, op: str, rhs: str, nov: str = "N1") -> None:
        key = (dom, lhs, op, rhs)
        if key in seen:
            return
        spec: Dict[str, object] = {
            "id": f"sym_{len(out) + 1:04d}",
            "family": fam,
            "domain": dom,
            "title": title,
            "lhs_expr": lhs,
            "op": op,
            "rhs_expr": rhs,
            "source": "grammar_symbolic",
            "confidence": 0.50,
            "novelty_tag": nov,
        }
        pf.validate_conjecture_spec(spec)
        seen.add(key)
        out.append(spec)

    # =========================================================================
    # FAMILY A: Spectral / Schur / Inertia / M-Matrix / Kuramoto (~560 conj)
    # =========================================================================
    fam_a = "A_spectral_schur"
    # A1: sym2_pd rational constant sweeps across exact thresholds
    a_sym2_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
        ("2x2 trace^2 vs det", "tr^2", ">=", ((2, 1), (3, 1), (7, 2), (4, 1), (9, 2), (5, 1), (6, 1), (8, 1)), "det"),
        ("2x2 frob2 vs tr^2 lower", "frob2", ">=", ((1, 4), (1, 3), (1, 2), (3, 5), (2, 3), (3, 4), (1, 1)), "tr^2"),
        ("2x2 frob2 vs tr^2 upper", "frob2", "<=", ((1, 2), (2, 3), (3, 4), (4, 5), (1, 1), (3, 2), (2, 1)), "tr^2"),
        ("2x2 frob2 vs det", "frob2", ">=", ((1, 1), (3, 2), (2, 1), (5, 2), (3, 1), (4, 1), (5, 1)), "det"),
        ("2x2 tr*tr_inv lower", "tr * tr_inv", ">=", ((2, 1), (3, 1), (7, 2), (4, 1), (9, 2), (5, 1), (6, 1)), "1"),
        ("2x2 inv_diag_sum*tr", "inv_diag_sum * tr", ">=", ((2, 1), (3, 1), (4, 1), (9, 2), (5, 1), (6, 1)), "1"),
        ("2x2 schur*diag_max vs det", "schur * diag_max", ">=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2), (2, 1)), "det"),
        ("2x2 schur*diag_min vs det", "schur * diag_min", "<=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2), (2, 1)), "det"),
        ("2x2 det vs diag_min*diag_max", "det", "<=", ((1, 2), (3, 4), (9, 10), (1, 1), (11, 10), (3, 2)), "diag_min * diag_max"),
        ("2x2 gersh_max vs tr", "gersh_max", "<=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2), (2, 1)), "tr"),
        ("2x2 disc vs tr^2", "disc", "<=", ((1, 2), (3, 4), (9, 10), (1, 1), (5, 4)), "tr^2"),
        ("2x2 disc + 4*det vs tr^2", "disc + 4 * det", "==", ((1, 1), (2, 1)), "tr^2"),
        ("2x2 cond_proxy vs tr*tr_inv", "cond_proxy", "<=", ((1, 2), (1, 1), (2, 1)), "tr * tr_inv"),
        ("2x2 schur vs tr", "schur", "<=", ((1, 4), (1, 2), (3, 4), (1, 1)), "tr"),
        ("2x2 off_abs^2 vs diag_min*diag_max", "off_abs^2", "<", ((1, 4), (1, 2), (3, 4), (1, 1), (5, 4)), "diag_min * diag_max"),
        ("2x2 inv_diag_sum vs tr_inv", "inv_diag_sum", "<=", ((1, 2), (3, 4), (1, 1), (3, 2)), "tr_inv"),
        ("2x2 tr_inv vs 2/diag_min", "tr_inv * diag_min", "<=", ((1, 1), (3, 2), (2, 1), (3, 1), (5, 1)), "1"),
        ("2x2 schur vs det/diag_min", "schur * diag_min", ">=", ((1, 2), (1, 1), (3, 2)), "det"),
    ]
    for label, lhs, op, ratios, rhs_base in a_sym2_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam_a, "sym2_pd", f"{label} ({num}/{den})", lhs, op, rhs)

    # A2: sym3_pd rational constant sweeps (Newton-Maclaurin, Hadamard, Fischer, Schur, power means)
    a_sym3_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
        ("3x3 tr^2 vs e2", "tr^2", ">=", ((2, 1), (5, 2), (3, 1), (7, 2), (4, 1), (5, 1), (6, 1)), "e2"),
        ("3x3 e2^2 vs tr*det", "e2^2", ">=", ((2, 1), (5, 2), (3, 1), (7, 2), (4, 1), (5, 1), (9, 2)), "tr * det"),
        ("3x3 tr^3 vs det", "tr^3", ">=", ((9, 1), (18, 1), (24, 1), (27, 1), (28, 1), (30, 1), (36, 1)), "det"),
        ("3x3 e2^3 vs det^2", "e2^3", ">=", ((9, 1), (24, 1), (27, 1), (28, 1), (32, 1)), "det^2"),
        ("3x3 frob2 vs tr^2 lower", "frob2", ">=", ((1, 4), (1, 3), (2, 5), (1, 2), (2, 3), (3, 4), (1, 1)), "tr^2"),
        ("3x3 frob2 vs tr^2 upper", "frob2", "<=", ((1, 2), (2, 3), (3, 4), (1, 1), (3, 2)), "tr^2"),
        ("3x3 frob2 vs e2", "frob2", ">=", ((1, 2), (1, 1), (3, 2), (2, 1), (5, 2), (3, 1)), "e2"),
        ("3x3 det vs diag_prod", "det", "<=", ((1, 2), (3, 4), (9, 10), (1, 1), (11, 10)), "diag_prod"),
        ("3x3 tr*tr_inv lower", "tr * tr_inv", ">=", ((3, 1), (6, 1), (8, 1), (9, 1), (10, 1), (12, 1)), "1"),
        ("3x3 schur_tr vs tr", "schur_tr", "<=", ((1, 2), (2, 3), (3, 4), (1, 1), (3, 2)), "tr"),
        ("3x3 schur1 vs diag_max", "schur1", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "diag_max"),
        ("3x3 schur1 vs diag_min", "schur1", "<=", ((1, 2), (1, 1), (3, 2), (2, 1)), "diag_min"),
        ("3x3 det vs diag_min*schur_det", "det", ">=", ((1, 2), (3, 4), (1, 1), (5, 4)), "diag_min * schur_det"),
        ("3x3 det vs diag_max*schur_det", "det", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "diag_max * schur_det"),
        ("3x3 tr3*tr vs frob2^2", "tr3 * tr", ">=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2), (2, 1)), "frob2^2"),
        ("3x3 tr3 vs tr^3 lower", "tr3", ">=", ((1, 12), (1, 9), (1, 8), (1, 6), (1, 4), (1, 3)), "tr^3"),
        ("3x3 tr3 vs tr^3 upper", "tr3", "<=", ((1, 2), (3, 4), (1, 1), (3, 2)), "tr^3"),
        ("3x3 tr3 vs det", "tr3", ">=", ((1, 1), (2, 1), (3, 1), (4, 1), (6, 1), (9, 1)), "det"),
        ("3x3 off_frob2 vs frob2", "off_frob2", "<=", ((1, 3), (1, 2), (2, 3), (3, 4), (1, 1)), "frob2"),
        ("3x3 gersh_max vs tr", "gersh_max", "<=", ((1, 2), (3, 4), (1, 1), (3, 2), (2, 1)), "tr"),
        ("3x3 schur_tr^2 vs schur_det", "schur_tr^2", ">=", ((2, 1), (3, 1), (4, 1), (5, 1), (6, 1)), "schur_det"),
        ("3x3 tr_inv*det vs e2", "tr_inv * det", "==", ((1, 1), (2, 1)), "e2"),
        ("3x3 frob2 + 2*e2 vs tr^2", "frob2 + 2 * e2", "==", ((1, 1), (2, 1)), "tr^2"),
    ]
    for label, lhs, op, ratios, rhs_base in a_sym3_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam_a, "sym3_pd", f"{label} ({num}/{den})", lhs, op, rhs)

    # A3: m_matrix_3x3 specific M-matrix / diagonally dominant sweeps
    a_mmat_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
        ("M-mat min_inv_entry >= c", "min_inv_entry", ">=", ((0, 1), (1, 100), (1, 10)), "1"),
        ("M-mat gersh_min vs row_margin_min", "gersh_min", "==", ((1, 1), (2, 1)), "row_margin_min"),
        ("M-mat row_margin_min*max_inv_entry", "row_margin_min * max_inv_entry", "<=", ((1, 2), (3, 4), (1, 1), (3, 2), (2, 1), (3, 1)), "1"),
        ("M-mat row_margin_min*tr_inv", "row_margin_min * tr_inv", "<=", ((1, 1), (2, 1), (5, 2), (3, 1), (7, 2), (4, 1)), "1"),
        ("M-mat det vs row_margin_min^3", "det", ">=", ((1, 2), (1, 1), (3, 2), (2, 1), (3, 1)), "row_margin_min^3"),
        ("M-mat tr vs row_margin_min", "tr", ">=", ((1, 1), (2, 1), (3, 1), (4, 1), (5, 1)), "row_margin_min"),
        ("M-mat e2 vs row_margin_min^2", "e2", ">=", ((1, 1), (2, 1), (3, 1), (4, 1), (6, 1)), "row_margin_min^2"),
        ("M-mat schur1 vs row_margin_min", "schur1", ">=", ((1, 2), (3, 4), (1, 1), (3, 2), (2, 1)), "row_margin_min"),
        ("M-mat schur_det vs row_margin_min^2", "schur_det", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "row_margin_min^2"),
        ("M-mat off_abs_sum vs tr", "off_abs_sum", "<", ((1, 2), (3, 4), (1, 1), (3, 2), (2, 1)), "tr"),
        ("M-mat det vs diag_prod", "det", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "diag_prod"),
        ("M-mat diag_min*max_inv_entry", "diag_min * max_inv_entry", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "1"),
        ("M-mat tr_inv vs 3/gersh_min", "tr_inv * gersh_min", "<=", ((2, 1), (5, 2), (3, 1), (4, 1)), "1"),
        ("M-mat tr_inv vs 3/diag_max", "tr_inv * diag_max", ">=", ((1, 1), (2, 1), (3, 1), (4, 1)), "1"),
        ("M-mat max_inv_entry*gersh_max", "max_inv_entry * gersh_max", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "1"),
        ("M-mat min_inv_entry*gersh_max", "min_inv_entry * gersh_max", "<=", ((1, 2), (1, 1), (3, 2)), "1"),
    ]
    for label, lhs, op, ratios, rhs_base in a_mmat_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam_a, "m_matrix_3x3", f"{label} ({num}/{den})", lhs, op, rhs)

    # A4: Kuramoto positive & indefinite 3-cycle sweeps
    a_kpos_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
        ("Kura+ lred_tr^2 vs lred_det", "lred_tr^2", ">=", ((2, 1), (3, 1), (4, 1), (9, 2), (5, 1), (6, 1)), "lred_det"),
        ("Kura+ lap_tr^2 vs lap_e2", "lap_tr^2", ">=", ((2, 1), (3, 1), (4, 1), (9, 2), (5, 1)), "lap_e2"),
        ("Kura+ w_sum^2 vs lred_det", "w_sum^2", ">=", ((2, 1), (5, 2), (3, 1), (7, 2), (4, 1), (5, 1)), "lred_det"),
        ("Kura+ lred_det vs w_min*w_sum", "lred_det", ">=", ((1, 2), (1, 1), (3, 2), (2, 1), (3, 1)), "w_min * w_sum"),
        ("Kura+ lred_det vs w_max*w_sum", "lred_det", "<=", ((1, 3), (1, 2), (2, 3), (3, 4), (1, 1)), "w_max * w_sum"),
        ("Kura+ lred_det^3 vs (w12*w23*w31)^2", "lred_det^3", ">=", ((9, 1), (18, 1), (27, 1), (28, 1), (36, 1)), "(w12 * w23 * w31)^2"),
        ("Kura+ kron_num vs kron_den*w_max", "kron_num", "<=", ((1, 1), (3, 2), (2, 1), (5, 2), (3, 1)), "kron_den * w_max"),
        ("Kura+ kron_num vs kron_den*w_min", "kron_num", ">=", ((1, 1), (3, 2), (2, 1), (5, 2), (3, 1)), "kron_den * w_min"),
        ("Kura+ kron_num vs lred_det", "kron_num", "==", ((1, 1), (2, 1)), "lred_det"),
        ("Kura+ lap_e2 vs lred_det", "lap_e2", "==", ((2, 1), (3, 1), (4, 1)), "lred_det"),
        ("Kura+ lred_tr vs w_sum", "lred_tr", ">=", ((1, 1), (3, 2), (2, 1)), "w_sum"),
        ("Kura+ lred_tr vs lap_tr", "lred_tr", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "lap_tr"),
        ("Kura+ w_sum vs 3*w_min", "w_sum", ">=", ((2, 1), (3, 1), (4, 1)), "w_min"),
        ("Kura+ w_sum vs 3*w_max", "w_sum", "<=", ((2, 1), (3, 1), (4, 1)), "w_max"),
        ("Kura+ m_matrix_flag", "m_matrix_flag", "==", ((1, 1), (0, 1)), "1"),
    ]
    for label, lhs, op, ratios, rhs_base in a_kpos_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam_a, "kuramoto_3cycle_pos", f"{label} ({num}/{den})", lhs, op, rhs)

    a_kind_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
        ("Kura± lap_tr^2 vs lap_e2", "lap_tr^2", ">=", ((2, 1), (3, 1), (4, 1), (9, 2), (5, 1)), "lap_e2"),
        ("Kura± w_sum^2 vs lred_det", "w_sum^2", ">=", ((2, 1), (3, 1), (7, 2), (4, 1)), "lred_det"),
        ("Kura± pos_count >= c", "pos_count", ">=", ((0, 1), (1, 1), (2, 1)), "1"),
        ("Kura± neg_count <= c", "neg_count", "<=", ((0, 1), (1, 1), (2, 1)), "1"),
        ("Kura± pos_count + neg_count <= c", "pos_count + neg_count", "<=", ((1, 1), (2, 1), (3, 1)), "1"),
        ("Kura± lred_det vs -w_max^2", "lred_det", ">=", ((-3, 1), (-2, 1), (-1, 1), (0, 1)), "w_max^2"),
        ("Kura± lred_det vs 3*w_max^2", "lred_det", "<=", ((1, 1), (2, 1), (3, 1), (4, 1)), "w_max^2"),
        ("Kura± lap_tr > 0", "lap_tr", ">", ((0, 1), (1, 1)), "1"),
        ("Kura± lred_tr vs w_sum", "lred_tr", ">=", ((0, 1), (1, 2), (1, 1), (3, 2)), "w_sum"),
        ("Kura± neg_count*lred_det <= 0", "neg_count * lred_det", "<=", ((-1, 1), (0, 1), (1, 1)), "1"),
        ("Kura± m_matrix_flag*neg_count == 0", "m_matrix_flag * neg_count", "==", ((0, 1), (1, 1)), "1"),
        ("Kura± w_max > 0", "w_max", ">", ((0, 1), (1, 1)), "1"),
        ("Kura± w_sum <= 3*w_max", "w_sum", "<=", ((2, 1), (3, 1), (4, 1)), "w_max"),
        ("Kura± w_min + 2*w_max > 0", "w_min + 2 * w_max", ">", ((0, 1), (1, 1)), "1"),
        ("Kura± kron_num == lred_det", "kron_num", "==", ((1, 1), (2, 1)), "lred_det"),
    ]
    for label, lhs, op, ratios, rhs_base in a_kind_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam_a, "kuramoto_3cycle_indef", f"{label} ({num}/{den})", lhs, op, rhs)

    # =========================================================================
    # FAMILY B: FWHT / 4-bit Quantization / Norm Concentration (~560 conj)
    # =========================================================================
    fam_b = "B_fwht_quant"
    for dom, n_val in (("fwht_h4", 4), ("fwht_h8", 8), ("fwht_h16", 16), ("fwht_h16_mc", 16)):
        b_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
            ("Parseval y_l2sq vs n*x_l2sq", "y_l2sq", "==", ((1, 1), (2, 1)), "n * x_l2sq"),
            ("CS x_l1^2 vs n*x_l2sq", "x_l1^2", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "n * x_l2sq"),
            ("CS y_l1^2 vs n*y_l2sq", "y_l1^2", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "n * y_l2sq"),
            ("Donoho-Stark nnz_prod vs n", "nnz_prod", ">=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2), (2, 1)), "n"),
            ("L1 uncertainty l1_prod_ratio vs n", "l1_prod_ratio", ">=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2), (2, 1)), "n"),
            ("Crest_x_sq lower", "crest_x_sq", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "1"),
            ("Crest_y_sq lower", "crest_y_sq", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "1"),
            ("Crest_x_sq upper vs n", "crest_x_sq", "<=", ((1, 2), (3, 4), (n_val - 1, n_val), (1, 1), (5, 4)), "n"),
            ("Crest_y_sq upper vs n", "crest_y_sq", "<=", ((1, 2), (3, 4), (n_val - 1, n_val), (1, 1), (5, 4)), "n"),
            ("Crest product lower", "crest_x_sq * crest_y_sq", ">=", ((1, 1), (2, 1), (4, 1), (n_val, 1)), "1"),
            ("Crest product upper", "crest_x_sq * crest_y_sq", "<=", ((n_val, 1), (2 * n_val, 1), (n_val * n_val // 2, 1), (n_val * n_val, 1)), "1"),
            ("Crest sum lower", "crest_x_sq + crest_y_sq", ">=", ((2, 1), (3, 1), (4, 1), (n_val, 1)), "1"),
            ("Crest sum upper", "crest_x_sq + crest_y_sq", "<=", ((n_val, 1), (n_val + 1, 1), (n_val + 2, 1), (2 * n_val, 1)), "1"),
            ("Kurt_x vs crest_x_sq upper", "kurt_x", "<=", ((1, 2), (3, 4), (1, 1), (3, 2)), "crest_x_sq"),
            ("Kurt_y vs crest_y_sq upper", "kurt_y", "<=", ((1, 2), (3, 4), (1, 1), (3, 2)), "crest_y_sq"),
            ("Kurt_x lower", "kurt_x", ">=", ((1, 1), (n_val, n_val - 1), (3, 2), (2, 1)), "1"),
            ("Kurt_y lower", "kurt_y", ">=", ((1, 1), (n_val, n_val - 1), (3, 2), (2, 1)), "1"),
            ("Kurt_x upper vs n", "kurt_x", "<=", ((1, 2), (3, 4), (n_val - 1, n_val), (1, 1)), "n"),
            ("Kurt_y upper vs n", "kurt_y", "<=", ((1, 2), (3, 4), (n_val - 1, n_val), (1, 1)), "n"),
            ("Hausdorff-Young y_linfsq vs x_l1^2", "y_linfsq", "<=", ((1, 2), (3, 4), (1, 1), (3, 2)), "x_l1^2"),
            ("Dual Hausdorff-Young x_linfsq*n^2 vs y_l1^2", "n^2 * x_linfsq", "<=", ((1, 2), (1, 1), (3, 2)), "y_l1^2"),
            ("L4 Parseval contrast y_l4 vs n^2*x_l4", "y_l4", "<=", ((1, 2), (1, 1), (2, 1), (n_val, 1)), "n^2 * x_l4"),
            ("L4 lower y_l4 vs n*x_l2sq^2", "y_l4", ">=", ((1, 2), (1, 1), (2, 1)), "n * x_l2sq^2"),
            ("DC+AC energy conservation", "dc_frac + ac_frac", "==", ((1, 1), (2, 1)), "1"),
            ("DC fraction vs crest_x_sq/n", "n * dc_frac", "<=", ((1, 2), (1, 1), (2, 1)), "crest_x_sq"),
            ("Q4 MSE x upper", "q4_rel_mse_x", "<=", ((1, 200), (1, 196), (1, 100), (1, 49), (1, 25), (1, 12), (1, 4)), "1"),
            ("Q4 MSE y upper", "q4_rel_mse_y", "<=", ((1, 200), (1, 196), (1, 100), (1, 49), (1, 25), (1, 12), (1, 4)), "1"),
            ("Q4 MSE x vs crest_x_sq", "196 * q4_rel_mse_x", "<=", ((1, 2), (1, 1), (2, 1), (4, 1)), "crest_x_sq"),
            ("Q4 MSE y vs crest_y_sq", "196 * q4_rel_mse_y", "<=", ((1, 2), (1, 1), (2, 1), (4, 1)), "crest_y_sq"),
            ("Q4 MSE x vs kurt_x", "196 * q4_rel_mse_x", "<=", ((1, 1), (2, 1), (4, 1)), "kurt_x"),
            ("Q4 MSE y vs kurt_y", "196 * q4_rel_mse_y", "<=", ((1, 1), (2, 1), (4, 1)), "kurt_y"),
            ("Q4 MSE y vs x ratio", "q4_rel_mse_y", "<=", ((1, 1), (2, 1), (4, 1), (10, 1)), "q4_rel_mse_x"),
        ]
        for label, lhs, op, ratios, rhs_base in b_sweeps:
            for num, den in ratios:
                rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
                add(fam_b, dom, f"{dom}: {label} ({num}/{den})", lhs, op, rhs)

    # Extra MC-H16 sharp structural identities & bounds
    add(fam_b, "fwht_h16_mc", "MC-H16 exact zero DC", "x_dc", "==", "0", "N0")
    add(fam_b, "fwht_h16_mc", "MC-H16 exact ac_frac == 1", "ac_frac", "==", "1", "N0")
    add(fam_b, "fwht_h16_mc", "MC-H16 sharp crest_x_sq <= 15", "crest_x_sq", "<=", "15", "N1")
    add(fam_b, "fwht_h16_mc", "MC-H16 sharp crest_x_sq <= 15/1 vs 29/2", "crest_x_sq", "<=", "29 / 2", "N1")
    add(fam_b, "fwht_h16_mc", "MC-H16 sharp x_nnz >= 2", "x_nnz", ">=", "2", "N0")
    add(fam_b, "fwht_h16_mc", "MC-H16 sharp x_nnz >= 3", "x_nnz", ">=", "3", "N1")
    add(fam_b, "fwht_h16_mc", "MC-H16 y_nnz <= 15", "y_nnz", "<=", "15", "N0")
    add(fam_b, "fwht_h16_mc", "MC-H16 sharp kurt_x <= 241/16", "16 * kurt_x", "<=", "241", "N1")
    add(fam_b, "fwht_h16_mc", "MC-H16 sharp kurt_x <= 15", "kurt_x", "<=", "15", "N1")
    add(fam_b, "fwht_h16_mc", "MC-H16 y_ac_l2sq == y_l2sq", "y_ac_l2sq", "==", "y_l2sq", "N0")
    add(fam_b, "fwht_h16_mc", "MC-H16 y_ac_linfsq == y_linfsq", "y_ac_linfsq", "==", "y_linfsq", "N0")

    # =========================================================================
    # FAMILY C: Number Theory & Additive Combinatorics (~560 conj)
    # =========================================================================
    fam_c = "C_number_theory"
    c_nat_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
        ("phi*sigma vs n^2 upper", "phi * sigma", "<=", ((1, 2), (3, 4), (9, 10), (1, 1), (11, 10), (3, 2)), "n^2"),
        ("phi*sigma vs n^2 lower", "phi * sigma", ">=", ((1, 4), (1, 3), (1, 2), (3, 5), (2, 3), (3, 4)), "n^2"),
        ("phi + sigma vs n lower", "phi + sigma", ">=", ((1, 1), (3, 2), (2, 1), (5, 2), (3, 1)), "n"),
        ("phi + sigma vs n upper", "phi + sigma", "<=", ((2, 1), (3, 1), (4, 1), (5, 1), (6, 1)), "n"),
        ("sigma vs n*tau", "sigma", "<=", ((1, 4), (1, 3), (1, 2), (2, 3), (3, 4), (1, 1)), "n * tau"),
        ("sigma vs n upper", "sigma", "<=", ((2, 1), (3, 1), (4, 1), (5, 1), (6, 1)), "n"),
        ("tau^2 vs n upper", "tau^2", "<=", ((1, 1), (2, 1), (3, 1), (4, 1), (8, 1), (16, 1), (32, 1), (64, 1)), "n"),
        ("tau vs n upper", "tau", "<=", ((1, 2), (3, 4), (1, 1), (3, 2), (2, 1)), "n"),
        ("phi vs n upper", "phi", "<=", ((1, 2), (3, 4), (9, 10), (1, 1)), "n"),
        ("phi vs n lower", "phi", ">=", ((1, 10), (1, 6), (1, 5), (1, 4), (1, 3), (1, 2)), "n"),
        ("phi*tau vs n", "phi * tau", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "n"),
        ("rad vs n upper", "rad", "<=", ((1, 2), (3, 4), (1, 1)), "n"),
        ("rad vs phi lower", "rad", ">=", ((1, 4), (1, 2), (1, 1), (2, 1)), "phi"),
        ("lpf*gpf vs n upper", "lpf * gpf", "<=", ((1, 2), (1, 1), (3, 2), (2, 1)), "n"),
        ("lpf*gpf vs n lower", "lpf * gpf", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "n"),
        ("lpf^2 vs n upper", "lpf^2", "<=", ((1, 2), (1, 1), (2, 1)), "n"),
        ("omega vs big_omega", "omega", "<=", ((1, 2), (3, 4), (1, 1)), "big_omega"),
        ("big_omega vs tau", "big_omega", "<=", ((1, 2), (3, 4), (1, 1), (3, 2), (2, 1)), "tau"),
        ("2^omega vs tau", "omega + 1", "<=", ((1, 2), (1, 1), (3, 2), (2, 1)), "tau"),
        ("mertens^2 vs n", "mertens^2", "<=", ((1, 10), (1, 5), (1, 4), (1, 3), (1, 2), (1, 1), (2, 1)), "n"),
        ("abs(mertens) vs n", "abs(mertens)", "<=", ((1, 100), (1, 50), (1, 20), (1, 10), (1, 5), (1, 2), (1, 1)), "n"),
        ("pi_n vs n upper", "pi_n", "<=", ((1, 5), (1, 4), (1, 3), (1, 2), (2, 3), (1, 1)), "n"),
        ("pi_n^2 vs n lower", "pi_n^2", ">=", ((1, 4), (1, 2), (1, 1), (2, 1)), "n"),
        ("totient_sum vs n^2 upper", "totient_sum", "<=", ((1, 4), (3, 10), (1, 3), (2, 5), (1, 2), (3, 5), (3, 4), (1, 1)), "n^2"),
        ("totient_sum vs n^2 lower", "totient_sum", ">=", ((1, 6), (1, 5), (1, 4), (3, 10), (1, 3), (2, 5)), "n^2"),
        ("Erdos-Straus 4*es_min_x vs n+c", "4 * es_min_x - n", "<=", ((3, 1), (4, 1), (8, 1), (12, 1), (20, 1), (40, 1), (100, 1)), "1"),
        ("Erdos-Straus es_min_x vs n upper", "es_min_x", "<=", ((1, 4), (1, 3), (1, 2), (2, 3), (3, 4), (1, 1)), "n"),
        ("Erdos-Straus 4*es_min_x > n", "4 * es_min_x", ">", ((1, 2), (1, 1), (5, 4)), "n"),
        ("is_sqfree*(n - rad) == 0", "is_sqfree * (n - rad)", "==", ((0, 1), (1, 1)), "1"),
        ("is_prime*(phi + 1 - n) == 0", "is_prime * (phi + 1 - n)", "==", ((0, 1), (1, 1)), "1"),
        ("is_prime*(sigma - n - 1) == 0", "is_prime * (sigma - n - 1)", "==", ((0, 1), (1, 1)), "1"),
        ("is_prime*(tau - 2) == 0", "is_prime * (tau - 2)", "==", ((0, 1), (1, 1)), "1"),
        ("mu^2 == is_sqfree", "mu^2", "==", ((1, 1), (2, 1)), "is_sqfree"),
        ("sigma - phi vs n lower", "sigma - phi", ">=", ((1, 4), (1, 2), (1, 1), (3, 2), (2, 1)), "n"),
    ]
    for label, lhs, op, ratios, rhs_base in c_nat_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam_c, "nat_ge_2", f"{label} ({num}/{den})", lhs, op, rhs)

    c_cop_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
        ("ABC c vs rad_abc", "c", "<=", ((1, 1), (2, 1), (3, 1), (5, 1), (10, 1), (15, 1), (20, 1), (25, 1), (50, 1)), "rad_abc"),
        ("ABC c vs rad_abc^2", "c", "<=", ((1, 10), (1, 4), (1, 2), (1, 1), (2, 1)), "rad_abc^2"),
        ("ABC c^2 vs rad_abc^3", "c^2", "<=", ((1, 4), (1, 2), (1, 1), (2, 1), (4, 1), (10, 1)), "rad_abc^3"),
        ("ABC c^3 vs rad_abc^5", "c^3", "<=", ((1, 2), (1, 1), (2, 1), (4, 1)), "rad_abc^5"),
        ("ABC c vs rad_abc^3", "c", "<=", ((1, 10), (1, 2), (1, 1)), "rad_abc^3"),
        ("Coprime phi_a+phi_b vs phi_c upper", "phi_a + phi_b", "<=", ((1, 1), (3, 2), (2, 1), (3, 1), (4, 1)), "phi_c"),
        ("Coprime phi_a+phi_b vs phi_c lower", "phi_a + phi_b", ">=", ((1, 4), (1, 3), (1, 2), (2, 3), (1, 1)), "phi_c"),
        ("Coprime sigma_c vs sigma_a+sigma_b", "sigma_c", "<=", ((1, 1), (3, 2), (2, 1), (3, 1), (4, 1)), "sigma_a + sigma_b"),
        ("Coprime sigma_c vs sigma_a+sigma_b lo", "sigma_c", ">=", ((1, 4), (1, 3), (1, 2), (2, 3), (1, 1)), "sigma_a + sigma_b"),
        ("Coprime tau_c vs tau_a*tau_b", "tau_c", "<=", ((1, 1), (2, 1), (4, 1), (8, 1), (16, 1)), "tau_a * tau_b"),
        ("Coprime tau_c vs tau_a+tau_b", "tau_c", "<=", ((1, 1), (2, 1), (4, 1), (8, 1)), "tau_a + tau_b"),
        ("Coprime rad_abc vs 2*c", "rad_abc", ">=", ((1, 25), (1, 20), (1, 10), (1, 2), (1, 1)), "c"),
        ("Coprime omega_abc >= c", "omega_abc", ">=", ((1, 1), (2, 1), (3, 1), (4, 1)), "1"),
        ("Coprime phi_c < c", "phi_c", "<", ((1, 1), (3, 4)), "c"),
        ("Coprime a + b == c", "a + b", "==", ((1, 1), (2, 1)), "c"),
        ("Coprime 2*a < c", "2 * a", "<", ((1, 1), (3, 2)), "c"),
        ("Coprime 2*b > c", "2 * b", ">", ((1, 1), (3, 2)), "c"),
        ("Coprime phi_a*phi_b vs phi_c*a", "phi_a * phi_b", "<=", ((1, 1), (2, 1), (4, 1)), "phi_c * a"),
    ]
    for label, lhs, op, ratios, rhs_base in c_cop_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam_c, "nat_pair_coprime", f"{label} ({num}/{den})", lhs, op, rhs)

    c_sid_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
        ("Sidon span vs k^2", "span", ">=", ((1, 4), (1, 3), (1, 2), (2, 3), (3, 4), (1, 1)), "k^2"),
        ("Sidon span vs k*(k-1)/2", "2 * span", ">=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2), (2, 1)), "k * (k - 1)"),
        ("Sidon span + 1 vs sumset_size", "span + 1", ">=", ((1, 2), (2, 3), (3, 4), (1, 1), (3, 2)), "sumset_size"),
        ("Sidon 2*span + 1 vs diffset_size", "2 * span + 1", ">=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2)), "diffset_size"),
        ("Sidon gap_max*(k-1) vs span", "gap_max * (k - 1)", ">=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2)), "span"),
        ("Sidon gap_min*(k-1) vs span", "gap_min * (k - 1)", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "span"),
        ("Sidon sum_elems vs k*span", "sum_elems", "<=", ((1, 2), (3, 4), (1, 1), (3, 2), (2, 1)), "k * span"),
        ("Sidon sum_elems vs k*(k-1)/2", "2 * sum_elems", ">=", ((1, 2), (1, 1), (3, 2), (2, 1), (3, 1)), "k * (k - 1)"),
        ("Sidon diffset_size vs sumset_size", "diffset_size", "<=", ((1, 1), (3, 2), (2, 1), (5, 2)), "sumset_size"),
        ("Sidon diffset_size vs 2*sumset_size", "diffset_size + 2 * k - 1", "==", ((2, 1), (3, 1)), "sumset_size"),
        ("Sidon gap_max vs gap_min", "gap_max", ">=", ((1, 1), (3, 2), (2, 1)), "gap_min"),
        ("Sidon gap_min >= c", "gap_min", ">=", ((1, 1), (2, 1), (3, 1)), "1"),
        ("Sidon span >= k - 1", "span", ">=", ((1, 1), (3, 2), (2, 1), (3, 1)), "k - 1"),
        ("Sidon 2*span >= (k-1)^2", "2 * span", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "(k - 1)^2"),
    ]
    for label, lhs, op, ratios, rhs_base in c_sid_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam_c, "sidon_set", f"{label} ({num}/{den})", lhs, op, rhs)

    # =========================================================================
    # FAMILY D: Binary F2 Linear & Quantum CSS Codes (~560 conj)
    # =========================================================================
    fam_d = "D_f2_coding"
    d_lin_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
        ("F2 Singleton k + d vs n + c", "k + d - n", "<=", ((-1, 1), (0, 1), (1, 1), (2, 1)), "1"),
        ("F2 Singleton k + 2*d vs n + c", "k + 2 * d - n", "<=", ((0, 1), (1, 1), (2, 1), (4, 1)), "1"),
        ("F2 Griesmer n vs griesmer_rhs", "n", ">=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2)), "griesmer_rhs"),
        ("F2 Hamming two_pow_m vs hamming_vol", "two_pow_m", ">=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2), (2, 1)), "hamming_vol"),
        ("F2 Plotkin 2*d vs n", "2 * d", "<=", ((1, 2), (1, 1), (3, 2), (2, 1)), "n"),
        ("F2 d vs w_row_min", "d", "<=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2)), "w_row_min"),
        ("F2 d vs w_row_max", "d", "<=", ((1, 2), (3, 4), (1, 1), (3, 2)), "w_row_max"),
        ("F2 d vs nz_cols", "d", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "nz_cols"),
        ("F2 d + d_dual vs n + c", "d + d_dual - n", "<=", ((0, 1), (1, 1), (2, 1), (3, 1), (4, 1)), "1"),
        ("F2 d*d_dual vs n^2", "d * d_dual", "<=", ((1, 4), (1, 3), (1, 2), (2, 3), (1, 1)), "n^2"),
        ("F2 k*d vs n^2", "k * d", "<=", ((1, 4), (1, 3), (1, 2), (2, 3), (1, 1)), "n^2"),
        ("F2 k + m == n", "k + m", "==", ((1, 1), (2, 1)), "n"),
        ("F2 d_dual vs k + c", "d_dual - k", "<=", ((0, 1), (1, 1), (2, 1)), "1"),
        ("F2 d_dual vs h_row_max", "d_dual", "<=", ((1, 2), (3, 4), (1, 1), (3, 2)), "h_row_max"),
        ("F2 nz_cols vs n", "nz_cols", "<=", ((1, 2), (3, 4), (1, 1)), "n"),
        ("F2 nz_cols vs k", "nz_cols", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "k"),
        ("F2 a_d >= c", "a_d", ">=", ((1, 1), (2, 1), (3, 1)), "1"),
        ("F2 sum_wt vs d*a_d", "sum_wt", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "d * a_d"),
        ("F2 w_row_min <= w_row_max", "w_row_min", "<=", ((1, 2), (1, 1), (3, 2)), "w_row_max"),
        ("F2 even_flag*(d - 2) >= 0", "even_flag * (d - 2)", ">=", ((-1, 1), (0, 1), (1, 1), (2, 1)), "1"),
        ("F2 self_orth_flag*(2*k - n) <= 0", "self_orth_flag * (2 * k - n)", "<=", ((-2, 1), (-1, 1), (0, 1), (1, 1)), "1"),
        ("F2 self_orth_flag <= even_flag", "self_orth_flag", "<=", ((1, 1), (0, 1)), "even_flag"),
        ("F2 2*sum_wt vs nz_cols*a_d", "2 * sum_wt", ">=", ((1, 1), (2, 1), (4, 1)), "nz_cols * a_d"),
        ("F2 d_dual + m vs n + c", "d_dual + m - n", "<=", ((0, 1), (1, 1), (2, 1)), "1"),
        ("F2 k + d vs nz_cols + c", "k + d - nz_cols", "<=", ((0, 1), (1, 1), (2, 1)), "1"),
        ("F2 d*(k + 1) vs n*k", "d * (k + 1)", "<=", ((1, 1), (3, 2), (2, 1), (3, 1)), "n * k"),
        ("F2 hamming_vol >= 1", "hamming_vol", ">=", ((1, 1), (2, 1), (n_val if False else 3, 1)), "1"),
        ("F2 w_row_max <= nz_cols", "w_row_max", "<=", ((1, 2), (3, 4), (1, 1)), "nz_cols"),
        ("F2 h_row_max <= n", "h_row_max", "<=", ((1, 2), (3, 4), (1, 1)), "n"),
        ("F2 d + m >= 2", "d + m", ">=", ((2, 1), (3, 1), (4, 1), (5, 1)), "1"),
    ]
    for label, lhs, op, ratios, rhs_base in d_lin_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam_d, "f2_linear_code", f"{label} ({num}/{den})", lhs, op, rhs)

    d_css_sweeps: List[Tuple[str, str, str, Sequence[Tuple[int, int]], str]] = [
        ("CSS Quantum Singleton k + 2*d - n", "k + 2 * d - n", "<=", ((0, 1), (1, 1), (2, 1), (3, 1), (4, 1)), "1"),
        ("CSS q_singleton_gap >= c", "q_singleton_gap", ">=", ((-1, 1), (0, 1), (1, 1), (2, 1)), "1"),
        ("CSS k + dx + dz - n", "k + dx + dz - n", "<=", ((0, 1), (1, 1), (2, 1), (3, 1), (4, 1)), "1"),
        ("CSS rx + rz + k == n", "rx + rz + k", "==", ((1, 1), (2, 1)), "n"),
        ("CSS d == min(dx, dz)", "d", "==", ((1, 1), (2, 1)), "min(dx, dz)"),
        ("CSS d <= dx", "d", "<=", ((1, 2), (1, 1), (3, 2)), "dx"),
        ("CSS d <= dz", "d", "<=", ((1, 2), (1, 1), (3, 2)), "dz"),
        ("CSS dx + dz vs n", "dx + dz", "<=", ((1, 2), (3, 4), (1, 1), (5, 4), (3, 2), (2, 1)), "n"),
        ("CSS dx*dz vs n^2", "dx * dz", "<=", ((1, 4), (1, 3), (1, 2), (2, 3), (1, 1)), "n^2"),
        ("CSS k*d^2 vs n^2", "k * d^2", "<=", ((1, 4), (1, 2), (3, 4), (1, 1), (3, 2), (2, 1)), "n^2"),
        ("CSS k_d2_over_n upper", "k_d2_over_n", "<=", ((1, 1), (2, 1), (3, 1), (4, 1), (6, 1), (8, 1), (12, 1)), "1"),
        ("CSS d vs w_max", "d", "<=", ((1, 2), (3, 4), (1, 1), (3, 2), (2, 1)), "w_max"),
        ("CSS d vs dx_stab_min", "d", "<=", ((1, 2), (1, 1), (3, 2), (2, 1), (3, 1)), "dx_stab_min"),
        ("CSS (1 - degen_flag)*d vs dx_stab_min", "(1 - degen_flag) * d", "<=", ((1, 2), (1, 1), (3, 2)), "dx_stab_min"),
        ("CSS wx <= n", "wx", "<=", ((1, 2), (3, 4), (1, 1)), "n"),
        ("CSS wz <= n", "wz", "<=", ((1, 2), (3, 4), (1, 1)), "n"),
        ("CSS w_max == max(wx, wz)", "w_max", "==", ((1, 1), (2, 1)), "max(wx, wz)"),
        ("CSS girth >= c", "girth", ">=", ((0, 1), (2, 1), (4, 1), (6, 1)), "1"),
        ("CSS girth <= 2*n", "girth", "<=", ((1, 2), (1, 1), (2, 1), (4, 1)), "n"),
        ("CSS dx <= n - rx", "dx", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "n - rx"),
        ("CSS dz <= n - rz", "dz", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "n - rz"),
        ("CSS k + dx <= n - rz + c", "k + dx - (n - rz)", "<=", ((0, 1), (1, 1), (2, 1)), "1"),
        ("CSS k + dz <= n - rx + c", "k + dz - (n - rx)", "<=", ((0, 1), (1, 1), (2, 1)), "1"),
        ("CSS dx <= rz + 1", "dx", "<=", ((1, 1), (3, 2), (2, 1)), "rz + 1"),
        ("CSS dz <= rx + 1", "dz", "<=", ((1, 1), (3, 2), (2, 1)), "rx + 1"),
        ("CSS k <= n - 2", "k", "<=", ((1, 1), (2, 1)), "n - 2"),
        ("CSS rx + rz >= 2", "rx + rz", ">=", ((2, 1), (3, 1), (4, 1)), "1"),
        ("CSS d*w_max vs n", "d * w_max", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "n"),
        ("CSS d*(rx + rz) vs n", "d * (rx + rz)", ">=", ((1, 2), (1, 1), (3, 2), (2, 1)), "n"),
        ("CSS 2*d <= n", "2 * d", "<=", ((1, 2), (1, 1), (3, 2), (2, 1)), "n"),
        ("CSS k*d vs n", "k * d", "<=", ((1, 2), (3, 4), (1, 1), (3, 2), (2, 1)), "n"),
        ("CSS dx_stab_min <= wx", "dx_stab_min", "<=", ((1, 2), (1, 1), (3, 2)), "wx"),
        ("CSS degen_flag <= 1", "degen_flag", "<=", ((0, 1), (1, 1)), "1"),
        ("CSS (rx + rz)*d vs n*k", "(rx + rz) * d", ">=", ((1, 2), (1, 1), (2, 1)), "n * k"),
    ]
    for label, lhs, op, ratios, rhs_base in d_css_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam_d, "f2_css_code", f"{label} ({num}/{den})", lhs, op, rhs)

    # Extra cross-atom nonlinear & rational combination sweeps to ensure >= 2,100 distinct conjectures
    extra_sweeps: List[Tuple[str, str, str, str, str, Sequence[Tuple[int, int]], str]] = [
        # Family A nonlinear Schur/spectrum tradeoffs
        (fam_a, "sym2_pd", "2x2 tr_inv*det == tr", "tr_inv * det", "==", ((1, 1), (2, 1)), "tr"),
        (fam_a, "sym2_pd", "2x2 frob2 - 2*det vs disc", "frob2 - 2 * det", "==", ((1, 1), (2, 1)), "disc"),
        (fam_a, "sym2_pd", "2x2 gersh_min + gersh_max vs tr", "gersh_min + gersh_max", "==", ((1, 1), (2, 1)), "tr"),
        (fam_a, "sym2_pd", "2x2 schur*tr vs det", "schur * tr", ">=", ((1, 1), (3, 2), (2, 1), (5, 2), (3, 1)), "det"),
        (fam_a, "sym2_pd", "2x2 cond_proxy >= 4", "cond_proxy", ">=", ((2, 1), (3, 1), (4, 1), (5, 1), (6, 1)), "1"),
        (fam_a, "sym2_pd", "2x2 (diag_max - diag_min)^2 vs disc", "(diag_max - diag_min)^2", "<=", ((1, 2), (1, 1), (3, 2)), "disc"),
        (fam_a, "sym2_pd", "2x2 4*off_abs^2 vs disc", "4 * off_abs^2", "<=", ((1, 2), (1, 1), (3, 2)), "disc"),
        (fam_a, "sym3_pd", "3x3 schur1*schur_det vs det", "schur1 * schur_det", "<=", ((1, 2), (1, 1), (3, 2), (2, 1)), "det"),
        (fam_a, "sym3_pd", "3x3 e2*tr_inv vs tr^2", "e2 * tr_inv", ">=", ((1, 3), (1, 2), (1, 1), (2, 1), (3, 1)), "tr"),
        (fam_a, "sym3_pd", "3x3 diag_min*tr_inv vs 3", "diag_min * tr_inv", ">=", ((1, 2), (1, 1), (2, 1), (3, 1)), "1"),
        (fam_a, "sym3_pd", "3x3 diag_max*tr_inv vs 3", "diag_max * tr_inv", ">=", ((1, 1), (2, 1), (3, 1), (4, 1)), "1"),
        (fam_a, "sym3_pd", "3x3 off_frob2 vs tr^2", "off_frob2", "<=", ((1, 4), (1, 3), (1, 2), (2, 3), (3, 4)), "tr^2"),
        (fam_a, "sym3_pd", "3x3 diag_min^3 vs det", "diag_min^3", "<=", ((1, 2), (1, 1), (2, 1)), "det"),
        (fam_a, "sym3_pd", "3x3 diag_max^3 vs det", "diag_max^3", ">=", ((1, 2), (1, 1), (2, 1), (3, 1)), "det"),
        (fam_a, "sym3_pd", "3x3 gersh_max^3 vs det", "gersh_max^3", ">=", ((1, 2), (1, 1), (2, 1)), "det"),
        (fam_a, "m_matrix_3x3", "M-mat min_inv_entry <= max_inv_entry", "min_inv_entry", "<=", ((1, 2), (1, 1), (2, 1)), "max_inv_entry"),
        (fam_a, "m_matrix_3x3", "M-mat max_inv_entry <= tr_inv", "max_inv_entry", "<=", ((1, 3), (1, 2), (2, 3), (1, 1)), "tr_inv"),
        (fam_a, "m_matrix_3x3", "M-mat 3*min_inv_entry <= tr_inv", "3 * min_inv_entry", "<=", ((1, 2), (1, 1), (3, 2)), "tr_inv"),
        (fam_a, "m_matrix_3x3", "M-mat det vs diag_min*e2", "det", "<=", ((1, 3), (1, 2), (2, 3), (1, 1)), "diag_min * e2"),
        (fam_a, "m_matrix_3x3", "M-mat off_abs_sum^2 vs off_frob2", "off_abs_sum^2", "<=", ((1, 1), (2, 1), (3, 1), (4, 1), (6, 1), (8, 1)), "off_frob2"),
        (fam_a, "kuramoto_3cycle_pos", "Kura+ w12*w23*w31 vs (w_sum/3)^3", "27 * w12 * w23 * w31", "<=", ((1, 2), (3, 4), (1, 1), (5, 4)), "w_sum^3"),
        (fam_a, "kuramoto_3cycle_pos", "Kura+ lred_det vs w_max^2", "lred_det", "<=", ((1, 1), (2, 1), (3, 1), (4, 1)), "w_max^2"),
        (fam_a, "kuramoto_3cycle_pos", "Kura+ lred_det vs w_min^2", "lred_det", ">=", ((1, 1), (2, 1), (3, 1), (4, 1)), "w_min^2"),
        (fam_a, "kuramoto_3cycle_pos", "Kura+ kron_den vs w_sum", "kron_den", "<=", ((1, 2), (3, 4), (1, 1)), "w_sum"),
        (fam_a, "kuramoto_3cycle_indef", "Kura± lred_tr <= 2*w_sum", "lred_tr", "<=", ((1, 1), (3, 2), (2, 1)), "w_sum"),
        (fam_a, "kuramoto_3cycle_indef", "Kura± abs(w_min) vs w_max", "abs(w_min)", "<=", ((1, 1), (3, 2), (2, 1), (3, 1)), "w_max"),

        # Family B cross-domain tradeoffs
        (fam_b, "fwht_h4", "H4 x_l4 vs x_l2sq^2 lower", "n * x_l4", ">=", ((1, 2), (3, 4), (1, 1), (5, 4)), "x_l2sq^2"),
        (fam_b, "fwht_h8", "H8 x_l4 vs x_l2sq^2 lower", "n * x_l4", ">=", ((1, 2), (3, 4), (1, 1), (5, 4)), "x_l2sq^2"),
        (fam_b, "fwht_h16", "H16 x_l4 vs x_l2sq^2 lower", "n * x_l4", ">=", ((1, 2), (3, 4), (1, 1), (5, 4)), "x_l2sq^2"),
        (fam_b, "fwht_h16_mc", "MC-H16 x_l4 vs x_l2sq^2 lower", "n * x_l4", ">=", ((1, 2), (1, 1), (16, 15), (5, 4)), "x_l2sq^2"),
        (fam_b, "fwht_h4", "H4 x_l4 vs x_l2sq^2 upper", "x_l4", "<=", ((1, 2), (3, 4), (1, 1)), "x_l2sq^2"),
        (fam_b, "fwht_h8", "H8 x_l4 vs x_l2sq^2 upper", "x_l4", "<=", ((1, 2), (3, 4), (1, 1)), "x_l2sq^2"),
        (fam_b, "fwht_h16", "H16 x_l4 vs x_l2sq^2 upper", "x_l4", "<=", ((1, 2), (3, 4), (1, 1)), "x_l2sq^2"),
        (fam_b, "fwht_h16_mc", "MC-H16 x_l4 vs x_l2sq^2 upper", "x_l4", "<=", ((1, 2), (3, 4), (1, 1)), "x_l2sq^2"),
        (fam_b, "fwht_h8", "H8 x_l1 vs x_linf*x_nnz", "x_l1", "<=", ((1, 2), (3, 4), (1, 1)), "x_linf * x_nnz"),
        (fam_b, "fwht_h16", "H16 x_l1 vs x_linf*x_nnz", "x_l1", "<=", ((1, 2), (3, 4), (1, 1)), "x_linf * x_nnz"),
        (fam_b, "fwht_h16", "H16 y_l1 vs y_linf*y_nnz", "y_l1", "<=", ((1, 2), (3, 4), (1, 1)), "y_linf * y_nnz"),
        (fam_b, "fwht_h16_mc", "MC-H16 x_l2sq vs x_linfsq*x_nnz", "x_l2sq", "<=", ((1, 2), (3, 4), (1, 1)), "x_linfsq * x_nnz"),
        (fam_b, "fwht_h16", "H16 y_ac_linfsq <= y_linfsq", "y_ac_linfsq", "<=", ((1, 2), (3, 4), (1, 1)), "y_linfsq"),
        (fam_b, "fwht_h16", "H16 y_ac_l2sq + x_dcsq == y_l2sq", "y_ac_l2sq + x_dcsq", "==", ((1, 1), (2, 1)), "y_l2sq"),
        (fam_b, "fwht_h4", "H4 kurt_x*kurt_y lower", "kurt_x * kurt_y", ">=", ((1, 1), (2, 1), (3, 1), (4, 1)), "1"),
        (fam_b, "fwht_h8", "H8 kurt_x*kurt_y lower", "kurt_x * kurt_y", ">=", ((1, 1), (2, 1), (4, 1), (8, 1)), "1"),
        (fam_b, "fwht_h16", "H16 kurt_x*kurt_y lower", "kurt_x * kurt_y", ">=", ((1, 1), (2, 1), (4, 1), (8, 1), (16, 1)), "1"),
        (fam_b, "fwht_h16_mc", "MC-H16 kurt_x*kurt_y lower", "kurt_x * kurt_y", ">=", ((1, 1), (2, 1), (4, 1), (8, 1)), "1"),

        # Family C cross-atom arithmetic bounds
        (fam_c, "nat_ge_2", "sigma*phi vs n^2 - 1", "phi * sigma", "<=", ((1, 1), (2, 1)), "n^2 - 1"),
        (fam_c, "nat_ge_2", "sigma vs n + phi", "sigma", ">=", ((1, 2), (1, 1), (3, 2)), "n + phi"),
        (fam_c, "nat_ge_2", "rad*tau vs sigma", "rad * tau", ">=", ((1, 2), (1, 1), (2, 1)), "sigma"),
        (fam_c, "nat_ge_2", "gpf <= n", "gpf", "<=", ((1, 2), (3, 4), (1, 1)), "n"),
        (fam_c, "nat_ge_2", "lpf <= gpf", "lpf", "<=", ((1, 2), (1, 1)), "gpf"),
        (fam_c, "nat_ge_2", "phi <= n - 1", "phi", "<=", ((1, 2), (1, 1)), "n - 1"),
        (fam_c, "nat_ge_2", "sigma >= n + 1", "sigma", ">=", ((1, 1), (3, 2), (2, 1)), "n + 1"),
        (fam_c, "nat_ge_2", "tau >= 2", "tau", ">=", ((2, 1), (3, 1), (4, 1)), "1"),
        (fam_c, "nat_ge_2", "omega >= 1", "omega", ">=", ((1, 1), (2, 1)), "1"),
        (fam_c, "nat_ge_2", "big_omega >= 1", "big_omega", ">=", ((1, 1), (2, 1)), "1"),
        (fam_c, "nat_ge_2", "totient_sum >= phi", "totient_sum", ">=", ((1, 1), (2, 1), (3, 1)), "phi"),
        (fam_c, "nat_ge_2", "rad >= lpf", "rad", ">=", ((1, 1), (2, 1)), "lpf"),
        (fam_c, "nat_ge_2", "rad >= gpf", "rad", ">=", ((1, 1), (2, 1)), "gpf"),
        (fam_c, "nat_ge_2", "pi_n >= 1", "pi_n", ">=", ((1, 1), (2, 1)), "1"),
        (fam_c, "nat_ge_2", "es_min_x >= 1", "es_min_x", ">=", ((1, 1), (2, 1)), "1"),
        (fam_c, "nat_pair_coprime", "Coprime sigma_a*sigma_b vs sigma_c", "sigma_a * sigma_b", ">=", ((1, 2), (1, 1), (2, 1), (3, 1)), "sigma_c"),
        (fam_c, "nat_pair_coprime", "Coprime phi_a + phi_b < c", "phi_a + phi_b", "<", ((1, 1), (3, 4)), "c"),
        (fam_c, "nat_pair_coprime", "Coprime rad_abc <= a*b*c", "rad_abc", "<=", ((1, 4), (1, 2), (1, 1)), "a * b * c"),
        (fam_c, "nat_pair_coprime", "Coprime tau_a + tau_b + tau_c >= 5", "tau_a + tau_b + tau_c", ">=", ((4, 1), (5, 1), (6, 1), (8, 1)), "1"),
        (fam_c, "sidon_set", "Sidon sumset_size == k*(k+1)/2", "2 * sumset_size", "==", ((1, 1), (2, 1)), "k * (k + 1)"),
        (fam_c, "sidon_set", "Sidon diffset_size == k*(k-1)+1", "diffset_size - 1", "==", ((1, 1), (2, 1)), "k * (k - 1)"),
        (fam_c, "sidon_set", "Sidon span >= gap_max", "span", ">=", ((1, 1), (2, 1), (3, 1)), "gap_max"),
        (fam_c, "sidon_set", "Sidon sum_elems >= span", "sum_elems", ">=", ((1, 1), (2, 1), (3, 1)), "span"),

        # Family D extra sharp F2 & CSS bounds
        (fam_d, "f2_linear_code", "F2 d >= 1", "d", ">=", ((1, 1), (2, 1), (3, 1)), "1"),
        (fam_d, "f2_linear_code", "F2 d_dual >= 1", "d_dual", ">=", ((1, 1), (2, 1), (3, 1)), "1"),
        (fam_d, "f2_linear_code", "F2 m >= 1", "m", ">=", ((1, 1), (2, 1)), "1"),
        (fam_d, "f2_linear_code", "F2 k >= 1", "k", ">=", ((1, 1), (2, 1)), "1"),
        (fam_d, "f2_linear_code", "F2 two_pow_m >= m + 1", "two_pow_m", ">=", ((1, 1), (2, 1)), "m + 1"),
        (fam_d, "f2_linear_code", "F2 griesmer_rhs >= d", "griesmer_rhs", ">=", ((1, 1), (3, 2), (2, 1)), "d"),
        (fam_d, "f2_linear_code", "F2 griesmer_rhs >= k + d - 1", "griesmer_rhs", ">=", ((1, 2), (1, 1), (3, 2)), "k + d - 1"),
        (fam_d, "f2_linear_code", "F2 d <= m + 1", "d", "<=", ((1, 2), (1, 1), (3, 2)), "m + 1"),
        (fam_d, "f2_linear_code", "F2 a_d <= 2^k - 1 proxy", "a_d * d", "<=", ((1, 2), (1, 1), (2, 1)), "sum_wt"),
        (fam_d, "f2_css_code", "CSS d >= 1", "d", ">=", ((1, 1), (2, 1), (3, 1)), "1"),
        (fam_d, "f2_css_code", "CSS dx >= 1", "dx", ">=", ((1, 1), (2, 1)), "1"),
        (fam_d, "f2_css_code", "CSS dz >= 1", "dz", ">=", ((1, 1), (2, 1)), "1"),
        (fam_d, "f2_css_code", "CSS k >= 1", "k", ">=", ((1, 1), (2, 1)), "1"),
        (fam_d, "f2_css_code", "CSS rx >= 1", "rx", ">=", ((1, 1), (2, 1)), "1"),
        (fam_d, "f2_css_code", "CSS rz >= 1", "rz", ">=", ((1, 1), (2, 1)), "1"),
        (fam_d, "f2_css_code", "CSS dx_stab_min >= 1", "dx_stab_min", ">=", ((1, 1), (2, 1), (3, 1)), "1"),
        (fam_d, "f2_css_code", "CSS wx >= 1", "wx", ">=", ((1, 1), (2, 1), (4, 1)), "1"),
        (fam_d, "f2_css_code", "CSS wz >= 1", "wz", ">=", ((1, 1), (2, 1), (4, 1)), "1"),
        (fam_d, "f2_css_code", "CSS k_d2_over_n*n == k*d^2", "k_d2_over_n * n", "==", ((1, 1), (2, 1)), "k * d^2"),
        (fam_d, "f2_css_code", "CSS q_singleton_gap == n + 2 - k - 2*d", "q_singleton_gap + k + 2 * d", "==", ((1, 1), (2, 1)), "n + 2"),
    ]
    for fam, dom, label, lhs, op, ratios, rhs_base in extra_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam, dom, f"{label} ({num}/{den})", lhs, op, rhs)

    # Fine-grained rational threshold sweeps across 4 families (high-resolution phase diagrams!)
    fine_sweeps: List[Tuple[str, str, str, str, str, Sequence[Tuple[int, int]], str]] = [
        # Family A: 400 fine rational thresholds
        (fam_a, "sym2_pd", "2x2 tr^2/det fine", "tr^2", ">=", [(k, 10) for k in range(30, 61)], "det"),
        (fam_a, "sym2_pd", "2x2 frob2/tr^2 fine", "frob2", ">=", [(k, 20) for k in range(6, 21)], "tr^2"),
        (fam_a, "sym2_pd", "2x2 schur*tr/det fine", "schur * tr", ">=", [(k, 10) for k in range(10, 31)], "det"),
        (fam_a, "sym3_pd", "3x3 tr^2/e2 fine", "tr^2", ">=", [(k, 10) for k in range(20, 45)], "e2"),
        (fam_a, "sym3_pd", "3x3 e2^2/(tr*det) fine", "e2^2", ">=", [(k, 10) for k in range(20, 45)], "tr * det"),
        (fam_a, "sym3_pd", "3x3 tr^3/det fine", "tr^3", ">=", [(k, 1) for k in range(18, 36)], "det"),
        (fam_a, "sym3_pd", "3x3 frob2/tr^2 fine", "frob2", ">=", [(k, 30) for k in range(6, 21)], "tr^2"),
        (fam_a, "m_matrix_3x3", "M-mat row_margin_min*tr_inv fine", "row_margin_min * tr_inv", "<=", [(k, 10) for k in range(15, 41)], "1"),
        (fam_a, "m_matrix_3x3", "M-mat det/diag_prod fine", "det", "<=", [(k, 20) for k in range(10, 26)], "diag_prod"),
        (fam_a, "kuramoto_3cycle_pos", "Kura+ lred_tr^2/lred_det fine", "lred_tr^2", ">=", [(k, 10) for k in range(30, 55)], "lred_det"),
        (fam_a, "kuramoto_3cycle_pos", "Kura+ w_sum^2/lred_det fine", "w_sum^2", ">=", [(k, 10) for k in range(20, 45)], "lred_det"),
        (fam_a, "kuramoto_3cycle_indef", "Kura± lap_tr^2/lap_e2 fine", "lap_tr^2", ">=", [(k, 10) for k in range(30, 50)], "lap_e2"),

        # Family B: fine FWHT crest, kurtosis, and 4-bit MSE sweeps
        (fam_b, "fwht_h4", "H4 crest_x_sq*crest_y_sq fine", "crest_x_sq * crest_y_sq", ">=", [(k, 4) for k in range(3, 21)], "1"),
        (fam_b, "fwht_h8", "H8 crest_x_sq*crest_y_sq fine", "crest_x_sq * crest_y_sq", ">=", [(k, 4) for k in range(3, 25)], "1"),
        (fam_b, "fwht_h16", "H16 crest_x_sq*crest_y_sq fine", "crest_x_sq * crest_y_sq", ">=", [(k, 2) for k in range(2, 26)], "1"),
        (fam_b, "fwht_h16_mc", "MC-H16 crest_x_sq upper fine", "crest_x_sq", "<=", [(k, 2) for k in range(20, 35)], "1"),
        (fam_b, "fwht_h16_mc", "MC-H16 crest_y_sq upper fine", "crest_y_sq", "<=", [(k, 2) for k in range(20, 35)], "1"),
        (fam_b, "fwht_h16_mc", "MC-H16 kurt_x upper fine", "kurt_x", "<=", [(k, 2) for k in range(20, 35)], "1"),
        (fam_b, "fwht_h4", "H4 196*q4_rel_mse_x/crest_x_sq fine", "196 * q4_rel_mse_x", "<=", [(k, 4) for k in range(1, 21)], "crest_x_sq"),
        (fam_b, "fwht_h8", "H8 196*q4_rel_mse_y/crest_y_sq fine", "196 * q4_rel_mse_y", "<=", [(k, 4) for k in range(1, 21)], "crest_y_sq"),
        (fam_b, "fwht_h16", "H16 196*q4_rel_mse_y/crest_y_sq fine", "196 * q4_rel_mse_y", "<=", [(k, 4) for k in range(1, 21)], "crest_y_sq"),
        (fam_b, "fwht_h16_mc", "MC-H16 196*q4_rel_mse_y/crest_y_sq fine", "196 * q4_rel_mse_y", "<=", [(k, 4) for k in range(1, 21)], "crest_y_sq"),
        (fam_b, "fwht_h16", "H16 l1_prod_ratio/n fine", "l1_prod_ratio", ">=", [(k, 10) for k in range(5, 25)], "n"),
        (fam_b, "fwht_h16_mc", "MC-H16 l1_prod_ratio/n fine", "l1_prod_ratio", ">=", [(k, 10) for k in range(5, 25)], "n"),

        # Family C: fine number-theory & combinatorics sweeps
        (fam_c, "nat_ge_2", "totient_sum/n^2 upper fine", "totient_sum", "<=", [(k, 100) for k in range(25, 56)], "n^2"),
        (fam_c, "nat_ge_2", "totient_sum/n^2 lower fine", "totient_sum", ">=", [(k, 100) for k in range(18, 42)], "n^2"),
        (fam_c, "nat_ge_2", "mertens^2/n upper fine", "mertens^2", "<=", [(k, 20) for k in range(1, 26)], "n"),
        (fam_c, "nat_ge_2", "phi*sigma/n^2 lower fine", "phi * sigma", ">=", [(k, 20) for k in range(5, 21)], "n^2"),
        (fam_c, "nat_ge_2", "4*es_min_x - n upper fine", "4 * es_min_x - n", "<=", [(k, 1) for k in range(2, 36)], "1"),
        (fam_c, "nat_ge_2", "tau^2/n upper fine", "tau^2", "<=", [(k, 1) for k in range(1, 30)], "n"),
        (fam_c, "nat_ge_2", "sigma/n upper fine", "sigma", "<=", [(k, 5) for k in range(8, 30)], "n"),
        (fam_c, "nat_pair_coprime", "ABC c/rad_abc fine", "c", "<=", [(k, 1) for k in range(1, 30)], "rad_abc"),
        (fam_c, "nat_pair_coprime", "ABC c^2/rad_abc^3 fine", "c^2", "<=", [(k, 10) for k in range(1, 25)], "rad_abc^3"),
        (fam_c, "sidon_set", "Sidon 2*span/(k*(k-1)) fine", "2 * span", ">=", [(k, 10) for k in range(5, 25)], "k * (k - 1)"),
        (fam_c, "sidon_set", "Sidon span/k^2 fine", "span", ">=", [(k, 20) for k in range(4, 24)], "k^2"),

        # Family D: fine F2 linear & CSS coding sweeps
        (fam_d, "f2_linear_code", "F2 n/griesmer_rhs fine", "n", ">=", [(k, 20) for k in range(12, 30)], "griesmer_rhs"),
        (fam_d, "f2_linear_code", "F2 two_pow_m/hamming_vol fine", "two_pow_m", ">=", [(k, 20) for k in range(12, 32)], "hamming_vol"),
        (fam_d, "f2_linear_code", "F2 d*d_dual/n^2 fine", "d * d_dual", "<=", [(k, 20) for k in range(4, 24)], "n^2"),
        (fam_d, "f2_linear_code", "F2 k*d/n^2 fine", "k * d", "<=", [(k, 20) for k in range(3, 23)], "n^2"),
        (fam_d, "f2_linear_code", "F2 (d + d_dual)/n fine", "d + d_dual", "<=", [(k, 10) for k in range(8, 25)], "n"),
        (fam_d, "f2_linear_code", "F2 (k + d)/n fine", "k + d", "<=", [(k, 10) for k in range(8, 25)], "n"),
        (fam_d, "f2_css_code", "CSS k_d2_over_n upper fine", "k_d2_over_n", "<=", [(k, 4) for k in range(2, 36)], "1"),
        (fam_d, "f2_css_code", "CSS k*d^2/n^2 fine", "k * d^2", "<=", [(k, 20) for k in range(4, 28)], "n^2"),
        (fam_d, "f2_css_code", "CSS dx*dz/n^2 fine", "dx * dz", "<=", [(k, 20) for k in range(4, 26)], "n^2"),
        (fam_d, "f2_css_code", "CSS (dx + dz)/n fine", "dx + dz", "<=", [(k, 10) for k in range(8, 25)], "n"),
        (fam_d, "f2_css_code", "CSS (k + 2*d)/n fine", "k + 2 * d", "<=", [(k, 10) for k in range(8, 25)], "n"),
        (fam_d, "f2_css_code", "CSS d/w_max fine", "d", "<=", [(k, 10) for k in range(5, 25)], "w_max"),
        (fam_d, "f2_css_code", "CSS d/dx_stab_min fine", "d", "<=", [(k, 10) for k in range(5, 25)], "dx_stab_min"),
    ]
    for fam, dom, label, lhs, op, ratios, rhs_base in fine_sweeps:
        for num, den in ratios:
            rhs = _rat_const(num, den) if rhs_base == "1" else _rat_mul_expr(num, den, rhs_base)
            add(fam, dom, f"{label} ({num}/{den})", lhs, op, rhs)

    return out


def generate_full_corpus(
    external_llm_path: Optional[Path] = None,
    out_jsonl: Optional[Path] = None,
) -> List[Dict[str, object]]:
    """Assemble and validate the full corpus (external LLM + symbolic + 50 traps)."""
    corpus: List[Dict[str, object]] = []
    seen_non_trap = set()

    # 1. Load validated external LLM conjectures first (keep their original IDs & confidences)
    if external_llm_path is not None and external_llm_path.exists():
        ext_data = json.loads(external_llm_path.read_text(encoding="utf-8"))
        _require(isinstance(ext_data, list), "BAD_EXT_JSON", "external_llm_conjectures.json must be a list")
        for item in ext_data:
            pf.validate_conjecture_spec(item)
            key = (str(item["domain"]), str(item["lhs_expr"]), str(item["op"]), str(item["rhs_expr"]))
            if key not in seen_non_trap:
                seen_non_trap.add(key)
                corpus.append(item)

    # 2. Append 50 planted false-claim sanity traps (always kept intact with trap_001..trap_050 IDs)
    traps = _build_planted_traps()
    trap_keys = {(str(t["domain"]), str(t["lhs_expr"]), str(t["op"]), str(t["rhs_expr"])) for t in traps}
    corpus.extend(traps)

    # 3. Append grammar-guided symbolic conjectures (deduplicated against traps & external LLM)
    symbolic = _build_symbolic_conjectures()
    for item in symbolic:
        key = (str(item["domain"]), str(item["lhs_expr"]), str(item["op"]), str(item["rhs_expr"]))
        if key not in seen_non_trap and key not in trap_keys:
            seen_non_trap.add(key)
            corpus.append(item)

    _require(len(corpus) >= 2000, "CORPUS_TOO_SMALL", f"Expected >= 2,000 conjectures, got {len(corpus)}")

    if out_jsonl is not None:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        with out_jsonl.open("w", encoding="utf-8") as fh:
            for spec in corpus:
                fh.write(json.dumps(spec, sort_keys=True) + "\n")
    return corpus


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate typed conjecture corpus for The Popper Machine.")
    parser.add_argument(
        "--external-llm",
        type=Path,
        default=_HERE / "corpus" / "external_llm_conjectures.json",
        help="Path to anonymized validated external-LLM conjectures JSON.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=_HERE / "corpus" / "conjectures_corpus.jsonl",
        help="Output JSONL path for full conjecture corpus.",
    )
    args = parser.parse_args(argv)
    corpus = generate_full_corpus(args.external_llm, args.out)
    by_src: Dict[str, int] = {}
    by_fam: Dict[str, int] = {}
    for c in corpus:
        src = str(c.get("source", "unknown"))
        fam = str(c["family"])
        by_src[src] = by_src.get(src, 0) + 1
        by_fam[fam] = by_fam.get(fam, 0) + 1
    print(json.dumps({
        "status": "CORPUS_GENERATED_OK",
        "total": len(corpus),
        "by_source": by_src,
        "by_family": by_fam,
        "out": str(args.out),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
