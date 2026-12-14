#!/usr/bin/env python3
"""Nebius Token Factory Batch Conjecture-Generation Adapter (Fail-Closed).

Stdlib-only chat-completions HTTP batch adapter with:
  - Strict environment-variable-only authentication (NEBIUS_API_KEY; never reads
    local credential stores or secret files).
  - Exact integer micro-USD spend accounting with a hard $8.00 (800 cents) cap
    enforced before every request.
  - Strict schema and recursive-descent DSL validation via popper_falsifier
    (zero eval(), zero bare assert statements).
  - Self-contained loopback HTTP unit test (--selftest) requiring zero network
    access and zero API credits.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, List, Optional, Tuple

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import popper_falsifier as pf


DEFAULT_API_BASE = "https://api.studio.nebius.com/v1"
DEFAULT_MODEL = "conjecture-generator-batch"
HARD_MAX_BUDGET_CENTS = 800  # Hard $8.00 USD ceiling
MICROUSD_PER_CENT = 10_000   # $0.01 = 10,000 micro-USD


class NebiusAdapterError(Exception):
    """Fail-closed adapter or response validation error."""


class NebiusBudgetError(NebiusAdapterError):
    """Raised when a batch request would exceed the hard spend cap."""


def _require(cond: bool, code: str, msg: str, err_cls: type = NebiusAdapterError) -> None:
    if not cond:
        raise err_cls(f"[{code}] {msg}")


@dataclass(frozen=True)
class RateCard:
    """Exact integer pricing in micro-USD per 1,000,000 tokens.
    Default conservative open-weight batch pricing: $0.20/1M input, $0.60/1M output.
    """
    input_microusd_per_1m: int = 200_000
    output_microusd_per_1m: int = 600_000


def estimate_cost_microusd(
    input_tokens: int,
    output_tokens: int,
    rates: RateCard = RateCard(),
) -> int:
    """Ceiling integer micro-USD cost for (input_tokens, output_tokens)."""
    _require(input_tokens >= 0 and output_tokens >= 0, "NEG_TOKENS", "Token counts must be >= 0")
    in_num = input_tokens * rates.input_microusd_per_1m
    out_num = output_tokens * rates.output_microusd_per_1m
    in_cost = (in_num + 999_999) // 1_000_000
    out_cost = (out_num + 999_999) // 1_000_000
    return in_cost + out_cost


def build_generation_prompt(family: str, count: int, seed_tag: str) -> str:
    """Build a strict JSON-only prompt describing exact domain atoms for one family."""
    _require(family in pf.FAMILY_DOMAINS, "BAD_FAMILY", f"Unknown family: {family}")
    _require(1 <= count <= 200, "BAD_COUNT", f"Batch count must be in [1, 200], got {count}")
    lines = [
        f"Generate exactly {count} distinct mathematical conjecture inequalities for family {family} (batch={seed_tag}).",
        "Return ONLY a JSON array of objects with keys: family, domain, title, lhs_expr, op, rhs_expr, confidence, novelty_tag.",
        "Allowed operators: <=, >=, <, >, ==. Allowed functions: abs(x), min(a,b), max(a,b). Allowed power: ^k for integer k in [0,6].",
        "Use integer constants only (no floats or decimals). Available domains and exact atoms:",
    ]
    for dom in pf.FAMILY_DOMAINS[family]:
        atoms = ", ".join(pf.DOMAIN_ATOMS[dom])
        lines.append(f"  - {dom}: {atoms}")
    return "\n".join(lines)


def parse_and_validate_batch_response(
    raw_content: str,
    source_label: str,
    id_prefix: str,
) -> Tuple[List[Dict[str, object]], List[str]]:
    """Extract JSON conjecture objects from model text and validate strictly via AST parser."""
    cleaned = re.sub(r"```(?:json)?", "", raw_content)
    decoder = json.JSONDecoder()
    raw_objs: List[Dict[str, object]] = []
    idx = 0
    while idx < len(cleaned):
        pos = cleaned.find("{", idx)
        if pos == -1:
            break
        try:
            obj, end = decoder.raw_decode(cleaned, pos)
            if isinstance(obj, dict) and "domain" in obj and "lhs_expr" in obj and "rhs_expr" in obj:
                raw_objs.append(obj)
            idx = end
        except ValueError:
            idx = pos + 1

    accepted: List[Dict[str, object]] = []
    rejected: List[str] = []
    seen_keys = set()
    for obj in raw_objs:
        spec = dict(obj)
        dom = str(spec.get("domain", ""))
        if "family" not in spec and dom in pf.DOMAIN_TO_FAMILY:
            spec["family"] = pf.DOMAIN_TO_FAMILY[dom]
        if "title" not in spec:
            spec["title"] = f"{spec.get('lhs_expr', '')} {spec.get('op', '')} {spec.get('rhs_expr', '')}"
        spec["id"] = f"{id_prefix}_{len(accepted) + 1:04d}"
        spec["source"] = source_label
        conf = spec.get("confidence", 0.5)
        try:
            conf_f = float(conf)
            if not (0.0 <= conf_f <= 1.0):
                conf_f = 0.5
        except (TypeError, ValueError):
            conf_f = 0.5
        spec["confidence"] = round(conf_f, 4)
        nov = str(spec.get("novelty_tag", "N0"))
        spec["novelty_tag"] = nov if nov in ("N0", "N1") else "N0"

        dedup_key = (dom, str(spec.get("lhs_expr")), str(spec.get("op")), str(spec.get("rhs_expr")))
        if dedup_key in seen_keys:
            rejected.append("DUPLICATE_SPEC")
            continue
        try:
            pf.validate_conjecture_spec(spec)
            seen_keys.add(dedup_key)
            accepted.append(spec)
        except pf.PopperError as exc:
            rejected.append(str(exc))
    return accepted, rejected


class NebiusBatchClient:
    """Fail-closed Nebius Token Factory chat-completions batch client."""

    def __init__(
        self,
        api_base: Optional[str] = None,
        api_key: Optional[str] = None,
        model: str = DEFAULT_MODEL,
        max_budget_cents: int = HARD_MAX_BUDGET_CENTS,
        rates: RateCard = RateCard(),
        timeout_sec: int = 60,
    ) -> None:
        _require(
            isinstance(max_budget_cents, int)
            and not isinstance(max_budget_cents, bool)
            and 1 <= max_budget_cents <= HARD_MAX_BUDGET_CENTS,
            "BUDGET_CAP_EXCEEDED",
            f"max_budget_cents={max_budget_cents} exceeds hard cap {HARD_MAX_BUDGET_CENTS}",
            NebiusBudgetError,
        )
        self.api_base = (api_base or os.environ.get("NEBIUS_API_BASE") or DEFAULT_API_BASE).rstrip("/")
        parsed_base = urllib.parse.urlparse(self.api_base)
        _require(
            parsed_base.scheme in ("http", "https") and bool(parsed_base.netloc),
            "INVALID_API_BASE",
            f"NEBIUS_API_BASE must use http:// or https:// with a host, got {self.api_base!r}",
        )
        self.api_key = api_key if api_key is not None else os.environ.get("NEBIUS_API_KEY", "").strip()
        self.model = model
        self.max_budget_microusd = max_budget_cents * MICROUSD_PER_CENT
        self.rates = rates
        self.timeout_sec = timeout_sec
        self.spent_microusd = 0
        self.calls_completed = 0

    def request_batch(
        self,
        family: str,
        count: int,
        seed_tag: str,
        max_output_tokens: int = 4096,
        source_label: str = "nebius_batch",
    ) -> Dict[str, object]:
        _require(bool(self.api_key), "MISSING_API_KEY", "NEBIUS_API_KEY is not set in environment")
        prompt = build_generation_prompt(family, count, seed_tag)
        est_in_tokens = max(256, len(prompt) // 3 + 128)
        est_cost = estimate_cost_microusd(est_in_tokens, max_output_tokens, self.rates)
        _require(
            self.spent_microusd + est_cost <= self.max_budget_microusd,
            "BUDGET_CAP_EXCEEDED",
            f"Projected spend {self.spent_microusd + est_cost} micro-USD exceeds cap {self.max_budget_microusd}",
            NebiusBudgetError,
        )

        payload = {
            "model": self.model,
            "temperature": 0.7,
            "max_tokens": max_output_tokens,
            "messages": [
                {"role": "system", "content": "Output strict JSON arrays of typed mathematical conjectures only."},
                {"role": "user", "content": prompt},
            ],
        }
        body = json.dumps(payload).encode("utf-8")
        url = f"{self.api_base}/chat/completions"
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                status = getattr(resp, "status", 200)
                _require(status == 200, "HTTP_ERROR", f"Unexpected HTTP status {status}")
                raw_resp = resp.read().decode("utf-8")
        except urllib.error.URLError as exc:
            raise NebiusAdapterError(f"[HTTP_ERROR] Request failed: {exc}") from exc

        try:
            parsed = json.loads(raw_resp)
        except ValueError as exc:
            raise NebiusAdapterError(f"[BAD_JSON] Malformed JSON response: {exc}") from exc

        choices = parsed.get("choices")
        _require(isinstance(choices, list) and len(choices) >= 1, "BAD_CHOICES", "Missing choices array")
        msg = choices[0].get("message", {})
        content = msg.get("content", "")
        _require(isinstance(content, str), "BAD_CONTENT", "Response message.content must be string")

        usage = parsed.get("usage", {})
        in_tok = int(usage.get("prompt_tokens", est_in_tokens))
        out_tok = int(usage.get("completion_tokens", max(1, len(content) // 4)))
        actual_cost = estimate_cost_microusd(in_tok, out_tok, self.rates)
        self.spent_microusd += actual_cost
        self.calls_completed += 1

        accepted, rejected = parse_and_validate_batch_response(
            content, source_label=source_label, id_prefix=f"{source_label}_{seed_tag}"
        )
        return {
            "accepted": accepted,
            "rejected_count": len(rejected),
            "rejected_reasons": rejected[:10],
            "prompt_tokens": in_tok,
            "completion_tokens": out_tok,
            "cost_microusd": actual_cost,
            "cumulative_spent_microusd": self.spent_microusd,
        }


def _selftest() -> None:
    """Run loopback HTTP mock unit tests verifying parsing, validation, and hard spend caps."""
    mock_conjectures = [
        {
            "family": "A_spectral_schur",
            "domain": "sym2_pd",
            "title": "Valid AM-GM trace-det bound",
            "lhs_expr": "tr^2",
            "op": ">=",
            "rhs_expr": "4 * det",
            "confidence": 0.95,
            "novelty_tag": "N0",
        },
        {
            "family": "B_fwht_quant",
            "domain": "fwht_h4",
            "title": "Valid Parseval identity",
            "lhs_expr": "y_l2sq",
            "op": "==",
            "rhs_expr": "n * x_l2sq",
            "confidence": 0.99,
            "novelty_tag": "N0",
        },
        {
            "family": "A_spectral_schur",
            "domain": "sym2_pd",
            "title": "Injected unsafe eval expression (must be rejected)",
            "lhs_expr": "__import__('os').system('id')",
            "op": "<=",
            "rhs_expr": "tr",
            "confidence": 0.50,
            "novelty_tag": "N1",
        },
        {
            "family": "C_number_theory",
            "domain": "nat_ge_2",
            "title": "Injected float literal (must be rejected)",
            "lhs_expr": "phi",
            "op": "<=",
            "rhs_expr": "0.5 * n",
            "confidence": 0.50,
            "novelty_tag": "N0",
        },
    ]

    class _MockHandler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            _ = self.rfile.read(length)
            resp_obj = {
                "id": "mock-batch-1",
                "choices": [{"message": {"role": "assistant", "content": json.dumps(mock_conjectures)}}],
                "usage": {"prompt_tokens": 500, "completion_tokens": 400},
            }
            payload = json.dumps(resp_obj).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, fmt: str, *args: object) -> None:
            return

    server = HTTPServer(("127.0.0.1", 0), _MockHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        # Test 1: Hard cap > $8.00 rejected at construction
        cap_rejected = False
        try:
            NebiusBatchClient(api_base=f"http://127.0.0.1:{port}/v1", api_key="test-key", max_budget_cents=801)
        except NebiusBudgetError:
            cap_rejected = True
        _require(cap_rejected, "SELF_CAP_INIT", "Expected max_budget_cents=801 to be rejected")

        # Test 2: Missing API key rejected fail-closed before HTTP call
        no_key_rejected = False
        try:
            c_nokey = NebiusBatchClient(api_base=f"http://127.0.0.1:{port}/v1", api_key="")
            c_nokey.request_batch("A_spectral_schur", 2, "t0")
        except NebiusAdapterError as exc:
            no_key_rejected = "MISSING_API_KEY" in str(exc)
        _require(no_key_rejected, "SELF_NOKEY", "Expected empty API key to fail closed")

        # Test 3: Loopback batch parses 2 valid and rejects 2 unsafe conjectures
        client = NebiusBatchClient(api_base=f"http://127.0.0.1:{port}/v1", api_key="loopback-test")
        res = client.request_batch("A_spectral_schur", 4, "t1", max_output_tokens=1024)
        _require(len(res["accepted"]) == 2, "SELF_ACC", f"Expected 2 accepted, got {len(res['accepted'])}")
        _require(res["rejected_count"] == 2, "SELF_REJ", f"Expected 2 rejected, got {res['rejected_count']}")
        _require(res["cost_microusd"] > 0, "SELF_COST", "Expected positive integer micro-USD cost")

        # Test 4: Budget exhaustion mid-session halts before next HTTP request
        tight_client = NebiusBatchClient(
            api_base=f"http://127.0.0.1:{port}/v1",
            api_key="loopback-test",
            max_budget_cents=1,
            rates=RateCard(input_microusd_per_1m=10_000_000, output_microusd_per_1m=10_000_000),
        )
        over_cap_blocked = False
        try:
            tight_client.request_batch("A_spectral_schur", 4, "t2", max_output_tokens=2000)
        except NebiusBudgetError:
            over_cap_blocked = True
        _require(over_cap_blocked, "SELF_MIDCAP", "Expected projected over-cap request to fail closed")
    finally:
        server.shutdown()
        server.server_close()

    print("NEBIUS_BATCH_ADAPTER_SELFTEST_OK (4/4 checks passed, hard_cap_cents=800)")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Nebius Token Factory batch conjecture adapter.")
    parser.add_argument("--selftest", action="store_true", help="Run local loopback HTTP unit tests.")
    parser.add_argument("--dry-run", action="store_true", help="Print budget plan without network calls.")
    parser.add_argument("--family", default="A_spectral_schur", choices=sorted(pf.FAMILY_DOMAINS.keys()))
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--max-budget-cents", type=int, default=HARD_MAX_BUDGET_CENTS)
    args = parser.parse_args(argv)

    if args.selftest:
        _selftest()
        return 0
    if args.dry_run:
        _require(
            isinstance(args.max_budget_cents, int)
            and not isinstance(args.max_budget_cents, bool)
            and 1 <= args.max_budget_cents <= HARD_MAX_BUDGET_CENTS,
            "BUDGET_CAP_EXCEEDED",
            f"max_budget_cents={args.max_budget_cents} exceeds hard cap {HARD_MAX_BUDGET_CENTS}",
            NebiusBudgetError,
        )
        api_base = (os.environ.get("NEBIUS_API_BASE") or DEFAULT_API_BASE).rstrip("/")
        parsed_base = urllib.parse.urlparse(api_base)
        _require(
            parsed_base.scheme in ("http", "https") and bool(parsed_base.netloc),
            "INVALID_API_BASE",
            f"NEBIUS_API_BASE must use http:// or https:// with a host, got {api_base!r}",
        )
        prompt = build_generation_prompt(args.family, args.count, "dryrun")
        est_cost = estimate_cost_microusd(max(256, len(prompt) // 3 + 128), 4096)
        has_key = bool(os.environ.get("NEBIUS_API_KEY", "").strip())
        print(json.dumps({
            "mode": "dry_run",
            "api_base": api_base,
            "api_key_present_in_env": has_key,
            "family": args.family,
            "count": args.count,
            "hard_cap_cents": HARD_MAX_BUDGET_CENTS,
            "requested_cap_cents": args.max_budget_cents,
            "estimated_batch_cost_microusd": est_cost,
        }, indent=2))
        return 0
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
