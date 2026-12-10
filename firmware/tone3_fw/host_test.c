// host_test.c - compile tone_parse.h on the PC and exercise it (stage 0f).
//   ./host_test parse   < lines      -> one result per input line: "OK nseg=.. fa=.. ..." or "INVALID <err>"
//   ./host_test check  file.bin ...  -> "ACCEPT file" / "REJECT file <reason>"
#include "tone_parse.h"

int main(int argc, char **argv) {
    if (argc >= 2 && !strcmp(argv[1], "parse")) {
        static char line[4000];
        while (fgets(line, sizeof(line), stdin)) {
            size_t n = strlen(line);
            while (n && (line[n - 1] == '\n' || line[n - 1] == '\r')) line[--n] = 0;
            ToneCfg c;
            if (tone_parse(line, &c)) {
                uint64_t tot = 0;
                for (int i = 0; i < c.nseg; i++) tot += c.us[i];
                printf("OK nseg=%u clk=%d div=%u fa=%u fb=%u settle=%u report=%d tonesrc=%d vdec=%u total=%llu first=%c%u\n",
                       c.nseg, c.clk, c.div, c.fa, c.fb, c.settle_us, c.report, c.tonesrc, c.vdec, (unsigned long long)tot,
                       c.tone[0], c.us[0]);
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
            const char *r = interlock_check(buf, (uint32_t)n);
            if (r) printf("REJECT %s %s\n", argv[i], r); else printf("ACCEPT %s\n", argv[i]);
        }
        return 0;
    }
    fprintf(stderr, "usage\n");
    return 2;
}
