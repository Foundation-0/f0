#!/usr/bin/env python3
"""Fail-Closed Semantic Mutation Kill Suite for The Popper Machine.

Verifies 20 targeted mutations across BOTH the Python exact Fraction verifier
and the ISO C11 verifier (compiled under both -O2 -Wall -Wextra -Werror and
-fsanitize=address,undefined). Zero bare assert statements; 3-mode -I clean.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Callable, Dict, List, Tuple

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import nebius_batch_adapter as nba
import popper_falsifier as pf
import run_popper_machine as rpm


class MutationFailure(Exception):
    """Raised when any semantic mutant survives detection."""


def _require(cond: bool, code: str, msg: str) -> None:
    if not cond:
        raise MutationFailure(f"[{code}] {msg}")


def _run_c11_rejects_witness_line(binaries: List[Tuple[str, Path]], record: Dict[str, object], td: Path, tag: str) -> None:
    p = td / f"mut_{tag}.jsonl"
    p.write_text(json.dumps(record, sort_keys=True) + "\n", encoding="utf-8")
    for bname, binary in binaries:
        pr = subprocess.run([str(binary), "--verify-witnesses", str(p)], capture_output=True, text=True)
        _require(
            pr.returncode != 0,
            f"C11_SURVIVED_{tag}_{bname}",
            f"{bname} failed to reject mutant {tag}: stdout={pr.stdout.strip()} stderr={pr.stderr.strip()}",
        )


def _py_rejects_witness(conj: Dict[str, object], verdict: Dict[str, object], sieve: pf.NumberTheorySieve, tag: str) -> None:
    rejected = False
    try:
        pf.verify_falsification_witness(conj, verdict, sieve)
    except pf.PopperError:
        rejected = True
    _require(rejected, f"PY_SURVIVED_{tag}", f"Python verifier failed to reject mutant {tag}")


def _both_reject_bad_dsl(
    binaries: List[Tuple[str, Path]],
    td: Path,
    tag: str,
    domain: str,
    family: str,
    lhs_expr: str,
    op: str,
    rhs_expr: str,
    witness_raw: Dict[str, object],
) -> None:
    conj = {
        "id": f"mut_{tag}",
        "family": family,
        "domain": domain,
        "title": f"Mutant {tag}",
        "lhs_expr": lhs_expr,
        "op": op,
        "rhs_expr": rhs_expr,
    }
    py_rejected = False
    try:
        pf.validate_conjecture_spec(conj)
    except pf.PopperError:
        py_rejected = True
    _require(py_rejected, f"PY_DSL_SURVIVED_{tag}", f"Python DSL failed to reject {tag}")

    rec = {
        "id": f"mut_{tag}",
        "family": family,
        "domain": domain,
        "lhs_expr": lhs_expr,
        "op": op,
        "rhs_expr": rhs_expr,
        "reason": "COUNTEREXAMPLE",
        "lhs_val": "1",
        "rhs_val": "0",
        "witness_raw": witness_raw,
    }
    _run_c11_rejects_witness_line(binaries, rec, td, tag)


def _scan_python_ast_hygiene(source: str) -> Tuple[List[int], List[int]]:
    """Return (bare_assert_lines, unsafe_eval_exec_lines) via Python AST."""
    tree = ast.parse(source)
    assert_lines: List[int] = []
    eval_lines: List[int] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            assert_lines.append(node.lineno)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in ("eval", "exec"):
                eval_lines.append(node.lineno)
    return assert_lines, eval_lines


def run_all_mutations() -> int:
    sieve = pf.NumberTheorySieve(limit=100000)
    results: List[Tuple[str, str]] = []

    with tempfile.TemporaryDirectory(prefix="popper_mut_") as td_str:
        td = Path(td_str)
        bin_o2, bin_asan = rpm.compile_c11_binaries(td)
        binaries = [("c11_o2", bin_o2), ("c11_asan_ubsan", bin_asan)]

        def _record(mid: str, desc: str, fn: Callable[[], None]) -> None:
            fn()
            results.append((mid, desc))

        # M01: Non-PD sym3_pd matrix witness rejected by Python + C11 (O2 & ASan)
        def m01() -> None:
            c = {
                "id": "m01", "family": "A_spectral_schur", "domain": "sym3_pd",
                "title": "m01", "lhs_expr": "det", "op": ">", "rhs_expr": "0",
            }
            raw = {"m": ["1", "2", "0", "1", "0", "1"]}
            v = {"status": "FALSIFIED", "reason": "COUNTEREXAMPLE", "lhs_val": "-3", "rhs_val": "0", "witness_raw": raw}
            _py_rejects_witness(c, v, sieve, "m01")
            _run_c11_rejects_witness_line(binaries, {**c, **v}, td, "m01")
        _record("M01", "Non-PD sym3_pd witness rejected by Python + C11", m01)

        # M02: Nonzero-mean fwht_h16_mc witness rejected by Python + C11
        def m02() -> None:
            c = {
                "id": "m02", "family": "B_fwht_quant", "domain": "fwht_h16_mc",
                "title": "m02", "lhs_expr": "crest_x_sq", "op": "<=", "rhs_expr": "15",
            }
            raw = {"x": [1] * 16}
            v = {"status": "FALSIFIED", "reason": "COUNTEREXAMPLE", "lhs_val": "1", "rhs_val": "15", "witness_raw": raw}
            _py_rejects_witness(c, v, sieve, "m02")
            _run_c11_rejects_witness_line(binaries, {**c, **v}, td, "m02")
        _record("M02", "Nonzero-mean fwht_h16_mc witness rejected by Python + C11", m02)

        # M03: Non-coprime nat_pair_coprime witness rejected by Python + C11
        def m03() -> None:
            c = {
                "id": "m03", "family": "C_number_theory", "domain": "nat_pair_coprime",
                "title": "m03", "lhs_expr": "rad_abc", "op": ">=", "rhs_expr": "c",
            }
            raw = {"a": 6, "b": 9}
            v = {"status": "FALSIFIED", "reason": "COUNTEREXAMPLE", "lhs_val": "30", "rhs_val": "15", "witness_raw": raw}
            _py_rejects_witness(c, v, sieve, "m03")
            _run_c11_rejects_witness_line(binaries, {**c, **v}, td, "m03")
        _record("M03", "Non-coprime nat_pair_coprime witness rejected by Python + C11", m03)

        # M04: Non-commuting f2_css_code witness rejected by Python + C11
        def m04() -> None:
            c = {
                "id": "m04", "family": "D_f2_coding", "domain": "f2_css_code",
                "title": "m04", "lhs_expr": "d", "op": "<=", "rhs_expr": "n",
            }
            # hx row 1 (bit 0) and hz row 1 (bit 0) have inner product 1 != 0 mod 2
            raw = {"n": 4, "hx": [1], "hz": [1]}
            v = {"status": "FALSIFIED", "reason": "COUNTEREXAMPLE", "lhs_val": "1", "rhs_val": "4", "witness_raw": raw}
            _py_rejects_witness(c, v, sieve, "m04")
            _run_c11_rejects_witness_line(binaries, {**c, **v}, td, "m04")
        _record("M04", "Non-commuting f2_css_code witness rejected by Python + C11", m04)

        # M05: Forged lhs_val on genuine counterexample witness
        def m05() -> None:
            c = {
                "id": "m05", "family": "A_spectral_schur", "domain": "sym2_pd",
                "title": "m05", "lhs_expr": "frob2", "op": "<=", "rhs_expr": "tr * diag_max",
            }
            raw = {"a": "1", "b": "1", "d": "2"}  # exact lhs=7, rhs=6
            v = {"status": "FALSIFIED", "reason": "COUNTEREXAMPLE", "lhs_val": "8", "rhs_val": "6", "witness_raw": raw}
            _py_rejects_witness(c, v, sieve, "m05")
            _run_c11_rejects_witness_line(binaries, {**c, **v}, td, "m05")
        _record("M05", "Forged lhs_val rejected by Python + C11", m05)

        # M06: Forged rhs_val on genuine counterexample witness
        def m06() -> None:
            c = {
                "id": "m06", "family": "B_fwht_quant", "domain": "fwht_h16_mc",
                "title": "m06", "lhs_expr": "l1_prod_ratio", "op": "<=", "rhs_expr": "n",
            }
            raw = {"x": [15] + [-1] * 15}  # exact lhs=225/4, rhs=16
            v = {"status": "FALSIFIED", "reason": "COUNTEREXAMPLE", "lhs_val": "225/4", "rhs_val": "15", "witness_raw": raw}
            _py_rejects_witness(c, v, sieve, "m06")
            _run_c11_rejects_witness_line(binaries, {**c, **v}, td, "m06")
        _record("M06", "Forged rhs_val rejected by Python + C11", m06)

        # M07: Non-violating witness (satisfies claim) falsely labelled FALSIFIED
        def m07() -> None:
            c = {
                "id": "m07", "family": "A_spectral_schur", "domain": "sym2_pd",
                "title": "m07", "lhs_expr": "frob2", "op": "<=", "rhs_expr": "tr * diag_max",
            }
            raw = {"a": "1", "b": "0", "d": "1"}  # exact lhs=2 <= rhs=2 (NOT a violation!)
            v = {"status": "FALSIFIED", "reason": "COUNTEREXAMPLE", "lhs_val": "2", "rhs_val": "2", "witness_raw": raw}
            _py_rejects_witness(c, v, sieve, "m07")
            _run_c11_rejects_witness_line(binaries, {**c, **v}, td, "m07")
        _record("M07", "Non-violating witness falsely marked FALSIFIED rejected by Python + C11", m07)

        # M08: Forged DIV_BY_ZERO_ON_DOMAIN when denominator is nonzero
        def m08() -> None:
            c = {
                "id": "m08", "family": "A_spectral_schur", "domain": "sym2_pd",
                "title": "m08", "lhs_expr": "tr / det", "op": ">", "rhs_expr": "0",
            }
            raw = {"a": "1", "b": "0", "d": "1"}  # det = 1 != 0
            v = {
                "status": "FALSIFIED", "reason": "DIV_BY_ZERO_ON_DOMAIN",
                "lhs_val": "DIV_BY_ZERO", "rhs_val": "DIV_BY_ZERO", "witness_raw": raw,
            }
            _py_rejects_witness(c, v, sieve, "m08")
            _run_c11_rejects_witness_line(binaries, {**c, **v}, td, "m08")
        _record("M08", "Forged DIV_BY_ZERO_ON_DOMAIN rejected by Python + C11", m08)

        # M09: Non-violating nat_ge_2 witness for Erdos-Straus bracket rejected
        def m09() -> None:
            c = {
                "id": "m09", "family": "C_number_theory", "domain": "nat_ge_2",
                "title": "m09", "lhs_expr": "4 * es_min_x - n", "op": "<=", "rhs_expr": "30",
            }
            raw = {"n": 10}  # es_min_x=3 -> 4*3-10=2 <= 30 (NOT a violation)
            v = {"status": "FALSIFIED", "reason": "COUNTEREXAMPLE", "lhs_val": "2", "rhs_val": "30", "witness_raw": raw}
            _py_rejects_witness(c, v, sieve, "m09")
            _run_c11_rejects_witness_line(binaries, {**c, **v}, td, "m09")
        _record("M09", "Non-violating nat_ge_2 witness rejected by Python + C11", m09)

        # M10-M15: Strict DSL / AST injection & grammar rejections (Python + C11)
        _record(
            "M10", "DSL rejects __import__ code injection in Python + C11",
            lambda: _both_reject_bad_dsl(
                binaries, td, "m10", "sym2_pd", "A_spectral_schur",
                "__import__('os').system('id')", "<=", "tr", {"a": "1", "b": "0", "d": "1"},
            ),
        )
        _record(
            "M11", "DSL rejects eval() call in Python + C11",
            lambda: _both_reject_bad_dsl(
                binaries, td, "m11", "sym2_pd", "A_spectral_schur",
                "eval('1+1')", "<=", "tr", {"a": "1", "b": "0", "d": "1"},
            ),
        )
        _record(
            "M12", "DSL rejects floating-point literal 0.5 in Python + C11",
            lambda: _both_reject_bad_dsl(
                binaries, td, "m12", "sym2_pd", "A_spectral_schur",
                "0.5 * tr", "<=", "det", {"a": "1", "b": "0", "d": "1"},
            ),
        )
        _record(
            "M13", "DSL rejects unknown atom bogus_atom in Python + C11",
            lambda: _both_reject_bad_dsl(
                binaries, td, "m13", "sym2_pd", "A_spectral_schur",
                "bogus_atom", "<=", "tr", {"a": "1", "b": "0", "d": "1"},
            ),
        )
        _record(
            "M14", "DSL rejects out-of-range exponent ^7 in Python + C11",
            lambda: _both_reject_bad_dsl(
                binaries, td, "m14", "sym2_pd", "A_spectral_schur",
                "tr ^ 7", ">=", "det", {"a": "1", "b": "0", "d": "1"},
            ),
        )
        _record(
            "M15", "DSL rejects unsupported function sqrt() in Python + C11",
            lambda: _both_reject_bad_dsl(
                binaries, td, "m15", "sym2_pd", "A_spectral_schur",
                "sqrt(tr)", "<=", "tr", {"a": "1", "b": "0", "d": "1"},
            ),
        )

        # M16: Nebius adapter hard budget cap ($8.01 / 801 cents) refused
        def m16() -> None:
            caught = False
            try:
                nba.NebiusBatchClient(api_key="dummy", max_budget_cents=801)
            except nba.NebiusBudgetError:
                caught = True
            _require(caught, "M16_CAP", "Nebius adapter accepted budget > 800 cents")
        _record("M16", "Nebius adapter rejects $8.01 (> 800 cents) budget cap", m16)

        # M17: Nebius adapter missing API key fails closed before HTTP
        def m17() -> None:
            caught = False
            try:
                cli = nba.NebiusBatchClient(api_base="http://127.0.0.1:9/v1", api_key="")
                cli.request_batch("A_spectral_schur", 2, "mut17")
            except nba.NebiusAdapterError as exc:
                caught = "MISSING_API_KEY" in str(exc)
            _require(caught, "M17_NOKEY", "Nebius adapter did not fail closed on missing API key")
        _record("M17", "Nebius adapter fails closed on missing NEBIUS_API_KEY", m17)

        # M18: Tampered popper_report.json count caught by verify_archived_results
        def m18() -> None:
            rdir = td / "res_m18"
            shutil.copytree(_HERE / "results", rdir)
            for p_item in [rdir, *rdir.rglob("*")]:
                p_item.chmod(p_item.stat().st_mode | 0o200)
            rp = rdir / "popper_report.json"
            rep = json.loads(rp.read_text(encoding="utf-8"))
            rep["totals"]["falsified"] = int(rep["totals"]["falsified"]) - 1
            rp.write_text(json.dumps(rep, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            caught = False
            try:
                rpm.verify_archived_results(_HERE / "corpus" / "conjectures_corpus.jsonl", rdir)
            except pf.PopperError as exc:
                caught = "REPORT_COUNT_MISMATCH" in str(exc)
            _require(caught, "M18_REPORT", "verify_archived_results missed tampered report count")
        _record("M18", "Tampered popper_report.json count caught by verify_archived_results", m18)

        # M19: Tampered witness operator vs corpus caught by verify_archived_results
        def m19() -> None:
            rdir = td / "res_m19"
            shutil.copytree(_HERE / "results", rdir)
            for p_item in [rdir, *rdir.rglob("*")]:
                p_item.chmod(p_item.stat().st_mode | 0o200)
            wp = rdir / "falsification_witnesses.jsonl"
            lines = wp.read_text(encoding="utf-8").splitlines()
            first = json.loads(lines[0])
            first["op"] = ">=" if first["op"] != ">=" else "<="
            lines[0] = json.dumps(first, sort_keys=True)
            wp.write_text("\n".join(lines) + "\n", encoding="utf-8")
            caught = False
            try:
                rpm.verify_archived_results(_HERE / "corpus" / "conjectures_corpus.jsonl", rdir)
            except pf.PopperError as exc:
                caught = "WIT_CORPUS_MISMATCH" in str(exc)
            _require(caught, "M19_WIT_OP", "verify_archived_results missed witness/corpus op tamper")
        _record("M19", "Tampered witness operator vs corpus caught by verify_archived_results", m19)

        # M20: AST hygiene check (0 bare asserts, 0 eval/exec) + non-vacuity self-check
        def m20() -> None:
            py_files = sorted(_HERE.glob("*.py"))
            _require(len(py_files) >= 4, "M20_COUNT", f"Expected >= 4 python files, found {len(py_files)}")
            for pf_path in py_files:
                al, el = _scan_python_ast_hygiene(pf_path.read_text(encoding="utf-8"))
                _require(not al, "M20_ASSERT", f"Bare assert found in {pf_path.name} lines {al}")
                _require(not el, "M20_EVAL", f"eval/exec found in {pf_path.name} lines {el}")
            # Non-vacuity: verify detector catches injected bare assert and eval
            al_syn, el_syn = _scan_python_ast_hygiene("def f(x):\n    assert x > 0\n    return eval('x')\n")
            _require(al_syn == [2] and el_syn == [3], "M20_NONVAC", "AST detector failed synthetic trap")
        _record("M20", "AST bare-assert & eval/exec scan clean + synthetic trap caught", m20)

    print(f"POPPER_MUTATION_SUITE_OK ({len(results)}/20 mutants killed, 100.0% kill rate)")
    for mid, desc in results:
        print(f"  [KILLED] {mid}: {desc}")
    return 0


if __name__ == "__main__":
    sys.exit(run_all_mutations())
