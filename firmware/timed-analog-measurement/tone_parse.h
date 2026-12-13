// tone_parse.h - pure C (no Pico SDK): "T ..." header parsing/validation and the bitstream interlock.
// Compiled into the tone firmware AND into a host test program (host_test.c in this folder), so the exact
// same code is tested on the PC against real headers and bitstreams before it ever runs on a board.
//
// Header (plan docs/09, section 5):
//   T clk=<0|1> div=<1..1000> fa=<Hz> fb=<Hz> settle_us=<us> report=<edges|high|tone_edges|adc> [tonesrc=<pwm|gpout|none>] [vdec=<1..100000>] seq=A<us>,B<us>,...
// tone2: tonesrc=none never drives GPIO 24 (no stimulus); every segment also reports the ADC1 variance (mean |delta|).
// Limits: tones 10 Hz .. 200 kHz; <= 256 segments; every segment >= 10 periods of its tone and longer
// than settle_us; total <= 30 s. Anything else -> invalid (the firmware then drives nothing).
#pragma once
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include "interlock.h"

#define TONE_MAX_SEG 256
#define TONE_MIN_HZ 10u
#define TONE_MAX_HZ 200000u
#define TONE_MAX_TOTAL_US 30000000ull
#define TONE_MIN_PERIODS 10ull

enum { REP_EDGES = 0, REP_HIGH = 1, REP_TONE_EDGES = 2, REP_ADC = 3 };

typedef struct {
    int present;            // a T line was received for the next bitstream
    int valid;
    char err[64];
    int clk;
    uint32_t div, fa, fb, settle_us;
    int report;
    int tonesrc;            // 0 = PWM on clk_sys (default; locked to the sampler), 1 = GPOUT2 on clk_usb (dithered),
                            // 2 = none (tone2: GPIO 24 never driven: input-free experiments, e.g. variance maximisation)
    uint32_t vdec;          // tone2: ADC1 variance decimation (ADC1 runs at 250 kS/s; 25 -> 10 kS/s, iCEFARM VarMax rate)
    uint16_t nseg;
    char tone[TONE_MAX_SEG];
    uint32_t us[TONE_MAX_SEG];
} ToneCfg;

static int tp_fail(ToneCfg *c, const char *msg, const char *tok) {
    c->valid = 0;
    snprintf(c->err, sizeof(c->err), "%s%s%.24s", msg, tok ? ": " : "", tok ? tok : "");
    return 0;
}

static int tp_uint(const char *s, uint32_t *out) {          // strict decimal, no sign, fits 32 bits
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

// Parse a NUL-terminated header line (without '\n'). Returns 1 if valid.
static int tone_parse(const char *line, ToneCfg *c) {
    memset(c, 0, sizeof(*c));
    c->present = 1;
    c->clk = -1; c->div = 0; c->report = -1; c->vdec = 25;
    int have_fa = 0, have_fb = 0, have_seq = 0, have_settle = 0;
    if (line[0] != 'T' || (line[1] != ' ' && line[1] != 0)) return tp_fail(c, "not a T line", 0);
    char buf[3000];
    if (strlen(line) >= sizeof(buf)) return tp_fail(c, "line too long", 0);
    strcpy(buf, line + 1);
    char *save = 0;
    for (char *tok = strtok_r(buf, " ", &save); tok; tok = strtok_r(0, " ", &save)) {
        char *eq = strchr(tok, '=');
        if (!eq) return tp_fail(c, "bad token", tok);
        *eq = 0;
        const char *k = tok, *v = eq + 1;
        uint32_t u;
        if (!strcmp(k, "clk")) {
            if (!tp_uint(v, &u) || u > 1) return tp_fail(c, "clk", v);
            c->clk = (int)u;
        } else if (!strcmp(k, "div")) {
            if (!tp_uint(v, &u) || u < 1 || u > 1000) return tp_fail(c, "div", v);
            c->div = u;
        } else if (!strcmp(k, "fa") || !strcmp(k, "fb")) {
            if (!tp_uint(v, &u) || u < TONE_MIN_HZ || u > TONE_MAX_HZ) return tp_fail(c, k, v);
            if (k[1] == 'a') { c->fa = u; have_fa = 1; } else { c->fb = u; have_fb = 1; }
        } else if (!strcmp(k, "settle_us")) {
            if (!tp_uint(v, &u)) return tp_fail(c, "settle_us", v);
            c->settle_us = u; have_settle = 1;
        } else if (!strcmp(k, "report")) {
            if (!strcmp(v, "edges")) c->report = REP_EDGES;
            else if (!strcmp(v, "high")) c->report = REP_HIGH;
            else if (!strcmp(v, "tone_edges")) c->report = REP_TONE_EDGES;
            else if (!strcmp(v, "adc")) c->report = REP_ADC;        // sum of per-segment ADC3 (RC) means, 0.1 mV
            else return tp_fail(c, "report", v);
        } else if (!strcmp(k, "vdec")) {
            if (!tp_uint(v, &u) || u < 1 || u > 100000) return tp_fail(c, "vdec", v);
            c->vdec = u;
        } else if (!strcmp(k, "tonesrc")) {
            if (!strcmp(v, "pwm")) c->tonesrc = 0;
            else if (!strcmp(v, "gpout")) c->tonesrc = 1;
            else if (!strcmp(v, "none")) c->tonesrc = 2;
            else return tp_fail(c, "tonesrc", v);
        } else if (!strcmp(k, "seq")) {
            char sbuf[3000];
            strcpy(sbuf, v);
            char *s2 = 0;
            for (char *seg = strtok_r(sbuf, ",", &s2); seg; seg = strtok_r(0, ",", &s2)) {
                if (c->nseg >= TONE_MAX_SEG) return tp_fail(c, "too many segments", 0);
                if ((seg[0] != 'A' && seg[0] != 'B') || !tp_uint(seg + 1, &u) || u == 0)
                    return tp_fail(c, "segment", seg);
                c->tone[c->nseg] = seg[0];
                c->us[c->nseg] = u;
                c->nseg++;
            }
            have_seq = 1;
        } else {
            return tp_fail(c, "unknown key", k);
        }
    }
    if (c->clk < 0 || !c->div || !have_fa || !have_fb || !have_seq || !have_settle || c->report < 0)
        return tp_fail(c, "missing key", 0);
    if (c->nseg == 0) return tp_fail(c, "no segments", 0);
    if (c->tonesrc == 1 && (c->fa < 750 || c->fb < 750))     // GPOUT divider <= 65536 from 48 MHz
        return tp_fail(c, "tonesrc=gpout needs tones >= 750 Hz", 0);
    if (c->tonesrc == 1 && (c->fa > 50000 || c->fb > 50000)) // switch detection polls GPIO 24
        return tp_fail(c, "tonesrc=gpout needs tones <= 50 kHz", 0);
    uint64_t total = 0;
    for (int i = 0; i < c->nseg; i++) {
        uint64_t f = c->tone[i] == 'A' ? c->fa : c->fb;
        if (c->tonesrc != 2 && (uint64_t)c->us[i] * f < TONE_MIN_PERIODS * 1000000ull) return tp_fail(c, "segment < 10 periods", 0);
        if (c->us[i] <= c->settle_us) return tp_fail(c, "segment <= settle_us", 0);
        total += c->us[i];
    }
    if (total > TONE_MAX_TOTAL_US) return tp_fail(c, "total > 30 s", 0);
    c->valid = 1;
    return 1;
}

// Firmware interlock (safety rule S3): NULL if the 104,090-byte bitstream is safe, else the reason.
static const char *interlock_check(const uint8_t *b, uint32_t len) {
    if (len != IL_SIZE) return "size";
    for (uint32_t i = 0; i < IL_HDR_LEN; i++)
        if (b[i] != IL_HDR[i]) return "header";
    for (uint32_t k = 0; k < IL_NBITS; k++)
        if ((b[IL_BITS[k][0]] >> IL_BITS[k][1]) & 1u) return IL_NAMES[k];
    return 0;
}
