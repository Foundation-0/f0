#!/usr/bin/env bash
set -euo pipefail

STUDY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export CUDA_VISIBLE_DEVICES=""
export PYTHONDONTWRITEBYTECODE=1

TMP_WORK="$(mktemp -d "${TMPDIR:-/tmp}/wilkinson_tube_unif.XXXXXX")"
trap 'rm -rf "$TMP_WORK"' EXIT

echo "[1/7] Compiling ISO C11 exact oracle (-O2 and ASan/UBSan, zero -lm)..."
gcc -std=c11 -O2 -Wall -Wextra -Werror -pedantic-errors \
    -o "$TMP_WORK/tube_o2" "$STUDY_DIR/c/universal_tube_check.c"
gcc -std=c11 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer \
    -Wall -Wextra -Werror -pedantic-errors \
    -o "$TMP_WORK/tube_san" "$STUDY_DIR/c/universal_tube_check.c"

echo "[2/7] Auditing C11 source for zero floats, zero <math.h>, and zero explicit dynamic allocation..."
python3 -I -B - "$STUDY_DIR/c/universal_tube_check.c" << 'PY'
import re, sys
with open(sys.argv[1], "r", encoding="utf-8") as fh:
    src = fh.read()
# Strip C block comments, line comments, and string literals
src_clean = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
src_clean = re.sub(r"//[^\n]*", " ", src_clean)
src_clean = re.sub(r'"(?:\\.|[^"\\])*"', '""', src_clean)
banned = [
    (r"\bfloat\b", "float type"),
    (r"\bdouble\b", "double type"),
    (r"math\.h", "math.h header"),
    (r"\b(malloc|calloc|realloc|free)\b", "dynamic allocation"),
]
errs = []
for pat, label in banned:
    if re.search(pat, src_clean):
        errs.append(f"C11 purity violation: {label}")
if errs:
    sys.stderr.write("\n".join(errs) + "\n")
    sys.exit(1)
print("C11_PURITY: PASS (0 floats, 0 math.h, 0 explicit dynamic allocation)")
PY

echo "[3/7] Running 5-way byte-identical parity (3 Python modes + C11 -O2 + C11 ASan/UBSan)..."
python3 -I -B "$STUDY_DIR/python/universal_tube_oracle.py" \
    --verify --check-json "$STUDY_DIR/results/unification_summary.json" \
    --dump-stream "$TMP_WORK/stream.txt" > "$TMP_WORK/py1.out"
python3 -I -O -B "$STUDY_DIR/python/universal_tube_oracle.py" \
    --verify --check-json "$STUDY_DIR/results/unification_summary.json" > "$TMP_WORK/py2.out"
python3 -I -B -W error "$STUDY_DIR/python/universal_tube_oracle.py" \
    --verify --check-json "$STUDY_DIR/results/unification_summary.json" > "$TMP_WORK/py3.out"
"$TMP_WORK/tube_o2" --verify > "$TMP_WORK/c_o2.out"
"$TMP_WORK/tube_san" --verify > "$TMP_WORK/c_san.out"

diff -u "$TMP_WORK/py1.out" "$TMP_WORK/py2.out"
diff -u "$TMP_WORK/py1.out" "$TMP_WORK/py3.out"
diff -u "$TMP_WORK/py1.out" "$TMP_WORK/c_o2.out"
diff -u "$TMP_WORK/py1.out" "$TMP_WORK/c_san.out"
echo "5-WAY_PARITY: PASS (byte-identical canonical report & SHA-256 verdict stream)"

echo "[4/7] Verifying raw decision stream independently in Python and C11..."
python3 -I -B "$STUDY_DIR/python/universal_tube_oracle.py" --verify-stream "$TMP_WORK/stream.txt"
"$TMP_WORK/tube_o2" --verify-stream "$TMP_WORK/stream.txt"
"$TMP_WORK/tube_san" --verify-stream "$TMP_WORK/stream.txt"

echo "[5/7] Running 20-mutation adversarial suite across 3 Python modes + C11 (-O2 & ASan/UBSan)..."
python3 -I -B "$STUDY_DIR/tests/test_universal_tube_mutations.py" \
    --c-bin "$TMP_WORK/tube_o2" --c-bin "$TMP_WORK/tube_san" > "$TMP_WORK/mut1.out"
python3 -I -O -B "$STUDY_DIR/tests/test_universal_tube_mutations.py" \
    --c-bin "$TMP_WORK/tube_o2" --c-bin "$TMP_WORK/tube_san" > "$TMP_WORK/mut2.out"
python3 -I -B -W error "$STUDY_DIR/tests/test_universal_tube_mutations.py" \
    --c-bin "$TMP_WORK/tube_o2" --c-bin "$TMP_WORK/tube_san" > "$TMP_WORK/mut3.out"
diff -u "$TMP_WORK/mut1.out" "$TMP_WORK/mut2.out"
diff -u "$TMP_WORK/mut1.out" "$TMP_WORK/mut3.out"
tail -n 3 "$TMP_WORK/mut1.out"

echo "[6/7] Checking zero __pycache__ artifacts..."
if find "$STUDY_DIR" -name '__pycache__' -o -name '*.pyc' | grep -q .; then
    echo "ERROR: __pycache__ or .pyc found inside $STUDY_DIR" >&2
    exit 1
fi
echo "PYCACHE_CHECK: PASS (0 bytecode artifacts)"

echo "[7/7] Verifying SHA256SUMS integrity..."
(cd "$STUDY_DIR" && sha256sum -c SHA256SUMS)

echo "ALL CHECKS PASSED."
