// stream_parse.h - pure C (no Pico SDK): "S ..." header parsing/validation + the bitstream interlock.
// Compiled into the stream firmware AND into a host test program (host_test.c in this folder).
//
// Header (docs/17):  S hz=<cycle rate> n=<cycles> bits=<hex>
//   bits: input bit for cycle i = (hexdigit[i / 4] >> (i % 4)) & 1   (LSB-first nibbles), ceil(n/4) digits.
//   Limits: hz in {125000, 250000, 500000, 1000000}; 1 <= n <= STREAM_MAX_N.
// Output (firmware): out bit i = pin 27 sampled after rising edge i, same hex convention.
// multi-output mode (added as stream2, milestone M7): optional  outs=<FPGA pin>[,<pin>...]  samples up to 9 FPGA outputs per cycle (pins 27, 18, 19, 20,
//   21, 23, 25, 9, 11 = RP2350 GPIOs 20, 27, 23, 22, 26, 25, 30, 28, 29; never 26 or 35). Absent = pin 27 only.
#pragma once
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include "interlock.h"

#define STREAM_MAX_N 16384u
#define STREAM_HDR_MAX (STREAM_MAX_N / 4 + 128)

#define STREAM_MAX_OUTS 9
static const uint8_t SP_PINS[STREAM_MAX_OUTS] = {27, 18, 19, 20, 21, 23, 25, 9, 11};
static const uint8_t SP_GPIO[STREAM_MAX_OUTS] = {20, 27, 23, 22, 26, 25, 30, 28, 29};

typedef struct {
    int present;
    int valid;
    char err[64];
    uint32_t hz, n;
    uint32_t words[STREAM_MAX_N / 32];      // input bits, bit i -> words[i / 32] bit (i % 32)
    uint32_t nouts;                         // 0 = legacy single output (pin 27)
    uint8_t outs[STREAM_MAX_OUTS];          // FPGA pin numbers, in header order
    uint8_t gpio[STREAM_MAX_OUTS];          // their RP2350 GPIOs
} StreamCfg;

// "27,18,9" -> c->outs/gpio/nouts. Returns 0 on any unknown, forbidden or repeated pin.
static int sp_outs(StreamCfg *c, const char *v, size_t vl) {
    size_t i = 0;
    c->nouts = 0;
    while (i < vl) {
        uint32_t pin = 0;
        size_t d = 0;
        while (i < vl && v[i] >= '0' && v[i] <= '9' && d < 3) { pin = pin * 10 + (uint32_t)(v[i] - '0'); i++; d++; }
        if (d == 0 || (i < vl && v[i] != ',')) return 0;
        if (i < vl) { i++; if (i == vl) return 0; }          // no trailing comma
        int k = -1;
        for (int j = 0; j < STREAM_MAX_OUTS; j++) if (SP_PINS[j] == pin) k = j;
        if (k < 0 || c->nouts >= STREAM_MAX_OUTS) return 0;
        for (uint32_t j = 0; j < c->nouts; j++) if (c->outs[j] == pin) return 0;
        c->outs[c->nouts] = (uint8_t)pin;
        c->gpio[c->nouts] = SP_GPIO[k];
        c->nouts++;
    }
    return c->nouts > 0;
}

static int sp_fail(StreamCfg *c, const char *msg, const char *tok) {
    c->valid = 0;
    snprintf(c->err, sizeof(c->err), "%s%s%.24s", msg, tok ? ": " : "", tok ? tok : "");
    return 0;
}
static int sp_uint(const char *s, uint32_t *out) {
    if (!*s) return 0;
    uint64_t v = 0;
    for (; *s; s++) {
        if (*s < '0' || *s > '9') return 0;
        v = v * 10 + (uint64_t)(*s - '0');
        if (v > 0xFFFFFFFFull) return 0;
    }
    *out = (uint32_t)v;
    return 1;
}
static int sp_hexval(char ch) {
    if (ch >= '0' && ch <= '9') return ch - '0';
    if (ch >= 'a' && ch <= 'f') return ch - 'a' + 10;
    if (ch >= 'A' && ch <= 'F') return ch - 'A' + 10;
    return -1;
}
// Parse a NUL-terminated header line (without '\n'), in place (the line is not modified). Returns 1 if valid.
static int stream_parse(const char *line, StreamCfg *c) {
    memset(c, 0, sizeof(*c));
    c->present = 1;
    if (line[0] != 'S' || line[1] != ' ') return sp_fail(c, "not an S line", 0);
    const char *p = line + 2;
    int have_hz = 0, have_n = 0, have_bits = 0;
    const char *bits = 0;
    size_t bits_len = 0;
    while (*p) {
        while (*p == ' ') p++;
        if (!*p) break;
        const char *tok = p;
        while (*p && *p != ' ') p++;
        size_t tl = (size_t)(p - tok);
        const char *eq = (const char *)memchr(tok, '=', tl);
        if (!eq) return sp_fail(c, "bad token", 0);
        size_t kl = (size_t)(eq - tok);
        const char *v = eq + 1;
        size_t vl = tl - kl - 1;
        char vb[16];
        if (kl == 2 && !strncmp(tok, "hz", 2)) {
            if (vl == 0 || vl >= sizeof(vb)) return sp_fail(c, "hz", 0);
            memcpy(vb, v, vl); vb[vl] = 0;
            uint32_t u;
            if (!sp_uint(vb, &u) || (u != 125000 && u != 250000 && u != 500000 && u != 1000000)) return sp_fail(c, "hz", vb);
            c->hz = u; have_hz = 1;
        } else if (kl == 1 && tok[0] == 'n') {
            if (vl == 0 || vl >= sizeof(vb)) return sp_fail(c, "n", 0);
            memcpy(vb, v, vl); vb[vl] = 0;
            uint32_t u;
            if (!sp_uint(vb, &u) || u < 1 || u > STREAM_MAX_N) return sp_fail(c, "n", vb);
            c->n = u; have_n = 1;
        } else if (kl == 4 && !strncmp(tok, "outs", 4)) {
            if (!sp_outs(c, v, vl)) return sp_fail(c, "outs", 0);
        } else if (kl == 4 && !strncmp(tok, "bits", 4)) {
            bits = v; bits_len = vl; have_bits = 1;
        } else {
            return sp_fail(c, "unknown key", 0);
        }
    }
    if (!have_hz || !have_n || !have_bits) return sp_fail(c, "missing hz/n/bits", 0);
    if (bits_len != (c->n + 3) / 4) return sp_fail(c, "bits length", 0);
    for (uint32_t i = 0; i < c->n; i++) {
        int h = sp_hexval(bits[i / 4]);
        if (h < 0) return sp_fail(c, "bits hex", 0);
        if ((h >> (i % 4)) & 1) c->words[i / 32] |= 1u << (i % 32);
    }
    for (uint32_t i = c->n; i < 4 * (uint32_t)bits_len; i++) {          // padding bits must be 0
        int h = sp_hexval(bits[i / 4]);
        if (h < 0 || ((h >> (i % 4)) & 1)) return sp_fail(c, "bits padding", 0);
    }
    c->valid = 1;
    return 1;
}
// Encode n bits (words, bit i -> words[i/32] bit i%32) as LSB-first hex into out (>= n/4+2 bytes).
static void stream_hex(const uint32_t *words, uint32_t n, char *out) {
    static const char hx[] = "0123456789abcdef";
    uint32_t nd = (n + 3) / 4;
    for (uint32_t d = 0; d < nd; d++) {
        uint32_t v = 0;
        for (uint32_t b = 0; b < 4; b++) {
            uint32_t i = 4 * d + b;
            if (i < n && ((words[i / 32] >> (i % 32)) & 1)) v |= 1u << b;
        }
        out[d] = hx[v];
    }
    out[nd] = 0;
}

// Interlock (identical to tone_parse.h): size, header prefix, and the output-enable bits of FPGA pins
// 26 and 35 must be 0. Returns 0 if OK, else a reason string.
static const char *interlock_check(const uint8_t *bs, uint32_t size) {
    if (size != IL_SIZE) return "size";
    for (uint32_t i = 0; i < IL_HDR_LEN; i++)
        if (bs[i] != IL_HDR[i]) return "header";
    for (uint32_t k = 0; k < IL_NBITS; k++)
        if ((bs[IL_BITS[k][0]] >> IL_BITS[k][1]) & 1) return IL_NAMES[k];
    return 0;
}
