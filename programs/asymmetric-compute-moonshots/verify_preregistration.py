#!/usr/bin/env python3
"""Zero-dependency, zero-float validator for the five-vector preregistration package."""

from __future__ import annotations

import argparse
import fractions
import hashlib
import json
import pathlib
import re
import sys
from typing import Any

EXPECTED_POOLS: tuple[str, ...] = (
    "brev",
    "nebius_b300",
    "daytona",
    "baseten",
    "hf_cloud",
    "nebius_token_factory",
)
EXPECTED_VECTOR_IDS: tuple[str, ...] = ("V1", "V2", "V3", "V4", "V5")
EXPECTED_WILDCARD_IDS: tuple[str, ...] = ("V6", "V7", "V8")
EXPECTED_SEALED_FILES: tuple[str, ...] = (
    "PREREGISTRATION.md",
    "README.md",
    "preregistration_manifest.json",
    "test_preregistration_mutations.py",
    "verify_preregistration.py",
)
PROSE_AND_MANIFEST_FILES: tuple[str, ...] = (
    "PREREGISTRATION.md",
    "README.md",
    "preregistration_manifest.json",
)


def _build_hygiene_patterns() -> tuple[tuple[str, re.Pattern[str]], ...]:
    """Assemble hygiene regexes from split fragments to avoid self-matching literals."""
    patterns: list[tuple[str, str, int]] = [
        ("host_path_unix", r"(?:/" + "ho" + r"me/|/" + "Us" + r"ers/|/" + "ro" + r"ot/)[A-Za-z0-9._-]+", 0),
        ("host_path_win", r"[A-Za-z]:\\" + "Us" + r"ers\\", 0),
        ("internal_exp_id", r"\b" + "EX" + r"P-[A-Z0-9-]{2,}\b", 0),
        ("internal_lpi_id", r"\b" + "LP" + r"I-\d+\b", 0),
        ("internal_track_id", r"\b" + "Tra" + r"ck\s+S\d+\b", 0),
        ("internal_sop_id", r"\b" + "SO" + r"P-\d+[a-z]?\b", 0),
        ("internal_cs_id", r"\b" + "CS" + r"-\d+\b", 0),
        ("internal_audit_id", r"\b" + "AUD" + r"IT-[A-Z0-9-]{2,}\b", 0),
        ("internal_vibe_id", r"\b" + "VI" + r"BE-\d+\b", 0),
        ("secret_gh_token", r"\b(?:" + "gh" + r"p_|" + "gh" + r"o_|" + "gh" + r"s_)[A-Za-z0-9]{10,}\b", 0),
        ("secret_hf_token", r"\b" + "hf" + r"_[A-Za-z0-9]{12,}\b", 0),
        ("secret_sk_token", r"\b" + "sk" + r"-[A-Za-z0-9]{12,}\b", 0),
        ("secret_pem_header", r"-----BE" + r"GIN [A-Z ]+PRIVATE KEY-----", 0),
        ("frozen_repo_bleed", r"\b" + "ahra" + r"zzle/" + "ha" + r"lo\b", re.IGNORECASE),
        (
            "commercial_ai_vendor_or_cli",
            r"\b(?:"
            + "clau" + "de|"
            + "anthro" + "pic|"
            + "gem" + "ini|"
            + "open" + "ai|"
            + "gp" + "t-[0-9]|"
            + "co" + "dex|"
            + "mis" + "tral|"
            + "muse-" + "ember|"
            + "muse-" + "wonder|"
            + "qwen4-" + "max|"
            + "de" + "vin|"
            + "her" + "mes|"
            + "open" + "code|"
            + "command" + "code|"
            + "deep" + "mind"
            + r")\b",
            re.IGNORECASE,
        ),
    ]
    return tuple((name, re.compile(expr, flags)) for name, expr, flags in patterns)


HYGIENE_PATTERNS = _build_hygiene_patterns()
SECRET_AND_PATH_PATTERNS = tuple(
    item for item in HYGIENE_PATTERNS if item[0].startswith(("host_path_", "secret_", "frozen_repo_"))
)


def _require_non_bool_int(val: Any, label: str) -> int:
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValueError(f"type_error: {label} must be an integer (not bool)")
    return val


def _require_non_negative_int(val: Any, label: str) -> int:
    num = _require_non_bool_int(val, label)
    if num < 0:
        raise ValueError(f"range_error: {label} must be >= 0, got {num}")
    return num


def _require_bool(val: Any, label: str) -> bool:
    if not isinstance(val, bool):
        raise ValueError(f"type_error: {label} must be a boolean")
    return val


def _require_non_empty_str(val: Any, label: str) -> str:
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"type_error: {label} must be a non-empty string")
    return val


def _require_non_empty_str_list(val: Any, label: str) -> list[str]:
    if not isinstance(val, list) or not val:
        raise ValueError(f"completeness_error: {label} must be a non-empty list of strings")
    out: list[str] = []
    for idx, entry in enumerate(val):
        out.append(_require_non_empty_str(entry, f"{label}[{idx}]"))
    return out


def _require_pool_map(val: Any, label: str) -> dict[str, int]:
    if not isinstance(val, dict):
        raise ValueError(f"type_error: {label} must be a JSON object")
    if set(val.keys()) != set(EXPECTED_POOLS):
        raise ValueError(
            f"schema_error: {label} keys {sorted(val.keys())} != expected {sorted(EXPECTED_POOLS)}"
        )
    return {pool: _require_non_negative_int(val[pool], f"{label}.{pool}") for pool in EXPECTED_POOLS}


def _sha256_file(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _format_usd_cents(cents: int) -> str:
    dollars, rem = divmod(cents, 100)
    return f"${dollars}.{rem:02d}"


def _verify_hygiene(program_dir: pathlib.Path) -> int:
    files_scanned = 0
    for rel_name in PROSE_AND_MANIFEST_FILES:
        file_path = program_dir / rel_name
        if not file_path.is_file():
            raise ValueError(f"missing_file: {rel_name}")
        text = file_path.read_text(encoding="utf-8")
        for rule_name, pattern in HYGIENE_PATTERNS:
            match = pattern.search(text)
            if match is not None:
                raise ValueError(
                    f"hygiene_violation:{rule_name}: matched {match.group(0)!r} in {rel_name}"
                )
        files_scanned += 1

    for py_name in ("verify_preregistration.py", "test_preregistration_mutations.py"):
        py_path = program_dir / py_name
        if not py_path.is_file():
            raise ValueError(f"missing_file: {py_name}")
        text = py_path.read_text(encoding="utf-8")
        for rule_name, pattern in SECRET_AND_PATH_PATTERNS:
            match = pattern.search(text)
            if match is not None:
                raise ValueError(
                    f"hygiene_violation:{rule_name}: matched {match.group(0)!r} in {py_name}"
                )
        files_scanned += 1
    return files_scanned


def _verify_markdown_consistency(program_dir: pathlib.Path, total_cents: int) -> None:
    expected_total_str = _format_usd_cents(total_cents)
    for doc_name in ("README.md", "PREREGISTRATION.md"):
        doc_path = program_dir / doc_name
        if not doc_path.is_file():
            raise ValueError(f"missing_file: {doc_name}")
        text = doc_path.read_text(encoding="utf-8")
        if not text.strip():
            raise ValueError(f"empty_file: {doc_name}")
        if "SHELVED / DEFERRED" not in text:
            raise ValueError(f"doc_mismatch: {doc_name} missing Vector 1 SHELVED / DEFERRED lock")
        if expected_total_str not in text:
            raise ValueError(f"doc_mismatch: {doc_name} missing exact total {expected_total_str}")
        if "$0.00" not in text:
            raise ValueError(f"doc_mismatch: {doc_name} missing $0.00 Vector 1 budget cap")
        for idx in range(1, 6):
            if f"Vector {idx}" not in text:
                raise ValueError(f"doc_mismatch: {doc_name} missing Vector {idx}")


def _verify_sha256sums(program_dir: pathlib.Path, sealed_files: list[str]) -> dict[str, str]:
    sums_path = program_dir / "SHA256SUMS"
    if not sums_path.is_file():
        raise ValueError("missing_file: SHA256SUMS")
    lines = [line.rstrip("\n") for line in sums_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    parsed: dict[str, str] = {}
    for line in lines:
        parts = line.split("  ", 1)
        if len(parts) != 2:
            raise ValueError(f"sha256_format_error: malformed line {line!r}")
        digest_hex, filename = parts
        if len(digest_hex) != 64 or any(ch not in "0123456789abcdef" for ch in digest_hex):
            raise ValueError(f"sha256_format_error: invalid hex digest for {filename!r}")
        if filename in parsed:
            raise ValueError(f"sha256_duplicate_error: duplicate entry {filename!r}")
        parsed[filename] = digest_hex

    if sorted(parsed.keys()) != sorted(sealed_files):
        raise ValueError(
            f"sha256_set_mismatch: SHA256SUMS files {sorted(parsed.keys())} != sealed_files {sorted(sealed_files)}"
        )

    for filename in sealed_files:
        target = program_dir / filename
        if not target.is_file():
            raise ValueError(f"missing_sealed_file: {filename}")
        actual = _sha256_file(target)
        if actual != parsed[filename]:
            raise ValueError(
                f"sha256_mismatch: {filename} expected {parsed[filename]} got {actual}"
            )
    return parsed


def verify_program(program_dir: pathlib.Path, *, check_sums: bool = False) -> dict[str, Any]:
    manifest_path = program_dir / "preregistration_manifest.json"
    if not manifest_path.is_file():
        raise ValueError(f"missing_file: {manifest_path.name}")

    try:
        raw_text = manifest_path.read_text(encoding="utf-8")
        manifest = json.loads(raw_text)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"json_error: failed to load manifest: {exc}") from exc

    if not isinstance(manifest, dict):
        raise ValueError("schema_error: manifest root must be a JSON object")

    _require_non_empty_str(manifest.get("schema_version"), "schema_version")
    program_id = _require_non_empty_str(manifest.get("program_id"), "program_id")
    prereg_date = _require_non_empty_str(manifest.get("preregistration_date_utc"), "preregistration_date_utc")
    if manifest.get("claim_status") != "CLAIMED":
        raise ValueError("claim_status_error: pre-execution manifest claim_status must be 'CLAIMED'")
    if manifest.get("currency") != "USD_CENTS":
        raise ValueError("schema_error: currency must be 'USD_CENTS'")

    _require_non_empty_str_list(manifest.get("unifying_pipeline"), "unifying_pipeline")
    exclusions = _require_non_empty_str_list(manifest.get("spending_exclusions"), "spending_exclusions")
    if len(exclusions) < 6:
        raise ValueError("completeness_error: spending_exclusions must list at least 6 hard rules")

    pools = _require_pool_map(manifest.get("compute_pools_cents"), "compute_pools_cents")
    total_budget_cents = _require_non_negative_int(manifest.get("total_budget_cents"), "total_budget_cents")
    pool_sum = sum(pools.values())
    if pool_sum != total_budget_cents:
        raise ValueError(f"budget_mismatch: sum(compute_pools_cents)={pool_sum} != total_budget_cents={total_budget_cents}")
    if total_budget_cents <= 0:
        raise ValueError("budget_error: total_budget_cents must be positive")

    hf_env = manifest.get("hf_cloud_envelope_cents")
    if not isinstance(hf_env, dict):
        raise ValueError("schema_error: hf_cloud_envelope_cents must be a JSON object")
    hf_min = _require_non_negative_int(hf_env.get("min_cents"), "hf_cloud_envelope_cents.min_cents")
    hf_sel = _require_non_negative_int(hf_env.get("selected_cents"), "hf_cloud_envelope_cents.selected_cents")
    hf_max = _require_non_negative_int(hf_env.get("max_cents"), "hf_cloud_envelope_cents.max_cents")
    if not (hf_min <= hf_sel <= hf_max) or hf_sel != pools["hf_cloud"]:
        raise ValueError("budget_error: hf_cloud selected cents outside envelope or inconsistent with compute_pools_cents")

    phase0 = manifest.get("phase0_caps_cents")
    if not isinstance(phase0, dict):
        raise ValueError("schema_error: phase0_caps_cents must be a JSON object")
    null_cap = _require_non_negative_int(phase0.get("universal_null_gate_cap_cents"), "phase0.universal_null_gate_cap_cents")
    scarce_cap = _require_non_negative_int(phase0.get("scarce_silicon_cap_cents"), "phase0.scarce_silicon_cap_cents")
    combined_cap = _require_non_negative_int(phase0.get("combined_phase0_cap_cents"), "phase0.combined_phase0_cap_cents")
    if null_cap == 0 or null_cap > 3500:
        raise ValueError(f"phase0_error: universal_null_gate_cap_cents={null_cap} must lie in (0, 3500]")
    if scarce_cap != pools["brev"] + pools["nebius_b300"]:
        raise ValueError("phase0_error: scarce_silicon_cap_cents must equal brev + nebius_b300")
    if null_cap + scarce_cap != combined_cap:
        raise ValueError("phase0_error: combined_phase0_cap_cents mismatch")

    vectors = manifest.get("vectors")
    if not isinstance(vectors, list) or len(vectors) != len(EXPECTED_VECTOR_IDS):
        raise ValueError("schema_error: vectors must contain exactly 5 entries (V1..V5)")

    column_sums: dict[str, int] = {pool: 0 for pool in EXPECTED_POOLS}
    vector_totals_cents: dict[str, int] = {}

    for idx, vec in enumerate(vectors):
        if not isinstance(vec, dict):
            raise ValueError(f"schema_error: vectors[{idx}] must be an object")
        expected_id = EXPECTED_VECTOR_IDS[idx]
        if vec.get("id") != expected_id:
            raise ValueError(f"schema_error: vectors[{idx}].id={vec.get('id')!r} != {expected_id!r}")
        _require_non_empty_str(vec.get("title"), f"{expected_id}.title")
        _require_non_empty_str(vec.get("policy_note"), f"{expected_id}.policy_note")
        _require_non_empty_str_list(vec.get("bare_operators"), f"{expected_id}.bare_operators")
        _require_non_empty_str_list(vec.get("hypotheses"), f"{expected_id}.hypotheses")
        _require_non_empty_str_list(vec.get("primary_metrics"), f"{expected_id}.primary_metrics")
        _require_non_empty_str_list(vec.get("baselines"), f"{expected_id}.baselines")
        _require_non_empty_str_list(vec.get("matched_nulls"), f"{expected_id}.matched_nulls")
        _require_non_empty_str_list(vec.get("kill_gates"), f"{expected_id}.kill_gates")

        allow_exec = _require_bool(vec.get("allow_cloud_execution"), f"{expected_id}.allow_cloud_execution")
        bio_domain = _require_bool(vec.get("bio_domain"), f"{expected_id}.bio_domain")
        recheck_req = _require_bool(vec.get("stateless_recheck_required"), f"{expected_id}.stateless_recheck_required")
        priority = _require_non_negative_int(vec.get("priority"), f"{expected_id}.priority")
        alloc = _require_pool_map(vec.get("allocation_cents"), f"{expected_id}.allocation_cents")
        total_alloc = _require_non_negative_int(vec.get("total_allocation_cents"), f"{expected_id}.total_allocation_cents")

        if sum(alloc.values()) != total_alloc:
            raise ValueError(
                f"budget_mismatch: {expected_id} row sum {sum(alloc.values())} != total_allocation_cents {total_alloc}"
            )

        if expected_id == "V1":
            if vec.get("status") != "SHELVED":
                raise ValueError("v1_policy_violation: V1 status must be 'SHELVED'")
            if allow_exec is not False:
                raise ValueError("v1_policy_violation: V1 allow_cloud_execution must be false")
            if bio_domain is not True:
                raise ValueError("v1_policy_violation: V1 bio_domain must be true")
            if priority != 0:
                raise ValueError("v1_policy_violation: V1 priority must be 0")
            if vec.get("claim_status") != "OPEN":
                raise ValueError("v1_policy_violation: V1 claim_status must be 'OPEN'")
            if total_alloc != 0 or any(val != 0 for val in alloc.values()):
                raise ValueError("v1_policy_violation: V1 allocation must be strictly 0 cents across all pools")
        else:
            if vec.get("status") != "ACTIVE":
                raise ValueError(f"vector_status_error: {expected_id} status must be 'ACTIVE'")
            if allow_exec is not True:
                raise ValueError(f"vector_status_error: {expected_id} allow_cloud_execution must be true")
            if bio_domain is not False:
                raise ValueError(f"bio_policy_violation: active vector {expected_id} must have bio_domain=false")
            if priority != 1:
                raise ValueError(f"vector_status_error: {expected_id} priority must be 1")
            if vec.get("claim_status") != "CLAIMED":
                raise ValueError(f"claim_status_error: {expected_id} claim_status must be 'CLAIMED'")
            if recheck_req is not True:
                raise ValueError(f"verification_error: {expected_id} must require stateless microVM re-check")
            if total_alloc <= 0:
                raise ValueError(f"budget_error: active vector {expected_id} must have positive allocation")

        for pool in EXPECTED_POOLS:
            column_sums[pool] += alloc[pool]
        vector_totals_cents[expected_id] = total_alloc

    reserve = manifest.get("reserve_pool")
    if not isinstance(reserve, dict):
        raise ValueError("schema_error: reserve_pool must be a JSON object")
    if reserve.get("status") != "GATED_RESERVE":
        raise ValueError("schema_error: reserve_pool.status must be 'GATED_RESERVE'")
    _require_non_empty_str(reserve.get("unlock_condition"), "reserve_pool.unlock_condition")
    reserve_alloc = _require_pool_map(reserve.get("allocation_cents"), "reserve_pool.allocation_cents")
    reserve_total = _require_non_negative_int(reserve.get("total_allocation_cents"), "reserve_pool.total_allocation_cents")
    if sum(reserve_alloc.values()) != reserve_total:
        raise ValueError("budget_mismatch: reserve_pool row sum != total_allocation_cents")

    for pool in EXPECTED_POOLS:
        column_sums[pool] += reserve_alloc[pool]
        if column_sums[pool] != pools[pool]:
            raise ValueError(
                f"budget_mismatch: pool {pool} allocated {column_sums[pool]} != pool total {pools[pool]}"
            )

    grand_allocated = sum(vector_totals_cents.values()) + reserve_total
    if grand_allocated != total_budget_cents:
        raise ValueError(
            f"budget_mismatch: grand allocated {grand_allocated} != total_budget_cents {total_budget_cents}"
        )

    reserve_policy = manifest.get("reserve_policy")
    if not isinstance(reserve_policy, dict):
        raise ValueError("schema_error: reserve_policy must be a JSON object")
    min_num = _require_non_negative_int(reserve_policy.get("min_reserve_numerator"), "reserve_policy.min_reserve_numerator")
    min_den = _require_non_negative_int(reserve_policy.get("min_reserve_denominator"), "reserve_policy.min_reserve_denominator")
    if min_num <= 0 or min_den <= 0:
        raise ValueError("reserve_policy_error: numerator and denominator must be positive")
    if _require_bool(reserve_policy.get("hour_48_redeployment_required"), "reserve_policy.hour_48_redeployment_required") is not True:
        raise ValueError("reserve_policy_error: hour_48_redeployment_required must be true")

    reserve_ratio = fractions.Fraction(reserve_total, total_budget_cents)
    min_ratio = fractions.Fraction(min_num, min_den)
    if reserve_ratio < min_ratio:
        raise ValueError(
            f"reserve_floor_violation: reserve ratio {reserve_ratio} < required floor {min_ratio}"
        )

    wild_cards = manifest.get("wild_card_addendum")
    if not isinstance(wild_cards, list) or len(wild_cards) != len(EXPECTED_WILDCARD_IDS):
        raise ValueError("schema_error: wild_card_addendum must contain exactly V6, V7, V8")
    for idx, wc in enumerate(wild_cards):
        if not isinstance(wc, dict):
            raise ValueError(f"schema_error: wild_card_addendum[{idx}] must be an object")
        expected_wc_id = EXPECTED_WILDCARD_IDS[idx]
        if wc.get("id") != expected_wc_id:
            raise ValueError(f"schema_error: wild_card_addendum[{idx}].id != {expected_wc_id!r}")
        _require_non_empty_str(wc.get("title"), f"{expected_wc_id}.title")
        if wc.get("status") != "RESERVE_GATED":
            raise ValueError(f"wildcard_error: {expected_wc_id}.status must be 'RESERVE_GATED'")
        if _require_bool(wc.get("bio_domain"), f"{expected_wc_id}.bio_domain") is not False:
            raise ValueError(f"bio_policy_violation: wild card {expected_wc_id} must have bio_domain=false")
        if _require_bool(
            wc.get("allow_cloud_execution_before_reserve_unlock"),
            f"{expected_wc_id}.allow_cloud_execution_before_reserve_unlock",
        ) is not False:
            raise ValueError(f"wildcard_error: {expected_wc_id} cannot execute before reserve unlock")
        _require_non_empty_str_list(wc.get("bare_operators"), f"{expected_wc_id}.bare_operators")
        _require_non_empty_str(wc.get("matched_null"), f"{expected_wc_id}.matched_null")
        _require_non_empty_str(wc.get("kill_gate"), f"{expected_wc_id}.kill_gate")

    deferred_bio = manifest.get("deferred_bio_adjacent_candidates")
    if not isinstance(deferred_bio, list) or not deferred_bio:
        raise ValueError("schema_error: deferred_bio_adjacent_candidates must be a non-empty list")
    for idx, item in enumerate(deferred_bio):
        if not isinstance(item, dict):
            raise ValueError(f"schema_error: deferred_bio_adjacent_candidates[{idx}] must be an object")
        _require_non_empty_str(item.get("id"), f"deferred_bio[{idx}].id")
        _require_non_empty_str(item.get("title"), f"deferred_bio[{idx}].title")
        if item.get("status") != "SHELVED":
            raise ValueError(f"bio_policy_violation: deferred_bio[{idx}].status must be 'SHELVED'")
        if _require_bool(item.get("bio_domain"), f"deferred_bio[{idx}].bio_domain") is not True:
            raise ValueError(f"bio_policy_violation: deferred_bio[{idx}].bio_domain must be true")
        if _require_non_negative_int(item.get("budget_cents"), f"deferred_bio[{idx}].budget_cents") != 0:
            raise ValueError(f"bio_policy_violation: deferred_bio[{idx}].budget_cents must be 0")

    sealed_files = _require_non_empty_str_list(manifest.get("sealed_files"), "sealed_files")
    if tuple(sorted(sealed_files)) != tuple(sorted(EXPECTED_SEALED_FILES)):
        raise ValueError(
            f"schema_error: sealed_files {sorted(sealed_files)} != expected {sorted(EXPECTED_SEALED_FILES)}"
        )

    _verify_markdown_consistency(program_dir, total_budget_cents)
    hygiene_files_scanned = _verify_hygiene(program_dir)

    sums_verified = False
    sealed_count = len(sealed_files)
    if check_sums:
        _verify_sha256sums(program_dir, sealed_files)
        sums_verified = True

    return {
        "status": "PASS",
        "program_id": program_id,
        "preregistration_date_utc": prereg_date,
        "claim_status": "CLAIMED",
        "v1_shelved_zero_cents": True,
        "active_vectors": list(EXPECTED_VECTOR_IDS[1:]),
        "reserve_gated_wild_cards": list(EXPECTED_WILDCARD_IDS),
        "total_budget_cents": total_budget_cents,
        "total_budget_usd": _format_usd_cents(total_budget_cents),
        "vector_totals_cents": vector_totals_cents,
        "reserve_total_cents": reserve_total,
        "reserve_ratio_exact": f"{reserve_ratio.numerator}/{reserve_ratio.denominator}",
        "phase0_combined_cap_cents": combined_cap,
        "hygiene_files_scanned": hygiene_files_scanned,
        "sealed_files_count": sealed_count,
        "sha256sums_verified": sums_verified,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate five-vector preregistration package.")
    parser.add_argument(
        "--dir",
        type=pathlib.Path,
        default=pathlib.Path(__file__).resolve().parent,
        help="Path to preregistration package directory.",
    )
    parser.add_argument(
        "--check-sums",
        action="store_true",
        help="Verify SHA256SUMS cryptographic seal against all sealed package files.",
    )
    args = parser.parse_args(argv)
    try:
        receipt = verify_program(args.dir.resolve(), check_sums=args.check_sums)
    except ValueError as exc:
        sys.stderr.write(f"FAIL: {exc}\n")
        return 1
    sys.stdout.write(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
