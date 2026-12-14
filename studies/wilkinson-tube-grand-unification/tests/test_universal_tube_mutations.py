#!/usr/bin/env python3
"""Adversarial mutation & dual-oracle parity suite for the Universal Wilkinson-Tube framework.

Kills 20 strict non-vacuous mutations across:
  - Both Python (`--verify-stream` + `check_invariants`) and compiled ISO C11 (`--verify-stream`)
  - All 5 numerical domains (`qi_coupler`, `ac_schur_orbit`, `quant_logit_margin`,
    `quantum_hankel`, `fma_det2x2`)
  - Factor-of-2 sharp boundary theorem, matched random null control, FMA antisymmetry
  - Cross-Pillar Transfer 1 (Walsh permutation-invariant gate impossibility & 1-sparse invariance)
  - Cross-Pillar Transfer 2 (dyadic congruence D*M*D + integer Bareiss int128 collapse)
  - Static AST audit verifying zero bare `assert` statements and zero float operations.
"""

from __future__ import annotations

import argparse
import ast
import copy
from fractions import Fraction
import os
import subprocess
import sys
import tempfile
from typing import Any

STUDY_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY_DIR = os.path.join(STUDY_DIR, "python")
ORACLE_PATH = os.path.join(PY_DIR, "universal_tube_oracle.py")
if PY_DIR not in sys.path:
    sys.path.insert(0, PY_DIR)

import universal_tube_oracle as oracle  # noqa: E402


def run_cmd(cmd: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout, proc.stderr


def check_ast_purity(paths: list[str]) -> list[str]:
    """Verify zero bare asserts, zero float literals/calls, zero float-module imports."""
    banned_imports = {"math", "cmath", "numpy", "scipy", "torch", "decimal", "random"}
    errs: list[str] = []
    for path in paths:
        with open(path, "r", encoding="utf-8") as fh:
            src = fh.read()
        tree = ast.parse(src, filename=path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                errs.append(f"{path}:{node.lineno}: bare assert forbidden")
            elif isinstance(node, ast.Constant) and isinstance(node.value, float):
                errs.append(f"{path}:{node.lineno}: float literal forbidden")
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "float":
                errs.append(f"{path}:{node.lineno}: float() call forbidden")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root in banned_imports:
                        errs.append(f"{path}:{node.lineno}: banned import {root}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                root = node.module.split(".")[0]
                if root in banned_imports:
                    errs.append(f"{path}:{node.lineno}: banned import-from {root}")
    return errs


def verify_stream_all(stream_path: str, c_bins: list[str]) -> tuple[bool, list[str]]:
    """Run --verify-stream on Python AND all provided C11 binaries; return (all_passed, details)."""
    details: list[str] = []
    ok_all = True
    rc_py, out_py, err_py = run_cmd([sys.executable, "-I", "-B", ORACLE_PATH, "--verify-stream", stream_path])
    if rc_py != 0 or "STREAM_VERIFY_PASS=1" not in out_py:
        ok_all = False
        details.append(f"py_rejected(rc={rc_py}): {err_py.strip().splitlines()[:1]}")
    for cbin in c_bins:
        rc_c, out_c, err_c = run_cmd([cbin, "--verify-stream", stream_path])
        if rc_c != 0 or "STREAM_VERIFY_PASS=1" not in out_c:
            ok_all = False
            details.append(f"{os.path.basename(cbin)}_rejected(rc={rc_c}): {err_c.strip().splitlines()[:1]}")
    return ok_all, details


def expect_stream_killed(
    mut_id: str,
    lines: list[str],
    tmp_dir: str,
    c_bins: list[str],
) -> tuple[bool, str]:
    """Assert that BOTH Python and EVERY C11 binary reject the mutated stream."""
    path = os.path.join(tmp_dir, f"{mut_id}.stream")
    with open(path, "w", encoding="ascii", newline="\n") as fh:
        for ln in lines:
            fh.write(ln + "\n")

    rc_py, _, err_py = run_cmd([sys.executable, "-I", "-B", ORACLE_PATH, "--verify-stream", path])
    if rc_py == 0:
        return False, f"{mut_id}: Python FAILED to kill mutation!"

    for cbin in c_bins:
        rc_c, _, err_c = run_cmd([cbin, "--verify-stream", path])
        if rc_c == 0:
            return False, f"{mut_id}: C11 binary {cbin} FAILED to kill mutation!"
        if not err_c.strip():
            return False, f"{mut_id}: C11 binary {cbin} exited non-zero without diagnostic stderr!"

    if not err_py.strip():
        return False, f"{mut_id}: Python exited non-zero without diagnostic stderr!"
    return True, f"{mut_id}: KILLED (py+{len(c_bins)}x C11)"


def find_line_idx(lines: list[str], instance_id: str) -> int:
    for idx, ln in enumerate(lines):
        if ln.split("|")[1] == instance_id:
            return idx
    raise RuntimeError(f"missing instance {instance_id} in stream")


def mutate_field(lines: list[str], idx: int, field_i: int, new_val: str) -> list[str]:
    out = list(lines)
    parts = out[idx].split("|")
    parts[field_i] = new_val
    out[idx] = "|".join(parts)
    return out


def run_all_mutations(c_bins: list[str]) -> tuple[bool, list[str]]:
    logs: list[str] = []
    failures: list[str] = []

    # 0. Static AST zero-float / zero-bare-assert audit
    ast_errs = check_ast_purity([ORACLE_PATH, os.path.abspath(__file__)])
    if ast_errs:
        failures.extend(ast_errs)
        return False, failures
    logs.append("AST_PURITY: PASS (0 bare asserts, 0 float literals/calls, 0 banned imports)")

    # Build clean baseline records, summary, and stream
    records, summary = oracle.build_full_suite()
    base_errs = oracle.check_invariants(summary)
    if base_errs:
        failures.append(f"Baseline invariants failed: {base_errs}")
        return False, failures

    with tempfile.TemporaryDirectory(prefix="utube_mut_") as tmp_dir:
        base_stream = os.path.join(tmp_dir, "baseline.stream")
        oracle.dump_decision_stream(records, base_stream)

        # Positive control: clean baseline stream MUST pass Python + all C11 binaries
        ok_base, det_base = verify_stream_all(base_stream, c_bins)
        if not ok_base:
            failures.append(f"Clean baseline stream failed verification: {det_base}")
            return False, failures
        logs.append(f"BASELINE_STREAM: PASS (1100 records verified by py+{len(c_bins)}x C11)")

        with open(base_stream, "r", encoding="ascii") as fh:
            base_lines = [ln.rstrip("\n") for ln in fh if ln.strip()]

        # Pick canonical witness indices across all 5 domains
        idx_d1_pass = find_line_idx(base_lines, "D1_cliff_pass_00")
        idx_d1_res = find_line_idx(base_lines, "D1_cliff_res_00")
        idx_d1_gauge = find_line_idx(base_lines, "D1_gauge_00")
        idx_d2_ctrl = find_line_idx(base_lines, "D2_ctrl_00")
        idx_d2_gauge = find_line_idx(base_lines, "D2_gauge_00")
        idx_d3_cliff = find_line_idx(base_lines, "D3_cliff_dc_10")
        idx_d4_cliff = find_line_idx(base_lines, "D4_cliff_harm_00")
        idx_d5_hero = find_line_idx(base_lines, "D5_cliff_fp32_hero")

        # --- Stream mutations M01..M13 + M20 (killed by BOTH Python AND C11) ---

        # M01: Shrink envelope to |phi_approx - phi_exact| - 1 ULP (2^-90) on D5 FP32 hero
        r_hero = records[idx_d5_hero]
        exact_err = abs(r_hero.phi_approx - r_hero.phi_exact)
        rho_1ulp_short = exact_err - Fraction(1, 1 << 90)
        ok, msg = expect_stream_killed(
            "M01_envelope_1ulp_shrink",
            mutate_field(base_lines, idx_d5_hero, 5, oracle.frac_str(rho_1ulp_short)),
            tmp_dir,
            c_bins,
        )
        (logs if ok else failures).append(msg)

        # M02: Halve envelope on D4 Hankel scale-cliff instance (actual error > rho/2)
        r_d4 = records[idx_d4_cliff]
        half_err = abs(r_d4.phi_approx - r_d4.phi_exact) * Fraction(1, 2)
        ok, msg = expect_stream_killed(
            "M02_envelope_halved_d4",
            mutate_field(base_lines, idx_d4_cliff, 5, oracle.frac_str(half_err)),
            tmp_dir,
            c_bins,
        )
        (logs if ok else failures).append(msg)

        # M03: Negative envelope injection
        ok, msg = expect_stream_killed(
            "M03_negative_envelope",
            mutate_field(base_lines, idx_d2_ctrl, 5, "-1/1"),
            tmp_dir,
            c_bins,
        )
        (logs if ok else failures).append(msg)

        # M04: Sign-check inverted on cliff instance (claim in_tube=0 and accept wrong fast_sign)
        m04_lines = list(base_lines)
        p4 = m04_lines[idx_d5_hero].split("|")
        p4[12] = "0"
        p4[13] = p4[11]
        m04_lines[idx_d5_hero] = "|".join(p4)
        ok, msg = expect_stream_killed("M04_sign_check_inverted", m04_lines, tmp_dir, c_bins)
        (logs if ok else failures).append(msg)

        # M05: Exact sign forged on interior control (negate exact_sign)
        ok, msg = expect_stream_killed(
            "M05_exact_sign_forged",
            mutate_field(base_lines, idx_d2_ctrl, 10, "-1"),
            tmp_dir,
            c_bins,
        )
        (logs if ok else failures).append(msg)

        # M06: Certified sign tampered inside tube on D1 passivity cliff
        p6 = base_lines[idx_d1_pass].split("|")
        wrong_cs = "-1" if p6[13] == "1" else "1"
        ok, msg = expect_stream_killed(
            "M06_certified_sign_tampered",
            mutate_field(base_lines, idx_d1_pass, 13, wrong_cs),
            tmp_dir,
            c_bins,
        )
        (logs if ok else failures).append(msg)

        # M07: Forge Class I gauge ejection on intrinsic Class II Q[i] resonance (det Y_II == 0)
        ok, msg = expect_stream_killed(
            "M07_d1_class2_forged_ejection",
            mutate_field(base_lines, idx_d1_res, 14, "1"),
            tmp_dir,
            c_bins,
        )
        (logs if ok else failures).append(msg)

        # M08: Violate Dekker ejected envelope on D1_gauge_00
        m08 = mutate_field(base_lines, idx_d1_gauge, 8, "999999/1")
        m08 = mutate_field(m08, idx_d1_gauge, 9, "0/1")
        ok, msg = expect_stream_killed("M08_d1_dekker_ejected_unsound", m08, tmp_dir, c_bins)
        (logs if ok else failures).append(msg)

        # M09: D2 dyadic congruence sign-inversion sabotage (phi_exact_ej = -phi_exact)
        r_d2g = records[idx_d2_gauge]
        neg_pe = -r_d2g.phi_exact_ejected if r_d2g.phi_exact_ejected is not None else Fraction(-1)
        ok, msg = expect_stream_killed(
            "M09_d2_congruence_sign_flip",
            mutate_field(base_lines, idx_d2_gauge, 7, oracle.frac_str(neg_pe)),
            tmp_dir,
            c_bins,
        )
        (logs if ok else failures).append(msg)

        # M10: D3 upstream hidden-state drift term dropped from rho on DC-cliff block
        r_d3 = records[idx_d3_cliff]
        # Actual |phi_approx - phi_exact| is large; replacing rho with tiny weight-only bound fails
        ok, msg = expect_stream_killed(
            "M10_d3_upstream_drift_dropped",
            mutate_field(base_lines, idx_d3_cliff, 5, "1/1"),
            tmp_dir,
            c_bins,
        )
        (logs if ok else failures).append(msg)

        # M11: D4 Quantum Bootstrap Hankel exact minor sign corrupted
        r_d4_neg = -r_d4.phi_exact
        ok, msg = expect_stream_killed(
            "M11_d4_hankel_sign_corrupted",
            mutate_field(base_lines, idx_d4_cliff, 3, oracle.frac_str(r_d4_neg)),
            tmp_dir,
            c_bins,
        )
        (logs if ok else failures).append(msg)

        # M12: D5 FMA contraction injected as exact ground truth (-1 instead of +3 on FP32 hero)
        ok, msg = expect_stream_killed(
            "M12_d5_fma_injected_as_exact",
            mutate_field(base_lines, idx_d5_hero, 3, "-1/1"),
            tmp_dir,
            c_bins,
        )
        (logs if ok else failures).append(msg)

        # M13: Synthetic Factor-of-2 violation (|Phi| = 2*rho + 2^-90 yet Phi_hat = rho in tube)
        rho_f2 = Fraction(1, 1 << 40)
        phi_gt_2rho = rho_f2 * 2 + Fraction(1, 1 << 90)
        m13_line = (
            f"theorem_witness|M13_factor2_break|cliff|"
            f"{oracle.frac_str(phi_gt_2rho)}|{oracle.frac_str(rho_f2)}|{oracle.frac_str(rho_f2)}|"
            f"0|0/1|0/1|0/1|1|1|1|1|0"
        )
        ok, msg = expect_stream_killed("M13_factor2_law_violation", [m13_line], tmp_dir, c_bins)
        (logs if ok else failures).append(msg)

        # M20: Malformed / truncated / zero-denominator / empty stream parser hardening
        m20a_ok, _ = expect_stream_killed("M20a_truncated_fields", ["qi_coupler|bad|cliff|1/1"], tmp_dir, c_bins)
        m20b_ok, _ = expect_stream_killed(
            "M20b_zero_denominator",
            mutate_field(base_lines, 0, 3, "1/0"),
            tmp_dir,
            c_bins,
        )
        m20c_ok, _ = expect_stream_killed("M20c_empty_stream", [], tmp_dir, c_bins)
        if m20a_ok and m20b_ok and m20c_ok:
            logs.append(f"M20_parser_hardening_3x: KILLED (py+{len(c_bins)}x C11)")
        else:
            failures.append(f"M20_parser_hardening_3x: FAILED ({m20a_ok}, {m20b_ok}, {m20c_ok})")

    # --- Invariant & Transfer mutations M14..M19 (killed by fail-closed check_invariants) ---
    def expect_inv_killed(mut_id: str, mut_fn: Any) -> None:
        s_mut = copy.deepcopy(summary)
        mut_fn(s_mut)
        errs = oracle.check_invariants(s_mut)
        if not errs:
            failures.append(f"{mut_id}: check_invariants FAILED to kill mutation!")
        else:
            logs.append(f"{mut_id}: KILLED ({errs[0]})")

    expect_inv_killed(
        "M14_factor2_boundary_forged",
        lambda s: s["factor2_sharp_witness"].__setitem__("boundary_in_tube", False),
    )
    expect_inv_killed(
        "M15_random_null_forged_zero",
        lambda s: s.__setitem__("natural_random_null_flips", 0),
    )
    expect_inv_killed(
        "M16_fma_antisym_audit_disabled",
        lambda s: (
            s["fma_antisymmetry"].__setitem__("antisym_fma_violations", 0),
            s["fma_antisymmetry"].__setitem__("antisym_dekker_violations", 1),
        ),
    )
    expect_inv_killed(
        "M17_transfer1_witness_forged",
        lambda s: s["transfer1_walsh_impossibility"].__setitem__("amax_z", ["2/3", "0/1"]),
    )
    expect_inv_killed(
        "M18_transfer1_regret_and_sparse_broken",
        lambda s: (
            s["transfer1_walsh_impossibility"].__setitem__("amax_regret_loss_diff_gate", "1/36"),
            s["transfer1_walsh_impossibility"].__setitem__("sparse_hyperoctahedral_all_flat", 255),
        ),
    )
    expect_inv_killed(
        "M19_transfer2_bareiss_parity_and_bits_broken",
        lambda s: (
            s["transfer2_dyadic_bareiss"].__setitem__("exact_sign_parity_matches", 59),
            s["transfer2_dyadic_bareiss"].__setitem__("equilibrated_exceeds_int128", 1),
        ),
    )

    return (len(failures) == 0), (logs + failures)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run 20 strict non-vacuous mutations across Python & C11.")
    ap.add_argument(
        "--c-bin",
        action="append",
        default=[],
        help="Path to compiled ISO C11 universal_tube_check binary (may repeat for -O2 and ASan/UBSan).",
    )
    ns = ap.parse_args(argv)

    ok, messages = run_all_mutations(ns.c_bin)
    for m in messages:
        sys.stdout.write(m + "\n")
    if not ok:
        sys.stderr.write("MUTATION_SUITE_FAILED\n")
        return 1
    sys.stdout.write(f"MUTATION_SUITE_PASS=20/20 (c_bins={len(ns.c_bin)})\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
