#!/usr/bin/env python3
"""The Popper Machine — Exact Zero-Float Mathematical Falsification Engine.

Strictly typed recursive-descent AST evaluator over exact integers and
fractions.Fraction (zero eval(), zero floats in mathematical adjudication,
zero bare assert statements). Covers four orthogonal mathematical families:
  A. Spectral / Schur / Inertia / Kuramoto / M-Matrix inequalities
  B. Walsh-Hadamard (FWHT H4/H8/H16/MC-H16) norm-concentration & 4-bit bounds
  C. Number theory & additive combinatorics (sieve up to N=100,000, ABC, Sidon)
  D. Binary F2 linear & quantum CSS qLDPC rank/distance/weight inequalities
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import json
import math
import random
from typing import Dict, List, Optional, Sequence, Tuple


class PopperError(Exception):
    """Fail-closed exception for malformed conjectures, domains, or witnesses."""


class EvalDomainError(Exception):
    """Raised when an expression divides by zero or exceeds safe exponent bounds."""


def require(cond: bool, code: str, detail: str) -> None:
    if not cond:
        raise PopperError(f"[{code}] {detail}")


# =============================================================================
# 1. Canonical Families, Domains, and Exact Observable Schemas
# =============================================================================

FAMILY_DOMAINS: Dict[str, Tuple[str, ...]] = {
    "A_spectral_schur": (
        "sym2_pd",
        "sym3_pd",
        "m_matrix_3x3",
        "kuramoto_3cycle_pos",
        "kuramoto_3cycle_indef",
    ),
    "B_fwht_quant": (
        "fwht_h4",
        "fwht_h8",
        "fwht_h16",
        "fwht_h16_mc",
    ),
    "C_number_theory": (
        "nat_ge_2",
        "nat_pair_coprime",
        "sidon_set",
    ),
    "D_f2_coding": (
        "f2_linear_code",
        "f2_css_code",
    ),
}

DOMAIN_TO_FAMILY: Dict[str, str] = {
    dom: fam for fam, doms in FAMILY_DOMAINS.items() for dom in doms
}

_SYM3_ATOMS = (
    "tr",
    "e2",
    "det",
    "frob2",
    "tr3",
    "diag_prod",
    "schur1",
    "schur_tr",
    "schur_det",
    "gersh_min",
    "gersh_max",
    "diag_min",
    "diag_max",
    "tr_inv",
    "off_frob2",
)

_KURAMOTO_ATOMS = (
    "w12",
    "w23",
    "w31",
    "w_sum",
    "w_min",
    "w_max",
    "lap_tr",
    "lap_e2",
    "lred_tr",
    "lred_det",
    "neg_count",
    "pos_count",
    "kron_num",
    "kron_den",
    "m_matrix_flag",
)

_FWHT_ATOMS = (
    "n",
    "x_l1",
    "x_l2sq",
    "x_linf",
    "x_linfsq",
    "x_l4",
    "x_dc",
    "x_dcsq",
    "x_nnz",
    "y_l1",
    "y_l2sq",
    "y_linf",
    "y_linfsq",
    "y_l4",
    "y_ac_linfsq",
    "y_ac_l2sq",
    "y_nnz",
    "crest_x_sq",
    "crest_y_sq",
    "kurt_x",
    "kurt_y",
    "nnz_prod",
    "l1_prod_ratio",
    "dc_frac",
    "ac_frac",
    "q4_rel_mse_x",
    "q4_rel_mse_y",
)

DOMAIN_ATOMS: Dict[str, Tuple[str, ...]] = {
    "sym2_pd": (
        "tr",
        "det",
        "frob2",
        "schur",
        "diag_min",
        "diag_max",
        "off_abs",
        "gersh_min",
        "gersh_max",
        "disc",
        "tr_inv",
        "cond_proxy",
        "inv_diag_sum",
    ),
    "sym3_pd": _SYM3_ATOMS,
    "m_matrix_3x3": _SYM3_ATOMS
    + ("min_inv_entry", "max_inv_entry", "row_margin_min", "off_abs_sum"),
    "kuramoto_3cycle_pos": _KURAMOTO_ATOMS,
    "kuramoto_3cycle_indef": _KURAMOTO_ATOMS,
    "fwht_h4": _FWHT_ATOMS,
    "fwht_h8": _FWHT_ATOMS,
    "fwht_h16": _FWHT_ATOMS,
    "fwht_h16_mc": _FWHT_ATOMS,
    "nat_ge_2": (
        "n",
        "phi",
        "sigma",
        "tau",
        "omega",
        "big_omega",
        "rad",
        "lpf",
        "gpf",
        "mu",
        "mertens",
        "pi_n",
        "totient_sum",
        "es_min_x",
        "is_prime",
        "is_sqfree",
    ),
    "nat_pair_coprime": (
        "a",
        "b",
        "c",
        "rad_abc",
        "phi_a",
        "phi_b",
        "phi_c",
        "sigma_a",
        "sigma_b",
        "sigma_c",
        "tau_a",
        "tau_b",
        "tau_c",
        "omega_abc",
    ),
    "sidon_set": (
        "k",
        "span",
        "sumset_size",
        "diffset_size",
        "sum_elems",
        "gap_max",
        "gap_min",
    ),
    "f2_linear_code": (
        "n",
        "k",
        "d",
        "d_dual",
        "m",
        "w_row_min",
        "w_row_max",
        "h_row_max",
        "a_d",
        "sum_wt",
        "nz_cols",
        "even_flag",
        "self_orth_flag",
        "griesmer_rhs",
        "hamming_vol",
        "two_pow_m",
    ),
    "f2_css_code": (
        "n",
        "rx",
        "rz",
        "k",
        "dx",
        "dz",
        "d",
        "dx_stab_min",
        "wx",
        "wz",
        "w_max",
        "girth",
        "q_singleton_gap",
        "k_d2_over_n",
        "degen_flag",
    ),
}

VALID_OPS = ("<=", ">=", "<", ">", "==")
MAX_EXPONENT = 6


# =============================================================================
# 2. Strictly Typed Recursive-Descent Expression AST (ZERO eval())
# =============================================================================

@dataclass(frozen=True)
class ExprNode:
    kind: str  # "int", "var", "neg", "bin", "func"
    val: object
    args: Tuple["ExprNode", ...] = ()


def tokenize_expr(text: str) -> List[Tuple[str, str]]:
    require(isinstance(text, str) and len(text.strip()) > 0, "EXPR_EMPTY", "Empty expression")
    require(len(text) <= 512, "EXPR_LEN", "Expression exceeds 512 characters")
    tokens: List[Tuple[str, str]] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        if ch.isdigit():
            j = i
            while j < n and text[j].isdigit():
                j += 1
            if j < n and text[j] == ".":
                raise PopperError(f"[NO_FLOAT_LITERAL] Float literal disallowed in DSL: {text!r}")
            tokens.append(("INT", text[i:j]))
            i = j
            continue
        if ch.isalpha() or ch == "_":
            j = i
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            tokens.append(("IDENT", text[i:j]))
            i = j
            continue
        if ch in "+-*/^(),":
            tokens.append((ch, ch))
            i += 1
            continue
        raise PopperError(f"[BAD_CHAR] Disallowed character {ch!r} in expression {text!r}")
    tokens.append(("EOF", ""))
    return tokens


class _Parser:
    def __init__(self, tokens: List[Tuple[str, str]], allowed_atoms: Sequence[str]) -> None:
        self.tokens = tokens
        self.pos = 0
        self.allowed = set(allowed_atoms)

    def peek(self) -> Tuple[str, str]:
        return self.tokens[self.pos]

    def consume(self, expected: Optional[str] = None) -> Tuple[str, str]:
        tok = self.tokens[self.pos]
        if expected is not None and tok[0] != expected:
            raise PopperError(f"[PARSE_ERR] Expected {expected!r}, got {tok!r}")
        self.pos += 1
        return tok

    def parse(self) -> ExprNode:
        node = self.parse_add()
        if self.peek()[0] != "EOF":
            raise PopperError(f"[PARSE_TAIL] Unexpected trailing token {self.peek()!r}")
        return node

    def parse_add(self) -> ExprNode:
        node = self.parse_mul()
        while self.peek()[0] in ("+", "-"):
            op = self.consume()[0]
            rhs = self.parse_mul()
            node = ExprNode("bin", op, (node, rhs))
        return node

    def parse_mul(self) -> ExprNode:
        node = self.parse_unary()
        while self.peek()[0] in ("*", "/"):
            op = self.consume()[0]
            rhs = self.parse_unary()
            node = ExprNode("bin", op, (node, rhs))
        return node

    def parse_unary(self) -> ExprNode:
        if self.peek()[0] == "-":
            self.consume("-")
            return ExprNode("neg", "-", (self.parse_unary(),))
        if self.peek()[0] == "+":
            self.consume("+")
            return self.parse_unary()
        return self.parse_pow()

    def parse_pow(self) -> ExprNode:
        base = self.parse_atom()
        if self.peek()[0] == "^":
            self.consume("^")
            exp_tok = self.consume("INT")
            exp_val = int(exp_tok[1])
            require(
                0 <= exp_val <= MAX_EXPONENT,
                "EXP_RANGE",
                f"Exponent {exp_val} outside [0, {MAX_EXPONENT}]",
            )
            return ExprNode("bin", "^", (base, ExprNode("int", exp_val)))
        return base

    def parse_atom(self) -> ExprNode:
        kind, val = self.peek()
        if kind == "INT":
            self.consume("INT")
            iv = int(val)
            require(iv <= 10**12, "INT_LITERAL_RANGE", f"Literal too large: {iv}")
            return ExprNode("int", iv)
        if kind == "(":
            self.consume("(")
            inner = self.parse_add()
            self.consume(")")
            return inner
        if kind == "IDENT":
            self.consume("IDENT")
            if self.peek()[0] == "(":
                self.consume("(")
                args: List[ExprNode] = [self.parse_add()]
                while self.peek()[0] == ",":
                    self.consume(",")
                    args.append(self.parse_add())
                self.consume(")")
                if val == "abs":
                    require(len(args) == 1, "FUNC_ARITY", "abs() expects 1 argument")
                elif val in ("min", "max"):
                    require(len(args) == 2, "FUNC_ARITY", f"{val}() expects 2 arguments")
                else:
                    raise PopperError(f"[UNKNOWN_FUNC] Disallowed function {val!r}")
                return ExprNode("func", val, tuple(args))
            require(val in self.allowed, "UNKNOWN_ATOM", f"Unknown atom {val!r} for domain")
            return ExprNode("var", val)
        raise PopperError(f"[UNEXPECTED_TOK] Unexpected token {(kind, val)!r}")


def parse_dsl_expr(text: str, domain: str) -> ExprNode:
    require(domain in DOMAIN_ATOMS, "UNKNOWN_DOMAIN", f"Unknown domain {domain!r}")
    tokens = tokenize_expr(text)
    return _Parser(tokens, DOMAIN_ATOMS[domain]).parse()


def eval_ast(node: ExprNode, env: Dict[str, Fraction]) -> Fraction:
    k = node.kind
    if k == "int":
        return Fraction(int(node.val), 1)
    if k == "var":
        return env[str(node.val)]
    if k == "neg":
        return -eval_ast(node.args[0], env)
    if k == "bin":
        op = str(node.val)
        if op == "^":
            base = eval_ast(node.args[0], env)
            exp = int(node.args[1].val)
            if exp == 0:
                return Fraction(1, 1)
            return base ** exp
        lv = eval_ast(node.args[0], env)
        rv = eval_ast(node.args[1], env)
        if op == "+":
            return lv + rv
        if op == "-":
            return lv - rv
        if op == "*":
            return lv * rv
        if op == "/":
            if rv == 0:
                raise EvalDomainError("Division by zero on valid domain element")
            return lv / rv
        raise PopperError(f"[BAD_OP] Unknown binary operator {op!r}")
    if k == "func":
        fn = str(node.val)
        if fn == "abs":
            return abs(eval_ast(node.args[0], env))
        lv = eval_ast(node.args[0], env)
        rv = eval_ast(node.args[1], env)
        if fn == "min":
            return lv if lv <= rv else rv
        if fn == "max":
            return lv if lv >= rv else rv
        raise PopperError(f"[BAD_FUNC] Unknown function {fn!r}")
    raise PopperError(f"[BAD_NODE] Unknown AST node kind {k!r}")


def compare_exact(lhs: Fraction, op: str, rhs: Fraction) -> bool:
    if op == "<=":
        return lhs <= rhs
    if op == ">=":
        return lhs >= rhs
    if op == "<":
        return lhs < rhs
    if op == ">":
        return lhs > rhs
    if op == "==":
        return lhs == rhs
    raise PopperError(f"[BAD_CMP] Unknown comparison operator {op!r}")


def frac_to_str(f: Fraction) -> str:
    return f"{f.numerator}" if f.denominator == 1 else f"{f.numerator}/{f.denominator}"


def parse_frac_str(s: object) -> Fraction:
    if isinstance(s, int):
        return Fraction(s, 1)
    require(isinstance(s, str) and len(s.strip()) > 0, "BAD_FRAC", f"Invalid rational: {s!r}")
    txt = s.strip()
    require("." not in txt and "e" not in txt.lower(), "FLOAT_IN_WITNESS", f"Float disallowed: {txt!r}")
    if "/" in txt:
        parts = txt.split("/")
        require(len(parts) == 2, "BAD_FRAC", f"Malformed fraction: {txt!r}")
        num = int(parts[0])
        den = int(parts[1])
        require(den != 0, "ZERO_DEN", f"Zero denominator: {txt!r}")
        return Fraction(num, den)
    return Fraction(int(txt), 1)


def validate_conjecture_spec(conj: Dict[str, object]) -> Tuple[ExprNode, ExprNode]:
    require(isinstance(conj, dict), "BAD_CONJ", "Conjecture must be dict")
    for req_key in ("id", "family", "domain", "title", "lhs_expr", "op", "rhs_expr"):
        require(req_key in conj, "MISSING_KEY", f"Missing key {req_key!r}")
    fam = str(conj["family"])
    dom = str(conj["domain"])
    op = str(conj["op"])
    require(fam in FAMILY_DOMAINS, "BAD_FAMILY", f"Unknown family {fam!r}")
    require(dom in FAMILY_DOMAINS[fam], "BAD_DOMAIN", f"Domain {dom!r} not in family {fam!r}")
    require(op in VALID_OPS, "BAD_OP", f"Invalid operator {op!r}")
    lhs_ast = parse_dsl_expr(str(conj["lhs_expr"]), dom)
    rhs_ast = parse_dsl_expr(str(conj["rhs_expr"]), dom)
    return lhs_ast, rhs_ast


# =============================================================================
# 3. Exact Observable Calculators (Zero-Float, Independent of C11)
# =============================================================================

# --- Family A: Spectral / Schur / Inertia / Kuramoto / M-Matrix ---

def obs_sym2_pd(raw: Dict[str, object]) -> Dict[str, Fraction]:
    a = parse_frac_str(raw["a"])
    b = parse_frac_str(raw["b"])
    d = parse_frac_str(raw["d"])
    det = a * d - b * b
    require(a > 0 and d > 0 and det > 0, "DOMAIN_SYM2_PD", f"Not PD: a={a}, b={b}, d={d}")
    tr = a + d
    abs_b = abs(b)
    return {
        "tr": tr,
        "det": det,
        "frob2": a * a + 2 * b * b + d * d,
        "schur": d - (b * b) / a,
        "diag_min": a if a <= d else d,
        "diag_max": a if a >= d else d,
        "off_abs": abs_b,
        "gersh_min": min(a - abs_b, d - abs_b),
        "gersh_max": max(a + abs_b, d + abs_b),
        "disc": (a - d) * (a - d) + 4 * b * b,
        "tr_inv": tr / det,
        "cond_proxy": (tr * tr) / det,
        "inv_diag_sum": Fraction(1, 1) / a + Fraction(1, 1) / d,
    }


def _obs_sym3_common(raw: Dict[str, object], require_m_matrix: bool) -> Dict[str, Fraction]:
    vals = raw["m"]
    require(isinstance(vals, list) and len(vals) == 6, "DOMAIN_SYM3", "Expected 6 upper-tri entries")
    m00, m01, m02, m11, m12, m22 = [parse_frac_str(x) for x in vals]
    d1 = m00
    d2 = m00 * m11 - m01 * m01
    d13 = m00 * m22 - m02 * m02
    d23 = m11 * m22 - m12 * m12
    c01 = -(m01 * m22 - m12 * m02)
    c02 = m01 * m12 - m11 * m02
    c12 = -(m00 * m12 - m01 * m02)
    det = m00 * d23 + m01 * c01 + m02 * c02
    require(d1 > 0 and d2 > 0 and det > 0, "DOMAIN_SYM3_PD", "Matrix is not strictly PD")
    r0 = m00 - abs(m01) - abs(m02)
    r1 = m11 - abs(m01) - abs(m12)
    r2 = m22 - abs(m02) - abs(m12)
    gersh_min = min(r0, r1, r2)
    gersh_max = max(
        m00 + abs(m01) + abs(m02),
        m11 + abs(m01) + abs(m12),
        m22 + abs(m02) + abs(m12),
    )
    if require_m_matrix:
        require(
            m01 <= 0 and m02 <= 0 and m12 <= 0 and gersh_min > 0,
            "DOMAIN_MMAT",
            "Matrix is not a strictly diagonally dominant M-matrix",
        )
    tr = m00 + m11 + m22
    e2 = d2 + d13 + d23
    off_frob2 = 2 * (m01 * m01 + m02 * m02 + m12 * m12)
    frob2 = m00 * m00 + m11 * m11 + m22 * m22 + off_frob2
    tr3 = tr * tr * tr - 3 * tr * e2 + 3 * det
    env: Dict[str, Fraction] = {
        "tr": tr,
        "e2": e2,
        "det": det,
        "frob2": frob2,
        "tr3": tr3,
        "diag_prod": m00 * m11 * m22,
        "schur1": det / d23,
        "schur_tr": (m11 - (m01 * m01) / m00) + (m22 - (m02 * m02) / m00),
        "schur_det": det / m00,
        "gersh_min": gersh_min,
        "gersh_max": gersh_max,
        "diag_min": min(m00, m11, m22),
        "diag_max": max(m00, m11, m22),
        "tr_inv": e2 / det,
        "off_frob2": off_frob2,
    }
    if require_m_matrix:
        inv_entries = [d23 / det, d13 / det, d2 / det, c01 / det, c02 / det, c12 / det]
        env["min_inv_entry"] = min(inv_entries)
        env["max_inv_entry"] = max(inv_entries)
        env["row_margin_min"] = gersh_min
        env["off_abs_sum"] = abs(m01) + abs(m02) + abs(m12)
    return env


def obs_kuramoto(raw: Dict[str, object], require_pos: bool) -> Dict[str, Fraction]:
    w12 = parse_frac_str(raw["w12"])
    w23 = parse_frac_str(raw["w23"])
    w31 = parse_frac_str(raw["w31"])
    w_sum = w12 + w23 + w31
    if require_pos:
        require(w12 > 0 and w23 > 0 and w31 > 0, "DOMAIN_KURA_POS", "Weights must be positive")
    else:
        require(w_sum > 0, "DOMAIN_KURA_INDEF", "Total edge stiffness sum must be positive")
    lap_tr = 2 * w_sum
    lred_det = w12 * w23 + w23 * w31 + w31 * w12
    lap_e2 = 3 * lred_det
    if lap_e2 > 0:
        pos_c, neg_c = (2, 0) if lap_tr > 0 else (0, 2)
    elif lap_e2 < 0:
        pos_c, neg_c = 1, 1
    else:
        if lap_tr > 0:
            pos_c, neg_c = 1, 0
        elif lap_tr < 0:
            pos_c, neg_c = 0, 1
        else:
            pos_c, neg_c = 0, 0
    m_flag = Fraction(1, 1) if (w12 > 0 and w23 > 0 and w31 > 0) else Fraction(0, 1)
    return {
        "w12": w12,
        "w23": w23,
        "w31": w31,
        "w_sum": w_sum,
        "w_min": min(w12, w23, w31),
        "w_max": max(w12, w23, w31),
        "lap_tr": lap_tr,
        "lap_e2": lap_e2,
        "lred_tr": 2 * w12 + w23 + w31,
        "lred_det": lred_det,
        "neg_count": Fraction(neg_c, 1),
        "pos_count": Fraction(pos_c, 1),
        "kron_num": lred_det,
        "kron_den": w23 + w31,
        "m_matrix_flag": m_flag,
    }


# --- Family B: Exact Integer FWHT H4/H8/H16/MC-H16 ---

def fwht_int(vec: Sequence[int]) -> List[int]:
    y = [int(v) for v in vec]
    n = len(y)
    step = 1
    while step < n:
        for i in range(0, n, step * 2):
            for j in range(step):
                a = y[i + j]
                b = y[i + j + step]
                y[i + j] = a + b
                y[i + j + step] = a - b
        step *= 2
    return y


def _q4_rel_mse_exact(vec: Sequence[int], l2sq: int, linf: int) -> Fraction:
    err_num = 0
    for v in vec:
        av = -v if v < 0 else v
        mag = (14 * av + linf) // (2 * linf)
        q = mag if v >= 0 else -mag
        diff = 7 * v - q * linf
        err_num += diff * diff
    return Fraction(err_num, 49 * l2sq)


def obs_fwht(raw: Dict[str, object], expected_n: int, require_mc: bool) -> Dict[str, Fraction]:
    x_raw = raw["x"]
    require(isinstance(x_raw, list) and len(x_raw) == expected_n, "DOMAIN_FWHT_LEN", f"Need len {expected_n}")
    x = [int(v) for v in x_raw]
    x_l2sq = sum(v * v for v in x)
    require(x_l2sq > 0, "DOMAIN_FWHT_ZERO", "Vector x must be nonzero")
    x_sum = sum(x)
    if require_mc:
        require(x_sum == 0, "DOMAIN_FWHT_MC", "Mean-centered vector must satisfy sum(x) == 0")
    y = fwht_int(x)
    y_l2sq = sum(v * v for v in y)
    require(y_l2sq == expected_n * x_l2sq, "PARSEVAL_FAIL", "Parseval identity violated")
    x_l1 = sum(abs(v) for v in x)
    x_linf = max(abs(v) for v in x)
    x_linfsq = x_linf * x_linf
    x_l4 = sum(v * v * v * v for v in x)
    x_dc = abs(x_sum)
    x_dcsq = x_sum * x_sum
    x_nnz = sum(1 for v in x if v != 0)
    y_l1 = sum(abs(v) for v in y)
    y_linf = max(abs(v) for v in y)
    y_linfsq = y_linf * y_linf
    y_l4 = sum(v * v * v * v for v in y)
    y_ac_linfsq = max(v * v for v in y[1:])
    y_ac_l2sq = sum(v * v for v in y[1:])
    y_nnz = sum(1 for v in y if v != 0)
    dc_frac = Fraction(x_dcsq, expected_n * x_l2sq)
    return {
        "n": Fraction(expected_n, 1),
        "x_l1": Fraction(x_l1, 1),
        "x_l2sq": Fraction(x_l2sq, 1),
        "x_linf": Fraction(x_linf, 1),
        "x_linfsq": Fraction(x_linfsq, 1),
        "x_l4": Fraction(x_l4, 1),
        "x_dc": Fraction(x_dc, 1),
        "x_dcsq": Fraction(x_dcsq, 1),
        "x_nnz": Fraction(x_nnz, 1),
        "y_l1": Fraction(y_l1, 1),
        "y_l2sq": Fraction(y_l2sq, 1),
        "y_linf": Fraction(y_linf, 1),
        "y_linfsq": Fraction(y_linfsq, 1),
        "y_l4": Fraction(y_l4, 1),
        "y_ac_linfsq": Fraction(y_ac_linfsq, 1),
        "y_ac_l2sq": Fraction(y_ac_l2sq, 1),
        "y_nnz": Fraction(y_nnz, 1),
        "crest_x_sq": Fraction(expected_n * x_linfsq, x_l2sq),
        "crest_y_sq": Fraction(y_linfsq, x_l2sq),
        "kurt_x": Fraction(expected_n * x_l4, x_l2sq * x_l2sq),
        "kurt_y": Fraction(expected_n * y_l4, y_l2sq * y_l2sq),
        "nnz_prod": Fraction(x_nnz * y_nnz, 1),
        "l1_prod_ratio": Fraction((x_l1 * y_l1) ** 2, x_l2sq * y_l2sq),
        "dc_frac": dc_frac,
        "ac_frac": Fraction(1, 1) - dc_frac,
        "q4_rel_mse_x": _q4_rel_mse_exact(x, x_l2sq, x_linf),
        "q4_rel_mse_y": _q4_rel_mse_exact(y, y_l2sq, y_linf),
    }


# --- Family C: Number Theory & Additive Combinatorics (Exact Sieve N=100,000) ---

class NumberTheorySieve:
    """Exact integer arithmetic-function sieve up to N (default 100,000)."""

    def __init__(self, limit: int = 100000) -> None:
        self.limit = limit
        n1 = limit + 1
        spf = list(range(n1))
        for i in range(2, math.isqrt(limit) + 1):
            if spf[i] == i:
                for j in range(i * i, n1, i):
                    if spf[j] == j:
                        spf[j] = i
        self.spf = spf
        phi = [0] * n1
        sigma = [0] * n1
        tau = [0] * n1
        omega = [0] * n1
        big_omega = [0] * n1
        rad = [0] * n1
        gpf = [0] * n1
        mu = [0] * n1
        phi[1] = sigma[1] = tau[1] = rad[1] = mu[1] = 1
        gpf[1] = 1
        for i in range(2, n1):
            p = spf[i]
            m = i // p
            if m % p == 0:
                phi[i] = phi[m] * p
                omega[i] = omega[m]
                big_omega[i] = big_omega[m] + 1
                rad[i] = rad[m]
                mu[i] = 0
                gpf[i] = gpf[m] if gpf[m] > p else p
                # Compute prime-power factor for sigma & tau
                pk = p
                e = 1
                rem = m
                while rem % p == 0:
                    pk *= p
                    e += 1
                    rem //= p
                pk_next = pk * p
                tau[i] = tau[rem] * (e + 1)
                sigma[i] = sigma[rem] * ((pk_next - 1) // (p - 1))
            else:
                phi[i] = phi[m] * (p - 1)
                sigma[i] = sigma[m] * (p + 1)
                tau[i] = tau[m] * 2
                omega[i] = omega[m] + 1
                big_omega[i] = big_omega[m] + 1
                rad[i] = rad[m] * p
                mu[i] = -mu[m]
                gpf[i] = gpf[m] if gpf[m] > p else p
        mertens = [0] * n1
        pi_n = [0] * n1
        totient_sum = [0] * n1
        ms = 0
        ps = 0
        ts = 0
        for i in range(1, n1):
            ms += mu[i]
            mertens[i] = ms
            if i >= 2 and spf[i] == i:
                ps += 1
            pi_n[i] = ps
            ts += phi[i]
            totient_sum[i] = ts
        self.phi = phi
        self.sigma = sigma
        self.tau = tau
        self.omega = omega
        self.big_omega = big_omega
        self.rad = rad
        self.gpf = gpf
        self.mu = mu
        self.mertens = mertens
        self.pi_n = pi_n
        self.totient_sum = totient_sum
        self._es_cache: Dict[int, int] = {}

    def _factor_counts(self, x: int) -> Dict[int, int]:
        counts: Dict[int, int] = {}
        spf = self.spf
        while x > 1:
            if x <= self.limit:
                p = spf[x]
            else:
                p = x
                d = 2
                while d * d <= x:
                    if x % d == 0:
                        p = d
                        break
                    d += 1 if d == 2 else 2
            counts[p] = counts.get(p, 0) + 1
            x //= p
        return counts

    def _has_two_unit_frac(self, a: int, b: int, factors_b: Dict[int, int]) -> bool:
        """Exact check: exists y, z >= 1 with a/b = 1/y + 1/z (gcd(a,b)=1).
        Equivalent to: exists divisor u of b^2 with u == (-b) mod a.
        """
        if a <= 2:
            return True
        target = (-b) % a
        # Generate all divisors of b^2 modulo a using BFS over prime powers
        rems = {1 % a}
        for p, e in factors_b.items():
            pm = p % a
            pows = [1]
            cur = 1
            for _ in range(2 * e):
                cur = (cur * pm) % a
                pows.append(cur)
            nxt = set()
            for r in rems:
                for pw in pows:
                    v = (r * pw) % a
                    if v == target:
                        return True
                    nxt.add(v)
            rems = nxt
        return target in rems

    def es_min_x(self, n: int) -> int:
        if n in self._es_cache:
            return self._es_cache[n]
        mod4 = n & 3
        if mod4 != 1:
            ans = (n // 4) + 1
            self._es_cache[n] = ans
            return ans
        fn = self._factor_counts(n)
        x = (n // 4) + 1
        while True:
            a_num = 4 * x - n
            b_den = n * x
            g = math.gcd(a_num, b_den)
            a = a_num // g
            b = b_den // g
            if a <= 2:
                self._es_cache[n] = x
                return x
            fx = self._factor_counts(x)
            fb = dict(fn)
            for p, e in fx.items():
                fb[p] = fb.get(p, 0) + e
            if g > 1:
                fg = self._factor_counts(g)
                for p, e in fg.items():
                    rem_e = fb[p] - e
                    if rem_e > 0:
                        fb[p] = rem_e
                    else:
                        del fb[p]
            if self._has_two_unit_frac(a, b, fb):
                self._es_cache[n] = x
                return x
            x += 1

    def obs_nat(self, n: int) -> Dict[str, Fraction]:
        require(2 <= n <= self.limit, "DOMAIN_NAT", f"n={n} outside [2, {self.limit}]")
        is_p = 1 if self.spf[n] == n else 0
        is_sqf = 1 if self.mu[n] != 0 else 0
        return {
            "n": Fraction(n, 1),
            "phi": Fraction(self.phi[n], 1),
            "sigma": Fraction(self.sigma[n], 1),
            "tau": Fraction(self.tau[n], 1),
            "omega": Fraction(self.omega[n], 1),
            "big_omega": Fraction(self.big_omega[n], 1),
            "rad": Fraction(self.rad[n], 1),
            "lpf": Fraction(self.spf[n], 1),
            "gpf": Fraction(self.gpf[n], 1),
            "mu": Fraction(self.mu[n], 1),
            "mertens": Fraction(self.mertens[n], 1),
            "pi_n": Fraction(self.pi_n[n], 1),
            "totient_sum": Fraction(self.totient_sum[n], 1),
            "es_min_x": Fraction(self.es_min_x(n), 1),
            "is_prime": Fraction(is_p, 1),
            "is_sqfree": Fraction(is_sqf, 1),
        }

    def obs_coprime_pair(self, a: int, b: int) -> Dict[str, Fraction]:
        c = a + b
        require(
            1 <= a < b and c <= self.limit and math.gcd(a, b) == 1,
            "DOMAIN_COPRIME",
            f"Invalid coprime pair ({a}, {b})",
        )
        # Since gcd(a,b)=gcd(b,c)=gcd(a,c)=1, rad(a*b*c) = rad(a)*rad(b)*rad(c)
        # and omega(a*b*c) = omega(a) + omega(b) + omega(c)!
        rad_abc = self.rad[a] * self.rad[b] * self.rad[c]
        omega_abc = self.omega[a] + self.omega[b] + self.omega[c]
        return {
            "a": Fraction(a, 1),
            "b": Fraction(b, 1),
            "c": Fraction(c, 1),
            "rad_abc": Fraction(rad_abc, 1),
            "phi_a": Fraction(self.phi[a], 1),
            "phi_b": Fraction(self.phi[b], 1),
            "phi_c": Fraction(self.phi[c], 1),
            "sigma_a": Fraction(self.sigma[a], 1),
            "sigma_b": Fraction(self.sigma[b], 1),
            "sigma_c": Fraction(self.sigma[c], 1),
            "tau_a": Fraction(self.tau[a], 1),
            "tau_b": Fraction(self.tau[b], 1),
            "tau_c": Fraction(self.tau[c], 1),
            "omega_abc": Fraction(omega_abc, 1),
        }


def obs_sidon_set(raw: Dict[str, object]) -> Dict[str, Fraction]:
    elems_raw = raw["elems"]
    require(isinstance(elems_raw, list) and len(elems_raw) >= 2, "DOMAIN_SIDON", "Need >=2 elems")
    elems = [int(x) for x in elems_raw]
    require(elems[0] >= 0, "DOMAIN_SIDON_NEG", "Sidon elements must be >= 0")
    for i in range(len(elems) - 1):
        require(elems[i] < elems[i + 1], "DOMAIN_SIDON_SORT", "Sidon elements must strictly increase")
    k = len(elems)
    sums = set()
    for i in range(k):
        for j in range(i, k):
            s = elems[i] + elems[j]
            require(s not in sums, "DOMAIN_SIDON_DUP", f"Duplicate sum {s} in Sidon set")
            sums.add(s)
    gaps = [elems[i + 1] - elems[i] for i in range(k - 1)]
    return {
        "k": Fraction(k, 1),
        "span": Fraction(elems[-1] - elems[0], 1),
        "sumset_size": Fraction(k * (k + 1) // 2, 1),
        "diffset_size": Fraction(k * (k - 1) + 1, 1),
        "sum_elems": Fraction(sum(elems), 1),
        "gap_max": Fraction(max(gaps), 1),
        "gap_min": Fraction(min(gaps), 1),
    }


# --- Family D: Exact F2 Linear & Quantum CSS Codes ---

def f2_rref(rows: Sequence[int], n: int) -> Tuple[List[int], List[int]]:
    """Return (basis_rows, pivot_cols) over F2 for bitmask rows of width n."""
    mat = [int(r) & ((1 << n) - 1) for r in rows]
    pivots: List[int] = []
    r_idx = 0
    for col in range(n):
        bit = 1 << col
        found = -1
        for i in range(r_idx, len(mat)):
            if mat[i] & bit:
                found = i
                break
        if found == -1:
            continue
        mat[r_idx], mat[found] = mat[found], mat[r_idx]
        for i in range(len(mat)):
            if i != r_idx and (mat[i] & bit):
                mat[i] ^= mat[r_idx]
        pivots.append(col)
        r_idx += 1
    return mat[:r_idx], pivots


def f2_nullspace(rows: Sequence[int], n: int) -> List[int]:
    basis, pivots = f2_rref(rows, n)
    piv_set = set(pivots)
    free_cols = [c for c in range(n) if c not in piv_set]
    null_basis: List[int] = []
    for fc in free_cols:
        vec = 1 << fc
        for row, pc in zip(basis, pivots):
            if (row >> fc) & 1:
                vec |= 1 << pc
        null_basis.append(vec)
    return null_basis


def f2_in_rowspan(vec: int, rref_basis: Sequence[int], pivots: Sequence[int]) -> bool:
    cur = vec
    for row, pc in zip(rref_basis, pivots):
        if (cur >> pc) & 1:
            cur ^= row
    return cur == 0


def f2_enumerate_span(basis: Sequence[int]) -> List[int]:
    span = [0]
    for b in basis:
        span.extend([x ^ b for x in span])
    return span


def _tanner_girth(rows: Sequence[int], n: int) -> int:
    """Exact shortest cycle length in bipartite Tanner graph (0 if acyclic)."""
    m = len(rows)
    if m == 0:
        return 0
    total = n + m
    adj: List[List[int]] = [[] for _ in range(total)]
    for r_i, mask in enumerate(rows):
        check_node = n + r_i
        for c in range(n):
            if (mask >> c) & 1:
                adj[c].append(check_node)
                adj[check_node].append(c)
    best = 10**9
    for start in range(total):
        dist = [-1] * total
        parent = [-1] * total
        dist[start] = 0
        q = [start]
        qi = 0
        while qi < len(q):
            u = q[qi]
            qi += 1
            du = dist[u]
            if 2 * du >= best:
                break
            for v in adj[u]:
                if dist[v] == -1:
                    dist[v] = du + 1
                    parent[v] = u
                    q.append(v)
                elif parent[u] != v:
                    cyc = du + dist[v] + 1
                    if cyc < best:
                        best = cyc
    return 0 if best == 10**9 else best


def obs_f2_linear_code(raw: Dict[str, object]) -> Dict[str, Fraction]:
    n = int(raw["n"])
    rows_raw = raw["rows"]
    require(1 <= n <= 16, "DOMAIN_F2_N", f"n={n} outside [1, 16]")
    require(isinstance(rows_raw, list) and 1 <= len(rows_raw) <= 12, "DOMAIN_F2_K", "Need 1..12 rows")
    rows = [int(r) for r in rows_raw]
    mask_all = (1 << n) - 1
    for r in rows:
        require(0 < r <= mask_all, "DOMAIN_F2_ROW", f"Row mask {r} out of range for n={n}")
    basis, _ = f2_rref(rows, n)
    k = len(basis)
    require(k == len(rows), "DOMAIN_F2_RANK", "Generator rows must be linearly independent over F2")
    m = n - k
    codewords = f2_enumerate_span(basis)
    d = n + 1
    a_d = 0
    sum_wt = 0
    even_flag = 1
    for cw in codewords[1:]:
        w = cw.bit_count()
        sum_wt += w
        if w & 1:
            even_flag = 0
        if w < d:
            d = w
            a_d = 1
        elif w == d:
            a_d += 1
    # Check self-orthogonality G G^T = 0 mod 2
    self_orth = 1
    for i in range(k):
        for j in range(i, k):
            if (rows[i] & rows[j]).bit_count() & 1:
                self_orth = 0
                break
        if self_orth == 0:
            break
    # Nonzero columns
    col_or = 0
    for r in rows:
        col_or |= r
    nz_cols = col_or.bit_count()
    # Dual code via nullspace
    h_rows = f2_nullspace(rows, n)
    if h_rows:
        h_row_max = max(r.bit_count() for r in h_rows)
        dual_cws = f2_enumerate_span(h_rows)
        d_dual = min(cw.bit_count() for cw in dual_cws[1:])
    else:
        h_row_max = 0
        d_dual = 0
    griesmer_rhs = 0
    for i in range(k):
        denom = 1 << i
        griesmer_rhs += (d + denom - 1) // denom
    t = (d - 1) // 2
    hamming_vol = sum(math.comb(n, j) for j in range(t + 1))
    return {
        "n": Fraction(n, 1),
        "k": Fraction(k, 1),
        "d": Fraction(d, 1),
        "d_dual": Fraction(d_dual, 1),
        "m": Fraction(m, 1),
        "w_row_min": Fraction(min(r.bit_count() for r in rows), 1),
        "w_row_max": Fraction(max(r.bit_count() for r in rows), 1),
        "h_row_max": Fraction(h_row_max, 1),
        "a_d": Fraction(a_d, 1),
        "sum_wt": Fraction(sum_wt, 1),
        "nz_cols": Fraction(nz_cols, 1),
        "even_flag": Fraction(even_flag, 1),
        "self_orth_flag": Fraction(self_orth, 1),
        "griesmer_rhs": Fraction(griesmer_rhs, 1),
        "hamming_vol": Fraction(hamming_vol, 1),
        "two_pow_m": Fraction(1 << m, 1),
    }


def obs_f2_css_code(raw: Dict[str, object]) -> Dict[str, Fraction]:
    n = int(raw["n"])
    hx_raw = raw["hx"]
    hz_raw = raw["hz"]
    require(4 <= n <= 16, "DOMAIN_CSS_N", f"n={n} outside [4, 16]")
    require(isinstance(hx_raw, list) and isinstance(hz_raw, list), "DOMAIN_CSS_LIST", "hx/hz must be lists")
    hx = [int(r) for r in hx_raw]
    hz = [int(r) for r in hz_raw]
    mask_all = (1 << n) - 1
    require(len(hx) >= 1 and len(hz) >= 1, "DOMAIN_CSS_NONEMPTY", "hx and hz must be nonempty")
    for r in hx + hz:
        require(0 < r <= mask_all, "DOMAIN_CSS_MASK", f"Mask {r} out of range")
    for rx_row in hx:
        for rz_row in hz:
            require(
                ((rx_row & rz_row).bit_count() & 1) == 0,
                "DOMAIN_CSS_ORTH",
                "CSS orthogonality H_X H_Z^T = 0 mod 2 violated",
            )
    bx, px = f2_rref(hx, n)
    bz, pz = f2_rref(hz, n)
    rx = len(bx)
    rz = len(bz)
    k = n - rx - rz
    require(k >= 1, "DOMAIN_CSS_K", f"Logical qubits k={k} < 1")
    # Exact d_X = min wt(v in ker(H_Z) \ rowspan(H_X))
    ker_z_basis = f2_nullspace(bz, n)
    ker_x_basis = f2_nullspace(bx, n)
    require(len(ker_z_basis) <= 13 and len(ker_x_basis) <= 13, "DOMAIN_CSS_ENUM", "Kernel too large")
    dx = n + 1
    for v in f2_enumerate_span(ker_z_basis)[1:]:
        if not f2_in_rowspan(v, bx, px):
            w = v.bit_count()
            if w < dx:
                dx = w
    dz = n + 1
    for v in f2_enumerate_span(ker_x_basis)[1:]:
        if not f2_in_rowspan(v, bz, pz):
            w = v.bit_count()
            if w < dz:
                dz = w
    d = dx if dx <= dz else dz
    stab_min = n + 1
    for v in f2_enumerate_span(bx)[1:]:
        w = v.bit_count()
        if w < stab_min:
            stab_min = w
    for v in f2_enumerate_span(bz)[1:]:
        w = v.bit_count()
        if w < stab_min:
            stab_min = w
    wx = max(r.bit_count() for r in hx)
    wz = max(r.bit_count() for r in hz)
    gx = _tanner_girth(hx, n)
    gz = _tanner_girth(hz, n)
    if gx == 0:
        girth = gz
    elif gz == 0:
        girth = gx
    else:
        girth = gx if gx <= gz else gz
    return {
        "n": Fraction(n, 1),
        "rx": Fraction(rx, 1),
        "rz": Fraction(rz, 1),
        "k": Fraction(k, 1),
        "dx": Fraction(dx, 1),
        "dz": Fraction(dz, 1),
        "d": Fraction(d, 1),
        "dx_stab_min": Fraction(stab_min, 1),
        "wx": Fraction(wx, 1),
        "wz": Fraction(wz, 1),
        "w_max": Fraction(wx if wx >= wz else wz, 1),
        "girth": Fraction(girth, 1),
        "q_singleton_gap": Fraction((n - k) - 2 * (d - 1), 1),
        "k_d2_over_n": Fraction(k * d * d, n),
        "degen_flag": Fraction(1 if d > stab_min else 0, 1),
    }


def compute_observables(
    domain: str, raw: Dict[str, object], sieve: NumberTheorySieve
) -> Dict[str, Fraction]:
    if domain == "sym2_pd":
        return obs_sym2_pd(raw)
    if domain == "sym3_pd":
        return _obs_sym3_common(raw, require_m_matrix=False)
    if domain == "m_matrix_3x3":
        return _obs_sym3_common(raw, require_m_matrix=True)
    if domain == "kuramoto_3cycle_pos":
        return obs_kuramoto(raw, require_pos=True)
    if domain == "kuramoto_3cycle_indef":
        return obs_kuramoto(raw, require_pos=False)
    if domain == "fwht_h4":
        return obs_fwht(raw, expected_n=4, require_mc=False)
    if domain == "fwht_h8":
        return obs_fwht(raw, expected_n=8, require_mc=False)
    if domain == "fwht_h16":
        return obs_fwht(raw, expected_n=16, require_mc=False)
    if domain == "fwht_h16_mc":
        return obs_fwht(raw, expected_n=16, require_mc=True)
    if domain == "nat_ge_2":
        return sieve.obs_nat(int(raw["n"]))
    if domain == "nat_pair_coprime":
        return sieve.obs_coprime_pair(int(raw["a"]), int(raw["b"]))
    if domain == "sidon_set":
        return obs_sidon_set(raw)
    if domain == "f2_linear_code":
        return obs_f2_linear_code(raw)
    if domain == "f2_css_code":
        return obs_f2_css_code(raw)
    raise PopperError(f"[UNKNOWN_DOMAIN] {domain!r}")


# =============================================================================
# 4. Adversarial Stress Battery Builders (>=5,000 Targeted + >=1,000 Random)
# =============================================================================

@dataclass(frozen=True)
class WitnessBank:
    domain: str
    triage_raw: List[Dict[str, object]]
    triage_env: List[Dict[str, Fraction]]
    targeted_count: int
    random_count: int
    stress_raw: List[Dict[str, object]]
    stress_env: List[Dict[str, Fraction]]


def _sym2_witnesses(seed: int) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    targeted: List[Dict[str, object]] = []
    # Diagonal, isotropic, extreme aspect ratios, near-singular cliffs (det = 1/q)
    for a in (1, 2, 3, 5, 10, 50, 100):
        for d in (1, 2, 3, 5, 10, 50):
            targeted.append({"a": str(a), "b": "0", "d": str(d)})
            max_b = math.isqrt(a * d - 1) if a * d > 1 else 0
            if max_b >= 1:
                targeted.append({"a": str(a), "b": str(max_b), "d": str(d)})
                targeted.append({"a": str(a), "b": str(-max_b), "d": str(d)})
    # Near-singular rational cliffs: a=1, d=1, b = (q-1)/q for q=2..80
    for q in range(2, 82):
        targeted.append({"a": "1", "b": f"{q - 1}/{q}", "d": "1"})
        targeted.append({"a": f"{q}", "b": f"{q - 1}", "d": f"{q}"})
        targeted.append({"a": "1", "b": f"1/{q}", "d": f"{q}"})
    # Asymmetric Schur boundary grid
    for a in range(1, 22):
        for d in range(1, 22):
            for b in (1, 2, 3):
                if a * d > b * b:
                    targeted.append({"a": str(a), "b": str(b), "d": str(d)})
    rng = random.Random(seed + 101)
    rand_list: List[Dict[str, object]] = []
    while len(rand_list) < 300:
        a = Fraction(rng.randint(1, 40), rng.randint(1, 6))
        d = Fraction(rng.randint(1, 40), rng.randint(1, 6))
        b = Fraction(rng.randint(-30, 30), rng.randint(1, 6))
        if a * d - b * b > 0:
            rand_list.append({"a": frac_to_str(a), "b": frac_to_str(b), "d": frac_to_str(d)})
    return targeted, rand_list


def _sym3_witnesses(seed: int, m_matrix: bool) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    targeted: List[Dict[str, object]] = []
    # Build Gram-based symmetric PD matrices M = L L^T + diag(eps) or M-matrices
    if not m_matrix:
        # Diagonals & extreme aspect ratios
        for a in (1, 2, 5, 20):
            for b in (1, 3, 10):
                for c in (1, 4, 15):
                    targeted.append({"m": [str(a), "0", "0", str(b), "0", str(c)]})
        # Equicorrelated matrices (1-rho)*I + rho*J, rho = p/q in (-1/2, 1)
        for q in range(3, 35):
            for p in (-q // 2 + 1, -1, 1, q - 2, q - 1):
                if 2 * p + q > 0 and p < q:
                    r = frac_to_str(Fraction(p, q))
                    targeted.append({"m": ["1", r, r, "1", r, "1"]})
        # Rank-1 + tiny epsilon cliffs: v v^T + (1/k) I
        vecs = [(1, 1, 1), (1, -1, 1), (2, 1, -1), (3, 1, 0), (4, -2, 1), (5, 3, 2)]
        for v0, v1, v2 in vecs:
            for k in (1, 2, 4, 8, 16, 32, 64):
                eps = Fraction(1, k)
                targeted.append(
                    {
                        "m": [
                            frac_to_str(v0 * v0 + eps),
                            str(v0 * v1),
                            str(v0 * v2),
                            frac_to_str(v1 * v1 + eps),
                            str(v1 * v2),
                            frac_to_str(v2 * v2 + eps),
                        ]
                    }
                )
        # Tridiagonal & arrowhead PD cliffs
        for d in (2, 3, 5, 10):
            for off in (-1, 1):
                targeted.append({"m": [str(d), str(off), "0", str(d), str(off), str(d)]})
                targeted.append({"m": [str(d), str(off), str(off), str(d), "0", str(d)]})
        # Indefinite-off-diagonal vs M-matrix contrast
        for k in range(1, 200):
            m00 = 2 + (k % 7)
            m11 = 2 + ((k * 3) % 7)
            m22 = 2 + ((k * 5) % 7)
            m01 = ((k % 5) - 2)
            m02 = (((k // 5) % 5) - 2)
            m12 = (((k // 25) % 5) - 2)
            d2 = m00 * m11 - m01 * m01
            d23 = m11 * m22 - m12 * m12
            det = m00 * d23 - m01 * (m01 * m22 - m12 * m02) + m02 * (m01 * m12 - m11 * m02)
            if d2 > 0 and det > 0:
                targeted.append({"m": [str(m00), str(m01), str(m02), str(m11), str(m12), str(m22)]})
    else:
        # Strictly diagonally dominant M-matrices: m_ij <= 0, row margins tiny -> large
        for o01 in (0, -1, -2, -3, -5):
            for o02 in (0, -1, -2, -4):
                for o12 in (0, -1, -2, -3):
                    for margin_num, margin_den in ((1, 20), (1, 4), (1, 1), (3, 1)):
                        mg = Fraction(margin_num, margin_den)
                        m00 = abs(o01) + abs(o02) + mg
                        m11 = abs(o01) + abs(o12) + mg
                        m22 = abs(o02) + abs(o12) + mg
                        targeted.append(
                            {
                                "m": [
                                    frac_to_str(m00),
                                    str(o01),
                                    str(o02),
                                    frac_to_str(m11),
                                    str(o12),
                                    frac_to_str(m22),
                                ]
                            }
                        )
    rng = random.Random(seed + (202 if m_matrix else 201))
    rand_list: List[Dict[str, object]] = []
    while len(rand_list) < 250:
        if m_matrix:
            o01 = -Fraction(rng.randint(0, 12), rng.randint(1, 4))
            o02 = -Fraction(rng.randint(0, 12), rng.randint(1, 4))
            o12 = -Fraction(rng.randint(0, 12), rng.randint(1, 4))
            m00 = abs(o01) + abs(o02) + Fraction(rng.randint(1, 10), rng.randint(1, 6))
            m11 = abs(o01) + abs(o12) + Fraction(rng.randint(1, 10), rng.randint(1, 6))
            m22 = abs(o02) + abs(o12) + Fraction(rng.randint(1, 10), rng.randint(1, 6))
            rand_list.append(
                {
                    "m": [
                        frac_to_str(m00),
                        frac_to_str(o01),
                        frac_to_str(o02),
                        frac_to_str(m11),
                        frac_to_str(o12),
                        frac_to_str(m22),
                    ]
                }
            )
        else:
            # Generate exact PD via L L^T with positive diagonal entries
            l00 = Fraction(rng.randint(1, 6), rng.randint(1, 3))
            l10 = Fraction(rng.randint(-5, 5), rng.randint(1, 3))
            l11 = Fraction(rng.randint(1, 6), rng.randint(1, 3))
            l20 = Fraction(rng.randint(-5, 5), rng.randint(1, 3))
            l21 = Fraction(rng.randint(-5, 5), rng.randint(1, 3))
            l22 = Fraction(rng.randint(1, 6), rng.randint(1, 3))
            m00 = l00 * l00
            m01 = l00 * l10
            m02 = l00 * l20
            m11 = l10 * l10 + l11 * l11
            m12 = l10 * l20 + l11 * l21
            m22 = l20 * l20 + l21 * l21 + l22 * l22
            rand_list.append(
                {
                    "m": [
                        frac_to_str(m00),
                        frac_to_str(m01),
                        frac_to_str(m02),
                        frac_to_str(m11),
                        frac_to_str(m12),
                        frac_to_str(m22),
                    ]
                }
            )
    return targeted, rand_list


def _kuramoto_witnesses(seed: int, require_pos: bool) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    # Exact Pythagorean-triple rational cosines cos(dtheta) = (u^2 - v^2)/(u^2 + v^2)
    pos_cos = [
        Fraction(1, 1),
        Fraction(4, 5),
        Fraction(3, 5),
        Fraction(12, 13),
        Fraction(5, 13),
        Fraction(15, 17),
        Fraction(8, 17),
        Fraction(24, 25),
        Fraction(7, 25),
        Fraction(1, 10),
    ]
    neg_cos = [-Fraction(3, 5), -Fraction(4, 5), -Fraction(5, 13), -Fraction(7, 25), -Fraction(1, 3), -Fraction(2, 5)]
    targeted: List[Dict[str, object]] = []
    if require_pos:
        for a in pos_cos:
            for b in pos_cos[:7]:
                for c in pos_cos[:5]:
                    targeted.append({"w12": frac_to_str(a), "w23": frac_to_str(b), "w31": frac_to_str(c)})
        for k in (1, 2, 5, 20):
            targeted.append({"w12": str(k), "w23": "1", "w31": "1"})
            targeted.append({"w12": "1", "w23": str(k), "w31": str(k)})
    else:
        # Specifically cover ALL three indefinite regimes:
        # 1) Single negative cosine with lred_det > 0 (PSD despite negative edge! Braess survivor!)
        # 2) Single negative cosine with lred_det == 0 (saddle-node cliff!)
        # 3) Single/double negative cosine with lred_det < 0 (genuinely unstable neg_count=1!)
        targeted.extend(
            [
                {"w12": "-1/3", "w23": "1", "w31": "1"},       # lred_det = 1/3 > 0, PSD!
                {"w12": "-1/2", "w23": "1", "w31": "1"},       # lred_det = 0, exact saddle-node!
                {"w12": "-3/5", "w23": "1", "w31": "1"},       # lred_det = -1/5 < 0, unstable!
                {"w12": "-4/5", "w23": "2", "w31": "2"},       # lred_det = 4/5 > 0, PSD!
                {"w12": "-5/13", "w23": "12/13", "w31": "12/13"},  # exact Pythagorean stable!
                {"w12": "-12/13", "w23": "5/13", "w31": "12/13"},  # unstable!
                {"w12": "1", "w23": "-1/4", "w31": "1"},       # PSD with w23 < 0
                {"w12": "1", "w23": "-1/2", "w31": "1"},       # saddle-node
                {"w12": "1", "w23": "-3/4", "w31": "1"},       # unstable
                {"w12": "5", "w23": "-1", "w31": "-1"},        # two negative edges, w_sum=3 > 0, lred_det=-9 < 0
            ]
        )
        for nc in neg_cos:
            for a in pos_cos[:7]:
                for b in pos_cos[:7]:
                    if nc + a + b > 0:
                        targeted.append({"w12": frac_to_str(nc), "w23": frac_to_str(a), "w31": frac_to_str(b)})
                        targeted.append({"w12": frac_to_str(a), "w23": frac_to_str(nc), "w31": frac_to_str(b)})
        # Include positive controls inside indef domain too
        for a in pos_cos[:5]:
            for b in pos_cos[:4]:
                targeted.append({"w12": frac_to_str(a), "w23": frac_to_str(b), "w31": "1"})
    rng = random.Random(seed + (301 if require_pos else 302))
    rand_list: List[Dict[str, object]] = []
    while len(rand_list) < 250:
        if require_pos:
            w12 = Fraction(rng.randint(1, 20), rng.randint(1, 13))
            w23 = Fraction(rng.randint(1, 20), rng.randint(1, 13))
            w31 = Fraction(rng.randint(1, 20), rng.randint(1, 13))
        else:
            w12 = Fraction(rng.randint(-15, 20), rng.randint(1, 13))
            w23 = Fraction(rng.randint(-15, 20), rng.randint(1, 13))
            w31 = Fraction(rng.randint(-15, 20), rng.randint(1, 13))
            if w12 + w23 + w31 <= 0:
                continue
        rand_list.append({"w12": frac_to_str(w12), "w23": frac_to_str(w23), "w31": frac_to_str(w31)})
    return targeted, rand_list


def _fwht_witnesses(seed: int, n: int, mc: bool) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    targeted: List[Dict[str, object]] = []
    seen = set()

    def add_vec(v: List[int]) -> None:
        if len(v) != n or all(x == 0 for x in v):
            return
        if mc and sum(v) != 0:
            return
        t = tuple(v)
        if t not in seen:
            seen.add(t)
            targeted.append({"x": list(v)})

    if not mc:
        # Standard basis vectors (maximally sparse in x, completely flat in Hx!)
        for i in range(n):
            v = [0] * n
            v[i] = 1
            add_vec(v)
        # All-ones DC vector (completely flat in x, maximally sparse in Hx!)
        add_vec([1] * n)
        # Walsh basis rows (exact H_n rows!)
        for i in range(n):
            e = [0] * n
            e[i] = 1
            add_vec(fwht_int(e))
        # Bent functions! (flat in BOTH x and Hx! Kills naive crest_x * crest_y >= n!)
        if n == 4:
            add_vec([1, 1, 1, -1])
            add_vec([1, 1, -1, 1])
            add_vec([1, -1, 1, 1])
            add_vec([-1, 1, 1, 1])
            # Exhaustive small ternary/quintary vectors on H4
            for a in (-2, -1, 0, 1, 2):
                for b in (-2, -1, 0, 1, 2):
                    for c in (-1, 0, 1, 2):
                        for d in (-1, 0, 1, 2):
                            add_vec([a, b, c, d])
        elif n == 8:
            # Near-bent & tensor products of H4 bent with (1, 0) and (1, 1)
            b4 = [1, 1, 1, -1]
            add_vec(b4 + b4)
            add_vec(b4 + [-v for v in b4])
            add_vec(b4 + [0, 0, 0, 0])
            add_vec([1, 1, 1, -1, 1, 1, -1, 1])
            add_vec([2, 1, 1, 0, 0, 0, 0, 0])
            add_vec([7, 1, 1, 1, 1, 1, 1, 1])
            add_vec([15, -1, 1, -1, 1, -1, 1, -1])
            add_vec([1, 2, 3, 4, 5, 6, 7, 8])
            add_vec([1, 0, 0, 0, 1, 0, 0, 0])
            add_vec([1, 1, 0, 0, 1, 1, 0, 0])
        elif n == 16:
            # Exact H16 bent function (tensor of H4 bent x H4 bent!) -> flat +/-1 in x AND flat +/-4 in H16 x!
            b4 = [1, 1, 1, -1]
            bent16 = [a * b for a in b4 for b in b4]
            add_vec(bent16)
            # Half-bent, sparse spikes, DC+outlier NVFP4 cliff vectors
            add_vec([15] + [1] * 15)
            add_vec([16] + [0] * 15)
            add_vec([14, 1, 1, 1, -1, -1, -1, 0, 0, 0, 0, 0, 0, 0, 0, 0])
            add_vec([1, 1, 1, 1] + [0] * 12)
            add_vec([1, 1, 0, 0] * 4)
            add_vec([7, 7, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1])
            add_vec(list(range(1, 17)))
            add_vec([(-1) ** i * (i + 1) for i in range(16)])
        # Pairwise sparse, k-hot, outlier + flat floor across scales
        for k in (2, 3, min(4, n), min(6, n)):
            add_vec([1] * k + [0] * (n - k))
            add_vec([1 if i < k else 0 for i in range(n)])
        for spike in (2, 3, 5, 7, 10, 15, 20):
            add_vec([spike] + [1] * (n - 1))
            add_vec([spike, -1] + [0] * (n - 2))
            add_vec([spike, 1] + [0] * (n - 2))
            add_vec([spike, spike] + [1] * (n - 2))
        # Boundary 4-bit rounding cliffs (v_i / M near half-steps (2k+1)/14)
        for num in (1, 2, 3, 5, 6, 7, 9, 11, 13):
            add_vec([14, num] + [0] * (n - 2))
            add_vec([14] + [num] * (n - 1))
    else:
        # Strictly mean-centered n=16 (sum(x) == 0)
        # All 15 non-DC Walsh rows are exact mean-centered!
        for i in range(1, 16):
            e = [0] * 16
            e[i] = 1
            add_vec(fwht_int(e))
        # Mean-centered spike: (15, -1, -1, ..., -1) -> maximal crest in x!
        add_vec([15] + [-1] * 15)
        # Two-entry dipole: (1, -1, 0, ..., 0)
        for j in range(1, 16):
            v = [0] * 16
            v[0] = 1
            v[j] = -1
            add_vec(v)
        # Mean-centered bent-like and balanced ±1 vectors
        add_vec([1] * 8 + [-1] * 8)
        add_vec([1, -1] * 8)
        add_vec([1, 1, -1, -1] * 4)
        add_vec([1, 1, 1, -1, -1, -1, -1, 1, 1, 1, -1, -1, -1, 1, -1, 1])
        add_vec([7, 7, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1])
        add_vec([14, -7, -7] + [0] * 13)
        add_vec([13, -13] + [0] * 14)
        add_vec([8, 4, 2, 1, -1, -2, -4, -8] + [0] * 8)
        add_vec(list(range(1, 9)) + [-i for i in range(1, 9)])
        for s in (1, 2, 3, 5, 7, 11, 13):
            add_vec([s * 3, -s, -s, -s] + [0] * 12)
            add_vec([s * 7] + [-s] * 7 + [0] * 8)
            add_vec([s * 15] + [-s] * 15)
        # Mean-centered sparse pairs/triples/quads
        for a in (1, 2, 3, 5, 7):
            for b in (1, 2, 4, 6):
                add_vec([a + b, -a, -b] + [0] * 13)
                add_vec([a, b, -a, -b] + [0] * 12)

    # Top up targeted extremal set cleanly to >= 450 per FWHT domain using structured sparse/outlier patterns
    rng_t = random.Random(seed + 400 + n + (50 if mc else 0))
    while len(targeted) < 420:
        if mc:
            v = [rng_t.randint(-12, 12) for _ in range(15)]
            v.append(-sum(v))
            if max(abs(x) for x in v) <= 24:
                add_vec(v)
        else:
            mode = rng_t.randint(0, 3)
            if mode == 0:
                # Sparse k-hot
                v = [0] * n
                k = rng_t.randint(1, max(2, n // 2))
                for idx in rng_t.sample(range(n), k):
                    v[idx] = rng_t.choice([-7, -3, -1, 1, 3, 7])
            elif mode == 1:
                # Binary +/-1
                v = [rng_t.choice([-1, 1]) for _ in range(n)]
            elif mode == 2:
                # Outlier + small noise
                v = [rng_t.randint(-2, 2) for _ in range(n)]
                v[rng_t.randrange(n)] = rng_t.choice([-15, 15, -10, 10])
            else:
                v = [rng_t.randint(-8, 8) for _ in range(n)]
            add_vec(v)

    rng = random.Random(seed + 450 + n + (50 if mc else 0))
    rand_list: List[Dict[str, object]] = []
    while len(rand_list) < 250:
        if mc:
            v = [rng.randint(-10, 10) for _ in range(15)]
            v.append(-sum(v))
            if any(x != 0 for x in v):
                rand_list.append({"x": v})
        else:
            v = [rng.randint(-12, 12) for _ in range(n)]
            if any(x != 0 for x in v):
                rand_list.append({"x": v})
    return targeted, rand_list


def _nat_witnesses(seed: int, limit: int = 100000) -> Tuple[List[int], List[int]]:
    # Triage / extremal targeted numbers: small n, highly composite, primorials, prime powers,
    # Carmichael numbers, Mertens peaks, Erdos-Straus Mordell primes (1,121,169,289,361,529 mod 840)
    targeted_set = set(range(2, 600))
    extremal = [
        # Highly composite & colossally abundant up to 100,000
        720, 840, 1260, 1680, 2520, 5040, 7560, 10080, 15120, 20160, 25200,
        27720, 45360, 50400, 55440, 83160, 92400, 99792,
        # Primorials & near-primorials
        2310, 30030, 60060, 90090, 30029, 30031,
        # Carmichael numbers
        561, 1105, 1729, 2465, 2821, 6601, 8911, 41041, 62745,
        # Powers of 2, 3, 6
        1024, 2048, 4096, 8192, 16384, 32768, 65536, 2187, 6561, 19683, 59049,
        # Mertens local extrema below 100,000
        1995, 3994, 7381, 14685, 29370, 58740, 71299, 94922, 99991, 100000,
        # Hard Mordell-class primes for Erdos-Straus
        1009, 1201, 2521, 5041, 10009, 25201, 50401, 99961, 99991,
    ]
    for x in extremal:
        if 2 <= x <= limit:
            targeted_set.add(x)
    # Strided coverage across full [2, limit]
    for x in range(600, limit + 1, 97):
        targeted_set.add(x)
    rng = random.Random(seed + 501)
    rand_list = [rng.randint(2, limit) for _ in range(300)]
    return sorted(targeted_set), rand_list


def _coprime_pair_witnesses(seed: int, limit: int = 100000) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    targeted: List[Dict[str, object]] = []
    seen = set()

    def add_pair(a: int, b: int) -> None:
        if 1 <= a < b and a + b <= limit and math.gcd(a, b) == 1:
            if (a, b) not in seen:
                seen.add((a, b))
                targeted.append({"a": a, "b": b})

    # Famous high-quality ABC triples (a, b, a+b) with c > rad(abc)!
    abc_triples = [
        (1, 8),       # 1 + 8 = 9, rad=6 < 9
        (1, 48),      # 49, rad=42 < 49
        (1, 63),      # 64, rad=42 < 64
        (1, 80),      # 81, rad=30 < 81
        (1, 224),     # 225, rad=210
        (1, 242),     # 243, rad=66 < 243
        (1, 512),     # 513, rad=114
        (1, 4374),    # 4375, rad=210 << 4375! (q ~ 1.568!)
        (2, 243),     # 245, rad=210
        (3, 125),     # 128, rad=30 << 128! (q ~ 1.426!)
        (5, 27),      # 32, rad=30 < 32
        (5, 507),     # 512, rad=390
        (7, 243),     # 250, rad=210
        (11, 6655),   # 6666
        (13, 243),    # 256, rad=78 < 256
        (19, 13 * 13 * 13),  # 19 + 2197 = 2216
        (27, 1093 * 1),
        (32, 49),     # 81, rad=42 < 81
        (49, 576),    # 625, rad=210 < 625
        (81, 175),    # 256, rad=210 < 256
        (125, 2187),  # 2312, rad=510 < 2312
        (128, 1089),  # 1217
        (243, 3125),  # 3368
        (343, 59049), # 59392
        (1, 2400),    # 2401 = 7^4, rad=210 << 2401!
        (2, 6561),    # 6563
        (3, 19683 - 3),
        (64, 9801),   # 9865
        (1, 16383),
        (1, 65535),
        (512, 59049), # 59561
    ]
    for a, b in abc_triples:
        add_pair(a, b)
    # Dense small coprime grid
    for a in range(1, 45):
        for b in range(a + 1, 60):
            if math.gcd(a, b) == 1:
                add_pair(a, b)
    rng = random.Random(seed + 502)
    rand_list: List[Dict[str, object]] = []
    while len(rand_list) < 250:
        a = rng.randint(1, 2000)
        b = rng.randint(a + 1, 4000)
        if math.gcd(a, b) == 1:
            rand_list.append({"a": a, "b": b})
    return targeted, rand_list


def _sidon_witnesses(seed: int) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    # Known optimal Sidon / Golomb rulers (minimal span for each k=2..12) + Singer/Erdos-Turan/greedy
    optimal_rulers = [
        [0, 1],
        [0, 1, 3],
        [0, 1, 4, 6],
        [0, 1, 4, 9, 11],
        [0, 2, 7, 8, 11],
        [0, 1, 4, 10, 12, 17],
        [0, 1, 4, 10, 15, 17],
        [0, 1, 8, 11, 13, 17],
        [0, 1, 4, 10, 18, 23, 25],
        [0, 2, 7, 13, 21, 22, 25],
        [0, 1, 4, 9, 15, 22, 32, 34],
        [0, 1, 5, 12, 25, 27, 35, 41, 44],
        [0, 1, 6, 10, 23, 26, 34, 41, 53, 55],
        [0, 1, 4, 13, 28, 33, 47, 54, 64, 70, 72],
        [0, 2, 6, 24, 29, 40, 43, 55, 68, 75, 76, 85],
    ]
    targeted: List[Dict[str, object]] = []
    seen = set()

    def add_sidon(elems: List[int]) -> None:
        t = tuple(elems)
        if t in seen or len(elems) < 2:
            return
        # Verify Sidon property
        sums = set()
        for i in range(len(elems)):
            for j in range(i, len(elems)):
                s = elems[i] + elems[j]
                if s in sums:
                    return
                sums.add(s)
        seen.add(t)
        targeted.append({"elems": list(elems)})

    for r in optimal_rulers:
        add_sidon(r)
        # Shifted & scaled versions
        add_sidon([x + 1 for x in r])
        add_sidon([x * 2 for x in r])
        add_sidon([x * 3 + 1 for x in r])
        # Reversed Golomb ruler
        mx = r[-1]
        add_sidon(sorted(mx - x for x in r))

    # Mian-Chowla greedy Sidon prefixes up to k=25
    mc = [0]
    mc_sums = {0}
    cand = 1
    while len(mc) < 25:
        ok = True
        new_sums = [2 * cand]
        for x in mc:
            s = x + cand
            if s in mc_sums:
                ok = False
                break
            new_sums.append(s)
        if ok:
            mc.append(cand)
            mc_sums.update(new_sums)
            add_sidon(list(mc))
        cand += 1

    # Erdos-Turan prime constructions: a_j = 2*p*j + (j^2 mod p) for primes p=3,5,7,11,13
    for p in (3, 5, 7, 11, 13):
        et = sorted(2 * p * j + ((j * j) % p) for j in range(p))
        add_sidon(et)
        for prefix_len in range(3, len(et)):
            add_sidon(et[:prefix_len])

    # Powers of 2 (lacunary Sidon sets)
    for k in range(3, 12):
        add_sidon([1 << i for i in range(k)])
        add_sidon([0] + [1 << i for i in range(k - 1)])

    # Random greedy Sidon sets for targeted + random banks
    rng = random.Random(seed + 503)
    rand_list: List[Dict[str, object]] = []
    for bucket, target_n in ((targeted, 260), (rand_list, 200)):
        while len(bucket) < target_n:
            k_goal = rng.randint(3, 11)
            elems = [rng.randint(0, 5)]
            sums = {2 * elems[0]}
            cur = elems[0]
            attempts = 0
            while len(elems) < k_goal and attempts < 80:
                attempts += 1
                cur_try = cur + rng.randint(1, 25)
                ok = True
                ns = [2 * cur_try]
                for x in elems:
                    s = x + cur_try
                    if s in sums:
                        ok = False
                        break
                    ns.append(s)
                if ok:
                    elems.append(cur_try)
                    sums.update(ns)
                    cur = cur_try
            if len(elems) >= 3:
                if bucket is targeted:
                    add_sidon(elems)
                else:
                    rand_list.append({"elems": elems})
    return targeted, rand_list


def _f2_linear_witnesses(seed: int) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    targeted: List[Dict[str, object]] = []
    seen = set()

    def add_code(n: int, rows: List[int]) -> None:
        basis, _ = f2_rref(rows, n)
        if len(basis) != len(rows) or len(rows) == 0 or len(rows) > 10:
            return
        key = (n, tuple(rows))
        if key not in seen:
            seen.add(key)
            targeted.append({"n": n, "rows": list(rows)})

    # Classical extremal codes:
    # 1) Repetition codes [n, 1, n] for n=2..16
    for n in range(2, 17):
        add_code(n, [(1 << n) - 1])
    # 2) Full universe codes [n, n, 1] for n=2..10
    for n in range(2, 11):
        add_code(n, [1 << i for i in range(n)])
    # 3) Single-parity-check [n, n-1, 2] for n=3..11
    for n in range(3, 12):
        add_code(n, [(1 << i) | (1 << (n - 1)) for i in range(n - 1)])
    # 4) Hamming [7, 4, 3] and its dual Simplex [7, 3, 4]
    ham7 = [0b1000110, 0b0100101, 0b0010011, 0b0001111]
    add_code(7, ham7)
    add_code(7, f2_nullspace(ham7, 7))
    # 5) Extended Hamming [8, 4, 4] (self-dual!)
    ext_ham8 = [0b10001101, 0b01001011, 0b00100111, 0b00011110]
    add_code(8, ext_ham8)
    # 6) First-order Reed-Muller RM(1,4) = [16, 5, 8] (Plotkin optimal!)
    rm14 = [
        0xFFFF,
        0xAAAA,
        0xCCCC,
        0xF0F0,
        0xFF00,
    ]
    add_code(16, rm14)
    # 7) Simplex [15, 4, 8] (punctured RM(1,4) without all-ones)
    add_code(15, [0x2AAA, 0x4CCC, 0x70F0, 0x7F00])
    # 8) Codes with an all-zero column (kills naive sum_wt == n * 2^(k-1)!)
    for n in range(3, 12):
        add_code(n, [1 << i for i in range(n - 2)])
    # 9) Non-even, non-self-orthogonal, and self-orthogonal codes
    add_code(6, [0b111000, 0b000111])
    add_code(6, [0b110000, 0b001100, 0b000011])  # [6,3,2] self-dual
    add_code(12, [0b111100000000, 0b000011110000, 0b000000001111, 0b110011001100])
    # 10) Punctured & shortened variations of Hamming/RM
    for p in range(7):
        rows = []
        for r in ham7:
            lo = r & ((1 << p) - 1)
            hi = (r >> (p + 1)) << p
            v = lo | hi
            if v != 0:
                rows.append(v)
        b, _ = f2_rref(rows, 6)
        add_code(6, b)

    rng_t = random.Random(seed + 601)
    while len(targeted) < 350:
        n = rng_t.randint(4, 14)
        k = rng_t.randint(1, min(8, n - 1))
        rows = []
        for _ in range(k):
            rows.append(rng_t.randint(1, (1 << n) - 1))
        b, _ = f2_rref(rows, n)
        if len(b) == k:
            add_code(n, b)

    rng = random.Random(seed + 602)
    rand_list: List[Dict[str, object]] = []
    while len(rand_list) < 200:
        n = rng.randint(4, 14)
        k = rng.randint(1, min(8, n - 1))
        rows = [rng.randint(1, (1 << n) - 1) for _ in range(k)]
        b, _ = f2_rref(rows, n)
        if len(b) == k:
            rand_list.append({"n": n, "rows": b})
    return targeted, rand_list


def _f2_css_witnesses(seed: int) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    targeted: List[Dict[str, object]] = []
    seen = set()

    def add_css(n: int, hx: List[int], hz: List[int]) -> None:
        if not (4 <= n <= 16) or not hx or not hz:
            return
        for a in hx:
            for b in hz:
                if (a & b).bit_count() & 1:
                    return
        bx, _ = f2_rref(hx, n)
        bz, _ = f2_rref(hz, n)
        k = n - len(bx) - len(bz)
        if k < 1 or (n - len(bx)) > 11 or (n - len(bz)) > 11:
            return
        key = (n, tuple(hx), tuple(hz))
        if key not in seen:
            seen.add(key)
            targeted.append({"n": n, "hx": list(hx), "hz": list(hz)})

    # 1) [[4, 2, 2]] smallest CSS code (saturates quantum Singleton bound!)
    add_css(4, [0b1111], [0b1111])
    # 2) [[6, 4, 2]] even-parity CSS code
    add_css(6, [0b111111], [0b111111])
    # 3) Steane [[7, 1, 3]] CSS code (Hamming self-orthogonal!)
    steane_h = [0b1010101, 0b0110011, 0b0001111]
    add_css(7, steane_h, steane_h)
    # 4) [[8, 3, 2]] color/RM CSS code
    add_css(8, [0xFF], [0x0F, 0x33, 0x55, 0xFF])
    # 5) Shor [[9, 1, 3]] DEGENERATE CSS code! (dx_stab_min = 2 < d = 3, degen_flag = 1!)
    shor_hx = [0b111111000, 0b000111111]
    shor_hz = [
        0b110000000,
        0b011000000,
        0b000110000,
        0b000011000,
        0b000000110,
        0b000000011,
    ]
    add_css(9, shor_hx, shor_hz)
    # Also dual Shor (swap hx, hz -> d_X=3, d_Z=3, asymmetric check weights!)
    add_css(9, shor_hz, shor_hx)
    # 6) [[10, 2, 2]], [[12, 2, 2]], [[14, 2, 2]] even-block & degenerate codes
    add_css(10, [0b1111110000, 0b0000111111], [0b1100000000, 0b0011000000, 0b0000110000, 0b0000001100, 0b0000000011, 0b1111111111])
    # 7) Reed-Muller [[15, 1, 3]] (asymmetric d_X=7, d_Z=3!)
    rm15_hx = [0x5555 & 0x7FFF, 0x3333 & 0x7FFF, 0x0F0F & 0x7FFF, 0x00FF]
    rm15_hz = [
        0x5555 & 0x7FFF,
        0x3333 & 0x7FFF,
        0x0F0F & 0x7FFF,
        0x00FF,
        (0x5555 & 0x3333) & 0x7FFF,
        (0x5555 & 0x0F0F) & 0x7FFF,
        (0x5555 & 0x00FF) & 0x7FFF,
        (0x3333 & 0x0F0F) & 0x7FFF,
        (0x3333 & 0x00FF) & 0x7FFF,
        (0x0F0F & 0x00FF) & 0x7FFF,
    ]
    add_css(15, rm15_hx, rm15_hz)
    add_css(15, rm15_hz, rm15_hx)
    # 8) [[15, 7, 3]] Hamming-15 CSS code
    add_css(15, rm15_hx, rm15_hx)
    # 9) [[16, 4, 3]] / [[16, 6, 4]] RM(1,4)-based self-orthogonal CSS codes
    rm16_hx = [0xFFFF, 0xAAAA, 0xCCCC, 0xF0F0, 0xFF00]
    add_css(16, rm16_hx, rm16_hx)
    # 10) Small hypergraph product / 2x2 and 3x3 toric-like CSS codes: [[8, 2, 2]] toric!
    # 2x2 toric code on 8 edges (4 horizontal 0..3, 4 vertical 4..7):
    toric8_hx = [
        0b00110011,
        0b11001100,
        0b10101010,
    ]
    toric8_hz = [
        0b01010101,
        0b00111100,
        0b11000011,
    ]
    add_css(8, toric8_hx, toric8_hz)
    # 11) Degenerate repetition-concatenated CSS family [[n, k, d]]
    for m in (2, 3, 4):
        n = 4 * m
        if n <= 16:
            hx = [((1 << (2 * m)) - 1) << (i * m) for i in range(0, 3)]
            hx = [r & ((1 << n) - 1) for r in hx if r < (1 << n)]
            hz = [0b11 << (2 * i) for i in range(n // 2)]
            # Keep only commuting subset
            hz_ok = [z for z in hz if all(((x & z).bit_count() & 1) == 0 for x in hx)]
            if hx and hz_ok:
                add_css(n, hx, hz_ok)

    # Systematic CSS synthesis: pick random H_X (rank rx), then pick H_Z inside nullspace(H_X)!
    rng_t = random.Random(seed + 701)
    while len(targeted) < 260:
        n = rng_t.randint(5, 13)
        rx_goal = rng_t.randint(1, max(1, (n - 2) // 2))
        hx_cand = [rng_t.randint(1, (1 << n) - 1) for _ in range(rx_goal)]
        bx, _ = f2_rref(hx_cand, n)
        if not bx or len(bx) >= n - 1:
            continue
        ns = f2_nullspace(bx, n)
        max_rz = n - len(bx) - 1
        if max_rz < 1 or not ns:
            continue
        rz_goal = rng_t.randint(1, min(max_rz, len(ns)))
        # Random linear combinations of nullspace basis vectors
        hz_cand = []
        for _ in range(rz_goal):
            comb = 0
            for bv in ns:
                if rng_t.randint(0, 1):
                    comb ^= bv
            if comb != 0:
                hz_cand.append(comb)
        bz, _ = f2_rref(hz_cand, n)
        if bz and len(bx) + len(bz) < n:
            add_css(n, bx, bz)

    rng = random.Random(seed + 702)
    rand_list: List[Dict[str, object]] = []
    while len(rand_list) < 150:
        n = rng.randint(5, 13)
        rx_goal = rng.randint(1, max(1, (n - 2) // 2))
        bx, _ = f2_rref([rng.randint(1, (1 << n) - 1) for _ in range(rx_goal)], n)
        if not bx or len(bx) >= n - 1:
            continue
        ns = f2_nullspace(bx, n)
        max_rz = n - len(bx) - 1
        if max_rz < 1 or not ns:
            continue
        rz_goal = rng.randint(1, min(max_rz, len(ns)))
        hz_cand = []
        for _ in range(rz_goal):
            comb = 0
            for bv in ns:
                if rng.randint(0, 1):
                    comb ^= bv
            if comb != 0:
                hz_cand.append(comb)
        bz, _ = f2_rref(hz_cand, n)
        if bz and len(bx) + len(bz) < n:
            rand_list.append({"n": n, "hx": bx, "hz": bz})
    return targeted, rand_list


def build_all_witness_banks(
    sieve: NumberTheorySieve, seed: int = 20261214
) -> Dict[str, WitnessBank]:
    """Build deterministic targeted+random exact witness banks for all 14 domains.
    Total primary stress witnesses across all 14 domains: >= 5,000 targeted + >= 1,000 random
    (plus per-domain deep expansion >= 5,000 targeted + >= 1,000 random for every survivor,
    and exhaustive N=2..100,000 scan in C11 for nat_ge_2).
    """
    raw_pairs: Dict[str, Tuple[List[Dict[str, object]], List[Dict[str, object]]]] = {
        "sym2_pd": _sym2_witnesses(seed),
        "sym3_pd": _sym3_witnesses(seed, m_matrix=False),
        "m_matrix_3x3": _sym3_witnesses(seed, m_matrix=True),
        "kuramoto_3cycle_pos": _kuramoto_witnesses(seed, require_pos=True),
        "kuramoto_3cycle_indef": _kuramoto_witnesses(seed, require_pos=False),
        "fwht_h4": _fwht_witnesses(seed, n=4, mc=False),
        "fwht_h8": _fwht_witnesses(seed, n=8, mc=False),
        "fwht_h16": _fwht_witnesses(seed, n=16, mc=False),
        "fwht_h16_mc": _fwht_witnesses(seed, n=16, mc=True),
        "nat_pair_coprime": _coprime_pair_witnesses(seed, limit=sieve.limit),
        "sidon_set": _sidon_witnesses(seed),
        "f2_linear_code": _f2_linear_witnesses(seed),
        "f2_css_code": _f2_css_witnesses(seed),
    }
    nat_t, nat_r = _nat_witnesses(seed, limit=sieve.limit)
    raw_pairs["nat_ge_2"] = ([{"n": x} for x in nat_t], [{"n": x} for x in nat_r])

    banks: Dict[str, WitnessBank] = {}
    for dom, (targ, rnd) in raw_pairs.items():
        all_raw = targ + rnd
        all_env = [compute_observables(dom, r, sieve) for r in all_raw]
        triage_k = min(len(targ), 160)
        banks[dom] = WitnessBank(
            domain=dom,
            triage_raw=targ[:triage_k],
            triage_env=all_env[:triage_k],
            targeted_count=len(targ),
            random_count=len(rnd),
            stress_raw=all_raw,
            stress_env=all_env,
        )
    return banks


def build_domain_deep_raw(
    domain: str,
    base_bank: WitnessBank,
    seed: int = 20261214,
    min_targeted: int = 5000,
    min_random: int = 1000,
) -> Tuple[List[Dict[str, object]], int, int]:
    """Deterministically expand a single domain bank to >= min_targeted targeted +
    >= min_random random raw witnesses (for per-survivor deep adversarial stress).
    Returns (all_raw, targeted_count, random_count).
    """
    targ: List[Dict[str, object]] = list(base_bank.stress_raw[: base_bank.targeted_count])
    rnd: List[Dict[str, object]] = list(base_bank.stress_raw[base_bank.targeted_count :])
    dom_idx = sorted(DOMAIN_TO_FAMILY.keys()).index(domain)
    rng_t = random.Random(seed + 7000 + dom_idx * 37)
    rng_r = random.Random(seed + 9000 + dom_idx * 53)

    if domain == "sym2_pd":
        # Boundary cliffs: near-singular det = 1, high aspect ratios, negative off-diags
        for a in range(1, 65):
            if len(targ) >= min_targeted:
                break
            for d in range(1, 65):
                if len(targ) >= min_targeted:
                    break
                mb = math.isqrt(a * d - 1) if a * d > 1 else 0
                if mb >= 1:
                    targ.append({"a": str(a), "b": str(mb), "d": str(d)})
                    if len(targ) < min_targeted:
                        targ.append({"a": str(a), "b": str(-mb), "d": str(d)})
        while len(targ) < min_targeted:
            q = rng_t.randint(2, 50)
            a = rng_t.randint(1, 30)
            d = rng_t.randint(1, 30)
            b_num = rng_t.randint(1, max(1, math.isqrt(a * d * q * q - 1)))
            if a * d * q * q > b_num * b_num:
                sgn = -1 if rng_t.randint(0, 1) else 1
                targ.append({"a": str(a), "b": frac_to_str(Fraction(sgn * b_num, q)), "d": str(d)})
        while len(rnd) < min_random:
            a = Fraction(rng_r.randint(1, 40), rng_r.randint(1, 5))
            d = Fraction(rng_r.randint(1, 40), rng_r.randint(1, 5))
            b = Fraction(rng_r.randint(-30, 30), rng_r.randint(1, 5))
            if a * d > b * b:
                rnd.append({"a": frac_to_str(a), "b": frac_to_str(b), "d": frac_to_str(d)})

    elif domain == "sym3_pd":
        while len(targ) < min_targeted:
            mode = rng_t.randint(0, 2)
            if mode == 0:
                # Near-singular rank-1 + eps*I
                v0, v1, v2 = rng_t.randint(-5, 5), rng_t.randint(-5, 5), rng_t.randint(-5, 5)
                if v0 == 0 and v1 == 0 and v2 == 0:
                    v0 = 1
                eps = Fraction(1, rng_t.choice((1, 2, 3, 4, 5, 8, 10)))
                targ.append({"m": [
                    frac_to_str(v0 * v0 + eps), str(v0 * v1), str(v0 * v2),
                    frac_to_str(v1 * v1 + eps), str(v1 * v2), frac_to_str(v2 * v2 + eps),
                ]})
            elif mode == 1:
                # Cholesky L L^T + diag(1) with structured signs
                l11 = rng_t.randint(1, 6)
                l21, l22 = rng_t.randint(-5, 5), rng_t.randint(1, 6)
                l31, l32, l33 = rng_t.randint(-5, 5), rng_t.randint(-5, 5), rng_t.randint(1, 6)
                m11 = l11 * l11
                m12 = l11 * l21
                m13 = l11 * l31
                m22 = l21 * l21 + l22 * l22
                m23 = l21 * l31 + l22 * l32
                m33 = l31 * l31 + l32 * l32 + l33 * l33
                targ.append({"m": [str(m11), str(m12), str(m13), str(m22), str(m23), str(m33)]})
            else:
                # Rank-2 + tiny eps*I
                u = (rng_t.randint(-3, 3), rng_t.randint(-3, 3), rng_t.randint(-3, 3))
                w = (rng_t.randint(-3, 3), rng_t.randint(-3, 3), rng_t.randint(-3, 3))
                eps = Fraction(1, rng_t.choice((2, 4, 8)))
                targ.append({"m": [
                    frac_to_str(u[0] * u[0] + w[0] * w[0] + eps),
                    str(u[0] * u[1] + w[0] * w[1]),
                    str(u[0] * u[2] + w[0] * w[2]),
                    frac_to_str(u[1] * u[1] + w[1] * w[1] + eps),
                    str(u[1] * u[2] + w[1] * w[2]),
                    frac_to_str(u[2] * u[2] + w[2] * w[2] + eps),
                ]})
        while len(rnd) < min_random:
            l11 = rng_r.randint(1, 5)
            l21, l22 = rng_r.randint(-4, 4), rng_r.randint(1, 5)
            l31, l32, l33 = rng_r.randint(-4, 4), rng_r.randint(-4, 4), rng_r.randint(1, 5)
            rnd.append({"m": [
                str(l11 * l11), str(l11 * l21), str(l11 * l31),
                str(l21 * l21 + l22 * l22), str(l21 * l31 + l22 * l32),
                str(l31 * l31 + l32 * l32 + l33 * l33),
            ]})

    elif domain == "m_matrix_3x3":
        # Strictly diagonally dominant or weakly-boundary symmetric M-matrices (off <= 0, PD)
        def _gen_m(rng: random.Random, tight: bool) -> Dict[str, object]:
            while True:
                b12 = -rng.randint(0, 6)
                b13 = -rng.randint(0, 6)
                b23 = -rng.randint(0, 6)
                if tight:
                    d1 = (-b12 - b13) + Fraction(rng.choice((1, 1, 2, 3)), rng.choice((1, 2, 4, 8)))
                    d2 = (-b12 - b23) + Fraction(rng.choice((1, 1, 2, 3)), rng.choice((1, 2, 4, 8)))
                    d3 = (-b13 - b23) + Fraction(rng.choice((1, 1, 2, 3)), rng.choice((1, 2, 4, 8)))
                else:
                    d1 = Fraction((-b12 - b13) + rng.randint(1, 8), 1)
                    d2 = Fraction((-b12 - b23) + rng.randint(1, 8), 1)
                    d3 = Fraction((-b13 - b23) + rng.randint(1, 8), 1)
                if d1 <= 0 or d2 <= 0 or d3 <= 0:
                    continue
                m12, m13, m23 = Fraction(b12), Fraction(b13), Fraction(b23)
                p2 = d1 * d2 - m12 * m12
                p3 = d1 * (d2 * d3 - m23 * m23) - m12 * (m12 * d3 - m23 * m13) + m13 * (m12 * m23 - d2 * m13)
                if p2 > 0 and p3 > 0:
                    return {"m": [frac_to_str(d1), str(b12), str(b13), frac_to_str(d2), str(b23), frac_to_str(d3)]}
        while len(targ) < min_targeted:
            targ.append(_gen_m(rng_t, tight=True))
        while len(rnd) < min_random:
            rnd.append(_gen_m(rng_r, tight=False))

    elif domain in ("kuramoto_3cycle_pos", "kuramoto_3cycle_indef"):
        pos_only = domain == "kuramoto_3cycle_pos"
        # Rational cosines (m^2 - n^2)/(m^2 + n^2) and exact integer/rational stiffnesses
        pyth_cos: List[Fraction] = [Fraction(1, 1), Fraction(3, 5), Fraction(4, 5), Fraction(5, 13), Fraction(12, 13), Fraction(7, 25), Fraction(24, 25), Fraction(8, 17), Fraction(15, 17), Fraction(1, 5), Fraction(1, 10), Fraction(1, 20)]
        if not pos_only:
            pyth_cos = pyth_cos + [-c for c in pyth_cos]
        while len(targ) < min_targeted:
            if pos_only:
                w12 = rng_t.choice(pyth_cos) * rng_t.randint(1, 12)
                w23 = rng_t.choice(pyth_cos) * rng_t.randint(1, 12)
                w31 = rng_t.choice(pyth_cos) * rng_t.randint(1, 12)
            else:
                # Target boundary around w12*w23 + w23*w31 + w31*w12 = 0 (indefinite but PSD cliff!)
                mode = rng_t.randint(0, 2)
                if mode == 0:
                    a = rng_t.randint(1, 15)
                    b = rng_t.randint(1, 15)
                    # c = -a*b/(a+b) + tiny delta
                    base = Fraction(-a * b, a + b)
                    delta = Fraction(rng_t.choice((-1, 1, 2, -2)), rng_t.choice((2, 3, 5, 7)))
                    w12, w23, w31 = Fraction(a), Fraction(b), base + delta
                    if w31 == 0:
                        w31 = Fraction(-1, 5)
                else:
                    w12 = rng_t.choice(pyth_cos) * rng_t.randint(1, 8)
                    w23 = rng_t.choice(pyth_cos) * rng_t.randint(1, 8)
                    w31 = rng_t.choice(pyth_cos) * rng_t.randint(1, 8)
                    if w12 + w23 + w31 <= 0:
                        continue
            if w12 + w23 + w31 <= 0:
                continue
            targ.append({"w12": frac_to_str(w12), "w23": frac_to_str(w23), "w31": frac_to_str(w31)})
        while len(rnd) < min_random:
            if pos_only:
                w12 = Fraction(rng_r.randint(1, 25), rng_r.randint(1, 5))
                w23 = Fraction(rng_r.randint(1, 25), rng_r.randint(1, 5))
                w31 = Fraction(rng_r.randint(1, 25), rng_r.randint(1, 5))
            else:
                w12 = Fraction(rng_r.choice((-1, 1)) * rng_r.randint(1, 20), rng_r.randint(1, 5))
                w23 = Fraction(rng_r.choice((-1, 1)) * rng_r.randint(1, 20), rng_r.randint(1, 5))
                w31 = Fraction(rng_r.choice((-1, 1)) * rng_r.randint(1, 20), rng_r.randint(1, 5))
                if w12 + w23 + w31 <= 0:
                    continue
            rnd.append({"w12": frac_to_str(w12), "w23": frac_to_str(w23), "w31": frac_to_str(w31)})

    elif domain in ("fwht_h4", "fwht_h8", "fwht_h16", "fwht_h16_mc"):
        n_val = 4 if domain == "fwht_h4" else (8 if domain == "fwht_h8" else 16)
        mc = domain == "fwht_h16_mc"
        while len(targ) < min_targeted:
            if mc:
                mode = rng_t.randint(0, 2)
                if mode == 0:
                    # Sparse zero-sum dipoles / tripoles / spikes
                    v = [0] * 16
                    k_nz = rng_t.randint(2, 6)
                    idxs = rng_t.sample(range(16), k_nz)
                    s = 0
                    for ix in idxs[:-1]:
                        val = rng_t.choice((-9, -5, -3, -1, 1, 3, 5, 9))
                        v[ix] = val
                        s += val
                    v[idxs[-1]] = -s
                elif mode == 1:
                    # Balanced +/-1 + outlier shift
                    v = [1] * 8 + [-1] * 8
                    rng_t.shuffle(v)
                    j1, j2 = rng_t.sample(range(16), 2)
                    amp = rng_t.randint(1, 12)
                    v[j1] += amp
                    v[j2] -= amp
                else:
                    v = [rng_t.randint(-8, 8) for _ in range(15)]
                    v.append(-sum(v))
                if any(x != 0 for x in v):
                    targ.append({"x": v})
            else:
                mode = rng_t.randint(0, 3)
                if mode == 0:
                    v = [0] * n_val
                    k_nz = rng_t.randint(1, max(2, n_val // 2))
                    for ix in rng_t.sample(range(n_val), k_nz):
                        v[ix] = rng_t.choice((-11, -7, -3, -1, 1, 3, 7, 11))
                elif mode == 1:
                    v = [rng_t.choice((-1, 1)) for _ in range(n_val)]
                    if rng_t.randint(0, 1):
                        v[rng_t.randrange(n_val)] *= rng_t.choice((2, 3, 5, 9))
                elif mode == 2:
                    # Quantization boundary cliff: half-integers scaled by 2
                    v = [rng_t.choice((-15, -13, -7, -5, -3, -1, 0, 1, 3, 5, 7, 13, 15)) for _ in range(n_val)]
                else:
                    v = [rng_t.randint(-10, 10) for _ in range(n_val)]
                if any(x != 0 for x in v):
                    targ.append({"x": v})
        while len(rnd) < min_random:
            if mc:
                v = [rng_r.randint(-10, 10) for _ in range(15)]
                v.append(-sum(v))
            else:
                v = [rng_r.randint(-12, 12) for _ in range(n_val)]
            if any(x != 0 for x in v):
                rnd.append({"x": v})

    elif domain == "nat_ge_2":
        seen_n = {int(r["n"]) for r in targ}
        for x in range(2, 100001):
            if len(targ) >= min_targeted:
                break
            if x not in seen_n and (x < 4000 or x % 17 == 1 or x % 12 == 0):
                seen_n.add(x)
                targ.append({"n": x})
        while len(rnd) < min_random:
            rnd.append({"n": rng_r.randint(2, 100000)})

    elif domain == "nat_pair_coprime":
        # Prime-power pairs (high ABC radical quality!) + dense small coprimes
        prime_pows = [1]
        for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31):
            v = p
            while v < 50000:
                prime_pows.append(v)
                v *= p
        prime_pows = sorted(set(prime_pows))
        seen_p = {(int(r["a"]), int(r["b"])) for r in targ}
        for i in range(len(prime_pows)):
            if len(targ) >= min_targeted:
                break
            a = prime_pows[i]
            for j in range(i + 1, len(prime_pows)):
                b = prime_pows[j]
                if a + b > 100000:
                    break
                if math.gcd(a, b) == 1 and (a, b) not in seen_p:
                    seen_p.add((a, b))
                    targ.append({"a": a, "b": b})
                    if len(targ) >= min_targeted:
                        break
        for a in range(1, 150):
            if len(targ) >= min_targeted:
                break
            for b in range(a + 1, 180):
                if math.gcd(a, b) == 1 and (a, b) not in seen_p:
                    seen_p.add((a, b))
                    targ.append({"a": a, "b": b})
                    if len(targ) >= min_targeted:
                        break
        while len(rnd) < min_random:
            a = rng_r.randint(1, 20000)
            b = rng_r.randint(a + 1, 50000)
            if a + b <= 100000 and math.gcd(a, b) == 1:
                rnd.append({"a": a, "b": b})

    elif domain == "sidon_set":
        def _gen_sidon(rng: random.Random, k_min: int, k_max: int, step_max: int) -> Dict[str, object]:
            k_goal = rng.randint(k_min, k_max)
            elems = [rng.randint(0, 3)]
            sums = {2 * elems[0]}
            cur = elems[0]
            while len(elems) < k_goal:
                cand = cur + rng.randint(1, step_max)
                bad = False
                new_s = []
                for e in elems:
                    s = e + cand
                    if s in sums:
                        bad = True
                        break
                    new_s.append(s)
                if not bad and (2 * cand) not in sums:
                    elems.append(cand)
                    for s in new_s:
                        sums.add(s)
                    sums.add(2 * cand)
                    cur = cand
                else:
                    cur += 1
            return {"elems": elems}
        while len(targ) < min_targeted:
            targ.append(_gen_sidon(rng_t, 3, 9, 4))
        while len(rnd) < min_random:
            rnd.append(_gen_sidon(rng_r, 3, 8, 12))

    elif domain == "f2_linear_code":
        while len(targ) < min_targeted:
            n = rng_t.randint(4, 11)
            k = rng_t.randint(1, min(6, n - 1))
            rows = [rng_t.randint(1, (1 << n) - 1) for _ in range(k)]
            b, _ = f2_rref(rows, n)
            if len(b) == k:
                targ.append({"n": n, "rows": b})
        while len(rnd) < min_random:
            n = rng_r.randint(4, 11)
            k = rng_r.randint(1, min(6, n - 1))
            rows = [rng_r.randint(1, (1 << n) - 1) for _ in range(k)]
            b, _ = f2_rref(rows, n)
            if len(b) == k:
                rnd.append({"n": n, "rows": b})

    elif domain == "f2_css_code":
        def _gen_css(rng: random.Random) -> Dict[str, object]:
            while True:
                n = rng.randint(5, 10)
                rx_goal = rng.randint(1, max(1, (n - 2) // 2))
                bx, _ = f2_rref([rng.randint(1, (1 << n) - 1) for _ in range(rx_goal)], n)
                if not bx or len(bx) >= n - 1:
                    continue
                ns = f2_nullspace(bx, n)
                max_rz = n - len(bx) - 1
                if max_rz < 1 or not ns:
                    continue
                rz_goal = rng.randint(1, min(max_rz, len(ns)))
                hz_cand = []
                for _ in range(rz_goal):
                    comb = 0
                    for bv in ns:
                        if rng.randint(0, 1):
                            comb ^= bv
                    if comb != 0:
                        hz_cand.append(comb)
                bz, _ = f2_rref(hz_cand, n)
                if bz and len(bx) + len(bz) < n and (n - len(bx)) <= 11 and (n - len(bz)) <= 11:
                    return {"n": n, "hx": bx, "hz": bz}
        while len(targ) < min_targeted:
            targ.append(_gen_css(rng_t))
        while len(rnd) < min_random:
            rnd.append(_gen_css(rng_r))

    return targ + rnd, len(targ), len(rnd)


# =============================================================================
# 5. Falsification Adjudicator & Independent Witness Verifier
# =============================================================================

def adjudicate_conjecture(
    conj: Dict[str, object],
    bank: WitnessBank,
) -> Dict[str, object]:
    """Adjudicate a single conjecture strictly over exact rational arithmetic.
    Returns status FALSIFIED (with minimal exact witness) or SURVIVED (passed full bank).
    """
    lhs_ast, rhs_ast = validate_conjecture_spec(conj)
    op = str(conj["op"])

    # Phase 1: fast triage bank; Phase 2: full adversarial stress bank
    checked = 0
    for idx, env in enumerate(bank.stress_env):
        checked += 1
        try:
            lv = eval_ast(lhs_ast, env)
            rv = eval_ast(rhs_ast, env)
        except EvalDomainError as exc:
            return {
                "id": conj["id"],
                "family": conj["family"],
                "domain": conj["domain"],
                "status": "FALSIFIED",
                "reason": "DIV_BY_ZERO_ON_DOMAIN",
                "detail": str(exc),
                "witness_raw": bank.stress_raw[idx],
                "lhs_val": "DIV_BY_ZERO",
                "rhs_val": "DIV_BY_ZERO",
                "checked_count": checked,
            }
        if not compare_exact(lv, op, rv):
            return {
                "id": conj["id"],
                "family": conj["family"],
                "domain": conj["domain"],
                "status": "FALSIFIED",
                "reason": "COUNTEREXAMPLE",
                "witness_raw": bank.stress_raw[idx],
                "lhs_val": frac_to_str(lv),
                "rhs_val": frac_to_str(rv),
                "checked_count": checked,
            }
    return {
        "id": conj["id"],
        "family": conj["family"],
        "domain": conj["domain"],
        "status": "SURVIVED",
        "checked_count": checked,
        "targeted_checked": bank.targeted_count,
        "random_checked": bank.random_count,
    }


def verify_falsification_witness(
    conj: Dict[str, object],
    verdict: Dict[str, object],
    sieve: NumberTheorySieve,
) -> None:
    """Independently re-verify a claimed falsification witness from raw mathematical data.
    Raises PopperError on any mismatch or forged witness (fail-closed!).
    """
    require(verdict.get("status") == "FALSIFIED", "NOT_FALSIFIED", "Verdict is not FALSIFIED")
    lhs_ast, rhs_ast = validate_conjecture_spec(conj)
    dom = str(conj["domain"])
    op = str(conj["op"])
    raw = verdict["witness_raw"]
    require(isinstance(raw, dict), "BAD_WITNESS", "witness_raw must be dict")
    env = compute_observables(dom, raw, sieve)
    reason = str(verdict.get("reason", "COUNTEREXAMPLE"))
    if reason == "DIV_BY_ZERO_ON_DOMAIN":
        try:
            eval_ast(lhs_ast, env)
            eval_ast(rhs_ast, env)
        except EvalDomainError:
            return
        raise PopperError("[FORGED_DIVZERO] Witness did not trigger division by zero")
    lv = eval_ast(lhs_ast, env)
    rv = eval_ast(rhs_ast, env)
    require(
        frac_to_str(lv) == str(verdict["lhs_val"]),
        "LHS_MISMATCH",
        f"Claimed LHS {verdict['lhs_val']} != exact {frac_to_str(lv)}",
    )
    require(
        frac_to_str(rv) == str(verdict["rhs_val"]),
        "RHS_MISMATCH",
        f"Claimed RHS {verdict['rhs_val']} != exact {frac_to_str(rv)}",
    )
    require(
        not compare_exact(lv, op, rv),
        "WITNESS_NOT_VIOLATION",
        f"Witness satisfies {lv} {op} {rv} — NOT a counterexample!",
    )


def _selftest() -> None:
    sieve = NumberTheorySieve(limit=100000)
    # 1. Verify Kuramoto negative-cosine PSD counterexample
    k_conj = {
        "id": "self_kura",
        "family": "A_spectral_schur",
        "domain": "kuramoto_3cycle_indef",
        "title": "Naive negative edge implies negative eigenvalue",
        "lhs_expr": "neg_count",
        "op": ">=",
        "rhs_expr": "1 - m_matrix_flag",
    }
    banks = build_all_witness_banks(sieve, seed=42)
    v = adjudicate_conjecture(k_conj, banks["kuramoto_3cycle_indef"])
    require(v["status"] == "FALSIFIED", "SELF_KURA", "Expected Kuramoto trap falsified")
    verify_falsification_witness(k_conj, v, sieve)
    # 2. Verify H4 bent function kills crest_x_sq * crest_y_sq >= n
    b_conj = {
        "id": "self_bent",
        "family": "B_fwht_quant",
        "domain": "fwht_h4",
        "title": "Naive crest product uncertainty",
        "lhs_expr": "crest_x_sq * crest_y_sq",
        "op": ">=",
        "rhs_expr": "n",
    }
    v2 = adjudicate_conjecture(b_conj, banks["fwht_h4"])
    require(v2["status"] == "FALSIFIED", "SELF_BENT", "Expected H4 bent trap falsified")
    verify_falsification_witness(b_conj, v2, sieve)
    # 3. Verify Shor [[9,1,3]] kills naive d <= dx_stab_min
    d_conj = {
        "id": "self_shor",
        "family": "D_f2_coding",
        "domain": "f2_css_code",
        "title": "Naive non-degenerate CSS stabilizer bound",
        "lhs_expr": "d",
        "op": "<=",
        "rhs_expr": "dx_stab_min",
    }
    v3 = adjudicate_conjecture(d_conj, banks["f2_css_code"])
    require(v3["status"] == "FALSIFIED", "SELF_SHOR", "Expected Shor degenerate trap falsified")
    verify_falsification_witness(d_conj, v3, sieve)
    total_t = sum(b.targeted_count for b in banks.values())
    total_r = sum(b.random_count for b in banks.values())
    require(total_t >= 5000 and total_r >= 1000, "SELF_BANK_SIZE", f"Bank too small: {total_t}/{total_r}")
    print(f"POPPER_FALSIFIER_SELFTEST_OK (targeted={total_t}, random={total_r})")


if __name__ == "__main__":
    _selftest()
