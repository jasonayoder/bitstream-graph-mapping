// host_test.c - compile stream_parse.h on the PC and exercise it.
//   ./host_test parse  < lines      -> "OK n=.. hz=.. ones=.. hex=<re-encoded>" or "INVALID <err>"
//   ./host_test check  file.bin ... -> "ACCEPT file" / "REJECT file <reason>"
//   ./host_test patch  base.bin patch.bin "<P line>" out.bin -> "PATCH OK" / "PATCH REJECT <reason>"  (version 4)
//   ./host_test bench  base.bin seed bytes out.bin  -> one iteration of the R bench's BRAM change ("BENCH OK crc=..")
//   ./host_test pline  < lines  -> "OK n=.. base=.. crc=.." / "INVALID <err>" for P lines, R lines likewise
// The bgm tests (tests/slow/test_firmware_patch.py) compare these with bgm.chip.bram.
#include "stream_parse.h"
#include "patch.h"

static uint32_t read_file(const char *path, uint8_t *buf, uint32_t cap) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    uint32_t n = (uint32_t)fread(buf, 1, cap, f);
    fclose(f);
    return n;
}

static int write_file(const char *path, const uint8_t *buf, uint32_t n) {
    FILE *f = fopen(path, "wb");
    if (!f) return 0;
    fwrite(buf, 1, n, f);
    fclose(f);
    return 1;
}

int main(int argc, char **argv) {
    if (argc >= 2 && !strcmp(argv[1], "parse")) {
        static char line[STREAM_HDR_MAX + 64];
        static char hex[STREAM_MAX_N / 4 + 8];
        static StreamCfg c;
        while (fgets(line, sizeof(line), stdin)) {
            size_t n = strlen(line);
            while (n && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = 0;
            if (stream_parse(line, &c)) {
                uint32_t ones = 0;
                for (uint32_t i = 0; i < c.n; i++) ones += (c.words[i / 32] >> (i % 32)) & 1u;
                stream_hex(c.words, c.n, hex);
                printf("OK n=%u hz=%u ones=%u hex=%s outs=", c.n, c.hz, ones, hex);
                for (uint32_t j = 0; j < c.nouts; j++) printf("%s%u:%u", j ? "," : "", c.outs[j], c.gpio[j]);
                printf("\n");
            } else {
                printf("INVALID %s\n", c.err);
            }
        }
        return 0;
    }
    if (argc >= 3 && !strcmp(argv[1], "check")) {
        static uint8_t buf[200000];
        for (int i = 2; i < argc; i++) {
            FILE *f = fopen(argv[i], "rb");
            if (!f) { printf("ERROR %s\n", argv[i]); continue; }
            size_t n = fread(buf, 1, sizeof(buf), f);
            fclose(f);
            const char *bad = interlock_check(buf, (uint32_t)n);
            if (bad) printf("REJECT %s %s\n", argv[i], bad); else printf("ACCEPT %s\n", argv[i]);
        }
        return 0;
    }
    static uint8_t base[200000], out[BL_SIZE], pbuf[PATCH_MAX + 16];
    crc_tabs_init();
    if (argc == 6 && !strcmp(argv[1], "patch")) {             // the firmware's patch path, step by step
        PatchCfg pc;
        if (!patch_parse(argv[4], &pc)) { printf("PATCH REJECT params %s\n", pc.err); return 0; }
        uint32_t nb = read_file(argv[2], base, sizeof(base)), np = read_file(argv[3], pbuf, sizeof(pbuf));
        if (nb != BL_SIZE || interlock_check(base, nb)) { printf("PATCH REJECT no base\n"); return 0; }
        if (np != pc.n) { printf("PATCH REJECT length\n"); return 0; }
        if (crc32_of(base, BL_SIZE) != pc.base_crc) { printf("PATCH REJECT base\n"); return 0; }
        const char *why = patch_apply(base, pbuf, np, out);
        if (why) { printf("PATCH REJECT %s\n", why); return 0; }
        if (crc32_of(out, BL_SIZE) != pc.crc) { printf("PATCH REJECT crc\n"); return 0; }
        const char *bad = interlock_check(out, BL_SIZE);
        if (bad) { printf("PATCH REJECT interlock %s\n", bad); return 0; }
        write_file(argv[5], out, BL_SIZE);
        printf("PATCH OK\n");
        return 0;
    }
    if (argc == 6 && !strcmp(argv[1], "bench")) {             // one iteration of the on-board BRAM change
        uint32_t nb = read_file(argv[2], base, sizeof(base));
        if (nb != BL_SIZE || !bram_structure_ok(base)) { printf("BENCH REJECT structure\n"); return 0; }
        uint32_t seed = (uint32_t)strtoul(argv[3], 0, 10), nbytes = (uint32_t)strtoul(argv[4], 0, 10);
        uint16_t pre = crc16_prefix(base);
        memcpy(out, base, BL_SIZE);
        bram_randomize(out, nbytes, &seed);
        crc16_fix_from(out, pre);
        write_file(argv[5], out, BL_SIZE);
        printf("BENCH OK crc=%02x%02x\n", out[BL_CRC_HI], out[BL_CRC_HI + 1]);
        return 0;
    }
    if (argc >= 2 && !strcmp(argv[1], "pline")) {             // P and R line parsers
        static char line[256];
        while (fgets(line, sizeof(line), stdin)) {
            size_t n = strlen(line);
            while (n && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = 0;
            if (line[0] == 'R') {
                BenchCfg b;
                if (bench_parse(line, &b)) printf("OK k=%u seed=%u bytes=%u\n", b.k, b.seed, b.bytes);
                else printf("INVALID %s\n", b.err);
            } else {
                PatchCfg p;
                if (patch_parse(line, &p)) printf("OK n=%u base=%08x crc=%08x\n", p.n, p.base_crc, p.crc);
                else printf("INVALID %s\n", p.err);
            }
        }
        return 0;
    }
    fprintf(stderr, "usage: host_test parse|check|patch|bench|pline ...\n");
    return 2;
}
