// host_test.c - compile stream_parse.h on the PC and exercise it.
//   ./host_test parse  < lines      -> "OK n=.. hz=.. ones=.. hex=<re-encoded>" or "INVALID <err>"
//   ./host_test check  file.bin ... -> "ACCEPT file" / "REJECT file <reason>"
#include "stream_parse.h"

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
    fprintf(stderr, "usage: host_test parse|check ...\n");
    return 2;
}
