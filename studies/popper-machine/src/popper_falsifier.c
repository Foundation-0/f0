/*
 * The Popper Machine -- Pure ISO C11 Exact __int128 Falsification & Replay Kernel
 * Zero floating-point operations in any mathematical calculation or verdict.
 * Zero external dependencies beyond ISO C11 standard headers.
 *
 * Build:
 *   gcc -std=c11 -O2 -Wall -Wextra -Werror src/popper_falsifier.c -o popper_falsifier
 *   gcc -std=c11 -O1 -g -Wall -Wextra -Werror -fsanitize=address,undefined \
 *       src/popper_falsifier.c -o popper_falsifier_asan
 */

#define _POSIX_C_SOURCE 200809L

#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef __int128 i128;
typedef unsigned __int128 u128;

static const u128 U128_I128_MAX = (((u128)1) << 127) - 1;

/* =========================================================================
 * 1. Overflow-Checked Exact __int128 Rational Arithmetic (ZERO UB / ZERO FLOAT)
 * ========================================================================= */

typedef struct {
    i128 num;
    i128 den; /* always > 0 */
} Rat;

enum {
    EVAL_OK = 0,
    EVAL_DIVZERO = 1,
    EVAL_OVERFLOW = 2,
    EVAL_PARSE_ERR = 3
};

static inline u128 i128_abs_u(i128 x) {
    if (x < 0) {
        return (u128)(-(x + 1)) + (u128)1;
    }
    return (u128)x;
}

static inline u128 u128_gcd(u128 a, u128 b) {
    while (b != 0) {
        u128 t = a % b;
        a = b;
        b = t;
    }
    return a;
}

static inline int i128_add_chk(i128 a, i128 b, i128 *out) {
    if (b > 0 && a > (i128)U128_I128_MAX - b) return 0;
    if (b < 0 && a < (-(i128)U128_I128_MAX) - b) return 0;
    *out = a + b;
    return 1;
}

static inline int i128_sub_chk(i128 a, i128 b, i128 *out) {
    if (b == (-(i128)U128_I128_MAX) - 1) return 0;
    return i128_add_chk(a, -b, out);
}

static inline int i128_mul_chk(i128 a, i128 b, i128 *out) {
    if (a == 0 || b == 0) {
        *out = 0;
        return 1;
    }
    int neg = ((a < 0) ^ (b < 0));
    u128 ua = i128_abs_u(a);
    u128 ub = i128_abs_u(b);
    if (ua > U128_I128_MAX / ub) return 0;
    u128 p = ua * ub;
    *out = neg ? -(i128)p : (i128)p;
    return 1;
}

static inline Rat rat_int(i128 v) {
    Rat r;
    r.num = v;
    r.den = 1;
    return r;
}

static int rat_make(i128 num, i128 den, Rat *out) {
    if (den == 0) return EVAL_DIVZERO;
    if (den < 0) {
        if (num == (-(i128)U128_I128_MAX) - 1 || den == (-(i128)U128_I128_MAX) - 1)
            return EVAL_OVERFLOW;
        num = -num;
        den = -den;
    }
    if (num == 0) {
        out->num = 0;
        out->den = 1;
        return EVAL_OK;
    }
    u128 g = u128_gcd(i128_abs_u(num), (u128)den);
    out->num = (num < 0) ? -(i128)(i128_abs_u(num) / g) : (i128)((u128)num / g);
    out->den = (i128)((u128)den / g);
    return EVAL_OK;
}

static int rat_add(Rat a, Rat b, Rat *out) {
    u128 g = u128_gcd((u128)a.den, (u128)b.den);
    i128 ad = (i128)((u128)a.den / g);
    i128 bd = (i128)((u128)b.den / g);
    i128 t1, t2, num, den;
    if (!i128_mul_chk(a.num, bd, &t1)) return EVAL_OVERFLOW;
    if (!i128_mul_chk(b.num, ad, &t2)) return EVAL_OVERFLOW;
    if (!i128_add_chk(t1, t2, &num)) return EVAL_OVERFLOW;
    if (!i128_mul_chk(ad, b.den, &den)) return EVAL_OVERFLOW;
    return rat_make(num, den, out);
}

static int rat_sub(Rat a, Rat b, Rat *out) {
    Rat nb = b;
    if (nb.num == (-(i128)U128_I128_MAX) - 1) return EVAL_OVERFLOW;
    nb.num = -nb.num;
    return rat_add(a, nb, out);
}

static int rat_mul(Rat a, Rat b, Rat *out) {
    if (a.num == 0 || b.num == 0) {
        *out = rat_int(0);
        return EVAL_OK;
    }
    u128 g1 = u128_gcd(i128_abs_u(a.num), (u128)b.den);
    u128 g2 = u128_gcd(i128_abs_u(b.num), (u128)a.den);
    i128 an = (a.num < 0) ? -(i128)(i128_abs_u(a.num) / g1) : (i128)((u128)a.num / g1);
    i128 bd = (i128)((u128)b.den / g1);
    i128 bn = (b.num < 0) ? -(i128)(i128_abs_u(b.num) / g2) : (i128)((u128)b.num / g2);
    i128 ad = (i128)((u128)a.den / g2);
    i128 num, den;
    if (!i128_mul_chk(an, bn, &num)) return EVAL_OVERFLOW;
    if (!i128_mul_chk(ad, bd, &den)) return EVAL_OVERFLOW;
    out->num = num;
    out->den = den;
    return EVAL_OK;
}

static int rat_div(Rat a, Rat b, Rat *out) {
    if (b.num == 0) return EVAL_DIVZERO;
    Rat inv;
    if (b.num < 0) {
        if (b.num == (-(i128)U128_I128_MAX) - 1) return EVAL_OVERFLOW;
        inv.num = -b.den;
        inv.den = -b.num;
    } else {
        inv.num = b.den;
        inv.den = b.num;
    }
    return rat_mul(a, inv, out);
}

static int rat_pow(Rat base, int exp, Rat *out) {
    if (exp == 0) {
        *out = rat_int(1);
        return EVAL_OK;
    }
    Rat acc = rat_int(1);
    Rat cur = base;
    int e = exp;
    while (e > 0) {
        if (e & 1) {
            int rc = rat_mul(acc, cur, &acc);
            if (rc != EVAL_OK) return rc;
        }
        e >>= 1;
        if (e > 0) {
            int rc = rat_mul(cur, cur, &cur);
            if (rc != EVAL_OK) return rc;
        }
    }
    *out = acc;
    return EVAL_OK;
}

static int rat_cmp(Rat a, Rat b, int *cmp_out) {
    if (a.num == b.num && a.den == b.den) {
        *cmp_out = 0;
        return EVAL_OK;
    }
    if (a.num <= 0 && b.num >= 0) {
        *cmp_out = (a.num == 0 && b.num == 0) ? 0 : -1;
        return EVAL_OK;
    }
    if (a.num >= 0 && b.num <= 0) {
        *cmp_out = 1;
        return EVAL_OK;
    }
    u128 g = u128_gcd((u128)a.den, (u128)b.den);
    i128 ad = (i128)((u128)a.den / g);
    i128 bd = (i128)((u128)b.den / g);
    i128 l, r;
    if (i128_mul_chk(a.num, bd, &l) && i128_mul_chk(b.num, ad, &r)) {
        *cmp_out = (l < r) ? -1 : ((l > r) ? 1 : 0);
        return EVAL_OK;
    }
    /* Fallback exact continued-fraction comparison for huge reduced rationals */
    int neg = (a.num < 0);
    u128 p1 = i128_abs_u(a.num), q1 = (u128)a.den;
    u128 p2 = i128_abs_u(b.num), q2 = (u128)b.den;
    int flip = neg ? -1 : 1;
    while (1) {
        u128 w1 = p1 / q1;
        u128 w2 = p2 / q2;
        if (w1 != w2) {
            *cmp_out = (w1 < w2) ? -flip : flip;
            return EVAL_OK;
        }
        u128 r1 = p1 % q1;
        u128 r2 = p2 % q2;
        if (r1 == 0 && r2 == 0) {
            *cmp_out = 0;
            return EVAL_OK;
        }
        if (r1 == 0) {
            *cmp_out = -flip;
            return EVAL_OK;
        }
        if (r2 == 0) {
            *cmp_out = flip;
            return EVAL_OK;
        }
        p1 = q1; q1 = r1;
        p2 = q2; q2 = r2;
        flip = -flip;
    }
}

static Rat rat_abs(Rat a) {
    if (a.num < 0) a.num = -a.num;
    return a;
}

static int i128_to_str(i128 v, char *buf, size_t sz) {
    char tmp[64];
    int pos = 0;
    int neg = (v < 0);
    u128 uv = i128_abs_u(v);
    if (uv == 0) {
        tmp[pos++] = '0';
    } else {
        while (uv > 0) {
            tmp[pos++] = (char)('0' + (int)(uv % 10));
            uv /= 10;
        }
    }
    size_t need = (size_t)pos + (neg ? 1 : 0) + 1;
    if (need > sz) return 0;
    size_t idx = 0;
    if (neg) buf[idx++] = '-';
    for (int i = pos - 1; i >= 0; --i) buf[idx++] = tmp[i];
    buf[idx] = '\0';
    return 1;
}

static void rat_to_str(Rat r, char *buf, size_t sz) {
    char nbuf[64], dbuf[64];
    i128_to_str(r.num, nbuf, sizeof(nbuf));
    if (r.den == 1) {
        snprintf(buf, sz, "%s", nbuf);
    } else {
        i128_to_str(r.den, dbuf, sizeof(dbuf));
        snprintf(buf, sz, "%s/%s", nbuf, dbuf);
    }
}

static int parse_i128_str(const char *s, i128 *out) {
    while (*s && isspace((unsigned char)*s)) s++;
    int neg = 0;
    if (*s == '-') {
        neg = 1;
        s++;
    } else if (*s == '+') {
        s++;
    }
    if (!isdigit((unsigned char)*s)) return 0;
    u128 acc = 0;
    while (isdigit((unsigned char)*s)) {
        u128 d = (u128)(*s - '0');
        if (acc > (U128_I128_MAX - d) / 10) return 0;
        acc = acc * 10 + d;
        s++;
    }
    while (*s && isspace((unsigned char)*s)) s++;
    if (*s != '\0') return 0;
    *out = neg ? -(i128)acc : (i128)acc;
    return 1;
}

static int parse_rat_str(const char *s, Rat *out) {
    const char *slash = strchr(s, '/');
    if (!slash) {
        i128 n;
        if (!parse_i128_str(s, &n)) return 0;
        *out = rat_int(n);
        return 1;
    }
    size_t nlen = (size_t)(slash - s);
    if (nlen >= 60) return 0;
    char nb[64];
    memcpy(nb, s, nlen);
    nb[nlen] = '\0';
    i128 num, den;
    if (!parse_i128_str(nb, &num)) return 0;
    if (!parse_i128_str(slash + 1, &den)) return 0;
    return rat_make(num, den, out) == EVAL_OK;
}

/* =========================================================================
 * 2. Domain Atom Tables & Environment Storage
 * ========================================================================= */

#define MAX_ATOMS 32

typedef enum {
    DOM_SYM2_PD = 0,
    DOM_SYM3_PD = 1,
    DOM_MMAT_3X3 = 2,
    DOM_KURA_POS = 3,
    DOM_KURA_INDEF = 4,
    DOM_FWHT_H4 = 5,
    DOM_FWHT_H8 = 6,
    DOM_FWHT_H16 = 7,
    DOM_FWHT_H16_MC = 8,
    DOM_NAT_GE_2 = 9,
    DOM_NAT_PAIR = 10,
    DOM_SIDON = 11,
    DOM_F2_LINEAR = 12,
    DOM_F2_CSS = 13,
    DOM_COUNT = 14
} DomainId;

static const char *DOMAIN_NAMES[DOM_COUNT] = {
    "sym2_pd",
    "sym3_pd",
    "m_matrix_3x3",
    "kuramoto_3cycle_pos",
    "kuramoto_3cycle_indef",
    "fwht_h4",
    "fwht_h8",
    "fwht_h16",
    "fwht_h16_mc",
    "nat_ge_2",
    "nat_pair_coprime",
    "sidon_set",
    "f2_linear_code",
    "f2_css_code",
};

static int domain_from_name(const char *name) {
    for (int i = 0; i < DOM_COUNT; ++i) {
        if (strcmp(name, DOMAIN_NAMES[i]) == 0) return i;
    }
    return -1;
}

static const char *ATOMS_SYM2[] = {
    "tr", "det", "frob2", "schur", "diag_min", "diag_max", "off_abs",
    "gersh_min", "gersh_max", "disc", "tr_inv", "cond_proxy", "inv_diag_sum", NULL
};

static const char *ATOMS_SYM3[] = {
    "tr", "e2", "det", "frob2", "tr3", "diag_prod", "schur1", "schur_tr",
    "schur_det", "gersh_min", "gersh_max", "diag_min", "diag_max", "tr_inv",
    "off_frob2", NULL
};

static const char *ATOMS_MMAT[] = {
    "tr", "e2", "det", "frob2", "tr3", "diag_prod", "schur1", "schur_tr",
    "schur_det", "gersh_min", "gersh_max", "diag_min", "diag_max", "tr_inv",
    "off_frob2", "min_inv_entry", "max_inv_entry", "row_margin_min",
    "off_abs_sum", NULL
};

static const char *ATOMS_KURA[] = {
    "w12", "w23", "w31", "w_sum", "w_min", "w_max", "lap_tr", "lap_e2",
    "lred_tr", "lred_det", "neg_count", "pos_count", "kron_num", "kron_den",
    "m_matrix_flag", NULL
};

static const char *ATOMS_FWHT[] = {
    "n", "x_l1", "x_l2sq", "x_linf", "x_linfsq", "x_l4", "x_dc", "x_dcsq",
    "x_nnz", "y_l1", "y_l2sq", "y_linf", "y_linfsq", "y_l4", "y_ac_linfsq",
    "y_ac_l2sq", "y_nnz", "crest_x_sq", "crest_y_sq", "kurt_x", "kurt_y",
    "nnz_prod", "l1_prod_ratio", "dc_frac", "ac_frac", "q4_rel_mse_x",
    "q4_rel_mse_y", NULL
};

static const char *ATOMS_NAT[] = {
    "n", "phi", "sigma", "tau", "omega", "big_omega", "rad", "lpf", "gpf",
    "mu", "mertens", "pi_n", "totient_sum", "es_min_x", "is_prime",
    "is_sqfree", NULL
};

static const char *ATOMS_PAIR[] = {
    "a", "b", "c", "rad_abc", "phi_a", "phi_b", "phi_c", "sigma_a",
    "sigma_b", "sigma_c", "tau_a", "tau_b", "tau_c", "omega_abc", NULL
};

static const char *ATOMS_SIDON[] = {
    "k", "span", "sumset_size", "diffset_size", "sum_elems", "gap_max",
    "gap_min", NULL
};

static const char *ATOMS_F2LIN[] = {
    "n", "k", "d", "d_dual", "m", "w_row_min", "w_row_max", "h_row_max",
    "a_d", "sum_wt", "nz_cols", "even_flag", "self_orth_flag", "griesmer_rhs",
    "hamming_vol", "two_pow_m", NULL
};

static const char *ATOMS_F2CSS[] = {
    "n", "rx", "rz", "k", "dx", "dz", "d", "dx_stab_min", "wx", "wz",
    "w_max", "girth", "q_singleton_gap", "k_d2_over_n", "degen_flag", NULL
};

static const char **domain_atoms(int dom) {
    switch (dom) {
        case DOM_SYM2_PD: return ATOMS_SYM2;
        case DOM_SYM3_PD: return ATOMS_SYM3;
        case DOM_MMAT_3X3: return ATOMS_MMAT;
        case DOM_KURA_POS:
        case DOM_KURA_INDEF: return ATOMS_KURA;
        case DOM_FWHT_H4:
        case DOM_FWHT_H8:
        case DOM_FWHT_H16:
        case DOM_FWHT_H16_MC: return ATOMS_FWHT;
        case DOM_NAT_GE_2: return ATOMS_NAT;
        case DOM_NAT_PAIR: return ATOMS_PAIR;
        case DOM_SIDON: return ATOMS_SIDON;
        case DOM_F2_LINEAR: return ATOMS_F2LIN;
        case DOM_F2_CSS: return ATOMS_F2CSS;
        default: return NULL;
    }
}

static int atom_index(int dom, const char *name) {
    const char **list = domain_atoms(dom);
    if (!list) return -1;
    for (int i = 0; list[i] != NULL; ++i) {
        if (strcmp(list[i], name) == 0) return i;
    }
    return -1;
}

typedef struct {
    Rat vals[MAX_ATOMS];
} Env;

/* =========================================================================
 * 3. Strictly Typed Recursive-Descent Expression AST Parser & Evaluator
 * ========================================================================= */

typedef enum {
    NK_INT = 0,
    NK_VAR,
    NK_NEG,
    NK_ADD,
    NK_SUB,
    NK_MUL,
    NK_DIV,
    NK_POW,
    NK_ABS,
    NK_MIN,
    NK_MAX
} NodeKind;

typedef struct {
    NodeKind kind;
    i128 ival;
    int var_idx;
    int left;
    int right;
} AstNode;

#define MAX_AST_NODES 256

typedef struct {
    AstNode nodes[MAX_AST_NODES];
    int count;
    int root;
} AstExpr;

typedef struct {
    const char *src;
    size_t pos;
    int dom;
    AstExpr *expr;
    int err;
} ExprParser;

static void ep_skip_ws(ExprParser *p) {
    while (p->src[p->pos] && isspace((unsigned char)p->src[p->pos])) p->pos++;
}

static int ep_alloc(ExprParser *p, AstNode node) {
    if (p->expr->count >= MAX_AST_NODES) {
        p->err = 1;
        return -1;
    }
    int idx = p->expr->count++;
    p->expr->nodes[idx] = node;
    return idx;
}

static int ep_parse_add(ExprParser *p);

static int ep_parse_atom(ExprParser *p) {
    ep_skip_ws(p);
    char c = p->src[p->pos];
    if (isdigit((unsigned char)c)) {
        u128 v = 0;
        while (isdigit((unsigned char)p->src[p->pos])) {
            u128 d = (u128)(p->src[p->pos] - '0');
            if (v > (U128_I128_MAX - d) / 10) {
                p->err = 1;
                return -1;
            }
            v = v * 10 + d;
            p->pos++;
        }
        if (p->src[p->pos] == '.') {
            p->err = 1; /* float literal forbidden */
            return -1;
        }
        AstNode nd;
        memset(&nd, 0, sizeof(nd));
        nd.kind = NK_INT;
        nd.ival = (i128)v;
        return ep_alloc(p, nd);
    }
    if (c == '(') {
        p->pos++;
        int inner = ep_parse_add(p);
        ep_skip_ws(p);
        if (p->src[p->pos] != ')') {
            p->err = 1;
            return -1;
        }
        p->pos++;
        return inner;
    }
    if (isalpha((unsigned char)c) || c == '_') {
        char ident[64];
        size_t len = 0;
        while (isalnum((unsigned char)p->src[p->pos]) || p->src[p->pos] == '_') {
            if (len + 1 >= sizeof(ident)) {
                p->err = 1;
                return -1;
            }
            ident[len++] = p->src[p->pos++];
        }
        ident[len] = '\0';
        ep_skip_ws(p);
        if (p->src[p->pos] == '(') {
            p->pos++;
            int a1 = ep_parse_add(p);
            ep_skip_ws(p);
            if (strcmp(ident, "abs") == 0) {
                if (p->src[p->pos] != ')') {
                    p->err = 1;
                    return -1;
                }
                p->pos++;
                AstNode nd = {NK_ABS, 0, -1, a1, -1};
                return ep_alloc(p, nd);
            }
            if (strcmp(ident, "min") == 0 || strcmp(ident, "max") == 0) {
                if (p->src[p->pos] != ',') {
                    p->err = 1;
                    return -1;
                }
                p->pos++;
                int a2 = ep_parse_add(p);
                ep_skip_ws(p);
                if (p->src[p->pos] != ')') {
                    p->err = 1;
                    return -1;
                }
                p->pos++;
                AstNode nd = {strcmp(ident, "min") == 0 ? NK_MIN : NK_MAX, 0, -1, a1, a2};
                return ep_alloc(p, nd);
            }
            p->err = 1;
            return -1;
        }
        int vidx = atom_index(p->dom, ident);
        if (vidx < 0) {
            p->err = 1;
            return -1;
        }
        AstNode nd = {NK_VAR, 0, vidx, -1, -1};
        return ep_alloc(p, nd);
    }
    p->err = 1;
    return -1;
}

static int ep_parse_pow(ExprParser *p) {
    int base = ep_parse_atom(p);
    if (p->err) return -1;
    ep_skip_ws(p);
    if (p->src[p->pos] == '^') {
        p->pos++;
        ep_skip_ws(p);
        if (!isdigit((unsigned char)p->src[p->pos])) {
            p->err = 1;
            return -1;
        }
        int e = 0;
        while (isdigit((unsigned char)p->src[p->pos])) {
            e = e * 10 + (p->src[p->pos] - '0');
            if (e > 6) {
                p->err = 1;
                return -1;
            }
            p->pos++;
        }
        AstNode nd = {NK_POW, (i128)e, -1, base, -1};
        return ep_alloc(p, nd);
    }
    return base;
}

static int ep_parse_unary(ExprParser *p) {
    ep_skip_ws(p);
    if (p->src[p->pos] == '-') {
        p->pos++;
        int child = ep_parse_unary(p);
        AstNode nd = {NK_NEG, 0, -1, child, -1};
        return ep_alloc(p, nd);
    }
    if (p->src[p->pos] == '+') {
        p->pos++;
        return ep_parse_unary(p);
    }
    return ep_parse_pow(p);
}

static int ep_parse_mul(ExprParser *p) {
    int left = ep_parse_unary(p);
    if (p->err) return -1;
    while (1) {
        ep_skip_ws(p);
        char c = p->src[p->pos];
        if (c == '*' || c == '/') {
            p->pos++;
            int right = ep_parse_unary(p);
            if (p->err) return -1;
            AstNode nd = {c == '*' ? NK_MUL : NK_DIV, 0, -1, left, right};
            left = ep_alloc(p, nd);
        } else {
            break;
        }
    }
    return left;
}

static int ep_parse_add(ExprParser *p) {
    int left = ep_parse_mul(p);
    if (p->err) return -1;
    while (1) {
        ep_skip_ws(p);
        char c = p->src[p->pos];
        if (c == '+' || c == '-') {
            p->pos++;
            int right = ep_parse_mul(p);
            if (p->err) return -1;
            AstNode nd = {c == '+' ? NK_ADD : NK_SUB, 0, -1, left, right};
            left = ep_alloc(p, nd);
        } else {
            break;
        }
    }
    return left;
}

static int compile_expr(const char *src, int dom, AstExpr *out) {
    out->count = 0;
    out->root = -1;
    ExprParser p = {src, 0, dom, out, 0};
    int root = ep_parse_add(&p);
    ep_skip_ws(&p);
    if (p.err || p.src[p.pos] != '\0' || root < 0) return 0;
    out->root = root;
    return 1;
}

static int eval_node(const AstExpr *e, int idx, const Env *env, Rat *out) {
    const AstNode *nd = &e->nodes[idx];
    switch (nd->kind) {
        case NK_INT:
            *out = rat_int(nd->ival);
            return EVAL_OK;
        case NK_VAR:
            *out = env->vals[nd->var_idx];
            return EVAL_OK;
        case NK_NEG: {
            Rat v;
            int rc = eval_node(e, nd->left, env, &v);
            if (rc != EVAL_OK) return rc;
            if (v.num == (-(i128)U128_I128_MAX) - 1) return EVAL_OVERFLOW;
            v.num = -v.num;
            *out = v;
            return EVAL_OK;
        }
        case NK_ABS: {
            Rat v;
            int rc = eval_node(e, nd->left, env, &v);
            if (rc != EVAL_OK) return rc;
            if (v.num == (-(i128)U128_I128_MAX) - 1) return EVAL_OVERFLOW;
            *out = rat_abs(v);
            return EVAL_OK;
        }
        case NK_POW: {
            Rat v;
            int rc = eval_node(e, nd->left, env, &v);
            if (rc != EVAL_OK) return rc;
            return rat_pow(v, (int)nd->ival, out);
        }
        case NK_ADD:
        case NK_SUB:
        case NK_MUL:
        case NK_DIV:
        case NK_MIN:
        case NK_MAX: {
            Rat lv, rv;
            int rc = eval_node(e, nd->left, env, &lv);
            if (rc != EVAL_OK) return rc;
            rc = eval_node(e, nd->right, env, &rv);
            if (rc != EVAL_OK) return rc;
            if (nd->kind == NK_ADD) return rat_add(lv, rv, out);
            if (nd->kind == NK_SUB) return rat_sub(lv, rv, out);
            if (nd->kind == NK_MUL) return rat_mul(lv, rv, out);
            if (nd->kind == NK_DIV) return rat_div(lv, rv, out);
            int cmp = 0;
            rc = rat_cmp(lv, rv, &cmp);
            if (rc != EVAL_OK) return rc;
            if (nd->kind == NK_MIN) *out = (cmp <= 0) ? lv : rv;
            else *out = (cmp >= 0) ? lv : rv;
            return EVAL_OK;
        }
    }
    return EVAL_PARSE_ERR;
}

typedef enum { OP_LE = 0, OP_GE, OP_LT, OP_GT, OP_EQ } CmpOp;

static int parse_cmp_op(const char *s, CmpOp *out) {
    if (strcmp(s, "<=") == 0) { *out = OP_LE; return 1; }
    if (strcmp(s, ">=") == 0) { *out = OP_GE; return 1; }
    if (strcmp(s, "<") == 0)  { *out = OP_LT; return 1; }
    if (strcmp(s, ">") == 0)  { *out = OP_GT; return 1; }
    if (strcmp(s, "==") == 0) { *out = OP_EQ; return 1; }
    return 0;
}

static int check_cmp(int cmp, CmpOp op) {
    switch (op) {
        case OP_LE: return cmp <= 0;
        case OP_GE: return cmp >= 0;
        case OP_LT: return cmp < 0;
        case OP_GT: return cmp > 0;
        case OP_EQ: return cmp == 0;
    }
    return 0;
}

/* =========================================================================
 * 4. Exact Number Theory Sieve (N = 100,000) & Exact Erdos-Straus Solver
 * ========================================================================= */

#define SIEVE_MAX 100000

typedef struct {
    int spf[SIEVE_MAX + 1];
    int phi[SIEVE_MAX + 1];
    int64_t sigma[SIEVE_MAX + 1];
    int tau[SIEVE_MAX + 1];
    int omega[SIEVE_MAX + 1];
    int big_omega[SIEVE_MAX + 1];
    int rad[SIEVE_MAX + 1];
    int gpf[SIEVE_MAX + 1];
    int8_t mu[SIEVE_MAX + 1];
    int mertens[SIEVE_MAX + 1];
    int pi_n[SIEVE_MAX + 1];
    int64_t totient_sum[SIEVE_MAX + 1];
    int es_min_x[SIEVE_MAX + 1];
} NTSieve;

static NTSieve g_sieve;
static int g_sieve_ready = 0;

static int64_t gcd64(int64_t a, int64_t b) {
    while (b != 0) {
        int64_t t = a % b;
        a = b;
        b = t;
    }
    return a;
}

static void add_factors_small(int64_t x, int *primes, int *exps, int *nf, int sign) {
    while (x > 1) {
        int p;
        if (x <= SIEVE_MAX) {
            p = g_sieve.spf[x];
        } else {
            p = (int)x;
            for (int64_t d = 2; d * d <= x; d += (d == 2 ? 1 : 2)) {
                if (x % d == 0) {
                    p = (int)d;
                    break;
                }
            }
        }
        int found = -1;
        for (int i = 0; i < *nf; ++i) {
            if (primes[i] == p) {
                found = i;
                break;
            }
        }
        if (found >= 0) {
            exps[found] += sign;
        } else if (sign > 0) {
            primes[*nf] = p;
            exps[*nf] = sign;
            (*nf)++;
        }
        x /= p;
    }
}

static int has_two_unit_frac(int64_t a, int64_t b, const int *primes, const int *exps, int nf) {
    if (a <= 2) return 1;
    int64_t target = (a - (b % a)) % a;
    if (a > 4096) {
        /* Safe fallback loop over y for rare large a */
        int64_t y_lo = b / a + 1;
        int64_t y_hi = (2 * b) / a;
        for (int64_t y = y_lo; y <= y_hi; ++y) {
            i128 den = (i128)a * (i128)y - (i128)b;
            if (((i128)b * (i128)y) % den == 0) return 1;
        }
        return 0;
    }
    uint8_t cur[4096];
    uint8_t nxt[4096];
    memset(cur, 0, (size_t)a);
    cur[1 % a] = 1;
    for (int i = 0; i < nf; ++i) {
        if (exps[i] <= 0) continue;
        int64_t pm = primes[i] % a;
        int64_t pows[64];
        int np = 2 * exps[i] + 1;
        if (np > 64) np = 64;
        pows[0] = 1 % a;
        for (int k = 1; k < np; ++k) pows[k] = (pows[k - 1] * pm) % a;
        memset(nxt, 0, (size_t)a);
        for (int64_t r = 0; r < a; ++r) {
            if (!cur[r]) continue;
            for (int k = 0; k < np; ++k) {
                int64_t v = (r * pows[k]) % a;
                if (v == target) return 1;
                nxt[v] = 1;
            }
        }
        memcpy(cur, nxt, (size_t)a);
    }
    return cur[target] != 0;
}

static int compute_es_min_x(int n) {
    if ((n & 3) != 1) return (n / 4) + 1;
    int x = (n / 4) + 1;
    while (1) {
        int64_t a_num = (int64_t)4 * x - n;
        int64_t b_den = (int64_t)n * x;
        int64_t g = gcd64(a_num, b_den);
        int64_t a = a_num / g;
        int64_t b = b_den / g;
        if (a <= 2) return x;
        int primes[32], exps[32], nf = 0;
        add_factors_small(n, primes, exps, &nf, 1);
        add_factors_small(x, primes, exps, &nf, 1);
        if (g > 1) add_factors_small(g, primes, exps, &nf, -1);
        if (has_two_unit_frac(a, b, primes, exps, nf)) return x;
        x++;
    }
}

static void init_sieve(void) {
    if (g_sieve_ready) return;
    for (int i = 0; i <= SIEVE_MAX; ++i) g_sieve.spf[i] = i;
    for (int i = 2; i * i <= SIEVE_MAX; ++i) {
        if (g_sieve.spf[i] == i) {
            for (int j = i * i; j <= SIEVE_MAX; j += i) {
                if (g_sieve.spf[j] == j) g_sieve.spf[j] = i;
            }
        }
    }
    g_sieve.phi[1] = 1;
    g_sieve.sigma[1] = 1;
    g_sieve.tau[1] = 1;
    g_sieve.omega[1] = 0;
    g_sieve.big_omega[1] = 0;
    g_sieve.rad[1] = 1;
    g_sieve.gpf[1] = 1;
    g_sieve.mu[1] = 1;
    for (int i = 2; i <= SIEVE_MAX; ++i) {
        int p = g_sieve.spf[i];
        int m = i / p;
        if (m % p == 0) {
            g_sieve.phi[i] = g_sieve.phi[m] * p;
            g_sieve.omega[i] = g_sieve.omega[m];
            g_sieve.big_omega[i] = g_sieve.big_omega[m] + 1;
            g_sieve.rad[i] = g_sieve.rad[m];
            g_sieve.mu[i] = 0;
            g_sieve.gpf[i] = (g_sieve.gpf[m] > p) ? g_sieve.gpf[m] : p;
            int64_t pk = p;
            int e = 1;
            int rem = m;
            while (rem % p == 0) {
                pk *= p;
                e++;
                rem /= p;
            }
            int64_t pk_next = pk * p;
            g_sieve.tau[i] = g_sieve.tau[rem] * (e + 1);
            g_sieve.sigma[i] = g_sieve.sigma[rem] * ((pk_next - 1) / (p - 1));
        } else {
            g_sieve.phi[i] = g_sieve.phi[m] * (p - 1);
            g_sieve.sigma[i] = g_sieve.sigma[m] * (p + 1);
            g_sieve.tau[i] = g_sieve.tau[m] * 2;
            g_sieve.omega[i] = g_sieve.omega[m] + 1;
            g_sieve.big_omega[i] = g_sieve.big_omega[m] + 1;
            g_sieve.rad[i] = g_sieve.rad[m] * p;
            g_sieve.mu[i] = (int8_t)(-g_sieve.mu[m]);
            g_sieve.gpf[i] = (g_sieve.gpf[m] > p) ? g_sieve.gpf[m] : p;
        }
    }
    int ms = 0, ps = 0;
    int64_t ts = 0;
    for (int i = 1; i <= SIEVE_MAX; ++i) {
        ms += g_sieve.mu[i];
        g_sieve.mertens[i] = ms;
        if (i >= 2 && g_sieve.spf[i] == i) ps++;
        g_sieve.pi_n[i] = ps;
        ts += g_sieve.phi[i];
        g_sieve.totient_sum[i] = ts;
        g_sieve.es_min_x[i] = 0;
    }
    g_sieve_ready = 1;
}

static int get_es_min_x(int n) {
    if (g_sieve.es_min_x[n] == 0) {
        g_sieve.es_min_x[n] = compute_es_min_x(n);
    }
    return g_sieve.es_min_x[n];
}

/* =========================================================================
 * 5. Domain Observable Computers (Independent Zero-Float C11 Implementations)
 * ========================================================================= */

static int rat_min2(Rat a, Rat b, Rat *out) {
    int c = 0;
    if (rat_cmp(a, b, &c) != EVAL_OK) return 0;
    *out = (c <= 0) ? a : b;
    return 1;
}

static int rat_max2(Rat a, Rat b, Rat *out) {
    int c = 0;
    if (rat_cmp(a, b, &c) != EVAL_OK) return 0;
    *out = (c >= 0) ? a : b;
    return 1;
}

static int build_env_sym2_pd(Rat a, Rat b, Rat d, Env *env) {
    Rat ad, bb, det;
    if (rat_mul(a, d, &ad) != EVAL_OK) return 0;
    if (rat_mul(b, b, &bb) != EVAL_OK) return 0;
    if (rat_sub(ad, bb, &det) != EVAL_OK) return 0;
    if (a.num <= 0 || d.num <= 0 || det.num <= 0) return 0;
    Rat tr, aa, dd, t2bb, frob2, bb_a, schur, dmin, dmax, off_abs;
    Rat am_b, dm_b, ap_b, dp_b, gmin, gmax, adiff, disc, tr_inv, tr2, cond_p, inv_a, inv_d, inv_sum;
    if (rat_add(a, d, &tr) != EVAL_OK) return 0;
    if (rat_mul(a, a, &aa) != EVAL_OK) return 0;
    if (rat_mul(d, d, &dd) != EVAL_OK) return 0;
    if (rat_mul(rat_int(2), bb, &t2bb) != EVAL_OK) return 0;
    if (rat_add(aa, t2bb, &frob2) != EVAL_OK || rat_add(frob2, dd, &frob2) != EVAL_OK) return 0;
    if (rat_div(bb, a, &bb_a) != EVAL_OK || rat_sub(d, bb_a, &schur) != EVAL_OK) return 0;
    if (!rat_min2(a, d, &dmin) || !rat_max2(a, d, &dmax)) return 0;
    off_abs = rat_abs(b);
    if (rat_sub(a, off_abs, &am_b) != EVAL_OK || rat_sub(d, off_abs, &dm_b) != EVAL_OK) return 0;
    if (rat_add(a, off_abs, &ap_b) != EVAL_OK || rat_add(d, off_abs, &dp_b) != EVAL_OK) return 0;
    if (!rat_min2(am_b, dm_b, &gmin) || !rat_max2(ap_b, dp_b, &gmax)) return 0;
    if (rat_sub(a, d, &adiff) != EVAL_OK || rat_mul(adiff, adiff, &disc) != EVAL_OK) return 0;
    Rat t4bb;
    if (rat_mul(rat_int(4), bb, &t4bb) != EVAL_OK || rat_add(disc, t4bb, &disc) != EVAL_OK) return 0;
    if (rat_div(tr, det, &tr_inv) != EVAL_OK) return 0;
    if (rat_mul(tr, tr, &tr2) != EVAL_OK || rat_div(tr2, det, &cond_p) != EVAL_OK) return 0;
    if (rat_div(rat_int(1), a, &inv_a) != EVAL_OK || rat_div(rat_int(1), d, &inv_d) != EVAL_OK) return 0;
    if (rat_add(inv_a, inv_d, &inv_sum) != EVAL_OK) return 0;
    env->vals[0] = tr;
    env->vals[1] = det;
    env->vals[2] = frob2;
    env->vals[3] = schur;
    env->vals[4] = dmin;
    env->vals[5] = dmax;
    env->vals[6] = off_abs;
    env->vals[7] = gmin;
    env->vals[8] = gmax;
    env->vals[9] = disc;
    env->vals[10] = tr_inv;
    env->vals[11] = cond_p;
    env->vals[12] = inv_sum;
    return 1;
}

static int build_env_sym3(const Rat m[6], int req_mmat, Env *env) {
    Rat m00 = m[0], m01 = m[1], m02 = m[2], m11 = m[3], m12 = m[4], m22 = m[5];
    Rat t1, t2, d2, d13, d23, c01, c02, c12, det;
    if (rat_mul(m00, m11, &t1) != EVAL_OK || rat_mul(m01, m01, &t2) != EVAL_OK || rat_sub(t1, t2, &d2) != EVAL_OK) return 0;
    if (rat_mul(m00, m22, &t1) != EVAL_OK || rat_mul(m02, m02, &t2) != EVAL_OK || rat_sub(t1, t2, &d13) != EVAL_OK) return 0;
    if (rat_mul(m11, m22, &t1) != EVAL_OK || rat_mul(m12, m12, &t2) != EVAL_OK || rat_sub(t1, t2, &d23) != EVAL_OK) return 0;
    if (rat_mul(m01, m22, &t1) != EVAL_OK || rat_mul(m12, m02, &t2) != EVAL_OK || rat_sub(t2, t1, &c01) != EVAL_OK) return 0;
    if (rat_mul(m01, m12, &t1) != EVAL_OK || rat_mul(m11, m02, &t2) != EVAL_OK || rat_sub(t1, t2, &c02) != EVAL_OK) return 0;
    if (rat_mul(m00, m12, &t1) != EVAL_OK || rat_mul(m01, m02, &t2) != EVAL_OK || rat_sub(t2, t1, &c12) != EVAL_OK) return 0;
    Rat p0, p1, p2;
    if (rat_mul(m00, d23, &p0) != EVAL_OK || rat_mul(m01, c01, &p1) != EVAL_OK || rat_mul(m02, c02, &p2) != EVAL_OK) return 0;
    if (rat_add(p0, p1, &det) != EVAL_OK || rat_add(det, p2, &det) != EVAL_OK) return 0;
    if (m00.num <= 0 || d2.num <= 0 || det.num <= 0) return 0;
    Rat a01 = rat_abs(m01), a02 = rat_abs(m02), a12 = rat_abs(m12);
    Rat r0, r1, r2, g0, g1, g2, gmin, gmax, dmin, dmax;
    if (rat_sub(m00, a01, &r0) != EVAL_OK || rat_sub(r0, a02, &r0) != EVAL_OK) return 0;
    if (rat_sub(m11, a01, &r1) != EVAL_OK || rat_sub(r1, a12, &r1) != EVAL_OK) return 0;
    if (rat_sub(m22, a02, &r2) != EVAL_OK || rat_sub(r2, a12, &r2) != EVAL_OK) return 0;
    if (!rat_min2(r0, r1, &gmin) || !rat_min2(gmin, r2, &gmin)) return 0;
    if (rat_add(m00, a01, &g0) != EVAL_OK || rat_add(g0, a02, &g0) != EVAL_OK) return 0;
    if (rat_add(m11, a01, &g1) != EVAL_OK || rat_add(g1, a12, &g1) != EVAL_OK) return 0;
    if (rat_add(m22, a02, &g2) != EVAL_OK || rat_add(g2, a12, &g2) != EVAL_OK) return 0;
    if (!rat_max2(g0, g1, &gmax) || !rat_max2(gmax, g2, &gmax)) return 0;
    if (!rat_min2(m00, m11, &dmin) || !rat_min2(dmin, m22, &dmin)) return 0;
    if (!rat_max2(m00, m11, &dmax) || !rat_max2(dmax, m22, &dmax)) return 0;
    if (req_mmat) {
        if (m01.num > 0 || m02.num > 0 || m12.num > 0 || gmin.num <= 0) return 0;
    }
    Rat tr, e2, off_f2, frob2, tr3, dprod, schur1, schur_tr, schur_det, tr_inv;
    if (rat_add(m00, m11, &tr) != EVAL_OK || rat_add(tr, m22, &tr) != EVAL_OK) return 0;
    if (rat_add(d2, d13, &e2) != EVAL_OK || rat_add(e2, d23, &e2) != EVAL_OK) return 0;
    Rat s01, s02, s12, s00, s11, s22;
    if (rat_mul(m01, m01, &s01) != EVAL_OK || rat_mul(m02, m02, &s02) != EVAL_OK || rat_mul(m12, m12, &s12) != EVAL_OK) return 0;
    if (rat_add(s01, s02, &off_f2) != EVAL_OK || rat_add(off_f2, s12, &off_f2) != EVAL_OK || rat_mul(rat_int(2), off_f2, &off_f2) != EVAL_OK) return 0;
    if (rat_mul(m00, m00, &s00) != EVAL_OK || rat_mul(m11, m11, &s11) != EVAL_OK || rat_mul(m22, m22, &s22) != EVAL_OK) return 0;
    if (rat_add(s00, s11, &frob2) != EVAL_OK || rat_add(frob2, s22, &frob2) != EVAL_OK || rat_add(frob2, off_f2, &frob2) != EVAL_OK) return 0;
    Rat tr_p3, t3te, t3d;
    if (rat_pow(tr, 3, &tr_p3) != EVAL_OK || rat_mul(rat_int(3), tr, &t3te) != EVAL_OK || rat_mul(t3te, e2, &t3te) != EVAL_OK) return 0;
    if (rat_mul(rat_int(3), det, &t3d) != EVAL_OK || rat_sub(tr_p3, t3te, &tr3) != EVAL_OK || rat_add(tr3, t3d, &tr3) != EVAL_OK) return 0;
    if (rat_mul(m00, m11, &dprod) != EVAL_OK || rat_mul(dprod, m22, &dprod) != EVAL_OK) return 0;
    if (rat_div(det, d23, &schur1) != EVAL_OK) return 0;
    Rat q01, q02, st1, st2;
    if (rat_div(s01, m00, &q01) != EVAL_OK || rat_div(s02, m00, &q02) != EVAL_OK) return 0;
    if (rat_sub(m11, q01, &st1) != EVAL_OK || rat_sub(m22, q02, &st2) != EVAL_OK || rat_add(st1, st2, &schur_tr) != EVAL_OK) return 0;
    if (rat_div(det, m00, &schur_det) != EVAL_OK || rat_div(e2, det, &tr_inv) != EVAL_OK) return 0;
    env->vals[0] = tr;
    env->vals[1] = e2;
    env->vals[2] = det;
    env->vals[3] = frob2;
    env->vals[4] = tr3;
    env->vals[5] = dprod;
    env->vals[6] = schur1;
    env->vals[7] = schur_tr;
    env->vals[8] = schur_det;
    env->vals[9] = gmin;
    env->vals[10] = gmax;
    env->vals[11] = dmin;
    env->vals[12] = dmax;
    env->vals[13] = tr_inv;
    env->vals[14] = off_f2;
    if (req_mmat) {
        Rat invs[6];
        if (rat_div(d23, det, &invs[0]) != EVAL_OK || rat_div(d13, det, &invs[1]) != EVAL_OK ||
            rat_div(d2, det, &invs[2]) != EVAL_OK || rat_div(c01, det, &invs[3]) != EVAL_OK ||
            rat_div(c02, det, &invs[4]) != EVAL_OK || rat_div(c12, det, &invs[5]) != EVAL_OK) return 0;
        Rat imin = invs[0], imax = invs[0];
        for (int i = 1; i < 6; ++i) {
            if (!rat_min2(imin, invs[i], &imin) || !rat_max2(imax, invs[i], &imax)) return 0;
        }
        Rat oas;
        if (rat_add(a01, a02, &oas) != EVAL_OK || rat_add(oas, a12, &oas) != EVAL_OK) return 0;
        env->vals[15] = imin;
        env->vals[16] = imax;
        env->vals[17] = gmin;
        env->vals[18] = oas;
    }
    return 1;
}

static int build_env_kuramoto(Rat w12, Rat w23, Rat w31, int req_pos, Env *env) {
    Rat wsum;
    if (rat_add(w12, w23, &wsum) != EVAL_OK || rat_add(wsum, w31, &wsum) != EVAL_OK) return 0;
    if (req_pos) {
        if (w12.num <= 0 || w23.num <= 0 || w31.num <= 0) return 0;
    } else {
        if (wsum.num <= 0) return 0;
    }
    Rat wmin, wmax, lap_tr, p1, p2, p3, lred_det, lap_e2, lred_tr, kden;
    if (!rat_min2(w12, w23, &wmin) || !rat_min2(wmin, w31, &wmin)) return 0;
    if (!rat_max2(w12, w23, &wmax) || !rat_max2(wmax, w31, &wmax)) return 0;
    if (rat_mul(rat_int(2), wsum, &lap_tr) != EVAL_OK) return 0;
    if (rat_mul(w12, w23, &p1) != EVAL_OK || rat_mul(w23, w31, &p2) != EVAL_OK || rat_mul(w31, w12, &p3) != EVAL_OK) return 0;
    if (rat_add(p1, p2, &lred_det) != EVAL_OK || rat_add(lred_det, p3, &lred_det) != EVAL_OK) return 0;
    if (rat_mul(rat_int(3), lred_det, &lap_e2) != EVAL_OK) return 0;
    if (rat_add(w23, w31, &kden) != EVAL_OK) return 0;
    Rat tw12;
    if (rat_mul(rat_int(2), w12, &tw12) != EVAL_OK || rat_add(tw12, kden, &lred_tr) != EVAL_OK) return 0;
    int pos_c = 0, neg_c = 0;
    if (lap_e2.num > 0) {
        if (lap_tr.num > 0) { pos_c = 2; neg_c = 0; }
        else { pos_c = 0; neg_c = 2; }
    } else if (lap_e2.num < 0) {
        pos_c = 1; neg_c = 1;
    } else {
        if (lap_tr.num > 0) { pos_c = 1; neg_c = 0; }
        else if (lap_tr.num < 0) { pos_c = 0; neg_c = 1; }
    }
    int mflag = (w12.num > 0 && w23.num > 0 && w31.num > 0) ? 1 : 0;
    env->vals[0] = w12;
    env->vals[1] = w23;
    env->vals[2] = w31;
    env->vals[3] = wsum;
    env->vals[4] = wmin;
    env->vals[5] = wmax;
    env->vals[6] = lap_tr;
    env->vals[7] = lap_e2;
    env->vals[8] = lred_tr;
    env->vals[9] = lred_det;
    env->vals[10] = rat_int(neg_c);
    env->vals[11] = rat_int(pos_c);
    env->vals[12] = lred_det;
    env->vals[13] = kden;
    env->vals[14] = rat_int(mflag);
    return 1;
}

static int q4_rel_mse_c(const i128 *v, int n, i128 l2sq, i128 linf, Rat *out) {
    if (l2sq <= 0 || linf <= 0) return 0;
    i128 err_num = 0;
    i128 two_linf = 0;
    if (!i128_mul_chk(2, linf, &two_linf)) return 0;
    const i128 i128_min = (-(i128)U128_I128_MAX) - 1;
    for (int i = 0; i < n; ++i) {
        if (v[i] == i128_min) return 0;
        i128 av = v[i] < 0 ? -v[i] : v[i];
        i128 t14 = 0, num_q = 0, seven_v = 0, q_linf = 0, diff = 0, dsq = 0;
        if (!i128_mul_chk(14, av, &t14)) return 0;
        if (!i128_add_chk(t14, linf, &num_q)) return 0;
        i128 mag = num_q / two_linf;
        i128 q = v[i] >= 0 ? mag : -mag;
        if (!i128_mul_chk(7, v[i], &seven_v)) return 0;
        if (!i128_mul_chk(q, linf, &q_linf)) return 0;
        if (!i128_sub_chk(seven_v, q_linf, &diff)) return 0;
        if (!i128_mul_chk(diff, diff, &dsq)) return 0;
        if (!i128_add_chk(err_num, dsq, &err_num)) return 0;
    }
    i128 denom = 0;
    if (!i128_mul_chk(49, l2sq, &denom)) return 0;
    return rat_make(err_num, denom, out) == EVAL_OK;
}

static int build_env_fwht(const i128 *x, int n, int req_mc, Env *env) {
    const i128 i128_min = (-(i128)U128_I128_MAX) - 1;
    i128 y[16];
    i128 x_l1 = 0, x_l2sq = 0, x_linf = 0, x_l4 = 0, x_sum = 0;
    int x_nnz = 0;
    for (int i = 0; i < n; ++i) {
        if (x[i] == i128_min) return 0;
        y[i] = x[i];
        i128 av = x[i] < 0 ? -x[i] : x[i];
        i128 sq = 0, sq4 = 0;
        if (!i128_add_chk(x_l1, av, &x_l1)) return 0;
        if (!i128_mul_chk(x[i], x[i], &sq)) return 0;
        if (!i128_add_chk(x_l2sq, sq, &x_l2sq)) return 0;
        if (av > x_linf) x_linf = av;
        if (!i128_mul_chk(sq, sq, &sq4)) return 0;
        if (!i128_add_chk(x_l4, sq4, &x_l4)) return 0;
        if (!i128_add_chk(x_sum, x[i], &x_sum)) return 0;
        if (x[i] != 0) x_nnz++;
    }
    if (x_l2sq <= 0) return 0;
    if (req_mc && x_sum != 0) return 0;
    for (int step = 1; step < n; step <<= 1) {
        for (int i = 0; i < n; i += step << 1) {
            for (int j = 0; j < step; ++j) {
                i128 a = y[i + j];
                i128 b = y[i + j + step];
                i128 s = 0, d = 0;
                if (!i128_add_chk(a, b, &s)) return 0;
                if (!i128_sub_chk(a, b, &d)) return 0;
                y[i + j] = s;
                y[i + j + step] = d;
            }
        }
    }
    i128 y_l1 = 0, y_l2sq = 0, y_linf = 0, y_l4 = 0, y_ac_linfsq = 0, y_ac_l2sq = 0;
    int y_nnz = 0;
    for (int i = 0; i < n; ++i) {
        if (y[i] == i128_min) return 0;
        i128 av = y[i] < 0 ? -y[i] : y[i];
        i128 sq = 0, sq4 = 0;
        if (!i128_add_chk(y_l1, av, &y_l1)) return 0;
        if (!i128_mul_chk(y[i], y[i], &sq)) return 0;
        if (!i128_add_chk(y_l2sq, sq, &y_l2sq)) return 0;
        if (av > y_linf) y_linf = av;
        if (!i128_mul_chk(sq, sq, &sq4)) return 0;
        if (!i128_add_chk(y_l4, sq4, &y_l4)) return 0;
        if (y[i] != 0) y_nnz++;
        if (i >= 1) {
            if (sq > y_ac_linfsq) y_ac_linfsq = sq;
            if (!i128_add_chk(y_ac_l2sq, sq, &y_ac_l2sq)) return 0;
        }
    }
    i128 n_x_l2sq = 0;
    if (!i128_mul_chk((i128)n, x_l2sq, &n_x_l2sq) || y_l2sq != n_x_l2sq) return 0;
    i128 x_linfsq = 0, y_linfsq = 0, x_dcsq = 0;
    if (!i128_mul_chk(x_linf, x_linf, &x_linfsq)) return 0;
    if (!i128_mul_chk(y_linf, y_linf, &y_linfsq)) return 0;
    if (x_sum == i128_min) return 0;
    i128 x_dc = x_sum < 0 ? -x_sum : x_sum;
    if (!i128_mul_chk(x_sum, x_sum, &x_dcsq)) return 0;

    i128 n_x_linfsq = 0, n_x_l4 = 0, x_l2sq_sq = 0, n_y_l4 = 0, y_l2sq_sq = 0;
    i128 l1p = 0, l1p_sq = 0, xy_l2sq = 0;
    if (!i128_mul_chk((i128)n, x_linfsq, &n_x_linfsq)) return 0;
    if (!i128_mul_chk((i128)n, x_l4, &n_x_l4)) return 0;
    if (!i128_mul_chk(x_l2sq, x_l2sq, &x_l2sq_sq)) return 0;
    if (!i128_mul_chk((i128)n, y_l4, &n_y_l4)) return 0;
    if (!i128_mul_chk(y_l2sq, y_l2sq, &y_l2sq_sq)) return 0;
    if (!i128_mul_chk(x_l1, y_l1, &l1p)) return 0;
    if (!i128_mul_chk(l1p, l1p, &l1p_sq)) return 0;
    if (!i128_mul_chk(x_l2sq, y_l2sq, &xy_l2sq)) return 0;

    Rat crest_x, crest_y, kurt_x, kurt_y, l1_pr, dc_f, ac_f, q4_x, q4_y;
    if (rat_make(n_x_linfsq, x_l2sq, &crest_x) != EVAL_OK) return 0;
    if (rat_make(y_linfsq, x_l2sq, &crest_y) != EVAL_OK) return 0;
    if (rat_make(n_x_l4, x_l2sq_sq, &kurt_x) != EVAL_OK) return 0;
    if (rat_make(n_y_l4, y_l2sq_sq, &kurt_y) != EVAL_OK) return 0;
    if (rat_make(l1p_sq, xy_l2sq, &l1_pr) != EVAL_OK) return 0;
    if (rat_make(x_dcsq, n_x_l2sq, &dc_f) != EVAL_OK) return 0;
    if (rat_sub(rat_int(1), dc_f, &ac_f) != EVAL_OK) return 0;
    if (!q4_rel_mse_c(x, n, x_l2sq, x_linf, &q4_x)) return 0;
    if (!q4_rel_mse_c(y, n, y_l2sq, y_linf, &q4_y)) return 0;

    env->vals[0] = rat_int(n);
    env->vals[1] = rat_int(x_l1);
    env->vals[2] = rat_int(x_l2sq);
    env->vals[3] = rat_int(x_linf);
    env->vals[4] = rat_int(x_linfsq);
    env->vals[5] = rat_int(x_l4);
    env->vals[6] = rat_int(x_dc);
    env->vals[7] = rat_int(x_dcsq);
    env->vals[8] = rat_int(x_nnz);
    env->vals[9] = rat_int(y_l1);
    env->vals[10] = rat_int(y_l2sq);
    env->vals[11] = rat_int(y_linf);
    env->vals[12] = rat_int(y_linfsq);
    env->vals[13] = rat_int(y_l4);
    env->vals[14] = rat_int(y_ac_linfsq);
    env->vals[15] = rat_int(y_ac_l2sq);
    env->vals[16] = rat_int(y_nnz);
    env->vals[17] = crest_x;
    env->vals[18] = crest_y;
    env->vals[19] = kurt_x;
    env->vals[20] = kurt_y;
    env->vals[21] = rat_int((i128)x_nnz * y_nnz);
    env->vals[22] = l1_pr;
    env->vals[23] = dc_f;
    env->vals[24] = ac_f;
    env->vals[25] = q4_x;
    env->vals[26] = q4_y;
    return 1;
}

static int build_env_nat(int n, int need_es, Env *env) {
    if (n < 2 || n > SIEVE_MAX) return 0;
    env->vals[0] = rat_int(n);
    env->vals[1] = rat_int(g_sieve.phi[n]);
    env->vals[2] = rat_int(g_sieve.sigma[n]);
    env->vals[3] = rat_int(g_sieve.tau[n]);
    env->vals[4] = rat_int(g_sieve.omega[n]);
    env->vals[5] = rat_int(g_sieve.big_omega[n]);
    env->vals[6] = rat_int(g_sieve.rad[n]);
    env->vals[7] = rat_int(g_sieve.spf[n]);
    env->vals[8] = rat_int(g_sieve.gpf[n]);
    env->vals[9] = rat_int(g_sieve.mu[n]);
    env->vals[10] = rat_int(g_sieve.mertens[n]);
    env->vals[11] = rat_int(g_sieve.pi_n[n]);
    env->vals[12] = rat_int(g_sieve.totient_sum[n]);
    env->vals[13] = rat_int(need_es ? get_es_min_x(n) : 0);
    env->vals[14] = rat_int(g_sieve.spf[n] == n ? 1 : 0);
    env->vals[15] = rat_int(g_sieve.mu[n] != 0 ? 1 : 0);
    return 1;
}

static int build_env_pair(int a, int b, Env *env) {
    int c = a + b;
    if (a < 1 || a >= b || c > SIEVE_MAX || gcd64(a, b) != 1) return 0;
    i128 rad_abc = (i128)g_sieve.rad[a] * (i128)g_sieve.rad[b] * (i128)g_sieve.rad[c];
    int om_abc = g_sieve.omega[a] + g_sieve.omega[b] + g_sieve.omega[c];
    env->vals[0] = rat_int(a);
    env->vals[1] = rat_int(b);
    env->vals[2] = rat_int(c);
    env->vals[3] = rat_int(rad_abc);
    env->vals[4] = rat_int(g_sieve.phi[a]);
    env->vals[5] = rat_int(g_sieve.phi[b]);
    env->vals[6] = rat_int(g_sieve.phi[c]);
    env->vals[7] = rat_int(g_sieve.sigma[a]);
    env->vals[8] = rat_int(g_sieve.sigma[b]);
    env->vals[9] = rat_int(g_sieve.sigma[c]);
    env->vals[10] = rat_int(g_sieve.tau[a]);
    env->vals[11] = rat_int(g_sieve.tau[b]);
    env->vals[12] = rat_int(g_sieve.tau[c]);
    env->vals[13] = rat_int(om_abc);
    return 1;
}

static int build_env_sidon(const int64_t *elems, int k, Env *env) {
    if (k < 2 || k > 64 || elems[0] < 0) return 0;
    for (int i = 0; i < k - 1; ++i) {
        if (elems[i] >= elems[i + 1]) return 0;
    }
    i128 sums[2100];
    int ns = 0;
    for (int i = 0; i < k; ++i) {
        for (int j = i; j < k; ++j) {
            i128 s = (i128)elems[i] + (i128)elems[j];
            for (int t = 0; t < ns; ++t) {
                if (sums[t] == s) return 0;
            }
            sums[ns++] = s;
        }
    }
    i128 sum_el = 0;
    i128 gmax = 0, gmin = (i128)elems[1] - (i128)elems[0];
    for (int i = 0; i < k; ++i) {
        if (!i128_add_chk(sum_el, (i128)elems[i], &sum_el)) return 0;
    }
    for (int i = 0; i < k - 1; ++i) {
        i128 g = (i128)elems[i + 1] - (i128)elems[i];
        if (g > gmax) gmax = g;
        if (g < gmin) gmin = g;
    }
    env->vals[0] = rat_int(k);
    env->vals[1] = rat_int((i128)elems[k - 1] - (i128)elems[0]);
    env->vals[2] = rat_int((i128)k * (k + 1) / 2);
    env->vals[3] = rat_int((i128)k * (k - 1) + 1);
    env->vals[4] = rat_int(sum_el);
    env->vals[5] = rat_int(gmax);
    env->vals[6] = rat_int(gmin);
    return 1;
}

/* --- Family D: Bitwise F2 Linear & CSS Codes --- */

static inline int popc32(uint32_t x) {
    int c = 0;
    while (x) {
        x &= (x - 1);
        c++;
    }
    return c;
}

static int f2_rref_c(const uint32_t *rows, int nrows, int n, uint32_t *basis, int *pivots) {
    uint32_t mat[32];
    uint32_t mask = (1u << n) - 1u;
    for (int i = 0; i < nrows; ++i) mat[i] = rows[i] & mask;
    int r = 0;
    for (int col = 0; col < n && r < nrows; ++col) {
        uint32_t bit = 1u << col;
        int found = -1;
        for (int i = r; i < nrows; ++i) {
            if (mat[i] & bit) { found = i; break; }
        }
        if (found < 0) continue;
        uint32_t tmp = mat[r]; mat[r] = mat[found]; mat[found] = tmp;
        for (int i = 0; i < nrows; ++i) {
            if (i != r && (mat[i] & bit)) mat[i] ^= mat[r];
        }
        pivots[r] = col;
        r++;
    }
    for (int i = 0; i < r; ++i) basis[i] = mat[i];
    return r;
}

static int f2_nullspace_c(const uint32_t *rows, int nrows, int n, uint32_t *ns_out) {
    uint32_t basis[32];
    int pivots[32];
    int rk = f2_rref_c(rows, nrows, n, basis, pivots);
    int is_piv[32];
    memset(is_piv, 0, sizeof(is_piv));
    for (int i = 0; i < rk; ++i) is_piv[pivots[i]] = 1;
    int n_ns = 0;
    for (int fc = 0; fc < n; ++fc) {
        if (is_piv[fc]) continue;
        uint32_t vec = 1u << fc;
        for (int i = 0; i < rk; ++i) {
            if ((basis[i] >> fc) & 1u) vec |= (1u << pivots[i]);
        }
        ns_out[n_ns++] = vec;
    }
    return n_ns;
}

static int f2_in_rowspan_c(uint32_t v, const uint32_t *basis, const int *pivots, int rk) {
    for (int i = 0; i < rk; ++i) {
        if ((v >> pivots[i]) & 1u) v ^= basis[i];
    }
    return v == 0;
}

static int tanner_girth_c(const uint32_t *rows, int nrows, int n) {
    if (nrows == 0) return 0;
    int total = n + nrows;
    int adj[64][32];
    int deg[64];
    memset(deg, 0, sizeof(deg));
    for (int r = 0; r < nrows; ++r) {
        int cn = n + r;
        for (int c = 0; c < n; ++c) {
            if ((rows[r] >> c) & 1u) {
                adj[c][deg[c]++] = cn;
                adj[cn][deg[cn]++] = c;
            }
        }
    }
    int best = 1000000;
    for (int s = 0; s < total; ++s) {
        int dist[64], par[64], q[64];
        for (int i = 0; i < total; ++i) { dist[i] = -1; par[i] = -1; }
        dist[s] = 0;
        int qh = 0, qt = 0;
        q[qt++] = s;
        while (qh < qt) {
            int u = q[qh++];
            int du = dist[u];
            if (2 * du >= best) break;
            for (int k = 0; k < deg[u]; ++k) {
                int v = adj[u][k];
                if (dist[v] == -1) {
                    dist[v] = du + 1;
                    par[v] = u;
                    q[qt++] = v;
                } else if (par[u] != v) {
                    int cyc = du + dist[v] + 1;
                    if (cyc < best) best = cyc;
                }
            }
        }
    }
    return (best == 1000000) ? 0 : best;
}

static int64_t comb_small(int n, int r) {
    if (r < 0 || r > n) return 0;
    if (r > n - r) r = n - r;
    int64_t res = 1;
    for (int i = 1; i <= r; ++i) res = (res * (n - r + i)) / i;
    return res;
}

static int build_env_f2_linear(int n, const uint32_t *rows, int nrows, Env *env) {
    if (n < 1 || n > 16 || nrows < 1 || nrows > 12) return 0;
    uint32_t mask_all = (1u << n) - 1u;
    for (int i = 0; i < nrows; ++i) {
        if (rows[i] == 0 || rows[i] > mask_all) return 0;
    }
    uint32_t basis[16];
    int pivots[16];
    int k = f2_rref_c(rows, nrows, n, basis, pivots);
    if (k != nrows) return 0;
    int m = n - k;
    int total_cw = 1 << k;
    int d = n + 1, a_d = 0, even_flag = 1;
    int64_t sum_wt = 0;
    for (int mask = 1; mask < total_cw; ++mask) {
        uint32_t cw = 0;
        for (int b = 0; b < k; ++b) {
            if ((mask >> b) & 1) cw ^= basis[b];
        }
        int w = popc32(cw);
        sum_wt += w;
        if (w & 1) even_flag = 0;
        if (w < d) { d = w; a_d = 1; }
        else if (w == d) { a_d++; }
    }
    int self_orth = 1;
    for (int i = 0; i < k && self_orth; ++i) {
        for (int j = i; j < k; ++j) {
            if (popc32(rows[i] & rows[j]) & 1) { self_orth = 0; break; }
        }
    }
    uint32_t col_or = 0;
    int w_rmin = n + 1, w_rmax = 0;
    for (int i = 0; i < k; ++i) {
        col_or |= rows[i];
        int w = popc32(rows[i]);
        if (w < w_rmin) w_rmin = w;
        if (w > w_rmax) w_rmax = w;
    }
    int nz_cols = popc32(col_or);
    uint32_t h_rows[16];
    int nh = f2_nullspace_c(rows, k, n, h_rows);
    int h_rmax = 0, d_dual = 0;
    if (nh > 0) {
        for (int i = 0; i < nh; ++i) {
            int w = popc32(h_rows[i]);
            if (w > h_rmax) h_rmax = w;
        }
        d_dual = n + 1;
        int total_d = 1 << nh;
        for (int mask = 1; mask < total_d; ++mask) {
            uint32_t cw = 0;
            for (int b = 0; b < nh; ++b) {
                if ((mask >> b) & 1) cw ^= h_rows[b];
            }
            int w = popc32(cw);
            if (w < d_dual) d_dual = w;
        }
    }
    int64_t griesmer = 0;
    for (int i = 0; i < k; ++i) {
        int64_t den = (int64_t)1 << i;
        griesmer += (d + den - 1) / den;
    }
    int t = (d - 1) / 2;
    int64_t hvol = 0;
    for (int j = 0; j <= t; ++j) hvol += comb_small(n, j);
    env->vals[0] = rat_int(n);
    env->vals[1] = rat_int(k);
    env->vals[2] = rat_int(d);
    env->vals[3] = rat_int(d_dual);
    env->vals[4] = rat_int(m);
    env->vals[5] = rat_int(w_rmin);
    env->vals[6] = rat_int(w_rmax);
    env->vals[7] = rat_int(h_rmax);
    env->vals[8] = rat_int(a_d);
    env->vals[9] = rat_int(sum_wt);
    env->vals[10] = rat_int(nz_cols);
    env->vals[11] = rat_int(even_flag);
    env->vals[12] = rat_int(self_orth);
    env->vals[13] = rat_int(griesmer);
    env->vals[14] = rat_int(hvol);
    env->vals[15] = rat_int((i128)1 << m);
    return 1;
}

static int build_env_f2_css(int n, const uint32_t *hx, int nhx, const uint32_t *hz, int nhz, Env *env) {
    if (n < 4 || n > 16 || nhx < 1 || nhz < 1 || nhx > 24 || nhz > 24) return 0;
    uint32_t mask_all = (1u << n) - 1u;
    for (int i = 0; i < nhx; ++i) if (hx[i] == 0 || hx[i] > mask_all) return 0;
    for (int i = 0; i < nhz; ++i) if (hz[i] == 0 || hz[i] > mask_all) return 0;
    for (int i = 0; i < nhx; ++i) {
        for (int j = 0; j < nhz; ++j) {
            if (popc32(hx[i] & hz[j]) & 1) return 0;
        }
    }
    uint32_t bx[24], bz[24];
    int px[24], pz[24];
    int rx = f2_rref_c(hx, nhx, n, bx, px);
    int rz = f2_rref_c(hz, nhz, n, bz, pz);
    int k = n - rx - rz;
    if (k < 1) return 0;
    uint32_t ker_z[24], ker_x[24];
    int nkz = f2_nullspace_c(bz, rz, n, ker_z);
    int nkx = f2_nullspace_c(bx, rx, n, ker_x);
    if (nkz > 13 || nkx > 13) return 0;
    int dx = n + 1;
    for (int mask = 1; mask < (1 << nkz); ++mask) {
        uint32_t v = 0;
        for (int b = 0; b < nkz; ++b) if ((mask >> b) & 1) v ^= ker_z[b];
        if (!f2_in_rowspan_c(v, bx, px, rx)) {
            int w = popc32(v);
            if (w < dx) dx = w;
        }
    }
    int dz = n + 1;
    for (int mask = 1; mask < (1 << nkx); ++mask) {
        uint32_t v = 0;
        for (int b = 0; b < nkx; ++b) if ((mask >> b) & 1) v ^= ker_x[b];
        if (!f2_in_rowspan_c(v, bz, pz, rz)) {
            int w = popc32(v);
            if (w < dz) dz = w;
        }
    }
    int d = (dx <= dz) ? dx : dz;
    int stab_min = n + 1;
    for (int mask = 1; mask < (1 << rx); ++mask) {
        uint32_t v = 0;
        for (int b = 0; b < rx; ++b) if ((mask >> b) & 1) v ^= bx[b];
        int w = popc32(v);
        if (w < stab_min) stab_min = w;
    }
    for (int mask = 1; mask < (1 << rz); ++mask) {
        uint32_t v = 0;
        for (int b = 0; b < rz; ++b) if ((mask >> b) & 1) v ^= bz[b];
        int w = popc32(v);
        if (w < stab_min) stab_min = w;
    }
    int wx = 0, wz = 0;
    for (int i = 0; i < nhx; ++i) { int w = popc32(hx[i]); if (w > wx) wx = w; }
    for (int i = 0; i < nhz; ++i) { int w = popc32(hz[i]); if (w > wz) wz = w; }
    int gx = tanner_girth_c(hx, nhx, n);
    int gz = tanner_girth_c(hz, nhz, n);
    int girth = (gx == 0) ? gz : ((gz == 0) ? gx : (gx <= gz ? gx : gz));
    Rat kd2n;
    rat_make((i128)k * d * d, n, &kd2n);
    env->vals[0] = rat_int(n);
    env->vals[1] = rat_int(rx);
    env->vals[2] = rat_int(rz);
    env->vals[3] = rat_int(k);
    env->vals[4] = rat_int(dx);
    env->vals[5] = rat_int(dz);
    env->vals[6] = rat_int(d);
    env->vals[7] = rat_int(stab_min);
    env->vals[8] = rat_int(wx);
    env->vals[9] = rat_int(wz);
    env->vals[10] = rat_int(wx >= wz ? wx : wz);
    env->vals[11] = rat_int(girth);
    env->vals[12] = rat_int((n - k) - 2 * (d - 1));
    env->vals[13] = kd2n;
    env->vals[14] = rat_int(d > stab_min ? 1 : 0);
    return 1;
}

/* =========================================================================
 * 6. Minimal Self-Contained JSON Line Parser (Zero External Dependencies)
 * ========================================================================= */

typedef enum { J_NULL, J_BOOL, J_INT, J_STR, J_ARR, J_OBJ } JType;

typedef struct JVal JVal;
struct JVal {
    JType type;
    int64_t ival;
    char *sval;
    JVal **items;
    char **keys;
    int count;
    int cap;
};

static void j_free(JVal *v) {
    if (!v) return;
    if (v->type == J_STR) free(v->sval);
    else if (v->type == J_ARR) {
        for (int i = 0; i < v->count; ++i) j_free(v->items[i]);
        free(v->items);
    } else if (v->type == J_OBJ) {
        for (int i = 0; i < v->count; ++i) {
            free(v->keys[i]);
            j_free(v->items[i]);
        }
        free(v->keys);
        free(v->items);
    }
    free(v);
}

static JVal *j_new(JType t) {
    JVal *v = (JVal *)calloc(1, sizeof(JVal));
    v->type = t;
    return v;
}

static const JVal *j_get(const JVal *obj, const char *key) {
    if (!obj || obj->type != J_OBJ) return NULL;
    for (int i = 0; i < obj->count; ++i) {
        if (strcmp(obj->keys[i], key) == 0) return obj->items[i];
    }
    return NULL;
}

typedef struct {
    const char *s;
    size_t pos;
    int err;
} JParser;

static void jp_ws(JParser *p) {
    while (p->s[p->pos] && isspace((unsigned char)p->s[p->pos])) p->pos++;
}

static char *jp_parse_str_raw(JParser *p) {
    jp_ws(p);
    if (p->s[p->pos] != '"') { p->err = 1; return NULL; }
    p->pos++;
    size_t cap = 64, len = 0;
    char *buf = (char *)malloc(cap);
    while (p->s[p->pos] && p->s[p->pos] != '"') {
        char ch = p->s[p->pos++];
        if (ch == '\\') {
            char e = p->s[p->pos++];
            if (e == '"' || e == '\\' || e == '/') ch = e;
            else if (e == 'n') ch = '\n';
            else if (e == 't') ch = '\t';
            else if (e == 'r') ch = '\r';
            else if (e == 'b') ch = '\b';
            else if (e == 'f') ch = '\f';
            else if (e == 'u') {
                unsigned int cp = 0;
                for (int hi = 0; hi < 4; ++hi) {
                    char hc = p->s[p->pos++];
                    unsigned int hv = 0;
                    if (hc >= '0' && hc <= '9') hv = (unsigned int)(hc - '0');
                    else if (hc >= 'a' && hc <= 'f') hv = (unsigned int)(hc - 'a' + 10);
                    else if (hc >= 'A' && hc <= 'F') hv = (unsigned int)(hc - 'A' + 10);
                    else { free(buf); p->err = 1; return NULL; }
                    cp = (cp << 4) | hv;
                }
                ch = (cp < 0x80 && cp != 0) ? (char)cp : '?';
            }
            else { free(buf); p->err = 1; return NULL; }
        }
        if (len + 2 >= cap) {
            cap *= 2;
            buf = (char *)realloc(buf, cap);
        }
        buf[len++] = ch;
    }
    if (p->s[p->pos] != '"') { free(buf); p->err = 1; return NULL; }
    p->pos++;
    buf[len] = '\0';
    return buf;
}

static JVal *jp_parse_val(JParser *p) {
    jp_ws(p);
    char c = p->s[p->pos];
    if (c == '"') {
        char *str = jp_parse_str_raw(p);
        if (!str) return NULL;
        JVal *v = j_new(J_STR);
        v->sval = str;
        return v;
    }
    if (c == '[') {
        p->pos++;
        JVal *arr = j_new(J_ARR);
        jp_ws(p);
        if (p->s[p->pos] == ']') { p->pos++; return arr; }
        while (1) {
            JVal *it = jp_parse_val(p);
            if (!it || p->err) { j_free(arr); return NULL; }
            if (arr->count >= arr->cap) {
                arr->cap = arr->cap ? arr->cap * 2 : 8;
                arr->items = (JVal **)realloc(arr->items, (size_t)arr->cap * sizeof(JVal *));
            }
            arr->items[arr->count++] = it;
            jp_ws(p);
            if (p->s[p->pos] == ',') { p->pos++; continue; }
            if (p->s[p->pos] == ']') { p->pos++; break; }
            p->err = 1; j_free(arr); return NULL;
        }
        return arr;
    }
    if (c == '{') {
        p->pos++;
        JVal *obj = j_new(J_OBJ);
        jp_ws(p);
        if (p->s[p->pos] == '}') { p->pos++; return obj; }
        while (1) {
            char *key = jp_parse_str_raw(p);
            if (!key) { j_free(obj); return NULL; }
            jp_ws(p);
            if (p->s[p->pos] != ':') { free(key); p->err = 1; j_free(obj); return NULL; }
            p->pos++;
            JVal *val = jp_parse_val(p);
            if (!val || p->err) { free(key); j_free(obj); return NULL; }
            if (obj->count >= obj->cap) {
                obj->cap = obj->cap ? obj->cap * 2 : 8;
                obj->keys = (char **)realloc(obj->keys, (size_t)obj->cap * sizeof(char *));
                obj->items = (JVal **)realloc(obj->items, (size_t)obj->cap * sizeof(JVal *));
            }
            obj->keys[obj->count] = key;
            obj->items[obj->count] = val;
            obj->count++;
            jp_ws(p);
            if (p->s[p->pos] == ',') { p->pos++; continue; }
            if (p->s[p->pos] == '}') { p->pos++; break; }
            p->err = 1; j_free(obj); return NULL;
        }
        return obj;
    }
    if (c == '-' || isdigit((unsigned char)c)) {
        int neg = 0;
        if (c == '-') { neg = 1; p->pos++; }
        if (!isdigit((unsigned char)p->s[p->pos])) { p->err = 1; return NULL; }
        uint64_t uv = 0;
        int ovf = 0;
        while (isdigit((unsigned char)p->s[p->pos])) {
            uint64_t d = (uint64_t)(p->s[p->pos] - '0');
            if (!ovf) {
                if (uv > (UINT64_MAX - d) / 10ULL) {
                    ovf = 1;
                } else {
                    uv = uv * 10ULL + d;
                }
            }
            p->pos++;
        }
        /* Allow skipping non-math float metadata like generator confidence */
        if (p->s[p->pos] == '.' || p->s[p->pos] == 'e' || p->s[p->pos] == 'E') {
            while (p->s[p->pos] && (isdigit((unsigned char)p->s[p->pos]) ||
                   p->s[p->pos] == '.' || p->s[p->pos] == 'e' || p->s[p->pos] == 'E' ||
                   p->s[p->pos] == '+' || p->s[p->pos] == '-')) {
                p->pos++;
            }
            return j_new(J_NULL);
        }
        uint64_t limit = neg ? ((uint64_t)INT64_MAX + 1ULL) : (uint64_t)INT64_MAX;
        if (ovf || uv > limit) { p->err = 1; return NULL; }
        JVal *v = j_new(J_INT);
        if (neg) {
            v->ival = (uv == (uint64_t)INT64_MAX + 1ULL) ? INT64_MIN : -(int64_t)uv;
        } else {
            v->ival = (int64_t)uv;
        }
        return v;
    }
    if (strncmp(p->s + p->pos, "true", 4) == 0) {
        p->pos += 4; JVal *v = j_new(J_BOOL); v->ival = 1; return v;
    }
    if (strncmp(p->s + p->pos, "false", 5) == 0) {
        p->pos += 5; JVal *v = j_new(J_BOOL); v->ival = 0; return v;
    }
    if (strncmp(p->s + p->pos, "null", 4) == 0) {
        p->pos += 4; return j_new(J_NULL);
    }
    p->err = 1;
    return NULL;
}

static JVal *parse_json_line(const char *line) {
    JParser p = {line, 0, 0};
    JVal *v = jp_parse_val(&p);
    jp_ws(&p);
    if (p.err || p.s[p.pos] != '\0') {
        j_free(v);
        return NULL;
    }
    return v;
}

/* Parse a raw JSON witness object into an exact Env for domain dom */
static int build_env_from_json(int dom, const JVal *w, Env *env) {
    if (!w || w->type != J_OBJ) return 0;
    if (dom == DOM_SYM2_PD) {
        const JVal *ja = j_get(w, "a"), *jb = j_get(w, "b"), *jd = j_get(w, "d");
        Rat a, b, d;
        if (!ja || !jb || !jd || ja->type != J_STR || jb->type != J_STR || jd->type != J_STR) return 0;
        if (!parse_rat_str(ja->sval, &a) || !parse_rat_str(jb->sval, &b) || !parse_rat_str(jd->sval, &d)) return 0;
        return build_env_sym2_pd(a, b, d, env);
    }
    if (dom == DOM_SYM3_PD || dom == DOM_MMAT_3X3) {
        const JVal *jm = j_get(w, "m");
        if (!jm || jm->type != J_ARR || jm->count != 6) return 0;
        Rat m[6];
        for (int i = 0; i < 6; ++i) {
            if (jm->items[i]->type != J_STR || !parse_rat_str(jm->items[i]->sval, &m[i])) return 0;
        }
        return build_env_sym3(m, dom == DOM_MMAT_3X3, env);
    }
    if (dom == DOM_KURA_POS || dom == DOM_KURA_INDEF) {
        const JVal *j1 = j_get(w, "w12"), *j2 = j_get(w, "w23"), *j3 = j_get(w, "w31");
        Rat w12, w23, w31;
        if (!j1 || !j2 || !j3 || j1->type != J_STR || j2->type != J_STR || j3->type != J_STR) return 0;
        if (!parse_rat_str(j1->sval, &w12) || !parse_rat_str(j2->sval, &w23) || !parse_rat_str(j3->sval, &w31)) return 0;
        return build_env_kuramoto(w12, w23, w31, dom == DOM_KURA_POS, env);
    }
    if (dom == DOM_FWHT_H4 || dom == DOM_FWHT_H8 || dom == DOM_FWHT_H16 || dom == DOM_FWHT_H16_MC) {
        int exp_n = (dom == DOM_FWHT_H4) ? 4 : ((dom == DOM_FWHT_H8) ? 8 : 16);
        const JVal *jx = j_get(w, "x");
        if (!jx || jx->type != J_ARR || jx->count != exp_n) return 0;
        i128 x[16];
        for (int i = 0; i < exp_n; ++i) {
            if (jx->items[i]->type != J_INT) return 0;
            x[i] = (i128)jx->items[i]->ival;
        }
        return build_env_fwht(x, exp_n, dom == DOM_FWHT_H16_MC, env);
    }
    if (dom == DOM_NAT_GE_2) {
        const JVal *jn = j_get(w, "n");
        if (!jn || jn->type != J_INT) return 0;
        return build_env_nat((int)jn->ival, 1, env);
    }
    if (dom == DOM_NAT_PAIR) {
        const JVal *ja = j_get(w, "a"), *jb = j_get(w, "b");
        if (!ja || !jb || ja->type != J_INT || jb->type != J_INT) return 0;
        return build_env_pair((int)ja->ival, (int)jb->ival, env);
    }
    if (dom == DOM_SIDON) {
        const JVal *je = j_get(w, "elems");
        if (!je || je->type != J_ARR || je->count < 2 || je->count > 64) return 0;
        int64_t el[64];
        for (int i = 0; i < je->count; ++i) {
            if (je->items[i]->type != J_INT) return 0;
            el[i] = je->items[i]->ival;
        }
        return build_env_sidon(el, je->count, env);
    }
    if (dom == DOM_F2_LINEAR) {
        const JVal *jn = j_get(w, "n"), *jr = j_get(w, "rows");
        if (!jn || !jr || jn->type != J_INT || jr->type != J_ARR || jr->count > 12) return 0;
        uint32_t rows[16];
        for (int i = 0; i < jr->count; ++i) {
            if (jr->items[i]->type != J_INT) return 0;
            rows[i] = (uint32_t)jr->items[i]->ival;
        }
        return build_env_f2_linear((int)jn->ival, rows, jr->count, env);
    }
    if (dom == DOM_F2_CSS) {
        const JVal *jn = j_get(w, "n"), *jhx = j_get(w, "hx"), *jhz = j_get(w, "hz");
        if (!jn || !jhx || !jhz || jn->type != J_INT || jhx->type != J_ARR || jhz->type != J_ARR) return 0;
        if (jhx->count > 24 || jhz->count > 24) return 0;
        uint32_t hx[24], hz[24];
        for (int i = 0; i < jhx->count; ++i) {
            if (jhx->items[i]->type != J_INT) return 0;
            hx[i] = (uint32_t)jhx->items[i]->ival;
        }
        for (int i = 0; i < jhz->count; ++i) {
            if (jhz->items[i]->type != J_INT) return 0;
            hz[i] = (uint32_t)jhz->items[i]->ival;
        }
        return build_env_f2_css((int)jn->ival, hx, jhx->count, hz, jhz->count, env);
    }
    return 0;
}

static int expr_uses_atom(const AstExpr *e, int var_idx) {
    for (int i = 0; i < e->count; ++i) {
        if (e->nodes[i].kind == NK_VAR && e->nodes[i].var_idx == var_idx) return 1;
    }
    return 0;
}

/* =========================================================================
 * 7. Mode 1: Independent Witness Replay (--verify-witnesses <jsonl>)
 * ========================================================================= */

static char *read_line_dyn(FILE *fp) {
    size_t cap = 1024, len = 0;
    char *buf = (char *)malloc(cap);
    int ch;
    while ((ch = fgetc(fp)) != EOF) {
        if (ch == '\n') break;
        if (len + 2 >= cap) {
            cap *= 2;
            buf = (char *)realloc(buf, cap);
        }
        buf[len++] = (char)ch;
    }
    if (ch == EOF && len == 0) {
        free(buf);
        return NULL;
    }
    buf[len] = '\0';
    return buf;
}

static int cmd_verify_witnesses(const char *path) {
    init_sieve();
    FILE *fp = fopen(path, "r");
    if (!fp) {
        fprintf(stderr, "FAIL: cannot open witness file %s\n", path);
        return 2;
    }
    char *line = NULL;
    long verified = 0;
    long lineno = 0;
    while ((line = read_line_dyn(fp)) != NULL) {
        lineno++;
        if (line[0] == '\0') { free(line); continue; }
        JVal *rec = parse_json_line(line);
        free(line);
        if (!rec || rec->type != J_OBJ) {
            fprintf(stderr, "FAIL: invalid JSON on line %ld\n", lineno);
            j_free(rec);
            fclose(fp);
            return 1;
        }
        const JVal *jid = j_get(rec, "id");
        const JVal *jdom = j_get(rec, "domain");
        const JVal *jop = j_get(rec, "op");
        const JVal *jlhs = j_get(rec, "lhs_expr");
        const JVal *jrhs = j_get(rec, "rhs_expr");
        const JVal *jlval = j_get(rec, "lhs_val");
        const JVal *jrval = j_get(rec, "rhs_val");
        const JVal *jrea = j_get(rec, "reason");
        const JVal *jw = j_get(rec, "witness_raw");
        if (!jid || !jdom || !jop || !jlhs || !jrhs || !jlval || !jrval || !jw ||
            jid->type != J_STR || jdom->type != J_STR || jop->type != J_STR ||
            jlhs->type != J_STR || jrhs->type != J_STR || jlval->type != J_STR ||
            jrval->type != J_STR) {
            fprintf(stderr, "FAIL: missing fields on line %ld\n", lineno);
            j_free(rec);
            fclose(fp);
            return 1;
        }
        int dom = domain_from_name(jdom->sval);
        CmpOp op;
        AstExpr lhs_ast, rhs_ast;
        if (dom < 0 || !parse_cmp_op(jop->sval, &op) ||
            !compile_expr(jlhs->sval, dom, &lhs_ast) ||
            !compile_expr(jrhs->sval, dom, &rhs_ast)) {
            fprintf(stderr, "FAIL: bad domain/op/expr for id=%s\n", jid->sval);
            j_free(rec);
            fclose(fp);
            return 1;
        }
        Env env;
        if (!build_env_from_json(dom, jw, &env)) {
            fprintf(stderr, "FAIL: witness violates domain predicate for id=%s\n", jid->sval);
            j_free(rec);
            fclose(fp);
            return 1;
        }
        Rat lv, rv;
        int rc1 = eval_node(&lhs_ast, lhs_ast.root, &env, &lv);
        int rc2 = eval_node(&rhs_ast, rhs_ast.root, &env, &rv);
        int is_divz = (jrea && jrea->type == J_STR && strcmp(jrea->sval, "DIV_BY_ZERO_ON_DOMAIN") == 0);
        if (is_divz) {
            if (rc1 != EVAL_DIVZERO && rc2 != EVAL_DIVZERO) {
                fprintf(stderr, "FAIL: forged DIV_BY_ZERO witness for id=%s\n", jid->sval);
                j_free(rec);
                fclose(fp);
                return 1;
            }
            verified++;
            j_free(rec);
            continue;
        }
        if (rc1 != EVAL_OK || rc2 != EVAL_OK) {
            fprintf(stderr, "FAIL: eval error (rc1=%d, rc2=%d) for id=%s\n", rc1, rc2, jid->sval);
            j_free(rec);
            fclose(fp);
            return 1;
        }
        char lbuf[140], rbuf[140];
        rat_to_str(lv, lbuf, sizeof(lbuf));
        rat_to_str(rv, rbuf, sizeof(rbuf));
        if (strcmp(lbuf, jlval->sval) != 0 || strcmp(rbuf, jrval->sval) != 0) {
            fprintf(stderr, "FAIL: value mismatch id=%s got=(%s, %s) expected=(%s, %s)\n",
                    jid->sval, lbuf, rbuf, jlval->sval, jrval->sval);
            j_free(rec);
            fclose(fp);
            return 1;
        }
        int cmp = 0;
        if (rat_cmp(lv, rv, &cmp) != EVAL_OK || check_cmp(cmp, op)) {
            fprintf(stderr, "FAIL: witness is NOT a counterexample for id=%s (%s %s %s holds!)\n",
                    jid->sval, lbuf, jop->sval, rbuf);
            j_free(rec);
            fclose(fp);
            return 1;
        }
        verified++;
        j_free(rec);
    }
    fclose(fp);
    printf("C11_WITNESS_REPLAY_OK verified=%ld\n", verified);
    return 0;
}

/* =========================================================================
 * 8. Mode 2: Full Stress-Bank + Exhaustive N=100,000 C11 Scan
 * ========================================================================= */

typedef struct {
    Env *envs;
    char **raw_jsons;
    int count;
    int cap;
} DomainBank;

static void bank_push(DomainBank *b, Env env, const char *raw_json) {
    if (b->count >= b->cap) {
        b->cap = b->cap ? b->cap * 2 : 256;
        b->envs = (Env *)realloc(b->envs, (size_t)b->cap * sizeof(Env));
        b->raw_jsons = (char **)realloc(b->raw_jsons, (size_t)b->cap * sizeof(char *));
    }
    b->envs[b->count] = env;
    size_t len = strlen(raw_json);
    b->raw_jsons[b->count] = (char *)malloc(len + 1);
    memcpy(b->raw_jsons[b->count], raw_json, len + 1);
    b->count++;
}

static void json_write_escaped(FILE *fp, const char *s) {
    fputc('"', fp);
    for (; *s; ++s) {
        if (*s == '"' || *s == '\\') fputc('\\', fp);
        fputc(*s, fp);
    }
    fputc('"', fp);
}

static int cmd_scan_full(const char *corpus_path, const char *bank_path, const char *out_path) {
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    init_sieve();

    DomainBank banks[DOM_COUNT];
    memset(banks, 0, sizeof(banks));

    /* Load raw stress bank for all non-exhaustive domains (and nat_ge_2 fallback) */
    FILE *bfp = fopen(bank_path, "r");
    if (!bfp) {
        fprintf(stderr, "FAIL: cannot open bank %s\n", bank_path);
        return 2;
    }
    char *line = NULL;
    while ((line = read_line_dyn(bfp)) != NULL) {
        if (line[0] == '\0') { free(line); continue; }
        JVal *rec = parse_json_line(line);
        if (!rec || rec->type != J_OBJ) {
            fprintf(stderr, "FAIL: malformed bank line\n");
            free(line); j_free(rec); fclose(bfp);
            return 1;
        }
        const JVal *jdom = j_get(rec, "domain");
        const JVal *jw = j_get(rec, "witness_raw");
        const JVal *jraws = j_get(rec, "raw_json");
        int dom = (jdom && jdom->type == J_STR) ? domain_from_name(jdom->sval) : -1;
        Env env;
        if (dom < 0 || !jw || !jraws || jraws->type != J_STR || !build_env_from_json(dom, jw, &env)) {
            fprintf(stderr, "FAIL: invalid bank witness in domain %s\n", jdom ? jdom->sval : "?");
            free(line); j_free(rec); fclose(bfp);
            return 1;
        }
        bank_push(&banks[dom], env, jraws->sval);
        j_free(rec);
        free(line);
    }
    fclose(bfp);

    FILE *cfp = fopen(corpus_path, "r");
    FILE *ofp = fopen(out_path, "w");
    if (!cfp || !ofp) {
        fprintf(stderr, "FAIL: cannot open corpus or output\n");
        if (cfp) fclose(cfp);
        if (ofp) fclose(ofp);
        return 2;
    }

    long total_conj = 0, total_falsified = 0, total_survived = 0, total_overflow = 0;
    int64_t total_evals = 0;

    while ((line = read_line_dyn(cfp)) != NULL) {
        if (line[0] == '\0') { free(line); continue; }
        JVal *rec = parse_json_line(line);
        free(line);
        if (!rec || rec->type != J_OBJ) {
            fprintf(stderr, "FAIL: malformed corpus JSON line\n");
            j_free(rec); fclose(cfp); fclose(ofp);
            return 1;
        }
        const JVal *jid = j_get(rec, "id");
        const JVal *jdom = j_get(rec, "domain");
        const JVal *jop = j_get(rec, "op");
        const JVal *jlhs = j_get(rec, "lhs_expr");
        const JVal *jrhs = j_get(rec, "rhs_expr");
        int dom = (jdom && jdom->type == J_STR) ? domain_from_name(jdom->sval) : -1;
        CmpOp op;
        AstExpr lhs_ast, rhs_ast;
        if (!jid || jid->type != J_STR || dom < 0 ||
            !jop || jop->type != J_STR ||
            !jlhs || jlhs->type != J_STR ||
            !jrhs || jrhs->type != J_STR ||
            !parse_cmp_op(jop->sval, &op) ||
            !compile_expr(jlhs->sval, dom, &lhs_ast) ||
            !compile_expr(jrhs->sval, dom, &rhs_ast)) {
            fprintf(stderr, "FAIL: invalid conjecture in corpus\n");
            j_free(rec); fclose(cfp); fclose(ofp);
            return 1;
        }
        total_conj++;
        int killed = 0;
        int divz = 0;
        int had_ovf = 0;
        int checked = 0;
        char lbuf[140] = "", rbuf[140] = "";
        char nat_raw[64] = "";
        const char *wit_raw = "";

        if (dom == DOM_NAT_GE_2) {
            /* Exhaustive C11 scan across ALL integers n = 2..100,000! */
            int need_es = expr_uses_atom(&lhs_ast, 13) || expr_uses_atom(&rhs_ast, 13);
            for (int n = 2; n <= SIEVE_MAX; ++n) {
                Env env;
                build_env_nat(n, need_es, &env);
                checked++;
                total_evals++;
                Rat lv, rv;
                int rc1 = eval_node(&lhs_ast, lhs_ast.root, &env, &lv);
                int rc2 = eval_node(&rhs_ast, rhs_ast.root, &env, &rv);
                if (rc1 == EVAL_DIVZERO || rc2 == EVAL_DIVZERO) {
                    killed = 1; divz = 1;
                    snprintf(nat_raw, sizeof(nat_raw), "{\"n\": %d}", n);
                    wit_raw = nat_raw;
                    break;
                }
                if (rc1 == EVAL_OVERFLOW || rc2 == EVAL_OVERFLOW) {
                    had_ovf = 1;
                    continue;
                }
                int cmp = 0;
                rat_cmp(lv, rv, &cmp);
                if (!check_cmp(cmp, op)) {
                    killed = 1;
                    rat_to_str(lv, lbuf, sizeof(lbuf));
                    rat_to_str(rv, rbuf, sizeof(rbuf));
                    snprintf(nat_raw, sizeof(nat_raw), "{\"n\": %d}", n);
                    wit_raw = nat_raw;
                    break;
                }
            }
        } else {
            DomainBank *b = &banks[dom];
            for (int i = 0; i < b->count; ++i) {
                checked++;
                total_evals++;
                Rat lv, rv;
                int rc1 = eval_node(&lhs_ast, lhs_ast.root, &b->envs[i], &lv);
                int rc2 = eval_node(&rhs_ast, rhs_ast.root, &b->envs[i], &rv);
                if (rc1 == EVAL_DIVZERO || rc2 == EVAL_DIVZERO) {
                    killed = 1; divz = 1;
                    wit_raw = b->raw_jsons[i];
                    break;
                }
                if (rc1 == EVAL_OVERFLOW || rc2 == EVAL_OVERFLOW) {
                    had_ovf = 1;
                    continue;
                }
                int cmp = 0;
                rat_cmp(lv, rv, &cmp);
                if (!check_cmp(cmp, op)) {
                    killed = 1;
                    rat_to_str(lv, lbuf, sizeof(lbuf));
                    rat_to_str(rv, rbuf, sizeof(rbuf));
                    wit_raw = b->raw_jsons[i];
                    break;
                }
            }
        }

        if (killed) {
            total_falsified++;
            fprintf(ofp, "{\"id\": ");
            json_write_escaped(ofp, jid->sval);
            fprintf(ofp, ", \"domain\": ");
            json_write_escaped(ofp, jdom->sval);
            fprintf(ofp, ", \"status\": \"FALSIFIED\", \"reason\": \"%s\", \"lhs_val\": ",
                    divz ? "DIV_BY_ZERO_ON_DOMAIN" : "COUNTEREXAMPLE");
            json_write_escaped(ofp, divz ? "DIV_BY_ZERO" : lbuf);
            fprintf(ofp, ", \"rhs_val\": ");
            json_write_escaped(ofp, divz ? "DIV_BY_ZERO" : rbuf);
            fprintf(ofp, ", \"checked_count\": %d, \"witness_raw\": %s}\n", checked, wit_raw);
        } else if (had_ovf) {
            total_overflow++;
            fprintf(ofp, "{\"id\": ");
            json_write_escaped(ofp, jid->sval);
            fprintf(ofp, ", \"domain\": ");
            json_write_escaped(ofp, jdom->sval);
            fprintf(ofp, ", \"status\": \"OVERFLOW_ESCALATE\", \"checked_count\": %d}\n", checked);
        } else {
            total_survived++;
            fprintf(ofp, "{\"id\": ");
            json_write_escaped(ofp, jid->sval);
            fprintf(ofp, ", \"domain\": ");
            json_write_escaped(ofp, jdom->sval);
            fprintf(ofp, ", \"status\": \"SURVIVED\", \"checked_count\": %d}\n", checked);
        }
        j_free(rec);
    }

    fclose(cfp);
    fclose(ofp);
    for (int d = 0; d < DOM_COUNT; ++d) {
        for (int i = 0; i < banks[d].count; ++i) free(banks[d].raw_jsons[i]);
        free(banks[d].raw_jsons);
        free(banks[d].envs);
    }

    clock_gettime(CLOCK_MONOTONIC, &t1);
    long elapsed_ms = (t1.tv_sec - t0.tv_sec) * 1000L + (t1.tv_nsec - t0.tv_nsec) / 1000000L;
    printf("C11_SCAN_OK total=%ld falsified=%ld survived=%ld overflow=%ld evals=%lld elapsed_ms=%ld\n",
           total_conj, total_falsified, total_survived, total_overflow,
           (long long)total_evals, elapsed_ms);
    return 0;
}

int main(int argc, char **argv) {
    if (argc == 3 && strcmp(argv[1], "--verify-witnesses") == 0) {
        return cmd_verify_witnesses(argv[2]);
    }
    if (argc == 5 && strcmp(argv[1], "--scan-full") == 0) {
        return cmd_scan_full(argv[2], argv[3], argv[4]);
    }
    fprintf(stderr, "Usage:\n"
                    "  %s --verify-witnesses <witnesses.jsonl>\n"
                    "  %s --scan-full <corpus.jsonl> <stress_bank.jsonl> <out_results.jsonl>\n",
            argv[0], argv[0]);
    return 2;
}
