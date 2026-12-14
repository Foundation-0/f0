#!/usr/bin/env python3
"""Adversarial negative-control mutation suite for verify_preregistration.py (0 bare asserts)."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import shutil
import sys
import tempfile
from typing import Any, Callable

PROGRAM_DIR = pathlib.Path(__file__).resolve().parent
PACKAGE_FILES: tuple[str, ...] = (
    "PREREGISTRATION.md",
    "README.md",
    "preregistration_manifest.json",
    "verify_preregistration.py",
    "test_preregistration_mutations.py",
    "SHA256SUMS",
)


def _load_verifier() -> Any:
    verifier_path = PROGRAM_DIR / "verify_preregistration.py"
    spec = importlib.util.spec_from_file_location("verify_preregistration_mod", verifier_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"failed to load verifier module from {verifier_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_manifest(work_dir: pathlib.Path) -> dict[str, Any]:
    return json.loads((work_dir / "preregistration_manifest.json").read_text(encoding="utf-8"))


def _save_manifest(work_dir: pathlib.Path, data: dict[str, Any]) -> None:
    (work_dir / "preregistration_manifest.json").write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf-8"
    )


def _mut_v1_activated(work_dir: pathlib.Path) -> None:
    data = _load_manifest(work_dir)
    data["vectors"][0]["status"] = "ACTIVE"
    _save_manifest(work_dir, data)


def _mut_v1_nonzero_budget(work_dir: pathlib.Path) -> None:
    data = _load_manifest(work_dir)
    data["vectors"][0]["allocation_cents"]["daytona"] = 1
    data["vectors"][0]["total_allocation_cents"] = 1
    data["reserve_pool"]["allocation_cents"]["daytona"] -= 1
    data["reserve_pool"]["total_allocation_cents"] -= 1
    _save_manifest(work_dir, data)


def _mut_v1_cloud_exec_true(work_dir: pathlib.Path) -> None:
    data = _load_manifest(work_dir)
    data["vectors"][0]["allow_cloud_execution"] = True
    _save_manifest(work_dir, data)


def _mut_pool_column_mismatch(work_dir: pathlib.Path) -> None:
    data = _load_manifest(work_dir)
    data["vectors"][1]["allocation_cents"]["daytona"] += 1
    data["vectors"][1]["total_allocation_cents"] += 1
    _save_manifest(work_dir, data)


def _mut_grand_total_mismatch(work_dir: pathlib.Path) -> None:
    data = _load_manifest(work_dir)
    data["total_budget_cents"] += 100
    _save_manifest(work_dir, data)


def _mut_reserve_below_floor(work_dir: pathlib.Path) -> None:
    data = _load_manifest(work_dir)
    shift = 2000
    data["reserve_pool"]["allocation_cents"]["daytona"] -= shift
    data["reserve_pool"]["total_allocation_cents"] -= shift
    data["vectors"][1]["allocation_cents"]["daytona"] += shift
    data["vectors"][1]["total_allocation_cents"] += shift
    _save_manifest(work_dir, data)


def _mut_missing_kill_gate(work_dir: pathlib.Path) -> None:
    data = _load_manifest(work_dir)
    data["vectors"][2]["kill_gates"] = []
    _save_manifest(work_dir, data)


def _mut_missing_matched_null(work_dir: pathlib.Path) -> None:
    data = _load_manifest(work_dir)
    data["vectors"][3]["matched_nulls"] = []
    _save_manifest(work_dir, data)


def _mut_bool_as_int_injection(work_dir: pathlib.Path) -> None:
    data = _load_manifest(work_dir)
    data["vectors"][0]["priority"] = False
    _save_manifest(work_dir, data)


def _mut_wildcard_bio_sneak(work_dir: pathlib.Path) -> None:
    data = _load_manifest(work_dir)
    data["wild_card_addendum"][0]["bio_domain"] = True
    _save_manifest(work_dir, data)


def _mut_hygiene_internal_id_leak(work_dir: pathlib.Path) -> None:
    target = work_dir / "PREREGISTRATION.md"
    token = "EX" + "P-LEAK-99"
    target.write_text(target.read_text(encoding="utf-8") + f"\n{token}\n", encoding="utf-8")


def _mut_hygiene_host_path_leak(work_dir: pathlib.Path) -> None:
    target = work_dir / "README.md"
    leak = "/" + "ho" + "me/example/secret.txt"
    target.write_text(target.read_text(encoding="utf-8") + f"\n{leak}\n", encoding="utf-8")


def _mut_hygiene_vendor_name_leak(work_dir: pathlib.Path) -> None:
    target = work_dir / "PREREGISTRATION.md"
    leak = "clau" + "de"
    target.write_text(target.read_text(encoding="utf-8") + f"\n{leak}\n", encoding="utf-8")


def _mut_sha256_tamper(work_dir: pathlib.Path) -> None:
    target = work_dir / "PREREGISTRATION.md"
    target.write_text(target.read_text(encoding="utf-8") + "\n ", encoding="utf-8")


MUTATION_CASES: tuple[tuple[str, Callable[[pathlib.Path], None], bool, str], ...] = (
    ("v1_activated", _mut_v1_activated, False, "v1_policy_violation"),
    ("v1_nonzero_budget", _mut_v1_nonzero_budget, False, "v1_policy_violation"),
    ("v1_cloud_exec_true", _mut_v1_cloud_exec_true, False, "v1_policy_violation"),
    ("pool_column_mismatch", _mut_pool_column_mismatch, False, "budget_mismatch"),
    ("grand_total_mismatch", _mut_grand_total_mismatch, False, "budget_mismatch"),
    ("reserve_below_floor", _mut_reserve_below_floor, False, "reserve_floor_violation"),
    ("missing_kill_gate", _mut_missing_kill_gate, False, "completeness_error"),
    ("missing_matched_null", _mut_missing_matched_null, False, "completeness_error"),
    ("bool_as_int_injection", _mut_bool_as_int_injection, False, "type_error"),
    ("wildcard_bio_sneak", _mut_wildcard_bio_sneak, False, "bio_policy_violation"),
    ("hygiene_internal_id_leak", _mut_hygiene_internal_id_leak, False, "hygiene_violation"),
    ("hygiene_host_path_leak", _mut_hygiene_host_path_leak, False, "hygiene_violation"),
    ("hygiene_vendor_name_leak", _mut_hygiene_vendor_name_leak, False, "hygiene_violation"),
    ("sha256_tamper", _mut_sha256_tamper, True, "sha256_mismatch"),
)


def _copy_package(dest: pathlib.Path) -> None:
    for name in PACKAGE_FILES:
        src = PROGRAM_DIR / name
        if src.is_file():
            shutil.copy2(src, dest / name)


def run_suite() -> dict[str, Any]:
    verifier = _load_verifier()
    positive_receipt = verifier.verify_program(PROGRAM_DIR, check_sums=True)
    if positive_receipt.get("status") != "PASS":
        raise RuntimeError("positive_control_failed: unmodified package did not return PASS")

    results: list[dict[str, str]] = []
    for case_name, mutator, check_sums, expected_prefix in MUTATION_CASES:
        with tempfile.TemporaryDirectory(prefix="f0_prereg_mut_") as tmp_name:
            work_dir = pathlib.Path(tmp_name)
            _copy_package(work_dir)
            mutator(work_dir)
            try:
                verifier.verify_program(work_dir, check_sums=check_sums)
            except ValueError as exc:
                msg = str(exc)
                if not msg.startswith(expected_prefix):
                    raise RuntimeError(
                        f"unexpected_error_tag for {case_name}: expected {expected_prefix!r}, got {msg!r}"
                    ) from exc
                results.append({"case": case_name, "status": "REJECTED_AS_EXPECTED", "tag": expected_prefix})
            else:
                raise RuntimeError(f"mutation_escaped: {case_name} unexpectedly passed verification")

    return {
        "status": "PASS",
        "positive_control": "PASS",
        "mutations_tested": len(MUTATION_CASES),
        "mutations_rejected": len(results),
        "cases": results,
    }


def main() -> int:
    try:
        summary = run_suite()
    except RuntimeError as exc:
        sys.stderr.write(f"FAIL: {exc}\n")
        return 1
    sys.stdout.write(json.dumps(summary, sort_keys=True, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
