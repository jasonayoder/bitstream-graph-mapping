// patch.h - pure C (no Pico SDK): patches and on-board block-RAM changes of a bitstream (WORKLOG item 15).
// THE SOURCE is firmware/common/patch.h; each firmware family holds a copy made by common/gen_patch_files.py (never
// edit a copy). Used by clocked-digital-stream v4 (patches + bench) and timed-analog-measurement v5 (patches).
// Compiled into the firmware AND into host_test.c, whose output the bgm tests compare with bgm.chip.bram (Python).
//
// Why: sending the whole 104,090-byte bitstream costs 175 ms of USB per evaluation. The board keeps a BASE (the last
// full bitstream that passed the interlock); the PC then sends only a PATCH, or the RP2350 changes block-RAM (BRAM)
// contents itself, and the FPGA is reprogrammed (about 24 ms).
//
//  Patch line:  P n=<patch bytes> base=<crc32 of the base, 8 hex> crc=<crc32 of the result, 8 hex>
//  Patch body:  records  offset (3 bytes, big-endian), length (2 bytes, big-endian), the new bytes
//  The result must have the expected CRC-32, else it is refused: the board then holds exactly the bytes the PC
//  verified (S3 + safety mask or S4); the firmware interlock (S3) runs on the result before loading, as always.
//
//  Bench line:  R k=<iterations> seed=<n> bytes=<BRAM bytes changed per iteration, 0..15360>
//  The RP2350 alone: per iteration, new random values for the first <bytes> BRAM data bytes of a copy of the base,
//  the bitstream checksum (CRC-16-CCITT) recomputed, interlock, FPGA programming (and the stream, if an S line came
//  first). Only BRAM data bytes and the 2 checksum bytes ever change, and only after bram_structure_ok() confirmed
//  that the base has the expected BRAM section (bram_layout.h, from src/bgm/data/bram_layout.json).
#pragma once
#include <stdint.h>
#include <string.h>
#include "bram_layout.h"

#define PATCH_MAX 49152u

// ---------------------------------------------------------------- checksums
static uint16_t crc16_tab[256];
static uint32_t crc32_tab[256];
static int crc_tabs_ready = 0;

static void crc_tabs_init(void) {
    if (crc_tabs_ready) return;
    for (uint32_t b = 0; b < 256; b++) {
        uint32_t c = b << 8;                              // CRC-16-CCITT, MSB first (icepack's bitstream checksum)
        for (int k = 0; k < 8; k++) c = (c & 0x8000) ? ((c << 1) ^ 0x1021) : (c << 1);
        crc16_tab[b] = (uint16_t)c;
        uint32_t d = b;                                   // CRC-32 (zlib), reflected
        for (int k = 0; k < 8; k++) d = (d & 1) ? ((d >> 1) ^ 0xEDB88320u) : (d >> 1);
        crc32_tab[b] = d;
    }
    crc_tabs_ready = 1;
}

static uint16_t crc16_update(uint16_t crc, const uint8_t *p, uint32_t n) {
    for (uint32_t i = 0; i < n; i++) crc = (uint16_t)((crc << 8) ^ crc16_tab[((crc >> 8) ^ p[i]) & 0xFF]);
    return crc;
}

static uint32_t crc32_of(const uint8_t *p, uint32_t n) {
    uint32_t c = 0xFFFFFFFFu;
    for (uint32_t i = 0; i < n; i++) c = (c >> 8) ^ crc32_tab[(c ^ p[i]) & 0xFF];
    return c ^ 0xFFFFFFFFu;
}

// ---------------------------------------------------------------- the BRAM section
// 1 if bs has the expected command bytes before, between and after the BRAM data runs (so those offsets are BRAM data).
static int bram_structure_ok(const uint8_t *bs) {
    uint32_t k = 0;
    for (uint32_t c = 0; c < BL_NCMDS; c++) {
        if (memcmp(bs + BL_CMDS[c][0], BL_CMD_BYTES + k, BL_CMDS[c][1])) return 0;
        k += BL_CMDS[c][1];
    }
    return 1;
}

// The checksum state just before the first BRAM byte (computed once per base; BRAM changes never touch the prefix).
static uint16_t crc16_prefix(const uint8_t *bs) {
    return crc16_update(0xFFFF, bs + BL_CRC_START, BL_RUNS[0][0] - BL_CRC_START);
}

// Recompute the checksum from the cached prefix state and store it (big-endian) at BL_CRC_HI.
static void crc16_fix_from(uint8_t *bs, uint16_t prefix) {
    uint16_t c = crc16_update(prefix, bs + BL_RUNS[0][0], BL_CRC_HI - BL_RUNS[0][0]);
    bs[BL_CRC_HI] = (uint8_t)(c >> 8);
    bs[BL_CRC_HI + 1] = (uint8_t)c;
}

// xorshift32: the bench's random BRAM values (any nonzero seed).
static uint32_t xs_next(uint32_t *s) {
    uint32_t x = *s ? *s : 1u;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    return *s = x;
}

// Overwrite the first `nbytes` BRAM data bytes (in run order) with random values. Touches BRAM data only.
static void bram_randomize(uint8_t *bs, uint32_t nbytes, uint32_t *seed) {
    for (uint32_t r = 0; r < BL_NRUNS && nbytes; r++) {
        uint32_t n = BL_RUNS[r][1] < nbytes ? BL_RUNS[r][1] : nbytes;
        uint8_t *p = bs + BL_RUNS[r][0];
        for (uint32_t i = 0; i < n; i++) p[i] = (uint8_t)xs_next(seed);
        nbytes -= n;
    }
}

// ---------------------------------------------------------------- patches
typedef struct {
    uint32_t n, base_crc, crc;
    int valid;
    char err[48];
} PatchCfg;

static int pc_hex32(const char *v, size_t vl, uint32_t *out) {
    if (vl != 8) return 0;
    uint32_t x = 0;
    for (size_t i = 0; i < vl; i++) {
        char ch = v[i];
        int h = (ch >= '0' && ch <= '9') ? ch - '0' : (ch >= 'a' && ch <= 'f') ? ch - 'a' + 10 : -1;
        if (h < 0) return 0;
        x = (x << 4) | (uint32_t)h;
    }
    *out = x;
    return 1;
}

static int pc_dec(const char *v, size_t vl, uint32_t *out) {
    if (vl == 0 || vl > 9) return 0;
    uint32_t x = 0;
    for (size_t i = 0; i < vl; i++) {
        if (v[i] < '0' || v[i] > '9') return 0;
        x = x * 10 + (uint32_t)(v[i] - '0');
    }
    *out = x;
    return 1;
}

// Parse "P n=.. base=.. crc=.." (no '\n'). Returns 1 if valid.
static int patch_parse(const char *line, PatchCfg *c) {
    memset(c, 0, sizeof(*c));
    if (line[0] != 'P' || line[1] != ' ') { strcpy(c->err, "not a P line"); return 0; }
    int have = 0;
    const char *p = line + 2;
    while (*p) {
        while (*p == ' ') p++;
        if (!*p) break;
        const char *tok = p;
        while (*p && *p != ' ') p++;
        const char *eq = (const char *)memchr(tok, '=', (size_t)(p - tok));
        if (!eq) { strcpy(c->err, "bad token"); return 0; }
        size_t kl = (size_t)(eq - tok), vl = (size_t)(p - eq - 1);
        if (kl == 1 && tok[0] == 'n' && pc_dec(eq + 1, vl, &c->n)) have |= 1;
        else if (kl == 4 && !strncmp(tok, "base", 4) && pc_hex32(eq + 1, vl, &c->base_crc)) have |= 2;
        else if (kl == 3 && !strncmp(tok, "crc", 3) && pc_hex32(eq + 1, vl, &c->crc)) have |= 4;
        else { strcpy(c->err, "bad key or value"); return 0; }
    }
    if (have != 7) { strcpy(c->err, "missing n/base/crc"); return 0; }
    if (c->n < 6 || c->n > PATCH_MAX) { strcpy(c->err, "n out of range"); return 0; }
    c->valid = 1;
    return 1;
}

// out = base with the patch records applied. Returns 0 if OK, else a reason (out is then unusable).
static const char *patch_apply(const uint8_t *base, const uint8_t *patch, uint32_t n, uint8_t *out) {
    memcpy(out, base, BL_SIZE);
    uint32_t k = 0;
    while (k < n) {
        if (k + 5 > n) return "truncated";
        uint32_t off = ((uint32_t)patch[k] << 16) | ((uint32_t)patch[k + 1] << 8) | patch[k + 2];
        uint32_t len = ((uint32_t)patch[k + 3] << 8) | patch[k + 4];
        k += 5;
        if (len == 0 || k + len > n || off + len > BL_SIZE) return "range";
        memcpy(out + off, patch + k, len);
        k += len;
    }
    return 0;
}

// ---------------------------------------------------------------- bench line
typedef struct {
    uint32_t k, seed, bytes;
    int valid;
    char err[48];
} BenchCfg;

static int bench_parse(const char *line, BenchCfg *c) {
    memset(c, 0, sizeof(*c));
    if (line[0] != 'R' || line[1] != ' ') { strcpy(c->err, "not an R line"); return 0; }
    int have = 0;
    const char *p = line + 2;
    while (*p) {
        while (*p == ' ') p++;
        if (!*p) break;
        const char *tok = p;
        while (*p && *p != ' ') p++;
        const char *eq = (const char *)memchr(tok, '=', (size_t)(p - tok));
        if (!eq) { strcpy(c->err, "bad token"); return 0; }
        size_t kl = (size_t)(eq - tok), vl = (size_t)(p - eq - 1);
        if (kl == 1 && tok[0] == 'k' && pc_dec(eq + 1, vl, &c->k)) have |= 1;
        else if (kl == 4 && !strncmp(tok, "seed", 4) && pc_dec(eq + 1, vl, &c->seed)) have |= 2;
        else if (kl == 5 && !strncmp(tok, "bytes", 5) && pc_dec(eq + 1, vl, &c->bytes)) have |= 4;
        else { strcpy(c->err, "bad key or value"); return 0; }
    }
    if (have != 7) { strcpy(c->err, "missing k/seed/bytes"); return 0; }
    if (c->k < 1 || c->k > 2000 || c->bytes > BL_BRAM_BYTES) { strcpy(c->err, "k or bytes out of range"); return 0; }
    c->valid = 1;
    return 1;
}
