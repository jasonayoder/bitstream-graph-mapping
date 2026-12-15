// Software twin of the clocked-digital-stream firmware for the BRAM loader (CXXRTL, yosys' iCE40 cell models):
// zero start, then per cycle t the input bit t is applied while the clock is low, the clock rises, and dout is sampled
// after the edge — what the firmware does with pins 26, 35 and 27 (adapted from ctrnn/sim/stream_tb.cc, one output).
//   stream_tb BITS        BITS = string of 0/1, one input bit per cycle   ->  one line of 0/1, dout per cycle
// Built by build.sh sim, which defines TOP and includes the generated model.
#include <cstdio>
#include <string>

int main(int argc, char **argv)
{
    if (argc != 2) { fprintf(stderr, "usage: %s BITS\n", argv[0]); return 2; }
    cxxrtl_design::TOP top;
    std::string dout;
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
    }
    printf("%s\n", dout.c_str());
    return 0;
}
