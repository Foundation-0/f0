#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1

echo "== [1/6] Static AST hygiene (0 bare asserts, 0 eval/exec) =="
python3 -I -B - << 'PY'
import ast
from pathlib import Path
import sys

here = Path(".")
py_files = sorted(here.glob("*.py"))
if len(py_files) < 5:
    raise SystemExit(f"Expected >= 5 Python modules, found {len(py_files)}")
for p in py_files:
    tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            raise SystemExit(f"Bare assert forbidden: {p}:{node.lineno}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
            raise SystemExit(f"eval/exec forbidden: {p}:{node.lineno}")
print(f"AST_HYGIENE_OK ({len(py_files)} files, 0 bare asserts, 0 eval/exec)")
PY

echo "== [2/6] SHA256SUMS integrity verification =="
sha256sum -c SHA256SUMS

echo "== [3/6] 3-mode Python -I parity (-I -B, -I -O -B, -I -B -W error) =="
for mode in "-I -B" "-I -O -B" "-I -B -W error"; do
    echo "  -- Python mode: ${mode} --"
    # shellcheck disable=SC2086
    python3 ${mode} popper_falsifier.py
    # shellcheck disable=SC2086
    python3 ${mode} nebius_batch_adapter.py --selftest
    # shellcheck disable=SC2086
    python3 ${mode} run_popper_machine.py --verify-only
    # shellcheck disable=SC2086
    python3 ${mode} test_popper_mutations.py
done

echo "== [4/6] Direct C11 -O2 -Wall -Wextra -Werror + ASan/UBSan witness replay =="
TMP_BUILD="$(mktemp -d)"
trap 'rm -rf "$TMP_BUILD"' EXIT

gcc -std=c11 -O2 -Wall -Wextra -Werror -o "${TMP_BUILD}/popper_o2" src/popper_falsifier.c -lm
"${TMP_BUILD}/popper_o2" --verify-witnesses results/falsification_witnesses.jsonl

gcc -std=c11 -O1 -g -Wall -Wextra -Werror -fsanitize=address,undefined -o "${TMP_BUILD}/popper_asan" src/popper_falsifier.c -lm
"${TMP_BUILD}/popper_asan" --verify-witnesses results/falsification_witnesses.jsonl

echo "== [5/6] Corpus reproducibility check (in isolated tempdir) =="
python3 -I -B generate_conjectures.py --out "${TMP_BUILD}/corpus_repro.jsonl"
cmp -s "${TMP_BUILD}/corpus_repro.jsonl" corpus/conjectures_corpus.jsonl
echo "CORPUS_REPRO_EXACT_MATCH=1"

echo "== [6/6] Bytecode hygiene check (0 __pycache__ / .pyc) =="
if find . -name "__pycache__" -o -name "*.pyc" | grep -q .; then
    echo "ERROR: Found Python bytecode artifacts in study directory" >&2
    exit 1
fi

echo "POPPER_MACHINE_CHECK_SH_5WAY_PASS=1"
