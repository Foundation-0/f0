#!/usr/bin/env python3
"""The Popper Machine — End-to-End Dual-Engine Adjudication & Proof-Queue Runner.

Executes zero-float mathematical falsification across 4 orthogonal families
(14 exact domains) using two zero-shared-code engines:
  1. Python exact arbitrary-precision fractions.Fraction / int AST evaluator
  2. ISO C11 overflow-checked __int128 rational AST evaluator (compiled with
     -O2 -Wall -Wextra -Werror AND verified under -fsanitize=address,undefined)

Every falsified conjecture emits a minimal independently recheckable witness
verified by BOTH Python AND C11. Every surviving conjecture passes a per-domain
deep adversarial stress battery (>= 5,000 targeted boundary/extremal/cliff
inputs + >= 1,000 seeded random inputs on its own domain, plus exhaustive
N = 2..100,000 integer scan in C11 for nat_ge_2), and is exported to a
structured Lean 4.36.0 proof-obligation queue with honest N0/N1 novelty tags.

Zero eval(), zero floats in mathematical verdicts, zero bare assert statements.
"""

from __future__ import annotations

import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from typing import Dict, List, Optional, Tuple

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import nebius_batch_adapter as nba
import popper_falsifier as pf


def _require(cond: bool, code: str, msg: str) -> None:
    if not cond:
        raise pf.PopperError(f"[{code}] {msg}")


def compile_c11_binaries(work_dir: Path) -> Tuple[Path, Path]:
    """Compile C11 falsifier with strict -Werror (-O2 and ASan/UBSan)."""
    src = _HERE / "src" / "popper_falsifier.c"
    _require(src.exists(), "MISSING_C_SRC", f"Missing C11 source: {src}")
    bin_o2 = work_dir / "popper_falsifier_o2"
    bin_asan = work_dir / "popper_falsifier_asan"
    cmd_o2 = [
        "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
        str(src), "-o", str(bin_o2),
    ]
    cmd_asan = [
        "gcc", "-std=c11", "-O1", "-g", "-Wall", "-Wextra", "-Werror",
        "-fsanitize=address,undefined", str(src), "-o", str(bin_asan),
    ]
    for label, cmd in (("C11_O2_BUILD", cmd_o2), ("C11_ASAN_BUILD", cmd_asan)):
        res = subprocess.run(cmd, capture_output=True, text=True)
        _require(
            res.returncode == 0,
            label,
            f"Build failed rc={res.returncode}: {res.stderr.strip()}",
        )
    return bin_o2, bin_asan


def _parse_c11_scan_stdout(stdout: str) -> Dict[str, int]:
    m = re.search(
        r"C11_SCAN_OK total=(\d+) falsified=(\d+) survived=(\d+) overflow=(\d+) evals=(\d+) elapsed_ms=(\d+)",
        stdout,
    )
    _require(m is not None, "C11_SCAN_PARSE", f"Unexpected C11 output: {stdout!r}")
    return {
        "total": int(m.group(1)),
        "falsified": int(m.group(2)),
        "survived": int(m.group(3)),
        "overflow": int(m.group(4)),
        "evals": int(m.group(5)),
        "elapsed_ms": int(m.group(6)),
    }


def _lean_ident(raw_id: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", raw_id)
    if not cleaned or cleaned[0].isdigit():
        cleaned = "c_" + cleaned
    return f"popper_obligation_{cleaned}"


def _lean_domain_binders(domain: str) -> str:
    binders = {
        "sym2_pd": "(a b d : Rat) (ha : 0 < a) (hd : 0 < d) (hdet : 0 < a * d - b * b)",
        "sym3_pd": "(M : Sym3Rat) (hpd : IsPosDef3 M)",
        "m_matrix_3x3": "(M : Sym3Rat) (hmmat : IsStrictlyDiagDomMMatrix3 M)",
        "kuramoto_3cycle_pos": "(w12 w23 w31 : Rat) (hpos : 0 < w12 ∧ 0 < w23 ∧ 0 < w31)",
        "kuramoto_3cycle_indef": "(w12 w23 w31 : Rat) (hsum : 0 < w12 + w23 + w31)",
        "fwht_h4": "(x : Fin 4 -> Int) (hnz : ∃ i, x i ≠ 0)",
        "fwht_h8": "(x : Fin 8 -> Int) (hnz : ∃ i, x i ≠ 0)",
        "fwht_h16": "(x : Fin 16 -> Int) (hnz : ∃ i, x i ≠ 0)",
        "fwht_h16_mc": "(x : Fin 16 -> Int) (hnz : ∃ i, x i ≠ 0) (hmc : sumVec x = 0)",
        "nat_ge_2": "(n : Nat) (hn : 2 ≤ n)",
        "nat_pair_coprime": "(a b : Nat) (h1 : 1 ≤ a) (hab : a < b) (hcop : Nat.Coprime a b)",
        "sidon_set": "(A : List Nat) (hsidon : IsSidonSet A)",
        "f2_linear_code": "(C : F2LinearCode) (hvalid : C.k ≥ 1 ∧ C.k < C.n)",
        "f2_css_code": "(Q : F2CssCode) (hcomm : CommutesCSS Q.hx Q.hz ∧ Q.k ≥ 1)",
    }
    return binders.get(domain, "(x : DomainObj)")


def _lean_op(op: str) -> str:
    return {"<=": "≤", ">=": "≥", "<": "<", ">": ">", "==": "="}[op]


def _classify_survivors_and_sharp_brackets(
    corpus: List[Dict[str, object]],
    verdicts: Dict[str, Dict[str, object]],
) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    """Identify Pareto-sharp threshold brackets from constant sweeps and assign honest N0/N1 tags."""
    # Group grammar_symbolic sweeps by (domain, base_label_without_ratio)
    sweep_pat = re.compile(r"^(.*)\s+\((-?\d+)/(\d+)\)$")
    sweep_groups: Dict[Tuple[str, str, str], List[Tuple[Fraction, str, str]]] = {}
    for c in corpus:
        if c.get("source") != "grammar_symbolic":
            continue
        cid = str(c["id"])
        title = str(c["title"])
        m = sweep_pat.match(title)
        if not m:
            continue
        base = m.group(1)
        val = Fraction(int(m.group(2)), int(m.group(3)))
        key = (str(c["domain"]), base, str(c["op"]))
        sweep_groups.setdefault(key, []).append((val, cid, str(verdicts[cid]["status"])))

    # A sweep survivor is Pareto-sharp if it is the tightest surviving constant
    # adjacent to a FALSIFIED constant in the same sweep!
    sharp_ids = set()
    brackets: List[Dict[str, object]] = []
    for (dom, base, op), rows in sorted(sweep_groups.items()):
        rows.sort(key=lambda t: t[0])
        statuses = {r[2] for r in rows}
        if "SURVIVED" not in statuses or "FALSIFIED" not in statuses:
            continue
        if op in (">=", ">"):
            # Larger constant is tighter: find max SURVIVED and min FALSIFIED above it
            surv = [r for r in rows if r[2] == "SURVIVED"]
            fals = [r for r in rows if r[2] == "FALSIFIED"]
            tightest = max(surv, key=lambda r: r[0])
            above_fals = [r for r in fals if r[0] > tightest[0]]
            if above_fals:
                nearest_kill = min(above_fals, key=lambda r: r[0])
                sharp_ids.add(tightest[1])
                brackets.append({
                    "domain": dom,
                    "family": pf.DOMAIN_TO_FAMILY[dom],
                    "sweep": base,
                    "op": op,
                    "tightest_survivor_id": tightest[1],
                    "tightest_survivor_const": pf.frac_to_str(tightest[0]),
                    "nearest_falsified_id": nearest_kill[1],
                    "nearest_falsified_const": pf.frac_to_str(nearest_kill[0]),
                    "falsified_witness_raw": verdicts[nearest_kill[1]]["witness_raw"],
                })
        elif op in ("<=", "<"):
            # Smaller constant is tighter: find min SURVIVED and max FALSIFIED below it
            surv = [r for r in rows if r[2] == "SURVIVED"]
            fals = [r for r in rows if r[2] == "FALSIFIED"]
            tightest = min(surv, key=lambda r: r[0])
            below_fals = [r for r in fals if r[0] < tightest[0]]
            if below_fals:
                nearest_kill = max(below_fals, key=lambda r: r[0])
                sharp_ids.add(tightest[1])
                brackets.append({
                    "domain": dom,
                    "family": pf.DOMAIN_TO_FAMILY[dom],
                    "sweep": base,
                    "op": op,
                    "tightest_survivor_id": tightest[1],
                    "tightest_survivor_const": pf.frac_to_str(tightest[0]),
                    "nearest_falsified_id": nearest_kill[1],
                    "nearest_falsified_const": pf.frac_to_str(nearest_kill[0]),
                    "falsified_witness_raw": verdicts[nearest_kill[1]]["witness_raw"],
                })

    # Classical / well-known expressions tagged strictly N0
    classical_lhs_rhs = {
        ("sym2_pd", "tr^2", ">=", "4 * det"),
        ("sym2_pd", "det", "<=", "diag_min * diag_max"),
        ("sym2_pd", "frob2", ">=", "(1 * tr^2) / 2"),
        ("sym2_pd", "tr * tr_inv", ">=", "4"),
        ("sym3_pd", "tr^2", ">=", "3 * e2"),
        ("sym3_pd", "e2^2", ">=", "3 * (tr * det)"),
        ("sym3_pd", "tr^3", ">=", "27 * det"),
        ("sym3_pd", "det", "<=", "diag_prod"),
        ("sym3_pd", "tr * tr_inv", ">=", "9"),
        ("fwht_h4", "y_l2sq", "==", "n * x_l2sq"),
        ("fwht_h8", "y_l2sq", "==", "n * x_l2sq"),
        ("fwht_h16", "y_l2sq", "==", "n * x_l2sq"),
        ("fwht_h16_mc", "y_l2sq", "==", "n * x_l2sq"),
        ("fwht_h4", "x_l1^2", "<=", "n * x_l2sq"),
        ("fwht_h8", "x_l1^2", "<=", "n * x_l2sq"),
        ("fwht_h16", "x_l1^2", "<=", "n * x_l2sq"),
        ("fwht_h16_mc", "x_l1^2", "<=", "n * x_l2sq"),
        ("fwht_h4", "nnz_prod", ">=", "n"),
        ("fwht_h8", "nnz_prod", ">=", "n"),
        ("fwht_h16", "nnz_prod", ">=", "n"),
        ("fwht_h16_mc", "nnz_prod", ">=", "n"),
        ("nat_ge_2", "phi", "<", "n"),
        ("nat_ge_2", "rad", "<=", "n"),
        ("nat_ge_2", "omega", "<=", "big_omega"),
        ("f2_linear_code", "k + d - n", "<=", "1"),
        ("f2_linear_code", "n", ">=", "griesmer_rhs"),
        ("f2_linear_code", "two_pow_m", ">=", "hamming_vol"),
        ("f2_css_code", "k + 2 * d - n", "<=", "2"),
        ("f2_css_code", "rx + rz + k", "==", "n"),
    }

    survivors_out: List[Dict[str, object]] = []
    for c in corpus:
        cid = str(c["id"])
        v = verdicts[cid]
        if v["status"] != "SURVIVED":
            continue
        dom = str(c["domain"])
        lhs = str(c["lhs_expr"])
        op = str(c["op"])
        rhs = str(c["rhs_expr"])
        src = str(c.get("source", "unknown"))
        is_classical = (dom, lhs, op, rhs) in classical_lhs_rhs
        is_sharp = cid in sharp_ids

        # Honest Law-4 novelty classification:
        # Default N0 for classical bounds & dominated non-sharp sweep members;
        # N1 only for Pareto-sharp non-classical boundary survivors or unverified N1 LLM proposals.
        if is_classical:
            nov = "N0"
            nov_note = "Classical/known inequality or identity (empirical survivor)."
        elif src.startswith("external_llm_"):
            nov = "N1" if str(c.get("novelty_tag", "N0")) == "N1" else "N0"
            nov_note = (
                "External-LLM candidate nontrivial survivor (empirical; requires formal proof)."
                if nov == "N1"
                else "External-LLM classical/baseline survivor."
            )
        elif is_sharp:
            nov = "N1"
            nov_note = "Pareto-sharp threshold survivor bracketed by adjacent falsified witness (unproved)."
        else:
            nov = "N0"
            nov_note = "Dominated or non-sharp symbolic survivor (loose constant or elementary bound)."

        lean_stmt = (
            f"theorem {_lean_ident(cid)} {_lean_domain_binders(dom)} :\n"
            f"    ({lhs}) {_lean_op(op)} ({rhs}) := by\n"
            f"  sorry -- UNPROVED EMPIRICAL SURVIVOR (queue target: Lean 4.36.0)"
        )
        survivors_out.append({
            "id": cid,
            "family": c["family"],
            "domain": dom,
            "source": src,
            "title": c["title"],
            "lhs_expr": lhs,
            "op": op,
            "rhs_expr": rhs,
            "novelty_tag": nov,
            "novelty_note": nov_note,
            "is_pareto_sharp": is_sharp,
            "verification_status": "EMPIRICAL_SURVIVOR_UNPROVED",
            "targeted_checked": int(v["targeted_checked"]),
            "random_checked": int(v["random_checked"]),
            "total_checked": int(v["checked_count"]),
            "c11_exhaustive_checked": int(v.get("c11_exhaustive_checked", 0)),
            "lean4_36_obligation": lean_stmt,
        })
    return survivors_out, brackets


def run_full_pipeline(
    corpus_path: Path,
    results_dir: Path,
    seed: int = 20261214,
) -> Dict[str, object]:
    """Execute full dual-engine falsification + per-survivor deep stress + Lean queue export."""
    t_start = time.monotonic()
    _require(corpus_path.exists(), "MISSING_CORPUS", f"Corpus not found: {corpus_path}")

    corpus: List[Dict[str, object]] = []
    for line in corpus_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            obj = json.loads(line)
            pf.validate_conjecture_spec(obj)
            corpus.append(obj)
    _require(len(corpus) >= 2000, "SMALL_CORPUS", f"Expected >= 2,000 conjectures, got {len(corpus)}")

    sieve = pf.NumberTheorySieve(limit=100000)
    banks = pf.build_all_witness_banks(sieve, seed=seed)
    primary_targeted_total = sum(b.targeted_count for b in banks.values())
    primary_random_total = sum(b.random_count for b in banks.values())

    with tempfile.TemporaryDirectory(prefix="popper_run_") as td:
        td_p = Path(td)
        bin_o2, bin_asan = compile_c11_binaries(td_p)

        # Export primary witness bank for C11 Phase-1 scan
        primary_bank_p = td_p / "primary_bank.jsonl"
        with primary_bank_p.open("w", encoding="utf-8") as bf:
            for dom, b in banks.items():
                if dom == "nat_ge_2":
                    continue
                for r in b.stress_raw:
                    bf.write(json.dumps({"domain": dom, "witness_raw": r, "raw_json": json.dumps(r)}) + "\n")

        # ---------------------------------------------------------------------
        # PHASE 1: Primary Full-Corpus Dual Adjudication (Python + C11 -O2)
        # ---------------------------------------------------------------------
        t_py0 = time.monotonic()
        py_verdicts: Dict[str, Dict[str, object]] = {}
        py_evals_p1 = 0
        for c in corpus:
            v = pf.adjudicate_conjecture(c, banks[str(c["domain"])])
            py_verdicts[str(c["id"])] = v
            py_evals_p1 += int(v["checked_count"])
        py_p1_ms = int((time.monotonic() - t_py0) * 1000)

        c11_p1_out = td_p / "c11_p1_out.jsonl"
        p_c1 = subprocess.run(
            [str(bin_o2), "--scan-full", str(corpus_path), str(primary_bank_p), str(c11_p1_out)],
            capture_output=True,
            text=True,
        )
        _require(p_c1.returncode == 0, "C11_P1_FAIL", f"C11 P1 rc={p_c1.returncode}: {p_c1.stderr.strip()}")
        c11_p1_stats = _parse_c11_scan_stdout(p_c1.stdout)

        c11_p1_verdicts: Dict[str, Dict[str, object]] = {}
        for line in c11_p1_out.read_text(encoding="utf-8").splitlines():
            if line.strip():
                obj = json.loads(line)
                c11_p1_verdicts[str(obj["id"])] = obj

        # Reconcile Phase 1 Python <-> C11 with ZERO silent discrepancies
        p1_parity_checked = 0
        p1_parity_mismatches = 0
        p1_c11_exhaustive_nat_kills = 0
        p1_c11_overflow_escalations = 0
        final_verdicts: Dict[str, Dict[str, object]] = {}

        for c in corpus:
            cid = str(c["id"])
            dom = str(c["domain"])
            pv = py_verdicts[cid]
            cv = c11_p1_verdicts[cid]

            if cv["status"] == "OVERFLOW_ESCALATE":
                # C11 __int128 safely flagged overflow instead of wrapping -> defer to exact Python Fraction
                p1_c11_overflow_escalations += 1
                final_verdicts[cid] = dict(pv)
                continue

            if dom == "nat_ge_2" and pv["status"] == "SURVIVED" and cv["status"] == "FALSIFIED":
                # C11 exhaustive n=2..100,000 killed a conjecture that survived Python's strided sample!
                # Independently verify C11's witness in Python!
                pf.verify_falsification_witness(c, cv, sieve)
                p1_c11_exhaustive_nat_kills += 1
                final_verdicts[cid] = dict(cv)
                continue

            p1_parity_checked += 1
            if pv["status"] != cv["status"]:
                p1_parity_mismatches += 1
            elif pv["status"] == "FALSIFIED":
                # On non-nat_ge_2 domains both scanned identical bank in identical order -> exact LHS/RHS parity!
                if dom != "nat_ge_2":
                    if pv["reason"] != cv["reason"] or pv["lhs_val"] != cv["lhs_val"] or pv["rhs_val"] != cv["rhs_val"]:
                        p1_parity_mismatches += 1
                else:
                    # On nat_ge_2 C11 scans 2..100,000 in strict order, so its witness is minimal n; verify in Python!
                    pf.verify_falsification_witness(c, cv, sieve)
                    final_verdicts[cid] = dict(cv)
                    continue
            merged = dict(pv)
            if dom == "nat_ge_2" and cv["status"] == "SURVIVED":
                merged["c11_exhaustive_checked"] = int(cv["checked_count"])
            final_verdicts[cid] = merged

        _require(
            p1_parity_mismatches == 0,
            "PY_C11_PARITY_FAIL",
            f"Detected {p1_parity_mismatches} Python<->C11 discrepancies in Phase 1!",
        )

        # ---------------------------------------------------------------------
        # PHASE 2: Per-Survivor Deep Adversarial Stress Battery
        # (>= 5,000 targeted + >= 1,000 random PER DOMAIN for EVERY survivor!)
        # ---------------------------------------------------------------------
        p1_survivors = [c for c in corpus if final_verdicts[str(c["id"])]["status"] == "SURVIVED"]
        surv_domains = sorted({str(c["domain"]) for c in p1_survivors})
        deep_counts: Dict[str, Tuple[int, int]] = {}
        deep_bank_p = td_p / "deep_bank.jsonl"
        deep_corpus_p = td_p / "deep_corpus.jsonl"
        c11_p2_out = td_p / "c11_p2_out.jsonl"

        with deep_bank_p.open("w", encoding="utf-8") as dbf:
            for dom in surv_domains:
                raws, nt, nr = pf.build_domain_deep_raw(
                    dom, banks[dom], seed=seed, min_targeted=5000, min_random=1000
                )
                deep_counts[dom] = (nt, nr)
                if dom != "nat_ge_2":
                    for r in raws:
                        dbf.write(json.dumps({"domain": dom, "witness_raw": r, "raw_json": json.dumps(r)}) + "\n")

        with deep_corpus_p.open("w", encoding="utf-8") as dcf:
            for c in p1_survivors:
                dcf.write(json.dumps(c, sort_keys=True) + "\n")

        p_c2 = subprocess.run(
            [str(bin_o2), "--scan-full", str(deep_corpus_p), str(deep_bank_p), str(c11_p2_out)],
            capture_output=True,
            text=True,
        )
        _require(p_c2.returncode == 0, "C11_P2_FAIL", f"C11 P2 rc={p_c2.returncode}: {p_c2.stderr.strip()}")
        c11_p2_stats = _parse_c11_scan_stdout(p_c2.stdout)

        p2_deep_kills = 0
        p2_overflow_escalations = 0
        for line in c11_p2_out.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            cv = json.loads(line)
            cid = str(cv["id"])
            dom = str(cv["domain"])
            c_obj = next(c for c in p1_survivors if str(c["id"]) == cid)
            nt, nr = deep_counts[dom]
            if cv["status"] == "FALSIFIED":
                # Independently verify Phase-2 deep counterexample in Python!
                pf.verify_falsification_witness(c_obj, cv, sieve)
                final_verdicts[cid] = dict(cv)
                p2_deep_kills += 1
            elif cv["status"] == "OVERFLOW_ESCALATE":
                # Escalate to exact arbitrary-precision Python Fraction over full 6,000-witness deep bank!
                p2_overflow_escalations += 1
                raws, nt, nr = pf.build_domain_deep_raw(
                    dom, banks[dom], seed=seed, min_targeted=5000, min_random=1000
                )
                lhs_ast, rhs_ast = pf.validate_conjecture_spec(c_obj)
                op = str(c_obj["op"])
                killed_py = False
                for idx_r, raw_w in enumerate(raws, 1):
                    env = pf.compute_observables(dom, raw_w, sieve)
                    try:
                        lv = pf.eval_ast(lhs_ast, env)
                        rv = pf.eval_ast(rhs_ast, env)
                    except pf.EvalDomainError as exc:
                        v_div = {
                            "id": cid, "family": c_obj["family"], "domain": dom,
                            "status": "FALSIFIED", "reason": "DIV_BY_ZERO_ON_DOMAIN",
                            "detail": str(exc), "witness_raw": raw_w,
                            "lhs_val": "DIV_BY_ZERO", "rhs_val": "DIV_BY_ZERO",
                            "checked_count": idx_r,
                        }
                        pf.verify_falsification_witness(c_obj, v_div, sieve)
                        final_verdicts[cid] = v_div
                        p2_deep_kills += 1
                        killed_py = True
                        break
                    if not pf.compare_exact(lv, op, rv):
                        v_ce = {
                            "id": cid, "family": c_obj["family"], "domain": dom,
                            "status": "FALSIFIED", "reason": "COUNTEREXAMPLE",
                            "witness_raw": raw_w,
                            "lhs_val": pf.frac_to_str(lv), "rhs_val": pf.frac_to_str(rv),
                            "checked_count": idx_r,
                        }
                        pf.verify_falsification_witness(c_obj, v_ce, sieve)
                        final_verdicts[cid] = v_ce
                        p2_deep_kills += 1
                        killed_py = True
                        break
                if not killed_py:
                    final_verdicts[cid] = {
                        "id": cid, "family": c_obj["family"], "domain": dom,
                        "status": "SURVIVED", "targeted_checked": nt, "random_checked": nr,
                        "checked_count": nt + nr,
                        "c11_exhaustive_checked": 0,
                    }
            else:
                final_verdicts[cid] = {
                    "id": cid, "family": c_obj["family"], "domain": dom,
                    "status": "SURVIVED",
                    "targeted_checked": nt,
                    "random_checked": nr,
                    "checked_count": int(cv["checked_count"]) if dom == "nat_ge_2" else (nt + nr),
                    "c11_exhaustive_checked": int(cv["checked_count"]) if dom == "nat_ge_2" else 0,
                }

        # ---------------------------------------------------------------------
        # PHASE 3: 100% Independent Dual Witness Verification (Python + C11 O2 + ASan)
        # ---------------------------------------------------------------------
        results_dir.mkdir(parents=True, exist_ok=True)
        wit_path = results_dir / "falsification_witnesses.jsonl"
        witness_records: List[Dict[str, object]] = []
        py_reverified = 0
        for c in corpus:
            cid = str(c["id"])
            v = final_verdicts[cid]
            if v["status"] != "FALSIFIED":
                continue
            # Python exact re-verification
            pf.verify_falsification_witness(c, v, sieve)
            py_reverified += 1
            witness_records.append({
                "id": cid,
                "family": c["family"],
                "domain": c["domain"],
                "source": c.get("source", "unknown"),
                "title": c["title"],
                "lhs_expr": c["lhs_expr"],
                "op": c["op"],
                "rhs_expr": c["rhs_expr"],
                "reason": v["reason"],
                "lhs_val": v["lhs_val"],
                "rhs_val": v["rhs_val"],
                "checked_count": int(v["checked_count"]),
                "witness_raw": v["witness_raw"],
            })

        with wit_path.open("w", encoding="utf-8") as wf:
            for rec in witness_records:
                wf.write(json.dumps(rec, sort_keys=True) + "\n")

        # C11 -O2 AND C11 ASan/UBSan independent witness replay on 100% of falsifications!
        c11_replay_counts: Dict[str, int] = {}
        for tag, binary in (("c11_o2", bin_o2), ("c11_asan_ubsan", bin_asan)):
            pr = subprocess.run(
                [str(binary), "--verify-witnesses", str(wit_path)],
                capture_output=True,
                text=True,
            )
            _require(
                pr.returncode == 0,
                f"REPLAY_FAIL_{tag}",
                f"{tag} witness replay failed rc={pr.returncode}: {pr.stderr.strip()}",
            )
            mr = re.search(r"C11_WITNESS_REPLAY_OK verified=(\d+)", pr.stdout)
            _require(mr is not None, f"REPLAY_PARSE_{tag}", f"Bad replay stdout: {pr.stdout!r}")
            cnt = int(mr.group(1))
            _require(
                cnt == len(witness_records),
                f"REPLAY_COUNT_{tag}",
                f"{tag} verified {cnt} != expected {len(witness_records)}",
            )
            c11_replay_counts[tag] = cnt

    # -------------------------------------------------------------------------
    # PHASE 4: Planted Traps, Calibration, Throughput & Pareto-Sharp Survivors
    # -------------------------------------------------------------------------
    traps_total = 0
    traps_killed = 0
    by_family: Dict[str, Dict[str, int]] = {}
    by_source: Dict[str, Dict[str, int]] = {}
    llm_high_conf_total = 0
    llm_high_conf_killed = 0
    llm_notable_kills: List[Dict[str, object]] = []

    for c in corpus:
        cid = str(c["id"])
        fam = str(c["family"])
        src = str(c.get("source", "unknown"))
        v = final_verdicts[cid]
        is_killed = v["status"] == "FALSIFIED"

        for bucket_map, k in ((by_family, fam), (by_source, src)):
            if k not in bucket_map:
                bucket_map[k] = {"total": 0, "falsified": 0, "survived": 0}
            bucket_map[k]["total"] += 1
            bucket_map[k]["falsified" if is_killed else "survived"] += 1

        if src == "planted_false_trap":
            traps_total += 1
            if is_killed:
                traps_killed += 1

        if src.startswith("external_llm_"):
            conf = float(c.get("confidence", 0.5))
            if conf >= 0.80:
                llm_high_conf_total += 1
                if is_killed:
                    llm_high_conf_killed += 1
            if is_killed and len(llm_notable_kills) < 25:
                llm_notable_kills.append({
                    "id": cid,
                    "source": src,
                    "family": fam,
                    "domain": c["domain"],
                    "title": c["title"],
                    "claim": f"{c['lhs_expr']} {c['op']} {c['rhs_expr']}",
                    "confidence": conf,
                    "lhs_val": v["lhs_val"],
                    "rhs_val": v["rhs_val"],
                    "witness_raw": v["witness_raw"],
                })

    _require(
        traps_total == 50 and traps_killed == 50,
        "PLANTED_TRAP_ESCAPE",
        f"Planted false-claim trap kill check failed: {traps_killed}/{traps_total}",
    )

    survivors_queue, sharp_brackets = _classify_survivors_and_sharp_brackets(corpus, final_verdicts)
    # Verify EVERY final survivor passed >= 5,000 targeted + >= 1,000 random on its own domain!
    for s in survivors_queue:
        _require(
            s["targeted_checked"] >= 5000 and s["random_checked"] >= 1000,
            "INSUFFICIENT_SURVIVOR_STRESS",
            f"Survivor {s['id']} stress {s['targeted_checked']}/{s['random_checked']} below 5000/1000",
        )

    total_conj = len(corpus)
    total_falsified = len(witness_records)
    total_survived = len(survivors_queue)
    _require(total_falsified + total_survived == total_conj, "ACCOUNTING_ERR", "Falsified + survived != total")

    total_c11_evals = c11_p1_stats["evals"] + c11_p2_stats["evals"]
    total_c11_ms = max(1, c11_p1_stats["elapsed_ms"] + c11_p2_stats["elapsed_ms"])
    total_wall_ms = int((time.monotonic() - t_start) * 1000)

    # Conservative projected Nebius Token Factory cost for 1,000 LLM conjectures
    # (~20 batches of 50 conjectures @ ~1,200 prompt tokens + ~4,000 completion tokens per batch)
    proj_1k_microusd = 20 * nba.estimate_cost_microusd(1200, 4096)
    llm_total = sum(v["total"] for k, v in by_source.items() if k.startswith("external_llm_"))
    llm_killed = sum(v["falsified"] for k, v in by_source.items() if k.startswith("external_llm_"))
    llm_kill_frac = Fraction(llm_killed, llm_total) if llm_total > 0 else Fraction(0, 1)
    # Projected falsehoods killed per USD at live LLM kill rate & Nebius Token Factory batch rate
    proj_kills_per_1k = llm_kill_frac * 1000
    proj_kills_per_usd = (proj_kills_per_1k * 1_000_000) / Fraction(proj_1k_microusd, 1)

    n0_surv = sum(1 for s in survivors_queue if s["novelty_tag"] == "N0")
    n1_surv = sum(1 for s in survivors_queue if s["novelty_tag"] == "N1")

    queue_payload = {
        "schema_version": "popper_lean_queue_v1",
        "lean_target_version": "4.36.0",
        "verification_status": "EMPIRICAL_SURVIVORS_UNPROVED",
        "per_survivor_stress_floor": {"targeted_min": 5000, "random_min": 1000, "nat_ge_2_c11_exhaustive": 99999},
        "total_survivors": total_survived,
        "novelty_counts": {"N0": n0_surv, "N1": n1_surv},
        "pareto_sharp_brackets_count": len(sharp_brackets),
        "pareto_sharp_brackets": sharp_brackets,
        "survivors": survivors_queue,
    }
    (results_dir / "survivors_queue.json").write_text(
        json.dumps(queue_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    report = {
        "schema_version": "popper_report_v1",
        "seed": seed,
        "totals": {
            "conjectures_evaluated": total_conj,
            "falsified": total_falsified,
            "survived": total_survived,
            "overall_kill_rate_exact": pf.frac_to_str(Fraction(total_falsified, total_conj)),
            "overall_kill_rate_pct": round(100.0 * total_falsified / total_conj, 2),
        },
        "planted_false_traps": {
            "total": traps_total,
            "killed": traps_killed,
            "kill_rate_pct": 100.0,
            "pass": True,
        },
        "dual_engine_parity": {
            "phase1_parity_checked": p1_parity_checked,
            "phase1_parity_mismatches": p1_parity_mismatches,
            "phase1_c11_exhaustive_nat_kills": p1_c11_exhaustive_nat_kills,
            "phase1_c11_overflow_escalations": p1_c11_overflow_escalations,
            "phase2_deep_kills": p2_deep_kills,
            "phase2_overflow_escalations": p2_overflow_escalations,
            "witnesses_python_reverified": py_reverified,
            "witnesses_c11_o2_reverified": c11_replay_counts["c11_o2"],
            "witnesses_c11_asan_ubsan_reverified": c11_replay_counts["c11_asan_ubsan"],
            "all_witnesses_dual_verified": (
                py_reverified == total_falsified
                and c11_replay_counts["c11_o2"] == total_falsified
                and c11_replay_counts["c11_asan_ubsan"] == total_falsified
            ),
        },
        "stress_battery": {
            "domains_count": len(pf.DOMAIN_TO_FAMILY),
            "primary_bank_targeted": primary_targeted_total,
            "primary_bank_random": primary_random_total,
            "per_survivor_deep_targeted_min": 5000,
            "per_survivor_deep_random_min": 1000,
            "c11_nat_ge_2_exhaustive_range": [2, 100000],
        },
        "throughput_and_economics": {
            "live_api_spend_usd": "0.00",
            "falsehoods_killed_live": total_falsified,
            "falsehoods_killed_per_dollar_live": "infinite (0.00 USD live spend)",
            "projected_nebius_1k_conjectures_microusd": proj_1k_microusd,
            "projected_nebius_1k_conjectures_usd": round(proj_1k_microusd / 1_000_000.0, 4),
            "projected_nebius_falsehoods_killed_per_usd_at_live_llm_rate": round(float(proj_kills_per_usd), 1),
            "python_phase1_evals": py_evals_p1,
            "python_phase1_elapsed_ms": py_p1_ms,
            "c11_phase1_evals": c11_p1_stats["evals"],
            "c11_phase1_elapsed_ms": c11_p1_stats["elapsed_ms"],
            "c11_phase2_evals": c11_p2_stats["evals"],
            "c11_phase2_elapsed_ms": c11_p2_stats["elapsed_ms"],
            "c11_total_evals": total_c11_evals,
            "c11_evals_per_sec": int(total_c11_evals * 1000 // total_c11_ms),
            "total_pipeline_wall_ms": total_wall_ms,
        },
        "llm_calibration_audit": {
            "external_llm_total": llm_total,
            "external_llm_falsified": llm_killed,
            "external_llm_survived": llm_total - llm_killed,
            "external_llm_kill_rate_pct": round(100.0 * llm_killed / llm_total, 2) if llm_total else 0.0,
            "high_confidence_ge_080_total": llm_high_conf_total,
            "high_confidence_ge_080_falsified": llm_high_conf_killed,
            "high_confidence_ge_080_kill_rate_pct": (
                round(100.0 * llm_high_conf_killed / llm_high_conf_total, 2) if llm_high_conf_total else 0.0
            ),
            "notable_external_llm_kills": llm_notable_kills,
        },
        "survivors_summary": {
            "total": total_survived,
            "N0_classical_or_dominated": n0_surv,
            "N1_pareto_sharp_or_candidate": n1_surv,
            "pareto_sharp_brackets": len(sharp_brackets),
        },
        "by_family": by_family,
        "by_source": by_source,
    }
    (results_dir / "popper_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


def verify_archived_results(corpus_path: Path, results_dir: Path) -> Dict[str, object]:
    """Fail-closed verification of sealed results: 100% Python + C11 O2 + C11 ASan/UBSan replay."""
    report_p = results_dir / "popper_report.json"
    wit_p = results_dir / "falsification_witnesses.jsonl"
    queue_p = results_dir / "survivors_queue.json"
    for p in (corpus_path, report_p, wit_p, queue_p):
        _require(p.exists(), "MISSING_ARTIFACT", f"Required artifact missing: {p}")

    corpus_by_id: Dict[str, Dict[str, object]] = {}
    for line in corpus_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            obj = json.loads(line)
            pf.validate_conjecture_spec(obj)
            corpus_by_id[str(obj["id"])] = obj

    report = json.loads(report_p.read_text(encoding="utf-8"))
    queue = json.loads(queue_p.read_text(encoding="utf-8"))
    sieve = pf.NumberTheorySieve(limit=100000)

    wit_ids = set()
    traps_verified = 0
    for line in wit_p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        cid = str(rec["id"])
        _require(cid in corpus_by_id, "UNKNOWN_WIT_ID", f"Witness ID not in corpus: {cid}")
        _require(cid not in wit_ids, "DUP_WIT_ID", f"Duplicate witness ID: {cid}")
        c = corpus_by_id[cid]
        _require(
            rec["domain"] == c["domain"]
            and rec["lhs_expr"] == c["lhs_expr"]
            and rec["op"] == c["op"]
            and rec["rhs_expr"] == c["rhs_expr"],
            "WIT_CORPUS_MISMATCH",
            f"Witness expression mismatch vs corpus for {cid}",
        )
        verdict_view = {
            "status": "FALSIFIED",
            "reason": rec["reason"],
            "lhs_val": rec["lhs_val"],
            "rhs_val": rec["rhs_val"],
            "witness_raw": rec["witness_raw"],
        }
        pf.verify_falsification_witness(c, verdict_view, sieve)
        wit_ids.add(cid)
        if c.get("source") == "planted_false_trap":
            traps_verified += 1

    _require(traps_verified == 50, "TRAP_VERIFY_FAIL", f"Expected 50 verified traps, got {traps_verified}")

    surv_ids = {str(s["id"]) for s in queue["survivors"]}
    _require(len(surv_ids) == len(queue["survivors"]), "DUP_SURV_ID", "Duplicate survivor IDs")
    _require(wit_ids.isdisjoint(surv_ids), "OVERLAP_VERDICT", "Conjecture in both witnesses and survivors")
    _require(
        len(wit_ids) + len(surv_ids) == len(corpus_by_id),
        "INCOMPLETE_COVERAGE",
        f"Verified {len(wit_ids)}+{len(surv_ids)} != corpus {len(corpus_by_id)}",
    )
    _require(
        len(wit_ids) == int(report["totals"]["falsified"])
        and len(surv_ids) == int(report["totals"]["survived"]),
        "REPORT_COUNT_MISMATCH",
        "Report counts do not match verified JSONL/JSON artifacts",
    )
    for s in queue["survivors"]:
        _require(
            int(s["targeted_checked"]) >= 5000 and int(s["random_checked"]) >= 1000,
            "SURV_STRESS_FLOOR",
            f"Survivor {s['id']} below 5000/1000 stress floor",
        )

    with tempfile.TemporaryDirectory(prefix="popper_verify_") as td:
        bin_o2, bin_asan = compile_c11_binaries(Path(td))
        for tag, binary in (("c11_o2", bin_o2), ("c11_asan_ubsan", bin_asan)):
            pr = subprocess.run([str(binary), "--verify-witnesses", str(wit_p)], capture_output=True, text=True)
            _require(pr.returncode == 0, f"VERIFY_{tag}", f"{tag} failed: {pr.stderr.strip()}")
            mr = re.search(r"C11_WITNESS_REPLAY_OK verified=(\d+)", pr.stdout)
            _require(mr is not None and int(mr.group(1)) == len(wit_ids), f"VERIFY_CNT_{tag}", pr.stdout.strip())

    return {
        "status": "VERIFY_ONLY_OK",
        "corpus_total": len(corpus_by_id),
        "witnesses_verified_python_c11_o2_asan": len(wit_ids),
        "survivors_verified": len(surv_ids),
        "planted_traps_verified": traps_verified,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run or verify The Popper Machine dual-engine falsifier.")
    parser.add_argument("--corpus", type=Path, default=_HERE / "corpus" / "conjectures_corpus.jsonl")
    parser.add_argument("--results-dir", type=Path, default=_HERE / "results")
    parser.add_argument("--seed", type=int, default=20261214)
    parser.add_argument("--verify-only", action="store_true", help="Independently re-verify archived results.")
    args = parser.parse_args(argv)

    if args.verify_only:
        summary = verify_archived_results(args.corpus, args.results_dir)
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0

    report = run_full_pipeline(args.corpus, args.results_dir, seed=args.seed)
    compact = {
        "status": "POPPER_MACHINE_RUN_OK",
        "totals": report["totals"],
        "planted_false_traps": report["planted_false_traps"],
        "dual_engine_parity": report["dual_engine_parity"],
        "throughput_and_economics": report["throughput_and_economics"],
        "llm_calibration_audit": {
            k: v for k, v in report["llm_calibration_audit"].items() if k != "notable_external_llm_kills"
        },
        "survivors_summary": report["survivors_summary"],
        "by_family": report["by_family"],
        "by_source": report["by_source"],
    }
    print(json.dumps(compact, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
