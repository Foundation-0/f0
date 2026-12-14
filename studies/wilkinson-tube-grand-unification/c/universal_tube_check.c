/*
 * Universal Wilkinson-Tube Sign-Stability & Two-Tier Escalation Oracle (ISO C11)
 *
 * Independent, zero-shared-code exact rational C11 implementation verifying:
 *   1. A SINGLE shared abstract operator `certified_sign_decision` across 5 domains:
 *        D1 (qi_coupler), D2 (ac_schur_orbit), D3 (quant_logit_margin),
 *        D4 (quantum_hankel), D5 (fma_det2x2)
 *   2. Exact zero-float normal-range IEEE-754 binary32/binary64 round-to-nearest-even & FMA emulation
 *   3. Exact Factor-of-2 boundary sharpness witness, Group-Action Class I/II dichotomy,
 *      and matched-rate random escalation null control
 *   4. Cross-Pillar Transfer 1 (permutation-invariant NVFP4 gate impossibility,
 *      optimal 1-bit loss-difference gate, 1-sparse hyperoctahedral invariance)
 *   5. Cross-Pillar Transfer 2 (dyadic congruence D*M*D + fraction-free integer Bareiss)
 *   6. Standalone FIPS 180-4 SHA-256 verdict stream digest & `--verify-stream` mode
 *
 * Strictly zero floating-point types/operations, zero <math.h>, zero explicit dynamic allocation in study code.
 */

#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* =========================================================================
 * Deterministic 64-bit LCG (exact mirror of Python DetRng)
 * ========================================================================= */

#define LCG_MULT UINT64_C(6364136223846793005)
#define LCG_INC  UINT64_C(1442695040888963407)

typedef struct {
    uint64_t state;
} DetRng;

static void rng_init(DetRng *r, uint64_t seed) {
    r->state = seed;
}

static uint64_t rng_next_u64(DetRng *r) {
    r->state = r->state * LCG_MULT + LCG_INC;
    return r->state;
}

static int64_t rng_rand_range(DetRng *r, int64_t bound) {
    if (bound <= 0) {
        fprintf(stderr, "FATAL: non-positive rng bound\n");
        exit(2);
    }
    return (int64_t)((rng_next_u64(r) >> 33) % (uint64_t)bound);
}

static int floor_div2(int x) {
    return (x >= 0) ? (x / 2) : -(((-x) + 1) / 2);
}

/* =========================================================================
 * Standalone FIPS 180-4 SHA-256 (zero external libraries)
 * ========================================================================= */

typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t data[64];
    size_t datalen;
} Sha256Ctx;

static const uint32_t SHA256_K[64] = {
    0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u,
    0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u,
    0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u,
    0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u,
    0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu,
    0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
    0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u,
    0xc6e00bf3u, 0xd5a79147u, 0x06ca6351u, 0x14292967u,
    0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u,
    0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
    0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u,
    0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
    0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u,
    0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu, 0x682e6ff3u,
    0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u,
    0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u
};

static uint32_t rotr32(uint32_t x, unsigned int n) {
    return (x >> n) | (x << (32u - n));
}

static void sha256_transform(Sha256Ctx *ctx, const uint8_t blk[64]) {
    uint32_t m[64];
    for (int i = 0; i < 16; ++i) {
        m[i] = ((uint32_t)blk[i * 4] << 24) |
               ((uint32_t)blk[i * 4 + 1] << 16) |
               ((uint32_t)blk[i * 4 + 2] << 8) |
               ((uint32_t)blk[i * 4 + 3]);
    }
    for (int i = 16; i < 64; ++i) {
        uint32_t s0 = rotr32(m[i - 15], 7) ^ rotr32(m[i - 15], 18) ^ (m[i - 15] >> 3);
        uint32_t s1 = rotr32(m[i - 2], 17) ^ rotr32(m[i - 2], 19) ^ (m[i - 2] >> 10);
        m[i] = m[i - 16] + s0 + m[i - 7] + s1;
    }
    uint32_t a = ctx->state[0], b = ctx->state[1], c = ctx->state[2], d = ctx->state[3];
    uint32_t e = ctx->state[4], f = ctx->state[5], g = ctx->state[6], h = ctx->state[7];
    for (int i = 0; i < 64; ++i) {
        uint32_t S1 = rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = h + S1 + ch + SHA256_K[i] + m[i];
        uint32_t S0 = rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = S0 + maj;
        h = g; g = f; f = e; e = d + t1;
        d = c; c = b; b = a; a = t1 + t2;
    }
    ctx->state[0] += a; ctx->state[1] += b; ctx->state[2] += c; ctx->state[3] += d;
    ctx->state[4] += e; ctx->state[5] += f; ctx->state[6] += g; ctx->state[7] += h;
}

static void sha256_init(Sha256Ctx *ctx) {
    ctx->datalen = 0;
    ctx->bitlen = 0;
    ctx->state[0] = 0x6a09e667u; ctx->state[1] = 0xbb67ae85u;
    ctx->state[2] = 0x3c6ef372u; ctx->state[3] = 0xa54ff53au;
    ctx->state[4] = 0x510e527fu; ctx->state[5] = 0x9b05688cu;
    ctx->state[6] = 0x1f83d9abu; ctx->state[7] = 0x5be0cd19u;
}

static void sha256_update(Sha256Ctx *ctx, const uint8_t *data, size_t len) {
    for (size_t i = 0; i < len; ++i) {
        ctx->data[ctx->datalen++] = data[i];
        if (ctx->datalen == 64) {
            sha256_transform(ctx, ctx->data);
            ctx->bitlen += 512;
            ctx->datalen = 0;
        }
    }
}

static void sha256_final_hex(Sha256Ctx *ctx, char out_hex[65]) {
    size_t i = ctx->datalen;
    ctx->bitlen += (uint64_t)ctx->datalen * 8u;
    ctx->data[i++] = 0x80u;
    if (i > 56) {
        while (i < 64) ctx->data[i++] = 0;
        sha256_transform(ctx, ctx->data);
        i = 0;
    }
    while (i < 56) ctx->data[i++] = 0;
    for (int j = 7; j >= 0; --j) {
        ctx->data[56 + (7 - j)] = (uint8_t)((ctx->bitlen >> (j * 8)) & 0xFFu);
    }
    sha256_transform(ctx, ctx->data);
    static const char HEX[] = "0123456789abcdef";
    for (int k = 0; k < 8; ++k) {
        uint32_t w = ctx->state[k];
        for (int b = 0; b < 4; ++b) {
            uint8_t byte = (uint8_t)((w >> ((3 - b) * 8)) & 0xFFu);
            out_hex[(k * 4 + b) * 2]     = HEX[byte >> 4];
            out_hex[(k * 4 + b) * 2 + 1] = HEX[byte & 0x0Fu];
        }
    }
    out_hex[64] = '\0';
}

/* =========================================================================
 * Static Fixed-Capacity Exact Signed BigInt (96 x 32-bit = 3072 bits)
 * Zero heap allocation, fail-closed overflow trap
 * ========================================================================= */

#define BIG_LIMBS 96

typedef struct {
    int sign; /* -1, 0, +1 */
    int len;  /* number of used non-zero limbs, 0 iff sign == 0 */
    uint32_t d[BIG_LIMBS];
} BigInt;

static void bi_trap(const char *msg) {
    fprintf(stderr, "FATAL BIGINT: %s\n", msg);
    exit(2);
}

static void bi_zero(BigInt *x) {
    x->sign = 0;
    x->len = 0;
}

static void bi_norm(BigInt *x) {
    while (x->len > 0 && x->d[x->len - 1] == 0u) {
        x->len--;
    }
    if (x->len == 0) {
        x->sign = 0;
    }
}

static void bi_from_u64(BigInt *x, uint64_t v) {
    if (v == 0u) {
        bi_zero(x);
        return;
    }
    x->sign = 1;
    x->d[0] = (uint32_t)(v & 0xFFFFFFFFu);
    uint32_t hi = (uint32_t)(v >> 32);
    if (hi != 0u) {
        x->d[1] = hi;
        x->len = 2;
    } else {
        x->len = 1;
    }
}

static void bi_from_i64(BigInt *x, int64_t v) {
    if (v == 0) {
        bi_zero(x);
        return;
    }
    uint64_t mag = (v < 0) ? (uint64_t)(-(v + 1)) + 1u : (uint64_t)v;
    bi_from_u64(x, mag);
    x->sign = (v < 0) ? -1 : 1;
}

static int bi_is_zero(const BigInt *x) {
    return x->sign == 0;
}

static int bi_is_one(const BigInt *x) {
    return x->sign == 1 && x->len == 1 && x->d[0] == 1u;
}

static int bi_bitlen(const BigInt *x) {
    if (x->len == 0) return 0;
    uint32_t top = x->d[x->len - 1];
    int b = 0;
    while (top > 0u) {
        top >>= 1;
        b++;
    }
    return (x->len - 1) * 32 + b;
}

static int bi_get_bit(const BigInt *x, int bit_idx) {
    int limb = bit_idx / 32;
    int off = bit_idx % 32;
    if (limb < 0 || limb >= x->len) return 0;
    return (int)((x->d[limb] >> off) & 1u);
}

static void bi_set_bit(BigInt *x, int bit_idx) {
    int limb = bit_idx / 32;
    int off = bit_idx % 32;
    if (limb < 0 || limb >= BIG_LIMBS) bi_trap("set_bit overflow");
    while (x->len <= limb) {
        x->d[x->len++] = 0u;
    }
    x->d[limb] |= (UINT32_C(1) << off);
    if (x->sign == 0) x->sign = 1;
}

static int bi_cmp_abs(const BigInt *a, const BigInt *b) {
    if (a->len != b->len) return (a->len < b->len) ? -1 : 1;
    for (int i = a->len - 1; i >= 0; --i) {
        if (a->d[i] != b->d[i]) return (a->d[i] < b->d[i]) ? -1 : 1;
    }
    return 0;
}

static int bi_cmp(const BigInt *a, const BigInt *b) {
    if (a->sign != b->sign) return (a->sign < b->sign) ? -1 : 1;
    if (a->sign == 0) return 0;
    return a->sign * bi_cmp_abs(a, b);
}

static void bi_add_abs(const BigInt *a, const BigInt *b, BigInt *out) {
    BigInt r;
    int maxl = (a->len > b->len) ? a->len : b->len;
    uint64_t carry = 0u;
    for (int i = 0; i < maxl; ++i) {
        uint64_t av = (i < a->len) ? a->d[i] : 0u;
        uint64_t bv = (i < b->len) ? b->d[i] : 0u;
        uint64_t s = av + bv + carry;
        r.d[i] = (uint32_t)(s & 0xFFFFFFFFu);
        carry = s >> 32;
    }
    r.len = maxl;
    if (carry != 0u) {
        if (r.len >= BIG_LIMBS) bi_trap("add_abs overflow");
        r.d[r.len++] = (uint32_t)carry;
    }
    r.sign = (r.len > 0) ? 1 : 0;
    *out = r;
}

/* Requires |a| >= |b| */
static void bi_sub_abs(const BigInt *a, const BigInt *b, BigInt *out) {
    BigInt r;
    int64_t borrow = 0;
    for (int i = 0; i < a->len; ++i) {
        int64_t av = (int64_t)a->d[i];
        int64_t bv = (i < b->len) ? (int64_t)b->d[i] : 0;
        int64_t diff = av - bv - borrow;
        if (diff < 0) {
            diff += (INT64_C(1) << 32);
            borrow = 1;
        } else {
            borrow = 0;
        }
        r.d[i] = (uint32_t)diff;
    }
    r.len = a->len;
    r.sign = 1;
    bi_norm(&r);
    *out = r;
}

static void bi_add(const BigInt *a, const BigInt *b, BigInt *out) {
    if (a->sign == 0) { *out = *b; return; }
    if (b->sign == 0) { *out = *a; return; }
    if (a->sign == b->sign) {
        int sgn = a->sign;
        bi_add_abs(a, b, out);
        if (out->len > 0) out->sign = sgn;
    } else {
        int c = bi_cmp_abs(a, b);
        if (c == 0) {
            bi_zero(out);
        } else if (c > 0) {
            int sgn = a->sign;
            bi_sub_abs(a, b, out);
            out->sign = sgn;
        } else {
            int sgn = b->sign;
            bi_sub_abs(b, a, out);
            out->sign = sgn;
        }
    }
}

static void bi_sub(const BigInt *a, const BigInt *b, BigInt *out) {
    BigInt nb = *b;
    nb.sign = -nb.sign;
    bi_add(a, &nb, out);
}

static void bi_mul(const BigInt *a, const BigInt *b, BigInt *out) {
    if (a->sign == 0 || b->sign == 0) {
        bi_zero(out);
        return;
    }
    if (a->len + b->len > BIG_LIMBS) {
        bi_trap("mul overflow");
    }
    BigInt r;
    r.len = a->len + b->len;
    for (int i = 0; i < r.len; ++i) r.d[i] = 0u;
    for (int i = 0; i < a->len; ++i) {
        uint64_t carry = 0u;
        uint64_t av = a->d[i];
        for (int j = 0; j < b->len; ++j) {
            uint64_t cur = (uint64_t)r.d[i + j] + av * (uint64_t)b->d[j] + carry;
            r.d[i + j] = (uint32_t)(cur & 0xFFFFFFFFu);
            carry = cur >> 32;
        }
        if (carry != 0u) {
            r.d[i + b->len] += (uint32_t)carry;
        }
    }
    r.sign = a->sign * b->sign;
    bi_norm(&r);
    *out = r;
}

static void bi_mul_u32(const BigInt *a, uint32_t m, BigInt *out) {
    if (a->sign == 0 || m == 0u) {
        bi_zero(out);
        return;
    }
    BigInt r;
    uint64_t carry = 0u;
    for (int i = 0; i < a->len; ++i) {
        uint64_t cur = (uint64_t)a->d[i] * (uint64_t)m + carry;
        r.d[i] = (uint32_t)(cur & 0xFFFFFFFFu);
        carry = cur >> 32;
    }
    r.len = a->len;
    if (carry != 0u) {
        if (r.len >= BIG_LIMBS) bi_trap("mul_u32 overflow");
        r.d[r.len++] = (uint32_t)carry;
    }
    r.sign = a->sign;
    bi_norm(&r);
    *out = r;
}

static void bi_shl(const BigInt *a, int shift, BigInt *out) {
    if (a->sign == 0 || shift == 0) {
        *out = *a;
        return;
    }
    if (shift < 0) bi_trap("negative shl");
    int word_shift = shift / 32;
    int bit_shift = shift % 32;
    if (a->len + word_shift + (bit_shift ? 1 : 0) > BIG_LIMBS) {
        bi_trap("shl overflow");
    }
    BigInt r;
    for (int i = 0; i < word_shift; ++i) r.d[i] = 0u;
    uint32_t carry = 0u;
    for (int i = 0; i < a->len; ++i) {
        uint32_t v = a->d[i];
        r.d[i + word_shift] = (v << bit_shift) | carry;
        carry = (bit_shift == 0) ? 0u : (v >> (32 - bit_shift));
    }
    r.len = a->len + word_shift;
    if (carry != 0u) {
        if (r.len >= BIG_LIMBS) bi_trap("shl carry overflow");
        r.d[r.len++] = carry;
    }
    r.sign = a->sign;
    bi_norm(&r);
    *out = r;
}

static void bi_shr(const BigInt *a, int shift, BigInt *out) {
    if (a->sign == 0 || shift == 0) {
        *out = *a;
        return;
    }
    if (shift < 0) bi_trap("negative shr");
    int word_shift = shift / 32;
    int bit_shift = shift % 32;
    if (word_shift >= a->len) {
        bi_zero(out);
        return;
    }
    BigInt r;
    int new_len = a->len - word_shift;
    for (int i = 0; i < new_len; ++i) {
        uint32_t lo = a->d[i + word_shift] >> bit_shift;
        uint32_t hi = (bit_shift != 0 && (i + word_shift + 1 < a->len))
                          ? (a->d[i + word_shift + 1] << (32 - bit_shift))
                          : 0u;
        r.d[i] = lo | hi;
    }
    r.len = new_len;
    r.sign = a->sign;
    bi_norm(&r);
    *out = r;
}

static void bi_shl1_addbit(BigInt *x, uint32_t bit) {
    if (x->len == 0) {
        if (bit) {
            x->d[0] = 1u;
            x->len = 1;
            x->sign = 1;
        }
        return;
    }
    uint32_t carry = bit;
    for (int i = 0; i < x->len; ++i) {
        uint32_t next_c = x->d[i] >> 31;
        x->d[i] = (x->d[i] << 1) | carry;
        carry = next_c;
    }
    if (carry != 0u) {
        if (x->len >= BIG_LIMBS) bi_trap("shl1 overflow");
        x->d[x->len++] = carry;
    }
}

/* Unsigned division: |a| = q * |b| + r, 0 <= r < |b| */
static void bi_divmod_abs(const BigInt *a, const BigInt *b, BigInt *q_out, BigInt *r_out) {
    if (b->sign == 0) bi_trap("division by zero");
    int cmp = bi_cmp_abs(a, b);
    if (cmp < 0) {
        if (q_out) bi_zero(q_out);
        if (r_out) { *r_out = *a; if (r_out->len > 0) r_out->sign = 1; }
        return;
    }
    if (cmp == 0) {
        if (q_out) bi_from_u64(q_out, 1u);
        if (r_out) bi_zero(r_out);
        return;
    }
    /* Fast path for single-limb divisor */
    if (b->len == 1) {
        BigInt q;
        uint64_t div = b->d[0];
        uint64_t rem = 0u;
        q.len = a->len;
        for (int i = a->len - 1; i >= 0; --i) {
            uint64_t cur = (rem << 32) | a->d[i];
            q.d[i] = (uint32_t)(cur / div);
            rem = cur % div;
        }
        q.sign = 1;
        bi_norm(&q);
        if (q_out) *q_out = q;
        if (r_out) bi_from_u64(r_out, rem);
        return;
    }
    BigInt q, rem;
    bi_zero(&q);
    bi_zero(&rem);
    int nbits = bi_bitlen(a);
    for (int i = nbits - 1; i >= 0; --i) {
        bi_shl1_addbit(&rem, (uint32_t)bi_get_bit(a, i));
        if (bi_cmp_abs(&rem, b) >= 0) {
            bi_sub_abs(&rem, b, &rem);
            bi_set_bit(&q, i);
        }
    }
    bi_norm(&q);
    bi_norm(&rem);
    if (q_out) *q_out = q;
    if (r_out) *r_out = rem;
}

static int bi_ctz(const BigInt *x) {
    if (x->len == 0) return 0;
    int tz = 0;
    for (int i = 0; i < x->len; ++i) {
        if (x->d[i] == 0u) {
            tz += 32;
        } else {
            uint32_t v = x->d[i];
            while ((v & 1u) == 0u) {
                v >>= 1;
                tz++;
            }
            break;
        }
    }
    return tz;
}

static void bi_gcd(const BigInt *a_in, const BigInt *b_in, BigInt *out) {
    BigInt u = *a_in;
    BigInt v = *b_in;
    if (u.len > 0) u.sign = 1;
    if (v.len > 0) v.sign = 1;
    if (u.sign == 0) { *out = v; return; }
    if (v.sign == 0) { *out = u; return; }
    int shift_u = bi_ctz(&u);
    int shift_v = bi_ctz(&v);
    int common = (shift_u < shift_v) ? shift_u : shift_v;
    if (shift_u > 0) bi_shr(&u, shift_u, &u);
    if (shift_v > 0) bi_shr(&v, shift_v, &v);
    for (;;) {
        int c = bi_cmp_abs(&u, &v);
        if (c == 0) break;
        if (c > 0) {
            bi_sub_abs(&u, &v, &u);
            int tz = bi_ctz(&u);
            if (tz > 0) bi_shr(&u, tz, &u);
        } else {
            bi_sub_abs(&v, &u, &v);
            int tz = bi_ctz(&v);
            if (tz > 0) bi_shr(&v, tz, &v);
        }
    }
    if (common > 0) bi_shl(&u, common, out);
    else *out = u;
}

static bool bi_parse_dec(const char *s, size_t len, BigInt *out) {
    if (len == 0) return false;
    size_t i = 0;
    int neg = 0;
    if (s[i] == '-') { neg = 1; i++; }
    else if (s[i] == '+') { i++; }
    if (i >= len) return false;
    BigInt acc;
    bi_zero(&acc);
    for (; i < len; ++i) {
        if (s[i] < '0' || s[i] > '9') return false;
        uint32_t dig = (uint32_t)(s[i] - '0');
        bi_mul_u32(&acc, 10u, &acc);
        BigInt dbi;
        bi_from_u64(&dbi, dig);
        bi_add(&acc, &dbi, &acc);
    }
    if (neg && acc.sign != 0) acc.sign = -1;
    *out = acc;
    return true;
}

static void bi_to_dec(const BigInt *x, char *buf, size_t cap) {
    if (x->sign == 0) {
        if (cap < 2) bi_trap("buf cap");
        buf[0] = '0'; buf[1] = '\0';
        return;
    }
    BigInt tmp = *x;
    tmp.sign = 1;
    char rev[1024];
    size_t pos = 0;
    BigInt base10;
    bi_from_u64(&base10, 1000000000u);
    while (!bi_is_zero(&tmp)) {
        BigInt q, r;
        bi_divmod_abs(&tmp, &base10, &q, &r);
        uint32_t chunk = (r.len > 0) ? r.d[0] : 0u;
        if (!bi_is_zero(&q)) {
            for (int k = 0; k < 9; ++k) {
                if (pos + 2 >= sizeof(rev)) bi_trap("dec buf overflow");
                rev[pos++] = (char)('0' + (chunk % 10u));
                chunk /= 10u;
            }
        } else {
            do {
                if (pos + 2 >= sizeof(rev)) bi_trap("dec buf overflow");
                rev[pos++] = (char)('0' + (chunk % 10u));
                chunk /= 10u;
            } while (chunk > 0u);
        }
        tmp = q;
    }
    size_t out_i = 0;
    if (x->sign < 0) {
        if (out_i + 1 >= cap) bi_trap("dec cap");
        buf[out_i++] = '-';
    }
    while (pos > 0) {
        if (out_i + 1 >= cap) bi_trap("dec cap");
        buf[out_i++] = rev[--pos];
    }
    buf[out_i] = '\0';
}

/* =========================================================================
 * Exact Rational Arithmetic BigRat (reduced, den > 0)
 * ========================================================================= */

typedef struct {
    BigInt num;
    BigInt den;
} BigRat;

static void br_zero(BigRat *r) {
    bi_zero(&r->num);
    bi_from_u64(&r->den, 1u);
}

static void br_reduce(BigRat *r) {
    if (r->den.sign == 0) bi_trap("zero rational denominator");
    if (r->den.sign < 0) {
        r->den.sign = 1;
        r->num.sign = -r->num.sign;
    }
    if (r->num.sign == 0) {
        bi_from_u64(&r->den, 1u);
        return;
    }
    if (bi_is_one(&r->den)) return;
    BigInt g;
    bi_gcd(&r->num, &r->den, &g);
    if (!bi_is_one(&g)) {
        int sgn = r->num.sign;
        BigInt qn, qd;
        bi_divmod_abs(&r->num, &g, &qn, NULL);
        bi_divmod_abs(&r->den, &g, &qd, NULL);
        qn.sign = sgn;
        r->num = qn;
        r->den = qd;
    }
}

static void br_from_i64(BigRat *r, int64_t n) {
    bi_from_i64(&r->num, n);
    bi_from_u64(&r->den, 1u);
}

static void br_from_frac_i64(BigRat *r, int64_t n, int64_t d) {
    bi_from_i64(&r->num, n);
    bi_from_i64(&r->den, d);
    br_reduce(r);
}

static void br_pow2(BigRat *r, int e) {
    BigInt one;
    bi_from_u64(&one, 1u);
    if (e >= 0) {
        bi_shl(&one, e, &r->num);
        bi_from_u64(&r->den, 1u);
    } else {
        bi_from_u64(&r->num, 1u);
        bi_shl(&one, -e, &r->den);
    }
}

static int br_sign(const BigRat *r) {
    return r->num.sign;
}

static void br_neg(const BigRat *a, BigRat *out) {
    *out = *a;
    out->num.sign = -out->num.sign;
}

static void br_abs(const BigRat *a, BigRat *out) {
    *out = *a;
    if (out->num.sign < 0) out->num.sign = 1;
}

static int br_cmp(const BigRat *a, const BigRat *b) {
    if (a->num.sign != b->num.sign) return (a->num.sign < b->num.sign) ? -1 : 1;
    if (a->num.sign == 0) return 0;
    BigInt lhs, rhs;
    bi_mul(&a->num, &b->den, &lhs);
    bi_mul(&b->num, &a->den, &rhs);
    return bi_cmp(&lhs, &rhs);
}

static void br_add(const BigRat *a, const BigRat *b, BigRat *out) {
    if (a->num.sign == 0) { *out = *b; return; }
    if (b->num.sign == 0) { *out = *a; return; }
    BigInt t1, t2, num, den;
    bi_mul(&a->num, &b->den, &t1);
    bi_mul(&b->num, &a->den, &t2);
    bi_add(&t1, &t2, &num);
    bi_mul(&a->den, &b->den, &den);
    out->num = num;
    out->den = den;
    br_reduce(out);
}

static void br_sub(const BigRat *a, const BigRat *b, BigRat *out) {
    BigRat nb;
    br_neg(b, &nb);
    br_add(a, &nb, out);
}

static void br_mul(const BigRat *a, const BigRat *b, BigRat *out) {
    if (a->num.sign == 0 || b->num.sign == 0) {
        br_zero(out);
        return;
    }
    BigInt num, den;
    bi_mul(&a->num, &b->num, &num);
    bi_mul(&a->den, &b->den, &den);
    out->num = num;
    out->den = den;
    br_reduce(out);
}

static void br_div(const BigRat *a, const BigRat *b, BigRat *out) {
    if (b->num.sign == 0) bi_trap("br_div by zero");
    if (a->num.sign == 0) {
        br_zero(out);
        return;
    }
    BigInt num, den;
    bi_mul(&a->num, &b->den, &num);
    bi_mul(&a->den, &b->num, &den);
    out->num = num;
    out->den = den;
    br_reduce(out);
}

static void br_to_str(const BigRat *r, char *buf, size_t cap) {
    char nb[512], db[512];
    bi_to_dec(&r->num, nb, sizeof(nb));
    bi_to_dec(&r->den, db, sizeof(db));
    int n = snprintf(buf, cap, "%s/%s", nb, db);
    if (n < 0 || (size_t)n >= cap) bi_trap("br_to_str cap");
}

static bool br_parse(const char *s, size_t len, BigRat *out) {
    const char *slash = memchr(s, '/', len);
    if (!slash) {
        BigInt n;
        if (!bi_parse_dec(s, len, &n)) return false;
        out->num = n;
        bi_from_u64(&out->den, 1u);
        return true;
    }
    size_t nlen = (size_t)(slash - s);
    size_t dlen = len - nlen - 1;
    BigInt n, d;
    if (!bi_parse_dec(s, nlen, &n)) return false;
    if (!bi_parse_dec(slash + 1, dlen, &d)) return false;
    if (d.sign <= 0) return false;
    out->num = n;
    out->den = d;
    br_reduce(out);
    return true;
}

/* =========================================================================
 * Exact Integer-Emulated Normal-Range IEEE-754 Round-to-Nearest-Even (binary32 & binary64)
 * ========================================================================= */

static void rn_ieee_rat(const BigRat *val, int p_bits, BigRat *out) {
    if (val->num.sign == 0) {
        br_zero(out);
        return;
    }
    int neg = (val->num.sign < 0);
    BigInt a = val->num;
    a.sign = 1;
    BigInt b = val->den;
    int e_top = bi_bitlen(&a) - bi_bitlen(&b);
    if (e_top >= 0) {
        BigInt bsh;
        bi_shl(&b, e_top, &bsh);
        if (bi_cmp_abs(&a, &bsh) < 0) e_top--;
    } else {
        BigInt ash;
        bi_shl(&a, -e_top, &ash);
        if (bi_cmp_abs(&ash, &b) < 0) e_top--;
    }
    int e = e_top - (p_bits - 1);
    BigInt q, rem, denom_cmp;
    if (e >= 0) {
        bi_shl(&b, e, &denom_cmp);
        bi_divmod_abs(&a, &denom_cmp, &q, &rem);
    } else {
        BigInt numer;
        bi_shl(&a, -e, &numer);
        denom_cmp = b;
        bi_divmod_abs(&numer, &denom_cmp, &q, &rem);
    }
    BigInt twice_rem;
    bi_shl(&rem, 1, &twice_rem);
    int cmp = bi_cmp_abs(&twice_rem, &denom_cmp);
    int q_odd = (q.len > 0 && (q.d[0] & 1u) != 0u);
    if (cmp > 0 || (cmp == 0 && q_odd)) {
        BigInt one;
        bi_from_u64(&one, 1u);
        bi_add(&q, &one, &q);
    }
    BigInt limit, one_bi;
    bi_from_u64(&one_bi, 1u);
    bi_shl(&one_bi, p_bits, &limit);
    if (bi_cmp_abs(&q, &limit) == 0) {
        bi_shr(&q, 1, &q);
        e++;
    }
    if (neg && q.sign != 0) q.sign = -1;
    if (e >= 0) {
        bi_shl(&q, e, &out->num);
        bi_from_u64(&out->den, 1u);
    } else {
        out->num = q;
        bi_shl(&one_bi, -e, &out->den);
        br_reduce(out);
    }
}

static void f_add(const BigRat *x, const BigRat *y, int p_bits, BigRat *out) {
    BigRat s;
    br_add(x, y, &s);
    rn_ieee_rat(&s, p_bits, out);
}

static void f_sub(const BigRat *x, const BigRat *y, int p_bits, BigRat *out) {
    BigRat d;
    br_sub(x, y, &d);
    rn_ieee_rat(&d, p_bits, out);
}

static void f_mul(const BigRat *x, const BigRat *y, int p_bits, BigRat *out) {
    BigRat p;
    br_mul(x, y, &p);
    rn_ieee_rat(&p, p_bits, out);
}

static void f_fma(const BigRat *a, const BigRat *b, const BigRat *c, int p_bits, BigRat *out) {
    BigRat ab, s;
    br_mul(a, b, &ab);
    br_add(&ab, c, &s);
    rn_ieee_rat(&s, p_bits, out);
}

static void dekker_two_prod(const BigRat *a, const BigRat *b, int p_bits, BigRat *p_out, BigRat *e_out) {
    BigRat p, np, err;
    f_mul(a, b, p_bits, &p);
    br_neg(&p, &np);
    f_fma(a, b, &np, p_bits, &err);
    *p_out = p;
    *e_out = err;
}

static void two_sum(const BigRat *a, const BigRat *b, int p_bits, BigRat *s_out, BigRat *e_out) {
    BigRat s, v, sv, t1, t2, e;
    f_add(a, b, p_bits, &s);
    f_sub(&s, a, p_bits, &v);
    f_sub(&s, &v, p_bits, &sv);
    f_sub(a, &sv, p_bits, &t1);
    f_sub(b, &v, p_bits, &t2);
    f_add(&t1, &t2, p_bits, &e);
    *s_out = s;
    *e_out = e;
}

static void dekker_det2x2(const BigRat *a, const BigRat *b, const BigRat *c, const BigRat *d, int p_bits, BigRat *out) {
    BigRat p1, e1, p2, e2, np2, d_hi, d_lo, e_diff, res;
    dekker_two_prod(a, d, p_bits, &p1, &e1);
    dekker_two_prod(b, c, p_bits, &p2, &e2);
    br_neg(&p2, &np2);
    two_sum(&p1, &np2, p_bits, &d_hi, &d_lo);
    f_sub(&e1, &e2, p_bits, &e_diff);
    f_add(&d_lo, &e_diff, p_bits, &res);
    f_add(&d_hi, &res, p_bits, out);
}

/* =========================================================================
 * SINGLE SHARED ABSTRACT OPERATOR: certified_sign_decision
 * ========================================================================= */

typedef struct {
    char domain[32];
    char instance_id[48];
    char regime[32];
    int exact_sign;
    int fast_sign;
    int in_tube;
    int certified_sign;
    int envelope_sound;
    int silent_flip_unguarded;
    int silent_flip_guarded;
    int gauge_ejected;
    int ejected_sound;
    int factor2_holds;
    int factor2_accepted;
} DecisionOutcome;

static bool certified_sign_decision(
    const char *domain,
    const char *instance_id,
    const char *regime,
    const BigRat *phi_exact,
    const BigRat *phi_approx,
    const BigRat *rho_envelope,
    int has_ejected,
    const BigRat *phi_exact_ej,
    const BigRat *phi_approx_ej,
    const BigRat *rho_ej,
    DecisionOutcome *out
) {
    if (rho_envelope->num.sign < 0) return false;
    memset(out, 0, sizeof(*out));
    snprintf(out->domain, sizeof(out->domain), "%s", domain);
    snprintf(out->instance_id, sizeof(out->instance_id), "%s", instance_id);
    snprintf(out->regime, sizeof(out->regime), "%s", regime);

    out->exact_sign = br_sign(phi_exact);
    out->fast_sign = br_sign(phi_approx);

    BigRat diff, abs_diff, abs_approx, abs_exact, two_rho;
    br_sub(phi_approx, phi_exact, &diff);
    br_abs(&diff, &abs_diff);
    out->envelope_sound = (br_cmp(&abs_diff, rho_envelope) <= 0) ? 1 : 0;

    br_abs(phi_approx, &abs_approx);
    out->in_tube = (br_cmp(&abs_approx, rho_envelope) <= 0) ? 1 : 0;
    out->certified_sign = out->in_tube ? out->exact_sign : out->fast_sign;

    out->silent_flip_unguarded = (out->fast_sign != out->exact_sign) ? 1 : 0;
    out->silent_flip_guarded = (out->certified_sign != out->exact_sign) ? 1 : 0;

    br_abs(phi_exact, &abs_exact);
    br_add(rho_envelope, rho_envelope, &two_rho);
    out->factor2_holds = (br_cmp(&abs_exact, &two_rho) > 0) ? 1 : 0;
    out->factor2_accepted = (!out->factor2_holds || !out->in_tube) ? 1 : 0;

    out->gauge_ejected = 0;
    out->ejected_sound = 1;
    if (has_ejected) {
        if (rho_ej->num.sign < 0) return false;
        int ej_sgn_pres = (br_sign(phi_exact_ej) == out->exact_sign) ? 1 : 0;
        BigRat ej_diff, abs_ej_diff, abs_ej_app;
        br_sub(phi_approx_ej, phi_exact_ej, &ej_diff);
        br_abs(&ej_diff, &abs_ej_diff);
        int ej_env_ok = (br_cmp(&abs_ej_diff, rho_ej) <= 0) ? 1 : 0;
        br_abs(phi_approx_ej, &abs_ej_app);
        int ej_outside = (br_cmp(&abs_ej_app, rho_ej) > 0) ? 1 : 0;
        int ej_matches = (!ej_outside || (br_sign(phi_approx_ej) == out->exact_sign)) ? 1 : 0;
        out->ejected_sound = (ej_sgn_pres && ej_env_ok && ej_matches) ? 1 : 0;
        out->gauge_ejected = (out->in_tube && ej_outside && out->ejected_sound) ? 1 : 0;
    }
    return true;
}

/* =========================================================================
 * Exact Matrix / Bareiss / Dyadic Congruence / Leibniz Primitives (3x3 & 4x4)
 * ========================================================================= */

static const int PERMS3_SGN[6] = { 1, -1, -1, 1, 1, -1 };
static const int PERMS3[6][3] = {
    {0, 1, 2}, {0, 2, 1}, {1, 0, 2}, {1, 2, 0}, {2, 0, 1}, {2, 1, 0}
};

static int PERMS4_SGN[24];
static int PERMS4[24][4];

static void init_perms4(void) {
    int idx = 0;
    for (int a = 0; a < 4; ++a) {
        for (int b = 0; b < 4; ++b) {
            if (b == a) continue;
            for (int c = 0; c < 4; ++c) {
                if (c == a || c == b) continue;
                int d = 6 - a - b - c;
                int p[4] = {a, b, c, d};
                int inv = 0;
                for (int i = 0; i < 4; ++i)
                    for (int j = i + 1; j < 4; ++j)
                        if (p[i] > p[j]) inv++;
                PERMS4_SGN[idx] = ((inv & 1) == 0) ? 1 : -1;
                for (int k = 0; k < 4; ++k) PERMS4[idx][k] = p[k];
                idx++;
            }
        }
    }
}

static void det_bareiss_exact(int n, BigRat M[4][4], BigRat *out) {
    BigRat A[4][4];
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j)
            A[i][j] = M[i][j];
    BigRat prev;
    br_from_i64(&prev, 1);
    int sign = 1;
    for (int k = 0; k < n - 1; ++k) {
        if (A[k][k].num.sign == 0) {
            int piv = -1;
            for (int r = k + 1; r < n; ++r) {
                if (A[r][k].num.sign != 0) { piv = r; break; }
            }
            if (piv < 0) { br_zero(out); return; }
            for (int j = 0; j < n; ++j) {
                BigRat tmp = A[k][j]; A[k][j] = A[piv][j]; A[piv][j] = tmp;
            }
            sign = -sign;
        }
        for (int i = k + 1; i < n; ++i) {
            for (int j = k + 1; j < n; ++j) {
                BigRat t1, t2, num;
                br_mul(&A[k][k], &A[i][j], &t1);
                br_mul(&A[i][k], &A[k][j], &t2);
                br_sub(&t1, &t2, &num);
                br_div(&num, &prev, &A[i][j]);
            }
        }
        prev = A[k][k];
    }
    *out = A[n - 1][n - 1];
    if (sign < 0) out->num.sign = -out->num.sign;
}

static void dyadic_scale_exponents(int n, BigRat M[4][4], int exps[4]) {
    for (int i = 0; i < n; ++i) {
        BigRat v;
        br_abs(&M[i][i], &v);
        if (v.num.sign == 0) {
            exps[i] = 0;
        } else {
            int lf = bi_bitlen(&v.num) - bi_bitlen(&v.den);
            if (lf >= 0) {
                BigInt dsh;
                bi_shl(&v.den, lf, &dsh);
                if (bi_cmp_abs(&v.num, &dsh) < 0) lf--;
            } else {
                BigInt nsh;
                bi_shl(&v.num, -lf, &nsh);
                if (bi_cmp_abs(&nsh, &v.den) < 0) lf--;
            }
            exps[i] = -floor_div2(lf);
        }
    }
}

static void apply_dyadic_congruence(int n, BigRat M[4][4], const int exps[4], BigRat out[4][4]) {
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            BigRat s;
            br_pow2(&s, exps[i] + exps[j]);
            br_mul(&M[i][j], &s, &out[i][j]);
        }
    }
}

static void eval_leibniz_f64_with_normwise_pert(
    int n,
    BigRat M[4][4],
    int pert_sign_00,
    int norm_mult,
    BigRat *phi_approx_out,
    BigRat *rho_out
) {
    BigRat u53, max_abs, nm_r, eps;
    br_pow2(&u53, -53);
    br_zero(&max_abs);
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            BigRat av;
            br_abs(&M[i][j], &av);
            if (br_cmp(&av, &max_abs) > 0) max_abs = av;
        }
    }
    br_from_i64(&nm_r, norm_mult);
    br_mul(&u53, &nm_r, &eps);
    br_mul(&eps, &max_abs, &eps);

    BigRat M_hat[4][4];
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j)
            rn_ieee_rat(&M[i][j], 53, &M_hat[i][j]);

    if (pert_sign_00 != 0 && eps.num.sign > 0) {
        BigRat pe = eps;
        if (pert_sign_00 < 0) pe.num.sign = -pe.num.sign;
        BigRat tmp;
        f_add(&M_hat[0][0], &pe, 53, &tmp);
        M_hat[0][0] = tmp;
    }

    int nperms = (n == 3) ? 6 : 24;
    int round_factor = (n == 3) ? 7 : 11;
    BigRat rf_u53, rf_r;
    br_from_i64(&rf_r, round_factor);
    br_mul(&u53, &rf_r, &rf_u53);

    BigRat acc;
    br_zero(&acc);
    for (int pi = 0; pi < nperms; ++pi) {
        int sgn = (n == 3) ? PERMS3_SGN[pi] : PERMS4_SGN[pi];
        const int *p = (n == 3) ? PERMS3[pi] : PERMS4[pi];
        BigRat prod = M_hat[0][p[0]];
        for (int r = 1; r < n; ++r) {
            BigRat nxt;
            f_mul(&prod, &M_hat[r][p[r]], 53, &nxt);
            prod = nxt;
        }
        if (sgn < 0) prod.num.sign = -prod.num.sign;
        BigRat nacc;
        f_add(&acc, &prod, 53, &nacc);
        acc = nacc;
    }

    BigRat rho;
    br_zero(&rho);
    for (int pi = 0; pi < nperms; ++pi) {
        const int *p = (n == 3) ? PERMS3[pi] : PERMS4[pi];
        BigRat base_prod, pert_prod;
        br_from_i64(&base_prod, 1);
        br_from_i64(&pert_prod, 1);
        for (int r = 0; r < n; ++r) {
            BigRat mag, umag, term;
            br_abs(&M[r][p[r]], &mag);
            br_mul(&base_prod, &mag, &base_prod);
            br_mul(&u53, &mag, &umag);
            br_add(&mag, &eps, &term);
            br_add(&term, &umag, &term);
            br_mul(&pert_prod, &term, &pert_prod);
        }
        BigRat diff, rterm, addv;
        br_sub(&pert_prod, &base_prod, &diff);
        br_mul(&rf_u53, &pert_prod, &rterm);
        br_add(&diff, &rterm, &addv);
        br_add(&rho, &addv, &rho);
    }
    *phi_approx_out = acc;
    *rho_out = rho;
}

/* =========================================================================
 * Global Suite Record Buffer (1100 records, static — zero heap!)
 * ========================================================================= */

#define TOTAL_INSTANCES 1100
static DecisionOutcome ALL_RECORDS[TOTAL_INSTANCES];
static int RECORD_COUNT = 0;

static void push_decision(
    const char *domain,
    const char *instance_id,
    const char *regime,
    const BigRat *phi_exact,
    const BigRat *phi_approx,
    const BigRat *rho_envelope,
    int has_ejected,
    const BigRat *phi_exact_ej,
    const BigRat *phi_approx_ej,
    const BigRat *rho_ej
) {
    if (RECORD_COUNT >= TOTAL_INSTANCES) bi_trap("record buffer overflow");
    if (!certified_sign_decision(
            domain, instance_id, regime,
            phi_exact, phi_approx, rho_envelope,
            has_ejected, phi_exact_ej, phi_approx_ej, rho_ej,
            &ALL_RECORDS[RECORD_COUNT])) {
        bi_trap("certified_sign_decision rejected input");
    }
    RECORD_COUNT++;
}

/* =========================================================================
 * Domain 1: Exact Q[i] Coupler Passivity det(H) & Resonance det(Y_II)
 * ========================================================================= */

static void d1_eval_passivity(int64_t a, int64_t b, int64_t c, int64_t d,
                              const char *iid, const char *regime, int try_dekker) {
    BigRat u53, fa, fb, fc, fd, ad, b2, c2, bc, phi_exact;
    br_pow2(&u53, -53);
    br_from_i64(&fa, a); br_from_i64(&fb, b); br_from_i64(&fc, c); br_from_i64(&fd, d);
    br_mul(&fa, &fd, &ad);
    br_mul(&fb, &fb, &b2);
    br_mul(&fc, &fc, &c2);
    br_add(&b2, &c2, &bc);
    br_sub(&ad, &bc, &phi_exact);

    BigRat ra, rb, rc, rd, p_ad, p_b2, p_c2, p_bc, phi_approx;
    rn_ieee_rat(&fa, 53, &ra); rn_ieee_rat(&fb, 53, &rb);
    rn_ieee_rat(&fc, 53, &rc); rn_ieee_rat(&fd, 53, &rd);
    f_mul(&ra, &rd, 53, &p_ad);
    f_mul(&rb, &rb, 53, &p_b2);
    f_mul(&rc, &rc, 53, &p_c2);
    f_add(&p_b2, &p_c2, 53, &p_bc);
    f_sub(&p_ad, &p_bc, 53, &phi_approx);

    BigRat abs_ad, mag_sum, four_u53, four_r, rho;
    br_abs(&ad, &abs_ad);
    br_add(&abs_ad, &b2, &mag_sum);
    br_add(&mag_sum, &c2, &mag_sum);
    br_from_i64(&four_r, 4);
    br_mul(&u53, &four_r, &four_u53);
    br_mul(&four_u53, &mag_sum, &rho);

    BigRat phi_ap_ej, rho_ej;
    br_zero(&phi_ap_ej); br_zero(&rho_ej);
    if (try_dekker) {
        BigRat p1, e1, p2, e2, p3, e3, s_bc, e_bc, ns_bc, d_hi, d_lo;
        BigRat t1, ne2, t2, t3, res;
        dekker_two_prod(&ra, &rd, 53, &p1, &e1);
        dekker_two_prod(&rb, &rb, 53, &p2, &e2);
        dekker_two_prod(&rc, &rc, 53, &p3, &e3);
        two_sum(&p2, &p3, 53, &s_bc, &e_bc);
        br_neg(&s_bc, &ns_bc);
        two_sum(&p1, &ns_bc, 53, &d_hi, &d_lo);
        f_sub(&e1, &e_bc, 53, &t1);
        br_neg(&e2, &ne2);
        f_sub(&ne2, &e3, 53, &t2);
        f_add(&d_lo, &t1, 53, &t3);
        f_add(&t3, &t2, 53, &res);
        f_add(&d_hi, &res, 53, &phi_ap_ej);

        BigRat u2, c16, term1, abs_ej, term2;
        br_mul(&u53, &u53, &u2);
        br_from_i64(&c16, 16);
        br_mul(&u2, &c16, &term1);
        br_mul(&term1, &mag_sum, &term1);
        br_abs(&phi_ap_ej, &abs_ej);
        br_mul(&four_u53, &abs_ej, &term2);
        br_add(&term1, &term2, &rho_ej);
    }
    push_decision("qi_coupler", iid, regime, &phi_exact, &phi_approx, &rho,
                  try_dekker, &phi_exact, &phi_ap_ej, &rho_ej);
}

static void cmul_i64(int64_t zr, int64_t zi, int64_t wr, int64_t wi, int64_t *or_, int64_t *oi) {
    *or_ = zr * wr - zi * wi;
    *oi = zr * wi + zi * wr;
}

static void d1_eval_resonance(int64_t k, const char *iid, const char *regime) {
    BigRat u53;
    br_pow2(&u53, -53);
    int64_t base = INT64_C(1) << 26;
    int64_t z1r = base + k, z1i = base + 3 * k + 1;
    int64_t z2r = base + 2 * k + 1, z2i = base + k + 2;
    int64_t ar_i, ai_i, br_i, bi_i, cr_i, ci_i, dr_i, di_i;
    cmul_i64(z1r, z1i, 3, -1, &ar_i, &ai_i);
    cmul_i64(z1r, z1i, 5,  2, &br_i, &bi_i);
    cmul_i64(z2r, z2i, 3, -1, &cr_i, &ci_i);
    cmul_i64(z2r, z2i, 5,  2, &dr_i, &di_i);

    BigRat far, fai, fbr, fbi, fcr, fci, fdr, fdi;
    br_from_i64(&far, ar_i); br_from_i64(&fai, ai_i);
    br_from_i64(&fbr, br_i); br_from_i64(&fbi, bi_i);
    br_from_i64(&fcr, cr_i); br_from_i64(&fci, ci_i);
    br_from_i64(&fdr, dr_i); br_from_i64(&fdi, di_i);

    BigRat t_ardr, t_aidi, t_brcr, t_bici, ad_ex, bc_ex, phi_exact;
    br_mul(&far, &fdr, &t_ardr);
    br_mul(&fai, &fdi, &t_aidi);
    br_mul(&fbr, &fcr, &t_brcr);
    br_mul(&fbi, &fci, &t_bici);
    br_sub(&t_ardr, &t_aidi, &ad_ex);
    br_sub(&t_brcr, &t_bici, &bc_ex);
    br_sub(&ad_ex, &bc_ex, &phi_exact);

    BigRat ar, ai, br, bi, cr, ci, dr, di;
    rn_ieee_rat(&far, 53, &ar); rn_ieee_rat(&fai, 53, &ai);
    rn_ieee_rat(&fbr, 53, &br); rn_ieee_rat(&fbi, 53, &bi);
    rn_ieee_rat(&fcr, 53, &cr); rn_ieee_rat(&fci, 53, &ci);
    rn_ieee_rat(&fdr, 53, &dr); rn_ieee_rat(&fdi, 53, &di);

    BigRat m1, m2, m3, m4, ad_re, bc_re, phi_approx;
    f_mul(&ar, &dr, 53, &m1); f_mul(&ai, &di, 53, &m2);
    f_mul(&br, &cr, 53, &m3); f_mul(&bi, &ci, 53, &m4);
    f_sub(&m1, &m2, 53, &ad_re);
    f_sub(&m3, &m4, 53, &bc_re);
    f_sub(&ad_re, &bc_re, 53, &phi_approx);

    BigRat a1, a2, a3, a4, mag, c4, rho;
    br_abs(&t_ardr, &a1); br_abs(&t_aidi, &a2);
    br_abs(&t_brcr, &a3); br_abs(&t_bici, &a4);
    br_add(&a1, &a2, &mag); br_add(&mag, &a3, &mag); br_add(&mag, &a4, &mag);
    br_from_i64(&c4, 4);
    br_mul(&u53, &c4, &rho);
    br_mul(&rho, &mag, &rho);

    BigRat p1, e1, p2, e2, p3, e3, p4, e4;
    dekker_two_prod(&ar, &dr, 53, &p1, &e1);
    dekker_two_prod(&ai, &di, 53, &p2, &e2);
    dekker_two_prod(&br, &cr, 53, &p3, &e3);
    dekker_two_prod(&bi, &ci, 53, &p4, &e4);
    BigRat np2, np3, s12, c12, s34, c34, d_hi, d_lo;
    BigRat cc, t_lo, e12, e43, ee, err_sum, phi_ap_ej;
    br_neg(&p2, &np2); br_neg(&p3, &np3);
    two_sum(&p1, &np2, 53, &s12, &c12);
    two_sum(&np3, &p4, 53, &s34, &c34);
    two_sum(&s12, &s34, 53, &d_hi, &d_lo);
    f_add(&c12, &c34, 53, &cc);
    f_add(&d_lo, &cc, 53, &t_lo);
    f_sub(&e1, &e2, 53, &e12);
    f_sub(&e4, &e3, 53, &e43);
    f_add(&e12, &e43, 53, &ee);
    f_add(&t_lo, &ee, 53, &err_sum);
    f_add(&d_hi, &err_sum, 53, &phi_ap_ej);

    BigRat u2, c16, eps90, rho_ej;
    br_mul(&u53, &u53, &u2);
    br_from_i64(&c16, 16);
    br_mul(&u2, &c16, &rho_ej);
    br_mul(&rho_ej, &mag, &rho_ej);
    br_pow2(&eps90, -90);
    br_add(&rho_ej, &eps90, &rho_ej);

    push_decision("qi_coupler", iid, regime, &phi_exact, &phi_approx, &rho,
                  1, &phi_exact, &phi_ap_ej, &rho_ej);
}

static void build_domain1(DetRng *rng) {
    const int64_t M_big = INT64_C(1) << 26;
    const int64_t divs[5] = {17, 19, 23, 29, 31};
    char iid[48];

    for (int idx = 0; idx < 25; ++idx) {
        int64_t k = idx + 1;
        int64_t b = 3 * M_big + 7 * k + 1;
        int64_t c = 4 * M_big + 11 * k + 3;
        int64_t d = divs[idx % 5];
        int64_t s_bc = b * b + c * c;
        int64_t a = (s_bc / d) + (idx & 1);
        if (a * d == s_bc) a += 1;
        snprintf(iid, sizeof(iid), "D1_cliff_pass_%02d", idx);
        d1_eval_passivity(a, b, c, d, iid, "cliff", 0);
    }
    for (int idx = 0; idx < 25; ++idx) {
        snprintf(iid, sizeof(iid), "D1_cliff_res_%02d", idx);
        d1_eval_resonance(idx + 1, iid, "cliff");
    }
    for (int idx = 0; idx < 30; ++idx) {
        int64_t k = idx + 40;
        int64_t b = 3 * M_big + 5 * k + 3;
        int64_t c = 4 * M_big + 9 * k + 1;
        int64_t d = divs[idx % 5];
        int64_t s_bc = b * b + c * c;
        int64_t a = (s_bc / d) + (((idx & 1) == 0) ? 1 : 0);
        if (a * d == s_bc) a += 1;
        snprintf(iid, sizeof(iid), "D1_gauge_%02d", idx);
        d1_eval_passivity(a, b, c, d, iid, "gauge_ejectable", 1);
    }
    for (int idx = 0; idx < 20; ++idx) {
        snprintf(iid, sizeof(iid), "D1_ctrl_%02d", idx);
        d1_eval_passivity(10000 + 37 * idx, 1200 + 19 * idx, 900 + 23 * idx, 10000 + 53 * idx,
                          iid, "interior_control", 0);
    }
    for (int idx = 0; idx < 20; ++idx) {
        snprintf(iid, sizeof(iid), "D1_null_%02d", idx);
        d1_eval_passivity(1500 + 13 * idx, 8000 + 41 * idx, 6000 + 29 * idx, 1400 + 17 * idx,
                          iid, "matched_null", 0);
    }
    for (int idx = 0; idx < 100; ++idx) {
        snprintf(iid, sizeof(iid), "D1_nat_%03d", idx);
        if (idx < 95) {
            int64_t a = 5000 + rng_rand_range(rng, 8000);
            int64_t d = 5000 + rng_rand_range(rng, 8000);
            int64_t b = 500 + rng_rand_range(rng, 2000);
            int64_t c = 500 + rng_rand_range(rng, 2000);
            d1_eval_passivity(a, b, c, d, iid, "natural", 0);
        } else {
            int64_t k = 100 + idx;
            int64_t b = 3 * M_big + 7 * k + 1;
            int64_t c = 4 * M_big + 11 * k + 3;
            int64_t d = 17;
            int64_t s_bc = b * b + c * c;
            int64_t rem = s_bc % d;
            int64_t a = (s_bc / d) + ((rem > (d / 2)) ? 1 : 0);
            if (a * d == s_bc) a += 1;
            d1_eval_passivity(a, b, c, d, iid, "natural", 0);
        }
    }
}

/* =========================================================================
 * Domain 2: Exact 3x3 AC-PF / Schur / Orbital Determinants det(J)
 * ========================================================================= */

static void d2_eval_mat3(BigRat M[4][4], const char *iid, const char *regime,
                         int pert_sign_00, int norm_mult, int try_equilibrate) {
    BigRat phi_exact, phi_approx, rho;
    det_bareiss_exact(3, M, &phi_exact);
    eval_leibniz_f64_with_normwise_pert(3, M, pert_sign_00, norm_mult, &phi_approx, &rho);

    BigRat phi_ex_ej, phi_ap_ej, rho_ej;
    br_zero(&phi_ex_ej); br_zero(&phi_ap_ej); br_zero(&rho_ej);
    if (try_equilibrate) {
        int exps[4];
        BigRat Meq[4][4];
        dyadic_scale_exponents(3, M, exps);
        apply_dyadic_congruence(3, M, exps, Meq);
        det_bareiss_exact(3, Meq, &phi_ex_ej);
        eval_leibniz_f64_with_normwise_pert(3, Meq, pert_sign_00, norm_mult, &phi_ap_ej, &rho_ej);
    }
    push_decision("ac_schur_orbit", iid, regime, &phi_exact, &phi_approx, &rho,
                  try_equilibrate, &phi_ex_ej, &phi_ap_ej, &rho_ej);
}

static void build_domain2(DetRng *rng) {
    char iid[48];
    BigRat M[4][4], B[4][4];
    const int64_t deltas[5] = {-2, -1, 0, 1, 2};
    const int exps_0_14_28[4] = {0, 14, 28, 0};

    for (int idx = 0; idx < 25; ++idx) {
        int64_t s = (INT64_C(1) << 16) + 7 * idx;
        int64_t u[3] = {s, s + 1, s + 2};
        int64_t delta = deltas[idx % 5];
        for (int i = 0; i < 3; ++i)
            for (int j = 0; j < 3; ++j)
                br_from_i64(&M[i][j], u[i] * u[j] + 1 + ((i == 2 && j == 2) ? delta : 0));
        snprintf(iid, sizeof(iid), "D2_cliff_nose_%02d", idx);
        d2_eval_mat3(M, iid, "cliff", (delta >= 0) ? -1 : 1, 4, 1);
    }
    for (int idx = 0; idx < 25; ++idx) {
        int64_t d_scale = INT64_C(1) << 28;
        int64_t base_diag = 4 + (idx % 5);
        int sign_blk = ((idx % 2) == 0) ? 1 : -1;
        br_from_i64(&M[0][0], base_diag * sign_blk);
        br_from_i64(&M[0][1], INT64_C(1) << 14);
        br_from_i64(&M[0][2], INT64_C(1) << 13);
        br_from_i64(&M[1][0], INT64_C(1) << 14);
        br_from_i64(&M[1][1], (6 + (idx % 3)) * d_scale);
        br_from_i64(&M[1][2], INT64_C(1) << 27);
        br_from_i64(&M[2][0], INT64_C(1) << 13);
        br_from_i64(&M[2][1], INT64_C(1) << 27);
        br_from_i64(&M[2][2], (5 + (idx % 4)) * d_scale + d_scale);
        snprintf(iid, sizeof(iid), "D2_cliff_schur_%02d", idx);
        d2_eval_mat3(M, iid, "cliff", -sign_blk, 8, 0);
    }
    for (int idx = 0; idx < 30; ++idx) {
        int64_t b00 = 5 + (idx % 4), b11 = 7 + (idx % 3), b22 = 9 + (idx % 5);
        int sgn = ((idx % 3) != 0) ? 1 : -1;
        br_from_i64(&B[0][0], b00 * sgn); br_from_i64(&B[0][1], 1);   br_from_i64(&B[0][2], 1);
        br_from_i64(&B[1][0], 1);         br_from_i64(&B[1][1], b11); br_from_i64(&B[1][2], 2);
        br_from_i64(&B[2][0], 1);         br_from_i64(&B[2][1], 2);   br_from_i64(&B[2][2], b22);
        apply_dyadic_congruence(3, B, exps_0_14_28, M);
        snprintf(iid, sizeof(iid), "D2_gauge_%02d", idx);
        d2_eval_mat3(M, iid, "gauge_ejectable", -sgn, 8, 1);
    }
    for (int idx = 0; idx < 20; ++idx) {
        int64_t w01 = 2 + (idx % 5), w12 = 3 + (idx % 4), w02 = 1 + (idx % 3), g = 4 + (idx % 3);
        br_from_i64(&M[0][0], w01 + w02 + g); br_from_i64(&M[0][1], -w01);          br_from_i64(&M[0][2], -w02);
        br_from_i64(&M[1][0], -w01);          br_from_i64(&M[1][1], w01 + w12 + g); br_from_i64(&M[1][2], -w12);
        br_from_i64(&M[2][0], -w02);          br_from_i64(&M[2][1], -w12);          br_from_i64(&M[2][2], w02 + w12 + g);
        snprintf(iid, sizeof(iid), "D2_ctrl_%02d", idx);
        d2_eval_mat3(M, iid, "interior_control", -1, 4, 0);
    }
    for (int idx = 0; idx < 20; ++idx) {
        int64_t a = 10 + idx;
        br_from_i64(&M[0][0], -a); br_from_i64(&M[0][1], 1);     br_from_i64(&M[0][2], 2);
        br_from_i64(&M[1][0], 1);  br_from_i64(&M[1][1], a + 3); br_from_i64(&M[1][2], 1);
        br_from_i64(&M[2][0], 2);  br_from_i64(&M[2][1], 1);     br_from_i64(&M[2][2], a + 5);
        snprintf(iid, sizeof(iid), "D2_null_%02d", idx);
        d2_eval_mat3(M, iid, "matched_null", 1, 4, 0);
    }
    for (int idx = 0; idx < 100; ++idx) {
        snprintf(iid, sizeof(iid), "D2_nat_%03d", idx);
        if (idx < 95) {
            int64_t d0 = 8 + rng_rand_range(rng, 16);
            int64_t d1 = 8 + rng_rand_range(rng, 16);
            int64_t d2 = 8 + rng_rand_range(rng, 16);
            int64_t o01 = rng_rand_range(rng, 3) - 1;
            int64_t o02 = rng_rand_range(rng, 3) - 1;
            int64_t o12 = rng_rand_range(rng, 3) - 1;
            br_from_i64(&M[0][0], d0);  br_from_i64(&M[0][1], o01); br_from_i64(&M[0][2], o02);
            br_from_i64(&M[1][0], o01); br_from_i64(&M[1][1], d1);  br_from_i64(&M[1][2], o12);
            br_from_i64(&M[2][0], o02); br_from_i64(&M[2][1], o12); br_from_i64(&M[2][2], d2);
            d2_eval_mat3(M, iid, "natural", -1, 4, 0);
        } else {
            int64_t b00 = 5 + (idx % 3);
            br_from_i64(&B[0][0], b00); br_from_i64(&B[0][1], 1); br_from_i64(&B[0][2], 1);
            br_from_i64(&B[1][0], 1);   br_from_i64(&B[1][1], 7); br_from_i64(&B[1][2], 2);
            br_from_i64(&B[2][0], 1);   br_from_i64(&B[2][1], 2); br_from_i64(&B[2][2], 9);
            apply_dyadic_congruence(3, B, exps_0_14_28, M);
            d2_eval_mat3(M, iid, "natural", -1, 8, 0);
        }
    }
}

/* =========================================================================
 * Exact 16-Point Walsh-Hadamard Transform & Exact E2M1 NVFP4 Quantizer
 * ========================================================================= */

static const int64_t E2M1_LEVELS_X2[8] = {0, 1, 2, 3, 4, 6, 8, 12};
static const int64_t E2M1_QUARTER_LEVELS[8] = {0, 2, 4, 6, 8, 12, 16, 24};

static void fwht16_int(const int64_t in[16], int64_t out[16]) {
    for (int i = 0; i < 16; ++i) out[i] = in[i];
    for (int step = 1; step < 16; step <<= 1) {
        for (int i = 0; i < 16; i += step * 2) {
            for (int j = 0; j < step; ++j) {
                int64_t x = out[i + j], y = out[i + j + step];
                out[i + j] = x + y;
                out[i + j + step] = x - y;
            }
        }
    }
}

static void fwht16_rat(const BigRat in[16], BigRat out[16]) {
    for (int i = 0; i < 16; ++i) out[i] = in[i];
    for (int step = 1; step < 16; step <<= 1) {
        for (int i = 0; i < 16; i += step * 2) {
            for (int j = 0; j < step; ++j) {
                BigRat x = out[i + j], y = out[i + j + step];
                br_add(&x, &y, &out[i + j]);
                br_sub(&x, &y, &out[i + j + step]);
            }
        }
    }
    BigRat inv4;
    br_pow2(&inv4, -2);
    for (int i = 0; i < 16; ++i) {
        BigRat tmp;
        br_mul(&out[i], &inv4, &tmp);
        out[i] = tmp;
    }
}

static void quantize_e2m1_block(const BigRat v[16], BigRat out[16], BigRat *delta_out) {
    BigRat amax;
    br_zero(&amax);
    for (int i = 0; i < 16; ++i) {
        BigRat ax;
        br_abs(&v[i], &ax);
        if (br_cmp(&ax, &amax) > 0) amax = ax;
    }
    if (amax.num.sign == 0) {
        for (int i = 0; i < 16; ++i) br_zero(&out[i]);
        br_zero(delta_out);
        return;
    }
    BigRat inv6, scale;
    br_from_frac_i64(&inv6, 1, 6);
    br_mul(&amax, &inv6, &scale);

    BigRat q_vals[8];
    for (int k = 0; k < 8; ++k) {
        BigRat lev;
        br_from_frac_i64(&lev, E2M1_LEVELS_X2[k], 2);
        br_mul(&scale, &lev, &q_vals[k]);
    }
    for (int i = 0; i < 16; ++i) {
        int neg = (v[i].num.sign < 0);
        BigRat ax, best_dist, diff;
        br_abs(&v[i], &ax);
        int best_idx = 0;
        br_sub(&ax, &q_vals[0], &diff);
        br_abs(&diff, &best_dist);
        for (int k = 1; k < 8; ++k) {
            BigRat dist;
            br_sub(&ax, &q_vals[k], &diff);
            br_abs(&diff, &dist);
            int cmp = br_cmp(&dist, &best_dist);
            if (cmp < 0 || (cmp == 0 && (best_idx & 1) == 1)) {
                best_dist = dist;
                best_idx = k;
            }
        }
        out[i] = q_vals[best_idx];
        if (neg && out[i].num.sign != 0) out[i].num.sign = -1;
    }
    *delta_out = scale;
}

/* =========================================================================
 * Domain 3: Exact Quantized Logit Margin z_(1) - z_(2) + MC-FWHT
 * ========================================================================= */

static void d3_eval_margin(const BigRat d_vec[16], const BigRat h_vec[16],
                           const char *iid, const char *regime, int try_mcfwht) {
    BigRat phi_exact, phi_approx, d_hat[16], h_hat[16], delta_d, delta_h;
    br_zero(&phi_exact);
    for (int i = 0; i < 16; ++i) {
        BigRat p;
        br_mul(&d_vec[i], &h_vec[i], &p);
        br_add(&phi_exact, &p, &phi_exact);
    }
    quantize_e2m1_block(d_vec, d_hat, &delta_d);
    quantize_e2m1_block(h_vec, h_hat, &delta_h);
    br_zero(&phi_approx);
    BigRat l1_d, l1_h;
    br_zero(&l1_d); br_zero(&l1_h);
    for (int i = 0; i < 16; ++i) {
        BigRat p, ad, ah;
        br_mul(&d_hat[i], &h_hat[i], &p);
        br_add(&phi_approx, &p, &phi_approx);
        br_abs(&d_hat[i], &ad); br_add(&l1_d, &ad, &l1_d);
        br_abs(&h_hat[i], &ah); br_add(&l1_h, &ah, &l1_h);
    }
    BigRat t1, t2, t3, c16, rho;
    br_mul(&l1_d, &delta_h, &t1);
    br_mul(&delta_d, &l1_h, &t2);
    br_mul(&delta_d, &delta_h, &t3);
    br_from_i64(&c16, 16);
    br_mul(&t3, &c16, &t3);
    br_add(&t1, &t2, &rho);
    br_add(&rho, &t3, &rho);

    BigRat phi_ap_ej, rho_ej;
    br_zero(&phi_ap_ej); br_zero(&rho_ej);
    if (try_mcfwht) {
        BigRat sum_h, sum_d, inv16, mu_h, dc_term;
        br_zero(&sum_h); br_zero(&sum_d);
        for (int i = 0; i < 16; ++i) {
            br_add(&sum_h, &h_vec[i], &sum_h);
            br_add(&sum_d, &d_vec[i], &sum_d);
        }
        br_pow2(&inv16, -4);
        br_mul(&sum_h, &inv16, &mu_h);
        br_mul(&mu_h, &sum_d, &dc_term);

        BigRat h_res[16], d_rot[16], h_rot[16], dr_hat[16], hr_hat[16], dd_rot, dh_rot;
        for (int i = 0; i < 16; ++i) br_sub(&h_vec[i], &mu_h, &h_res[i]);
        fwht16_rat(d_vec, d_rot);
        fwht16_rat(h_res, h_rot);
        quantize_e2m1_block(d_rot, dr_hat, &dd_rot);
        quantize_e2m1_block(h_rot, hr_hat, &dh_rot);

        phi_ap_ej = dc_term;
        BigRat l1_dr, l1_hr;
        br_zero(&l1_dr); br_zero(&l1_hr);
        for (int i = 0; i < 16; ++i) {
            BigRat p, adr, ahr;
            br_mul(&dr_hat[i], &hr_hat[i], &p);
            br_add(&phi_ap_ej, &p, &phi_ap_ej);
            br_abs(&dr_hat[i], &adr); br_add(&l1_dr, &adr, &l1_dr);
            br_abs(&hr_hat[i], &ahr); br_add(&l1_hr, &ahr, &l1_hr);
        }
        BigRat e1, e2, e3;
        br_mul(&l1_dr, &dh_rot, &e1);
        br_mul(&dd_rot, &l1_hr, &e2);
        br_mul(&dd_rot, &dh_rot, &e3);
        br_mul(&e3, &c16, &e3);
        br_add(&e1, &e2, &rho_ej);
        br_add(&rho_ej, &e3, &rho_ej);
    }
    push_decision("quant_logit_margin", iid, regime, &phi_exact, &phi_approx, &rho,
                  try_mcfwht, &phi_exact, &phi_ap_ej, &rho_ej);
}

static int popcount_u32(uint32_t x) {
    int c = 0;
    while (x) { c += (int)(x & 1u); x >>= 1; }
    return c;
}

static void build_domain3(DetRng *rng) {
    char iid[48];
    BigRat d_vec[16], h_vec[16];

    for (int idx = 0; idx < 50; ++idx) {
        if (idx < 10) {
            for (int i = 0; i < 16; ++i) {
                br_from_i64(&d_vec[i], ((i & 1) == 0) ? 6 : -6);
                br_from_i64(&h_vec[i], 20 + (idx % 5) + ((i < 2) ? 5 : 0));
            }
            snprintf(iid, sizeof(iid), "D3_cliff_tie_%02d", idx);
            d3_eval_margin(d_vec, h_vec, iid, "cliff", 1);
        } else {
            int64_t s_dc = 10 + (idx - 10);
            int64_t sgn = ((idx & 1) == 0) ? 1 : -1;
            for (int i = 0; i < 16; ++i) {
                br_from_i64(&d_vec[i], (i < 8) ? (6 * sgn) : (-6 * sgn));
                br_from_i64(&h_vec[i], (i < 8) ? (5 * s_dc + 1) : (5 * s_dc - 1));
            }
            br_from_i64(&h_vec[0], 4 * s_dc);
            br_from_i64(&h_vec[8], 6 * s_dc);
            snprintf(iid, sizeof(iid), "D3_cliff_dc_%02d", idx);
            d3_eval_margin(d_vec, h_vec, iid, "cliff", 0);
        }
    }
    for (int idx = 0; idx < 30; ++idx) {
        int64_t mu = 120 + 6 * idx;
        int64_t sgn = ((idx & 1) == 0) ? 1 : -1;
        int64_t amp_h = 3 + (idx % 3);
        uint32_t mode = (uint32_t)(1 + (idx % 15));
        for (int i = 0; i < 16; ++i) {
            int64_t wm = ((popcount_u32((uint32_t)i & mode) & 1) == 0) ? 1 : -1;
            br_from_i64(&d_vec[i], 6 * wm);
            br_from_i64(&h_vec[i], mu + sgn * amp_h * wm);
        }
        snprintf(iid, sizeof(iid), "D3_gauge_%02d", idx);
        d3_eval_margin(d_vec, h_vec, iid, "gauge_ejectable", 1);
    }
    for (int idx = 0; idx < 20; ++idx) {
        for (int i = 0; i < 16; ++i) {
            br_from_i64(&d_vec[i], 6);
            br_from_i64(&h_vec[i], 6 + (idx % 4));
        }
        snprintf(iid, sizeof(iid), "D3_ctrl_%02d", idx);
        d3_eval_margin(d_vec, h_vec, iid, "interior_control", 0);
    }
    for (int idx = 0; idx < 20; ++idx) {
        for (int i = 0; i < 16; ++i) {
            br_from_i64(&d_vec[i], -6);
            br_from_i64(&h_vec[i], 6 + (idx % 4));
        }
        snprintf(iid, sizeof(iid), "D3_null_%02d", idx);
        d3_eval_margin(d_vec, h_vec, iid, "matched_null", 0);
    }
    for (int idx = 0; idx < 100; ++idx) {
        snprintf(iid, sizeof(iid), "D3_nat_%03d", idx);
        if (idx < 95) {
            int64_t sgn = ((rng_next_u64(rng) & 1u) == 0u) ? 1 : -1;
            int64_t base = 4 + rng_rand_range(rng, 4);
            for (int i = 0; i < 16; ++i) br_from_i64(&d_vec[i], sgn * (4 + rng_rand_range(rng, 3)));
            for (int i = 0; i < 16; ++i) br_from_i64(&h_vec[i], base + rng_rand_range(rng, 3));
            d3_eval_margin(d_vec, h_vec, iid, "natural", 0);
        } else {
            int64_t s_dc = 12 + (idx - 95);
            int64_t sgn = ((idx & 1) == 0) ? 1 : -1;
            for (int i = 0; i < 16; ++i) {
                br_from_i64(&d_vec[i], (i < 8) ? (6 * sgn) : (-6 * sgn));
                br_from_i64(&h_vec[i], (i < 8) ? (5 * s_dc + 1) : (5 * s_dc - 1));
            }
            br_from_i64(&h_vec[0], 4 * s_dc);
            br_from_i64(&h_vec[8], 6 * s_dc);
            d3_eval_margin(d_vec, h_vec, iid, "natural", 0);
        }
    }
}

/* =========================================================================
 * Domain 4: Exact Quantum Bootstrap 4x4 Hankel Sylvester Minor det(M^(4))
 * ========================================================================= */

static void hhk_quantum_moments(const BigRat *mu, const BigRat *g, const BigRat *E,
                                const BigRat *m2, int n_max, BigRat m_out[24]) {
    br_from_i64(&m_out[0], 1);
    m_out[1] = *m2;
    for (int k = 1; k < n_max; ++k) {
        if (g->num.sign == 0) {
            int64_t kk = k + 1;
            BigRat c1, c2, t1, t2, rhs, den, c8;
            br_from_i64(&c1, 4 * (2 * kk - 1));
            br_mul(&c1, E, &t1);
            br_mul(&t1, &m_out[kk - 1], &t1);
            br_from_i64(&c2, (2 * kk - 1) * (2 * kk - 2) * (2 * kk - 3));
            br_mul(&c2, &m_out[kk - 2], &t2);
            br_add(&t1, &t2, &rhs);
            br_from_i64(&c8, 8 * kk);
            br_mul(&c8, mu, &den);
            br_div(&rhs, &den, &m_out[k + 1]);
        } else {
            BigRat c1, c8, t1, t2, rhs, den, c4;
            br_from_i64(&c1, 4 * (2 * k - 1));
            br_mul(&c1, E, &t1);
            br_mul(&t1, &m_out[k - 1], &t1);
            br_from_i64(&c8, 8 * k);
            br_mul(&c8, mu, &t2);
            br_mul(&t2, &m_out[k], &t2);
            br_sub(&t1, &t2, &rhs);
            if (k >= 2) {
                BigRat c3, t3;
                br_from_i64(&c3, (int64_t)(2 * k - 1) * (2 * k - 2) * (2 * k - 3));
                br_mul(&c3, &m_out[k - 2], &t3);
                br_add(&rhs, &t3, &rhs);
            }
            br_from_i64(&c4, 4 * (2 * k + 1));
            br_mul(&c4, g, &den);
            br_div(&rhs, &den, &m_out[k + 1]);
        }
    }
}

static void d4_eval_hankel4(BigRat M[4][4], const char *iid, const char *regime,
                            int pert_sign_00, int norm_mult, int try_equilibrate) {
    BigRat phi_exact, phi_approx, rho;
    det_bareiss_exact(4, M, &phi_exact);
    eval_leibniz_f64_with_normwise_pert(4, M, pert_sign_00, norm_mult, &phi_approx, &rho);

    BigRat phi_ex_ej, phi_ap_ej, rho_ej;
    br_zero(&phi_ex_ej); br_zero(&phi_ap_ej); br_zero(&rho_ej);
    if (try_equilibrate) {
        int exps[4];
        BigRat Meq[4][4];
        dyadic_scale_exponents(4, M, exps);
        apply_dyadic_congruence(4, M, exps, Meq);
        det_bareiss_exact(4, Meq, &phi_ex_ej);
        eval_leibniz_f64_with_normwise_pert(4, Meq, pert_sign_00, norm_mult, &phi_ap_ej, &rho_ej);
    }
    push_decision("quantum_hankel", iid, regime, &phi_exact, &phi_approx, &rho,
                  try_equilibrate, &phi_ex_ej, &phi_ap_ej, &rho_ej);
}

static int64_t ipow_i64(int64_t base, int exp) {
    int64_t r = 1;
    for (int i = 0; i < exp; ++i) r *= base;
    return r;
}

static void build_domain4(DetRng *rng) {
    char iid[48];
    BigRat mu1, g0, g1, mu_dw, E1, m2_h, m_harm[24];
    br_from_i64(&mu1, 1); br_from_i64(&g0, 0); br_from_i64(&g1, 1);
    br_from_i64(&mu_dw, -4); br_from_i64(&E1, 1); br_from_frac_i64(&m2_h, 1, 2);
    hhk_quantum_moments(&mu1, &g0, &E1, &m2_h, 22, m_harm);

    const int exps_h[4] = {0, 9, 18, 27};
    BigRat M_base[4][4], M[4][4], ms[24];

    for (int idx = 0; idx < 25; ++idx) {
        int s0 = idx % 4;
        for (int i = 0; i < 4; ++i)
            for (int j = 0; j < 4; ++j)
                M_base[i][j] = m_harm[s0 + i + j];
        apply_dyadic_congruence(4, M_base, exps_h, M);
        snprintf(iid, sizeof(iid), "D4_cliff_harm_%02d", idx);
        d4_eval_hankel4(M, iid, "cliff", -1, 8, 0);
    }
    for (int idx = 0; idx < 25; ++idx) {
        if (idx < 10) {
            int64_t r1 = 1 + (idx % 3), r2 = 2 + (idx % 4), r3 = 4 + (idx % 3);
            for (int k = 0; k < 7; ++k)
                br_from_i64(&ms[k], ipow_i64(r1, k) + ipow_i64(r2, k) + ipow_i64(r3, k));
            for (int i = 0; i < 4; ++i)
                for (int j = 0; j < 4; ++j)
                    M[i][j] = ms[i + j];
            snprintf(iid, sizeof(iid), "D4_cliff_deg_%02d", idx);
            d4_eval_hankel4(M, iid, "cliff", -1, 4, 1);
        } else {
            BigRat E, m2, det_ex;
            br_from_frac_i64(&E, -175 + 2 * (idx - 10), 100);
            br_from_frac_i64(&m2, 205 + (idx - 10), 100);
            hhk_quantum_moments(&mu_dw, &g1, &E, &m2, 8, ms);
            for (int i = 0; i < 4; ++i)
                for (int j = 0; j < 4; ++j)
                    M_base[i][j] = ms[i + j];
            apply_dyadic_congruence(4, M_base, exps_h, M);
            det_bareiss_exact(4, M, &det_ex);
            int es = br_sign(&det_ex);
            snprintf(iid, sizeof(iid), "D4_cliff_dw_%02d", idx);
            d4_eval_hankel4(M, iid, "cliff", (es != 0) ? -es : -1, 8, 0);
        }
    }
    for (int idx = 0; idx < 30; ++idx) {
        if (idx < 15) {
            int s0 = idx % 5;
            for (int i = 0; i < 4; ++i)
                for (int j = 0; j < 4; ++j)
                    M_base[i][j] = m_harm[s0 + i + j];
        } else {
            BigRat E, m2;
            br_from_frac_i64(&E, 1392 + (idx - 15), 1000);
            br_from_frac_i64(&m2, 305 + ((idx - 15) % 3), 1000);
            hhk_quantum_moments(&mu1, &g1, &E, &m2, 8, ms);
            for (int i = 0; i < 4; ++i)
                for (int j = 0; j < 4; ++j)
                    M_base[i][j] = ms[i + j];
        }
        apply_dyadic_congruence(4, M_base, exps_h, M);
        BigRat det_ex;
        det_bareiss_exact(4, M, &det_ex);
        int es = br_sign(&det_ex);
        snprintf(iid, sizeof(iid), "D4_gauge_%02d", idx);
        d4_eval_hankel4(M, iid, "gauge_ejectable", (es != 0) ? -es : -1, 8, 1);
    }
    for (int idx = 0; idx < 20; ++idx) {
        BigRat E, m2;
        br_from_frac_i64(&E, 139 + (idx % 3), 100);
        br_from_frac_i64(&m2, 305 + (idx % 5), 1000);
        hhk_quantum_moments(&mu1, &g1, &E, &m2, 7, ms);
        for (int i = 0; i < 4; ++i)
            for (int j = 0; j < 4; ++j)
                M[i][j] = ms[i + j];
        snprintf(iid, sizeof(iid), "D4_ctrl_%02d", idx);
        d4_eval_hankel4(M, iid, "interior_control", -1, 4, 0);
    }
    for (int idx = 0; idx < 20; ++idx) {
        BigRat E, m2;
        br_from_frac_i64(&E, -2 - (idx % 5), 2);
        br_from_frac_i64(&m2, 1 + (idx % 3), 2);
        hhk_quantum_moments(&mu1, &g1, &E, &m2, 7, ms);
        for (int i = 0; i < 4; ++i)
            for (int j = 0; j < 4; ++j)
                M[i][j] = ms[i + j];
        snprintf(iid, sizeof(iid), "D4_null_%02d", idx);
        d4_eval_hankel4(M, iid, "matched_null", 1, 4, 0);
    }
    for (int idx = 0; idx < 100; ++idx) {
        snprintf(iid, sizeof(iid), "D4_nat_%03d", idx);
        if (idx < 95) {
            BigRat E, m2;
            br_from_frac_i64(&E, 100 + rng_rand_range(rng, 80), 100);
            br_from_frac_i64(&m2, 25 + rng_rand_range(rng, 30), 100);
            hhk_quantum_moments(&mu1, &g1, &E, &m2, 7, ms);
            for (int i = 0; i < 4; ++i)
                for (int j = 0; j < 4; ++j)
                    M[i][j] = ms[i + j];
            d4_eval_hankel4(M, iid, "natural", -1, 4, 0);
        } else {
            int s0 = idx - 95;
            for (int i = 0; i < 4; ++i)
                for (int j = 0; j < 4; ++j)
                    M_base[i][j] = m_harm[s0 + i + j];
            apply_dyadic_congruence(4, M_base, exps_h, M);
            d4_eval_hankel4(M, iid, "natural", -1, 8, 0);
        }
    }
}

/* =========================================================================
 * Domain 5: Exact 2x2 FMA vs No-FMA Determinant Antisymmetry (ad - bc)
 * ========================================================================= */

typedef struct {
    int checked;
    int fma_viol;
    int dekker_viol;
} FmaStats;

static void d5_eval_det2(int64_t a, int64_t b, int64_t c, int64_t d, int p_bits,
                         const char *iid, const char *regime, int try_dekker, FmaStats *st) {
    BigRat u, fa, fb, fc, fd, ad, bc, phi_exact;
    br_pow2(&u, -p_bits);
    br_from_i64(&fa, a); br_from_i64(&fb, b); br_from_i64(&fc, c); br_from_i64(&fd, d);
    br_mul(&fa, &fd, &ad);
    br_mul(&fb, &fc, &bc);
    br_sub(&ad, &bc, &phi_exact);

    BigRat bc_r, nbc_r, phi_fma, ad_r, nad_r, phi_fma_swap, asym;
    f_mul(&fb, &fc, p_bits, &bc_r);
    br_neg(&bc_r, &nbc_r);
    f_fma(&fa, &fd, &nbc_r, p_bits, &phi_fma);

    f_mul(&fa, &fd, p_bits, &ad_r);
    br_neg(&ad_r, &nad_r);
    f_fma(&fc, &fb, &nad_r, p_bits, &phi_fma_swap);
    br_add(&phi_fma, &phi_fma_swap, &asym);
    st->checked++;
    if (asym.num.sign != 0) st->fma_viol++;

    BigRat abs_ad, abs_bc, u2, two_u, coeff_bc, t1, t2, rho;
    br_abs(&ad, &abs_ad); br_abs(&bc, &abs_bc);
    br_mul(&u, &u, &u2);
    br_add(&u, &u, &two_u);
    br_add(&two_u, &u2, &coeff_bc);
    br_mul(&u, &abs_ad, &t1);
    br_mul(&coeff_bc, &abs_bc, &t2);
    br_add(&t1, &t2, &rho);

    BigRat phi_dek, phi_dek_swap, dasym;
    dekker_det2x2(&fa, &fb, &fc, &fd, p_bits, &phi_dek);
    dekker_det2x2(&fc, &fd, &fa, &fb, p_bits, &phi_dek_swap);
    br_add(&phi_dek, &phi_dek_swap, &dasym);
    if (dasym.num.sign != 0) st->dekker_viol++;

    BigRat phi_ap_ej, rho_ej;
    br_zero(&phi_ap_ej); br_zero(&rho_ej);
    if (try_dekker) {
        phi_ap_ej = phi_dek;

        BigRat sum_m, c4, e1, abs_dek, e2;
        br_add(&abs_ad, &abs_bc, &sum_m);
        br_from_i64(&c4, 4);
        br_mul(&u2, &c4, &e1);
        br_mul(&e1, &sum_m, &e1);
        br_abs(&phi_dek, &abs_dek);
        br_mul(&two_u, &abs_dek, &e2);
        br_add(&e1, &e2, &rho_ej);
    }
    push_decision("fma_det2x2", iid, regime, &phi_exact, &phi_fma, &rho,
                  try_dekker, &phi_exact, &phi_ap_ej, &rho_ej);
}

static void build_domain5(DetRng *rng, FmaStats *st) {
    char iid[48];
    st->checked = 0; st->fma_viol = 0; st->dekker_viol = 0;

    d5_eval_det2(16391, 16390, 16394, 16393, 24, "D5_cliff_fp32_hero", "cliff", 1, st);
    d5_eval_det2(268435463, 268435464, 268435465, 268435466, 53, "D5_cliff_fp64_hero", "cliff", 1, st);

    int64_t base32 = INT64_C(1) << 14;
    for (int idx = 0; idx < 24; ++idx) {
        if (idx < 5) {
            int64_t m = base32 + 3 * idx + 1;
            snprintf(iid, sizeof(iid), "D5_cliff_col32_%02d", idx);
            d5_eval_det2(m, m, m + 2, m + 2, 24, iid, "cliff", 1, st);
        } else {
            int64_t k = idx + 1;
            int64_t a = base32 + 2 * k + 1, b = base32 + 2 * k;
            int64_t c = base32 + 2 * k + 4, d = base32 + 2 * k + 3;
            snprintf(iid, sizeof(iid), "D5_cliff_fp32_%02d", idx);
            if ((idx & 1) == 0) d5_eval_det2(a, b, c, d, 24, iid, "cliff", 0, st);
            else                d5_eval_det2(b, a, d, c, 24, iid, "cliff", 0, st);
        }
    }
    int64_t base64 = INT64_C(1) << 28;
    for (int idx = 0; idx < 24; ++idx) {
        if (idx < 5) {
            int64_t m = base64 + 3 * idx + 1;
            snprintf(iid, sizeof(iid), "D5_cliff_col64_%02d", idx);
            d5_eval_det2(m, m, m + 2, m + 2, 53, iid, "cliff", 1, st);
        } else {
            int64_t k = idx + 1;
            int64_t a = base64 + 2 * k + 1, b = base64 + 2 * k + 2;
            int64_t c = base64 + 2 * k + 3, d = base64 + 2 * k + 4;
            snprintf(iid, sizeof(iid), "D5_cliff_fp64_%02d", idx);
            if ((idx & 1) == 0) d5_eval_det2(a, b, c, d, 53, iid, "cliff", 0, st);
            else                d5_eval_det2(b, a, d, c, 53, iid, "cliff", 0, st);
        }
    }
    for (int idx = 0; idx < 15; ++idx) {
        int64_t k = idx + 30;
        snprintf(iid, sizeof(iid), "D5_gauge32_%02d", idx);
        d5_eval_det2(base32 + 2 * k + 1, base32 + 2 * k, base32 + 2 * k + 4, base32 + 2 * k + 3,
                     24, iid, "gauge_ejectable", 1, st);
    }
    for (int idx = 0; idx < 15; ++idx) {
        int64_t k = idx + 30;
        snprintf(iid, sizeof(iid), "D5_gauge64_%02d", idx);
        d5_eval_det2(base64 + 2 * k + 1, base64 + 2 * k + 2, base64 + 2 * k + 3, base64 + 2 * k + 4,
                     53, iid, "gauge_ejectable", 1, st);
    }
    for (int idx = 0; idx < 20; ++idx) {
        snprintf(iid, sizeof(iid), "D5_ctrl_%02d", idx);
        d5_eval_det2(1000 + 13 * idx, 5 + idx, 7 + idx, 1000 + 17 * idx, 53, iid, "interior_control", 0, st);
    }
    for (int idx = 0; idx < 20; ++idx) {
        snprintf(iid, sizeof(iid), "D5_null_%02d", idx);
        d5_eval_det2(5 + idx, 1000 + 13 * idx, 1000 + 17 * idx, 7 + idx, 53, iid, "matched_null", 0, st);
    }
    for (int idx = 0; idx < 100; ++idx) {
        snprintf(iid, sizeof(iid), "D5_nat_%03d", idx);
        if (idx < 95) {
            int64_t a = 500 + rng_rand_range(rng, 4000);
            int64_t d = 500 + rng_rand_range(rng, 4000);
            int64_t b = 1 + rng_rand_range(rng, 200);
            int64_t c = 1 + rng_rand_range(rng, 200);
            d5_eval_det2(a, b, c, d, 24, iid, "natural", 0, st);
        } else {
            int64_t sh = 16 * (idx - 95);
            d5_eval_det2(16391 + sh, 16390 + sh, 16394 + sh, 16393 + sh, 24, iid, "natural", 0, st);
        }
    }
}

/* =========================================================================
 * Transfer 1: Permutation-Invariant NVFP4 Gate Impossibility
 * ========================================================================= */

static int64_t e2m1_fixed_loss_q16(const int64_t v_q[16]) {
    int64_t total = 0;
    for (int i = 0; i < 16; ++i) {
        int64_t at = (v_q[i] < 0) ? -v_q[i] : v_q[i];
        int64_t best = (at - E2M1_QUARTER_LEVELS[0]) * (at - E2M1_QUARTER_LEVELS[0]);
        for (int k = 1; k < 8; ++k) {
            int64_t d = (at - E2M1_QUARTER_LEVELS[k]) * (at - E2M1_QUARTER_LEVELS[k]);
            if (d < best) best = d;
        }
        total += best;
    }
    return total;
}

static void e2m1_amax_loss_exact(const BigRat v[16], BigRat *out) {
    BigRat vh[16], delta;
    quantize_e2m1_block(v, vh, &delta);
    br_zero(out);
    for (int i = 0; i < 16; ++i) {
        BigRat d, d2;
        br_sub(&v[i], &vh[i], &d);
        br_mul(&d, &d, &d2);
        br_add(out, &d2, out);
    }
}

static void t1_fixed_pair(const int64_t v[16], int64_t *l0, int64_t *l1) {
    int64_t v4[16], wv[16];
    for (int i = 0; i < 16; ++i) v4[i] = 4 * v[i];
    fwht16_int(v, wv);
    *l0 = e2m1_fixed_loss_q16(v4);
    *l1 = e2m1_fixed_loss_q16(wv);
}

static void t1_amax_pair(const int64_t v[16], BigRat *l0, BigRat *l1) {
    BigRat vf[16], wf[16];
    for (int i = 0; i < 16; ++i) br_from_i64(&vf[i], v[i]);
    fwht16_rat(vf, wf);
    e2m1_amax_loss_exact(vf, l0);
    e2m1_amax_loss_exact(wf, l1);
}

static int crest_gate_bypass(const int64_t v[16]) {
    int64_t S = 0;
    for (int i = 0; i < 16; ++i) S += v[i];
    int64_t c_ss = 0, c_amax = 0;
    for (int i = 0; i < 16; ++i) {
        int64_t ci = 16 * v[i] - S;
        int64_t aci = (ci < 0) ? -ci : ci;
        if (aci > c_amax) c_amax = aci;
        c_ss += ci * ci;
    }
    return (2 * c_amax * c_amax > c_ss) && (48 * S * S < c_ss);
}

static void sort16(int64_t a[16]) {
    for (int i = 1; i < 16; ++i) {
        int64_t key = a[i];
        int j = i - 1;
        while (j >= 0 && a[j] > key) { a[j + 1] = a[j]; j--; }
        a[j + 1] = key;
    }
}

typedef struct {
    int multiset_ok;
    int64_t fx0, fx1, fy0, fy1, fw0, fw1;
    BigRat ax0, ax1, ay0, ay1, az0, az1, aw0, aw1;
    int n_perms, crest_byp;
    int f_opt_t, f_opt_b, f_opt_tie;
    int a_opt_t, a_opt_b, a_opt_tie;
    int64_t f_reg_t, f_reg_b, f_reg_ld;
    BigRat a_reg_t, a_reg_b, a_reg_rnd, a_reg_ld;
    int sparse_flat, sparse_checked;
} Transfer1Stats;

static void run_transfer1(Transfer1Stats *st) {
    memset(st, 0, sizeof(*st));
    int64_t x[16], y[16], z[16];
    const int64_t w[16] = {-3,-3,5,5,-3,-1,-1,-1,5,5,-1,-3,-1,-1,-1,-1};
    for (int idx = 0; idx < 16; ++idx) {
        int a = (idx >> 3) & 1, b = (idx >> 2) & 1, c = (idx >> 1) & 1, d = idx & 1;
        int64_t s_abc = 1 - 2 * ((a + b * c) & 1);
        int64_t s_d = 1 - 2 * (d & 1);
        x[idx] = 4 * s_abc * ((d == 0) ? 1 : 0) + s_d;
        y[idx] = 2 * (1 - 2 * a) + 2 * (1 - 2 * b) + (1 - 2 * ((a + b) & 1));
        z[idx] = x[idx];
    }
    int64_t tmp = z[1]; z[1] = z[6]; z[6] = tmp;

    int64_t sx[16], sy[16], sz[16], sw[16];
    memcpy(sx, x, sizeof(sx)); memcpy(sy, y, sizeof(sy));
    memcpy(sz, z, sizeof(sz)); memcpy(sw, w, sizeof(sw));
    sort16(sx); sort16(sy); sort16(sz); sort16(sw);
    st->multiset_ok = (memcmp(sx, sy, sizeof(sx)) == 0 &&
                       memcmp(sx, sz, sizeof(sx)) == 0 &&
                       memcmp(sx, sw, sizeof(sx)) == 0) ? 1 : 0;

    t1_fixed_pair(x, &st->fx0, &st->fx1);
    t1_fixed_pair(y, &st->fy0, &st->fy1);
    t1_fixed_pair(w, &st->fw0, &st->fw1);
    t1_amax_pair(x, &st->ax0, &st->ax1);
    t1_amax_pair(y, &st->ay0, &st->ay1);
    t1_amax_pair(z, &st->az0, &st->az1);
    t1_amax_pair(w, &st->aw0, &st->aw1);

    DetRng rng, null_rng;
    rng_init(&rng, UINT64_C(0x123456789ABCDEF1));
    rng_init(&null_rng, UINT64_C(0xCAFEBABE12345679));
    st->n_perms = 200;
    br_zero(&st->a_reg_t); br_zero(&st->a_reg_b);
    br_zero(&st->a_reg_rnd); br_zero(&st->a_reg_ld);

    for (int it = 0; it < st->n_perms; ++it) {
        int64_t v[16];
        memcpy(v, x, sizeof(v));
        for (int k = 15; k > 0; --k) {
            int j = (int)rng_rand_range(&rng, k + 1);
            int64_t swp = v[k]; v[k] = v[j]; v[j] = swp;
        }
        if (crest_gate_bypass(v)) st->crest_byp++;
        int64_t lf0, lf1;
        t1_fixed_pair(v, &lf0, &lf1);
        int64_t l_opt_f = (lf0 < lf1) ? lf0 : lf1;
        if (lf1 < lf0) st->f_opt_t++;
        else if (lf1 > lf0) st->f_opt_b++;
        else st->f_opt_tie++;
        st->f_reg_t += (lf1 - l_opt_f);
        st->f_reg_b += (lf0 - l_opt_f);
        int64_t chosen_f = (lf1 > lf0) ? lf0 : lf1;
        st->f_reg_ld += (chosen_f - l_opt_f);

        BigRat la0, la1, l_opt_a, diff;
        t1_amax_pair(v, &la0, &la1);
        int cmp = br_cmp(&la1, &la0);
        l_opt_a = (cmp < 0) ? la1 : la0;
        if (cmp < 0) st->a_opt_t++;
        else if (cmp > 0) st->a_opt_b++;
        else st->a_opt_tie++;
        br_sub(&la1, &l_opt_a, &diff); br_add(&st->a_reg_t, &diff, &st->a_reg_t);
        br_sub(&la0, &l_opt_a, &diff); br_add(&st->a_reg_b, &diff, &st->a_reg_b);
        BigRat chosen_a = (cmp > 0) ? la0 : la1;
        br_sub(&chosen_a, &l_opt_a, &diff); br_add(&st->a_reg_ld, &diff, &st->a_reg_ld);
        int rnd_byp = (int)(rng_next_u64(&null_rng) & 1u);
        BigRat rch = rnd_byp ? la0 : la1;
        br_sub(&rch, &l_opt_a, &diff); br_add(&st->a_reg_rnd, &diff, &st->a_reg_rnd);
    }

    DetRng sg_rng;
    rng_init(&sg_rng, UINT64_C(0x00C0FFEE55AA3311));
    for (int pos = 0; pos < 16; ++pos) {
        for (int g_idx = 0; g_idx < 16; ++g_idx) {
            uint64_t mask = (g_idx > 0) ? (rng_next_u64(&sg_rng) & 0xFFFFu) : 0u;
            int64_t vec[16] = {0}, wout[16];
            vec[pos] = (((mask >> pos) & 1u) == 0u) ? 4 : -4;
            fwht16_int(vec, wout);
            st->sparse_checked++;
            int ok = 1;
            for (int j = 0; j < 16; ++j) {
                int64_t av = (wout[j] < 0) ? -wout[j] : wout[j];
                if (av != 4) { ok = 0; break; }
            }
            if (ok) st->sparse_flat++;
        }
    }
}

/* =========================================================================
 * Transfer 2: Dyadic Congruence D*M*D + Fraction-Free Integer Bareiss
 * ========================================================================= */

typedef struct {
    int matrices_tested;
    int parity_matches;
    int raw_gt128;
    int eq_gt128;
    int raw_max_bits;
    int eq_max_bits;
} Transfer2Stats;

static void clear_to_int_matrix(int n, BigRat M[4][4], BigInt out[4][4]) {
    BigInt lcm;
    bi_from_u64(&lcm, 1u);
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            BigInt g, q;
            bi_gcd(&lcm, &M[i][j].den, &g);
            bi_divmod_abs(&lcm, &g, &q, NULL);
            bi_mul(&q, &M[i][j].den, &lcm);
        }
    }
    for (int i = 0; i < n; ++i) {
        for (int j = 0; j < n; ++j) {
            BigInt q;
            bi_divmod_abs(&lcm, &M[i][j].den, &q, NULL);
            bi_mul(&M[i][j].num, &q, &out[i][j]);
        }
    }
}

static void det_bareiss_int_pivots(int n, BigInt M_in[4][4], BigInt *det_out, int *max_bits_out) {
    BigInt A[4][4];
    for (int i = 0; i < n; ++i)
        for (int j = 0; j < n; ++j)
            A[i][j] = M_in[i][j];
    BigInt prev;
    bi_from_u64(&prev, 1u);
    int sign = 1;
    int max_bits = 0;
    for (int k = 0; k < n; ++k) {
        int b = bi_bitlen(&A[k][k]);
        if (b > max_bits) max_bits = b;
        if (k == n - 1) break;
        if (A[k][k].sign == 0) {
            int piv = -1;
            for (int r = k + 1; r < n; ++r) {
                if (A[r][k].sign != 0) { piv = r; break; }
            }
            if (piv < 0) {
                bi_zero(det_out);
                *max_bits_out = max_bits;
                return;
            }
            for (int j = 0; j < n; ++j) {
                BigInt tmp = A[k][j]; A[k][j] = A[piv][j]; A[piv][j] = tmp;
            }
            sign = -sign;
        }
        for (int i = k + 1; i < n; ++i) {
            for (int j = k + 1; j < n; ++j) {
                BigInt t1, t2, num, q, rem;
                bi_mul(&A[k][k], &A[i][j], &t1);
                bi_mul(&A[i][k], &A[k][j], &t2);
                bi_sub(&t1, &t2, &num);
                bi_divmod_abs(&num, &prev, &q, &rem);
                if (!bi_is_zero(&rem)) bi_trap("Bareiss divisibility invariant violated");
                if (q.len > 0) q.sign = num.sign * prev.sign;
                int qb = bi_bitlen(&q);
                if (qb > max_bits) max_bits = qb;
                A[i][j] = q;
            }
        }
        prev = A[k][k];
    }
    *det_out = A[n - 1][n - 1];
    if (sign < 0) det_out->sign = -det_out->sign;
    *max_bits_out = max_bits;
}

static void t2_test_matrix(int n, BigRat M[4][4], Transfer2Stats *st) {
    st->matrices_tested++;
    BigRat exact_det, eq_exact_det, Meq[4][4];
    int exps[4];
    det_bareiss_exact(n, M, &exact_det);
    dyadic_scale_exponents(n, M, exps);
    apply_dyadic_congruence(n, M, exps, Meq);
    det_bareiss_exact(n, Meq, &eq_exact_det);

    BigInt raw_i[4][4], eq_i[4][4], raw_det, eq_det;
    int raw_bits = 0, eq_bits = 0;
    clear_to_int_matrix(n, M, raw_i);
    clear_to_int_matrix(n, Meq, eq_i);
    det_bareiss_int_pivots(n, raw_i, &raw_det, &raw_bits);
    det_bareiss_int_pivots(n, eq_i, &eq_det, &eq_bits);

    if (raw_bits > st->raw_max_bits) st->raw_max_bits = raw_bits;
    if (eq_bits > st->eq_max_bits) st->eq_max_bits = eq_bits;
    if (raw_bits > 127) st->raw_gt128++;
    if (eq_bits > 127) st->eq_gt128++;

    int s_ex = br_sign(&exact_det);
    if (raw_det.sign == s_ex && eq_det.sign == s_ex && br_sign(&eq_exact_det) == s_ex) {
        st->parity_matches++;
    }
}

static void run_transfer2(Transfer2Stats *st) {
    memset(st, 0, sizeof(*st));
    BigRat mu1, g0, E1, m2_h, m_harm[24], B[4][4], M[4][4];
    br_from_i64(&mu1, 1); br_from_i64(&g0, 0); br_from_i64(&E1, 1); br_from_frac_i64(&m2_h, 1, 2);
    hhk_quantum_moments(&mu1, &g0, &E1, &m2_h, 16, m_harm);

    const int exps3[4] = {0, 14, 28, 0};
    for (int idx = 0; idx < 30; ++idx) {
        int sgn = ((idx % 3) != 0) ? 1 : -1;
        br_from_i64(&B[0][0], (5 + (idx % 4)) * sgn); br_from_i64(&B[0][1], 1);               br_from_i64(&B[0][2], 1);
        br_from_i64(&B[1][0], 1);                     br_from_i64(&B[1][1], 7 + (idx % 3));   br_from_i64(&B[1][2], 2);
        br_from_i64(&B[2][0], 1);                     br_from_i64(&B[2][1], 2);               br_from_i64(&B[2][2], 9 + (idx % 5));
        apply_dyadic_congruence(3, B, exps3, M);
        t2_test_matrix(3, M, st);
    }
    const int exps4[4] = {0, 9, 18, 27};
    for (int idx = 0; idx < 30; ++idx) {
        int s0 = idx % 5;
        for (int i = 0; i < 4; ++i)
            for (int j = 0; j < 4; ++j)
                B[i][j] = m_harm[s0 + i + j];
        apply_dyadic_congruence(4, B, exps4, M);
        t2_test_matrix(4, M, st);
    }
}

/* =========================================================================
 * External Decision Stream Verifier (`--verify-stream <path>`)
 * ========================================================================= */

static int parse_int_slice(const char *s, size_t len, int *out) {
    if (len == 0 || len > 15) return 0;
    char buf[16];
    memcpy(buf, s, len);
    buf[len] = '\0';
    char *endp = NULL;
    long v = strtol(buf, &endp, 10);
    if (!endp || *endp != '\0') return 0;
    *out = (int)v;
    return 1;
}

static int run_verify_stream(const char *path) {
    FILE *fp = fopen(path, "r");
    if (!fp) {
        fprintf(stderr, "STREAM_OPEN_FAIL: %s\n", path);
        return 1;
    }
    static char line[8192];
    int line_no = 0, count = 0, errors = 0;
    while (fgets(line, (int)sizeof(line), fp) != NULL) {
        line_no++;
        size_t len = strlen(line);
        while (len > 0 && (line[len - 1] == '\n' || line[len - 1] == '\r')) line[--len] = '\0';
        if (len == 0) continue;

        const char *fstart[16];
        size_t flen[16];
        int nf = 0;
        const char *p = line;
        for (;;) {
            if (nf >= 16) { nf++; break; }
            const char *bar = strchr(p, '|');
            if (!bar) {
                fstart[nf] = p;
                flen[nf] = strlen(p);
                nf++;
                break;
            }
            fstart[nf] = p;
            flen[nf] = (size_t)(bar - p);
            nf++;
            p = bar + 1;
        }
        if (nf != 15) {
            fprintf(stderr, "line %d: expected 15 fields, got %d\n", line_no, nf);
            errors++;
            if (errors >= 20) break;
            continue;
        }
        count++;
        char dom[32], iid[48], reg[32];
        size_t dcp = (flen[0] < 31) ? flen[0] : 31;
        size_t icp = (flen[1] < 47) ? flen[1] : 47;
        size_t rcp = (flen[2] < 31) ? flen[2] : 31;
        memcpy(dom, fstart[0], dcp); dom[dcp] = '\0';
        memcpy(iid, fstart[1], icp); iid[icp] = '\0';
        memcpy(reg, fstart[2], rcp); reg[rcp] = '\0';

        BigRat pe, pa, rho, pe_ej, pa_ej, rho_ej;
        int ej_flag = 0, exp_es = 0, exp_fs = 0, exp_tube = 0, exp_cs = 0, exp_ge = 0;
        if (!br_parse(fstart[3], flen[3], &pe) ||
            !br_parse(fstart[4], flen[4], &pa) ||
            !br_parse(fstart[5], flen[5], &rho) ||
            !parse_int_slice(fstart[6], flen[6], &ej_flag) ||
            !br_parse(fstart[7], flen[7], &pe_ej) ||
            !br_parse(fstart[8], flen[8], &pa_ej) ||
            !br_parse(fstart[9], flen[9], &rho_ej) ||
            !parse_int_slice(fstart[10], flen[10], &exp_es) ||
            !parse_int_slice(fstart[11], flen[11], &exp_fs) ||
            !parse_int_slice(fstart[12], flen[12], &exp_tube) ||
            !parse_int_slice(fstart[13], flen[13], &exp_cs) ||
            !parse_int_slice(fstart[14], flen[14], &exp_ge)) {
            fprintf(stderr, "line %d: parse error\n", line_no);
            errors++;
            if (errors >= 20) break;
            continue;
        }
        DecisionOutcome rec;
        if (!certified_sign_decision(dom, iid, reg, &pe, &pa, &rho, ej_flag, &pe_ej, &pa_ej, &rho_ej, &rec)) {
            fprintf(stderr, "line %d (%s): negative envelope\n", line_no, iid);
            errors++;
            if (errors >= 20) break;
            continue;
        }
        if (!rec.envelope_sound) {
            fprintf(stderr, "line %d (%s): ENVELOPE_VIOLATION\n", line_no, iid);
            errors++;
        } else if (rec.silent_flip_guarded) {
            fprintf(stderr, "line %d (%s): SILENT_FLIP_GUARDED\n", line_no, iid);
            errors++;
        } else if (!rec.ejected_sound) {
            fprintf(stderr, "line %d (%s): EJECTED_UNSOUND\n", line_no, iid);
            errors++;
        } else if (!rec.factor2_accepted) {
            fprintf(stderr, "line %d (%s): FACTOR2_VIOLATION\n", line_no, iid);
            errors++;
        } else if (rec.exact_sign != exp_es || rec.fast_sign != exp_fs ||
                   rec.in_tube != exp_tube || rec.certified_sign != exp_cs ||
                   rec.gauge_ejected != exp_ge) {
            fprintf(stderr, "line %d (%s): DECISION_MISMATCH\n", line_no, iid);
            errors++;
        }
        if (errors >= 20) break;
    }
    fclose(fp);
    if (count == 0) {
        fprintf(stderr, "empty decision stream\n");
        return 1;
    }
    if (errors > 0) return 1;
    printf("STREAM_VERIFY_PASS=1\n");
    return 0;
}

/* =========================================================================
 * Main Entry: Full 5-Domain Suite + Factor-of-2 + Transfers 1 & 2
 * ========================================================================= */

int main(int argc, char **argv) {
    init_perms4();

    if (argc == 3 && strcmp(argv[1], "--verify-stream") == 0) {
        return run_verify_stream(argv[2]);
    }
    if (argc > 2 || (argc == 2 && strcmp(argv[1], "--verify") != 0)) {
        fprintf(stderr, "usage: %s [--verify | --verify-stream PATH]\n", argv[0]);
        return 2;
    }

    DetRng rng;
    rng_init(&rng, UINT64_C(0x57494C4B494E534F));
    FmaStats fma_st;
    RECORD_COUNT = 0;

    build_domain1(&rng);
    build_domain2(&rng);
    build_domain3(&rng);
    build_domain4(&rng);
    build_domain5(&rng, &fma_st);

    const char *dom_names[5] = {
        "qi_coupler", "ac_schur_orbit", "quant_logit_margin", "quantum_hankel", "fma_det2x2"
    };
    typedef struct {
        int total, cliff_total, cliff_ung, cliff_grd;
        int gauge_cand, gauge_ej;
        int ctrl_total, ctrl_flips, ctrl_esc;
        int nat_total, nat_esc, nat_ung, nat_grd, nat_rnd_null;
        int out_total, out_flips, ung_all, grd_all, env_viol, ej_unsound, f2_viol;
    } DomAgg;
    DomAgg dagg[5];
    memset(dagg, 0, sizeof(dagg));

    DetRng null_rng;
    rng_init(&null_rng, UINT64_C(0x4E554C4C52414E44));

    int tot_out = 0, tot_out_flips = 0, tot_ung = 0, tot_grd = 0;
    int tot_cliff = 0, tot_cliff_ung = 0, tot_cliff_grd = 0;
    int tot_gauge = 0, tot_gauge_ej = 0;
    int tot_ctrl = 0, tot_ctrl_f = 0, tot_ctrl_e = 0;
    int tot_nat = 0, tot_nat_esc = 0, tot_nat_ung = 0, tot_nat_grd = 0, tot_nat_rnd = 0;
    int tot_env_viol = 0, tot_ej_unsound = 0, tot_f2_viol = 0;

    for (int di = 0; di < 5; ++di) {
        int nat_idx[100];
        int nat_n = 0;
        for (int i = 0; i < RECORD_COUNT; ++i) {
            const DecisionOutcome *r = &ALL_RECORDS[i];
            if (strcmp(r->domain, dom_names[di]) != 0) continue;
            dagg[di].total++;
            if (r->silent_flip_unguarded) dagg[di].ung_all++;
            if (r->silent_flip_guarded) dagg[di].grd_all++;
            if (!r->in_tube) {
                dagg[di].out_total++;
                if (r->silent_flip_unguarded) dagg[di].out_flips++;
            }
            if (!r->envelope_sound) dagg[di].env_viol++;
            if (!r->ejected_sound) dagg[di].ej_unsound++;
            if (!r->factor2_accepted) dagg[di].f2_viol++;

            if (strcmp(r->regime, "cliff") == 0) {
                dagg[di].cliff_total++;
                if (r->silent_flip_unguarded) dagg[di].cliff_ung++;
                if (r->silent_flip_guarded) dagg[di].cliff_grd++;
            } else if (strcmp(r->regime, "gauge_ejectable") == 0) {
                dagg[di].gauge_cand++;
                if (r->gauge_ejected) dagg[di].gauge_ej++;
            } else if (strcmp(r->regime, "interior_control") == 0 ||
                       strcmp(r->regime, "matched_null") == 0) {
                dagg[di].ctrl_total++;
                if (r->silent_flip_unguarded) dagg[di].ctrl_flips++;
                if (r->in_tube) dagg[di].ctrl_esc++;
            } else if (strcmp(r->regime, "natural") == 0) {
                nat_idx[nat_n++] = i;
                dagg[di].nat_total++;
                if (r->in_tube) dagg[di].nat_esc++;
                if (r->silent_flip_unguarded) dagg[di].nat_ung++;
                if (r->silent_flip_guarded) dagg[di].nat_grd++;
            }
        }
        int perm[100];
        for (int k = 0; k < nat_n; ++k) perm[k] = k;
        for (int k = nat_n - 1; k > 0; --k) {
            int j = (int)rng_rand_range(&null_rng, k + 1);
            int sw = perm[k]; perm[k] = perm[j]; perm[j] = sw;
        }
        int in_esc[100] = {0};
        for (int k = 0; k < dagg[di].nat_esc; ++k) in_esc[perm[k]] = 1;
        for (int k = 0; k < nat_n; ++k) {
            if (!in_esc[k] && ALL_RECORDS[nat_idx[k]].silent_flip_unguarded) {
                dagg[di].nat_rnd_null++;
            }
        }
        tot_out += dagg[di].out_total; tot_out_flips += dagg[di].out_flips;
        tot_ung += dagg[di].ung_all;   tot_grd += dagg[di].grd_all;
        tot_cliff += dagg[di].cliff_total; tot_cliff_ung += dagg[di].cliff_ung; tot_cliff_grd += dagg[di].cliff_grd;
        tot_gauge += dagg[di].gauge_cand;  tot_gauge_ej += dagg[di].gauge_ej;
        tot_ctrl += dagg[di].ctrl_total;   tot_ctrl_f += dagg[di].ctrl_flips;   tot_ctrl_e += dagg[di].ctrl_esc;
        tot_nat += dagg[di].nat_total;     tot_nat_esc += dagg[di].nat_esc;
        tot_nat_ung += dagg[di].nat_ung;   tot_nat_grd += dagg[di].nat_grd;
        tot_nat_rnd += dagg[di].nat_rnd_null;
        tot_env_viol += dagg[di].env_viol; tot_ej_unsound += dagg[di].ej_unsound;
        tot_f2_viol += dagg[di].f2_viol;
    }

    /* Canonical SHA-256 verdict stream */
    Sha256Ctx sha;
    sha256_init(&sha);
    for (int i = 0; i < RECORD_COUNT; ++i) {
        const DecisionOutcome *r = &ALL_RECORDS[i];
        char line[256];
        int n = snprintf(line, sizeof(line),
            "%s|%s|%s|%d|%d|%d|%d|%d|%d|%d|%d|%d|%d\n",
            r->domain, r->instance_id, r->regime,
            r->exact_sign, r->fast_sign, r->in_tube, r->certified_sign,
            r->envelope_sound, r->silent_flip_unguarded, r->silent_flip_guarded,
            r->gauge_ejected, r->ejected_sound, r->factor2_accepted);
        sha256_update(&sha, (const uint8_t *)line, (size_t)n);
    }
    char sha_hex[65];
    sha256_final_hex(&sha, sha_hex);

    /* Factor-of-2 Sharp Witness */
    BigRat rho_f2, phi_2rho, phi_ext, eps_p, phi_abv, phi_abv_w, dummy;
    br_zero(&dummy);
    br_pow2(&rho_f2, -40);
    br_add(&rho_f2, &rho_f2, &phi_2rho);
    br_sub(&phi_2rho, &rho_f2, &phi_ext);
    br_pow2(&eps_p, -90);
    br_add(&phi_2rho, &eps_p, &phi_abv);
    br_sub(&phi_abv, &rho_f2, &phi_abv_w);
    DecisionOutcome f2_bnd, f2_abv;
    certified_sign_decision("theorem_witness", "factor2_sharp_boundary", "cliff",
                            &phi_2rho, &phi_ext, &rho_f2, 0, &dummy, &dummy, &dummy, &f2_bnd);
    certified_sign_decision("theorem_witness", "factor2_strictly_above", "interior_control",
                            &phi_abv, &phi_abv_w, &rho_f2, 0, &dummy, &dummy, &dummy, &f2_abv);

    Transfer1Stats t1;
    run_transfer1(&t1);
    Transfer2Stats t2;
    run_transfer2(&t2);

    /* Fail-closed invariant verification */
    int inv_fail = 0;
    if (RECORD_COUNT != 1100 || tot_out_flips != 0 || tot_grd != 0 ||
        tot_env_viol != 0 || tot_ej_unsound != 0 || tot_f2_viol != 0 ||
        tot_ctrl_f != 0 || tot_ctrl_e != 0 ||
        tot_nat_esc * 10 >= tot_nat || tot_nat_grd != 0 ||
        tot_nat_ung <= 0 || tot_nat_rnd <= 0 ||
        tot_cliff_ung * 100 < tot_cliff * 30 ||
        tot_gauge_ej != tot_gauge ||
        fma_st.fma_viol <= 0 || fma_st.dekker_viol != 0 ||
        !f2_bnd.in_tube || !f2_bnd.envelope_sound || f2_abv.in_tube ||
        !f2_abv.factor2_accepted || !f2_abv.envelope_sound ||
        !t1.multiset_ok || t1.f_reg_ld != 0 || t1.a_reg_ld.num.sign != 0 ||
        t1.sparse_flat != t1.sparse_checked ||
        t2.parity_matches != t2.matrices_tested ||
        t2.raw_gt128 <= 0 || t2.eq_gt128 != 0) {
        inv_fail = 1;
    }
    if (inv_fail) {
        fprintf(stderr, "C11_INVARIANT_FAILURE\n");
        return 1;
    }

    char ax0[64], ax1[64], ay0[64], ay1[64], az0[64], az1[64], aw0[64], aw1[64];
    char art[128], arb[128], arr[128], arl[128];
    br_to_str(&t1.ax0, ax0, sizeof(ax0)); br_to_str(&t1.ax1, ax1, sizeof(ax1));
    br_to_str(&t1.ay0, ay0, sizeof(ay0)); br_to_str(&t1.ay1, ay1, sizeof(ay1));
    br_to_str(&t1.az0, az0, sizeof(az0)); br_to_str(&t1.az1, az1, sizeof(az1));
    br_to_str(&t1.aw0, aw0, sizeof(aw0)); br_to_str(&t1.aw1, aw1, sizeof(aw1));
    br_to_str(&t1.a_reg_t, art, sizeof(art));
    br_to_str(&t1.a_reg_b, arb, sizeof(arb));
    br_to_str(&t1.a_reg_rnd, arr, sizeof(arr));
    br_to_str(&t1.a_reg_ld, arl, sizeof(arl));

    printf("UNIVERSAL_WILKINSON_TUBE_UNIFICATION_V1\n");
    printf("TOTAL=%d OUTSIDE_TUBE=%d OUTSIDE_FLIPS=%d UNGUARDED_FLIPS=%d GUARDED_FLIPS=%d\n",
           RECORD_COUNT, tot_out, tot_out_flips, tot_ung, tot_grd);
    printf("CLIFF=%d/%d->%d GAUGE_EJECTED=%d/%d CONTROLS=%d/%d/%d\n",
           tot_cliff_ung, tot_cliff, tot_cliff_grd, tot_gauge_ej, tot_gauge,
           tot_ctrl_f, tot_ctrl_e, tot_ctrl);
    printf("NATURAL_ESC=%d/%d NAT_FLIPS=%d->%d NAT_RND_NULL_FLIPS=%d ENV_VIOL=%d F2_VIOL=%d\n",
           tot_nat_esc, tot_nat, tot_nat_ung, tot_nat_grd, tot_nat_rnd, tot_env_viol, tot_f2_viol);
    for (int di = 0; di < 5; ++di) {
        printf("DOM %s n=%d cliff=%d/%d->%d gauge=%d/%d ctrl=%d/%d/%d "
               "nat_esc=%d/%d nat_flip=%d->%d rnd_null=%d out_flip=%d\n",
               dom_names[di], dagg[di].total,
               dagg[di].cliff_ung, dagg[di].cliff_total, dagg[di].cliff_grd,
               dagg[di].gauge_ej, dagg[di].gauge_cand,
               dagg[di].ctrl_flips, dagg[di].ctrl_esc, dagg[di].ctrl_total,
               dagg[di].nat_esc, dagg[di].nat_total,
               dagg[di].nat_ung, dagg[di].nat_grd,
               dagg[di].nat_rnd_null, dagg[di].out_flips);
    }
    printf("FMA_ANTISYM checked=%d fma_viol=%d dekker_viol=%d\n",
           fma_st.checked, fma_st.fma_viol, fma_st.dekker_viol);
    printf("FACTOR2_WITNESS boundary_in_tube=%d above_in_tube=%d sound=%d\n",
           f2_bnd.in_tube, f2_abv.in_tube,
           (f2_bnd.envelope_sound && f2_abv.envelope_sound) ? 1 : 0);
    printf("TRANSFER1 multiset=%d fx=%" PRId64 ":%" PRId64 " fy=%" PRId64 ":%" PRId64
           " fw=%" PRId64 ":%" PRId64 " ax=%s:%s ay=%s:%s az=%s:%s aw=%s:%s\n",
           t1.multiset_ok, t1.fx0, t1.fx1, t1.fy0, t1.fy1, t1.fw0, t1.fw1,
           ax0, ax1, ay0, ay1, az0, az1, aw0, aw1);
    printf("TRANSFER1_PERMS n=%d crest_byp=%d f_opt=%d/%d/%d a_opt=%d/%d/%d "
           "f_reg=%" PRId64 ",%" PRId64 ",%" PRId64 " a_reg=%s,%s,%s,%s sparse=%d/%d\n",
           t1.n_perms, t1.crest_byp,
           t1.f_opt_t, t1.f_opt_b, t1.f_opt_tie,
           t1.a_opt_t, t1.a_opt_b, t1.a_opt_tie,
           t1.f_reg_t, t1.f_reg_b, t1.f_reg_ld,
           art, arb, arr, arl, t1.sparse_flat, t1.sparse_checked);
    printf("TRANSFER2 n=%d parity=%d raw_gt128=%d eq_gt128=%d raw_max_bits=%d eq_max_bits=%d\n",
           t2.matrices_tested, t2.parity_matches, t2.raw_gt128, t2.eq_gt128,
           t2.raw_max_bits, t2.eq_max_bits);
    printf("VERDICT_STREAM_SHA256=%s\n", sha_hex);
    return 0;
}
