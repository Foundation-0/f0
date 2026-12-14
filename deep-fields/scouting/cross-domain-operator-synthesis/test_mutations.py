#!/usr/bin/env python3
"""Mutation suite for verify_operators.py (20 non-tautological mutants).

Every mutant injects a concrete mathematical perturbation (sign flip, exponent
shift, boundary collapse, commuting vs non-commuting swap, repeated root,
rounding-boundary change, or inertia tuple-order swap) into the real check
functions in verify_operators.py and verifies that ValueError is raised.

Runs identically under python3 -I -B, python3 -I -O -B, and python3 -I -B -W error
with zero bare assert statements.
"""

from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import sys


def _load_oracle():
    oracle_path = Path(__file__).resolve().parent / "verify_operators.py"
    spec = importlib.util.spec_from_file_location("verify_operators", oracle_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load verify_operators.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_mutations():
    vo = _load_oracle()

    # First verify the unmutated baseline passes cleanly.
    baseline = vo.run_all()
    if baseline.get("status") != "VERIFIED" or baseline.get("anchors_passed") != 8:
        raise ValueError("unmutated baseline oracle did not verify all 8 anchors")

    mutants = [
        ("M01_G1_schur_plus_sign", lambda: vo.check_g1(schur_sign=1)),
        ("M02_G1_double_resolvent_power_1", lambda: vo.check_g1(double_resolvent_power=1)),
        ("M03_G1_commuting_eigenvector_as_mixed", lambda: vo.check_g1(noncommuting_v=(Fraction(1), Fraction(0)))),
        ("M04_G2_triangular_per_eq_det", lambda: vo.check_g2(witness_matrix=[[1, 1, 1], [0, 1, 1], [0, 0, 1]])),
        ("M05_G2_rule150_support_off_by_one", lambda: vo.check_g2(expected_f2_support=(0, 16, 48))),
        ("M06_G2_css_noncommuting_B", lambda: vo.check_g2(css_b=[[1, 0], [1, 1]])),
        ("M07_G3_A_ne_D_as_zero_lift", lambda: vo.check_g3(d_equal_diag=(1, 2, 3, 5))),
        ("M08_G3_grouped_ratio_missing_sqrt", lambda: vo.check_g3(expected_grouped_ratio=Fraction(4))),
        ("M09_G4_biruni_nz_no_sign_flip", lambda: vo.check_g4(expected_nz_flip_sign=1)),
        ("M10_G4_elliptic_c_as_hyperbolic", lambda: vo.check_g4(hyperbolic_c=Fraction(3, 5))),
        ("M11_G4_krawczyk_wide_box_no_contraction", lambda: vo.check_g4(krawczyk_1d_box=(Fraction(1), Fraction(5, 2)))),
        ("M12_G4_sturm_repeated_triple_root", lambda: vo.check_g4(sturm_poly=(-8, 12, -6, 1))),
        ("M13_G5_leech_m10_bad_denominator", lambda: vo.check_g5(m10_override=Fraction(3, 53240))),
        ("M14_G5_covering_gap_collapsed_to_2", lambda: vo.check_g5(t_cov_sq_upper=Fraction(2))),
        ("M15_G6_fl_recurrence_plus_sign", lambda: vo.check_g6(fl_sign=1)),
        ("M16_G6_crossover_tie_at_3d", lambda: vo.check_g6(crossover_n_lam_d3=9)),
        ("M17_G7_walsh8_wrong_exponent_3d_minus_4", lambda: vo.check_g7(walsh8_exponent_fn=lambda d: -(3 * d - 4))),
        (
            "M18_G7_bin64_drop_tie_breaker",
            lambda: vo.check_g7(bin64_h_override=Fraction(1) + Fraction(1, 1 << 25) + Fraction(1, 1 << 52)),
        ),
        ("M19_G8_stiffness_D_perturbed", lambda: vo.check_g8(d_block_override=[[4, 1], [1, 6]])),
        ("M20_G8_inertia_tuple_order_swapped", lambda: vo.check_g8(expected_psd_rank1_inertia=(1, 1, 0))),
    ]

    killed = []
    survived = []
    for name, fn in mutants:
        try:
            fn()
        except ValueError as exc:
            killed.append({"mutant": name, "killed": True, "reason": str(exc)})
        else:
            survived.append(name)

    if survived:
        raise ValueError(f"mutants survived: {', '.join(survived)}")

    return {
        "status": "ALL_MUTANTS_KILLED",
        "mutants_killed": len(killed),
        "mutants_total": len(mutants),
        "details": killed,
    }


def main():
    report = run_mutations()
    sys.stdout.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
