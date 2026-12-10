// Software twin of the stream2 firmware for one design (CXXRTL): zero start, then per cycle t the input bit t is
// applied while the clock is low, the clock rises, and the outputs are sampled after the edge.
//   stream_tb BITS        BITS = string of 0/1, one input bit per cycle
// Output: two lines of 0/1, dout then sync, one character per cycle.
// Built per design by tools/sim_stream.sh, which defines TOP (the CXXRTL class) and includes the generated model.
#include <cstdio>
#include <cstring>
#include <string>

int main(int argc, char **argv)
{
    if (argc != 2) { fprintf(stderr, "usage: %s BITS\n", argv[0]); return 2; }
    cxxrtl_design::TOP top;
    std::string dout, sync;
    top.p_clk.set<bool>(false);
    top.p_din.set<bool>(false);
    top.step();
    for (const char *b = argv[1]; *b; b++) {
        top.p_din.set<bool>(*b == '1');
        top.p_clk.set<bool>(false);
        top.step();
        top.p_clk.set<bool>(true);
        top.step();
        top.step();     // settle: CXXRTL computes outputs before it commits the edge, so evaluate once more
        dout += top.p_dout.get<bool>() ? '1' : '0';
        sync += top.p_sync.get<bool>() ? '1' : '0';
    }
    printf("%s\n%s\n", dout.c_str(), sync.c_str());
    return 0;
}
