// beer_run: run Randall Beer's CTRNN class (Evolutionary Agents v1.2, CTRNN.cpp) and print the trajectory.
// This driver is ours; the CTRNN class is Beer's, compiled unchanged from ctrnn/refs/beer/EvolutionaryAgents.
//
//   beer_run NET.ns DT STEPS euler|rk4 Y0_1 ... Y0_N
//
// NET.ns is Beer's CTRNN file format (size, time constants, biases, gains, weights[from][to]).
// Output: one line per step, step 0 = initial condition:  step  y_1..y_N  o_1..o_N   (%.17g, round-trip exact)
#include "CTRNN.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>

int main(int argc, char *argv[])
{
    if (argc < 5) {
        fprintf(stderr, "usage: %s NET.ns DT STEPS euler|rk4 Y0_1 ... Y0_N\n", argv[0]);
        return 2;
    }
    ifstream ifs(argv[1]);
    if (!ifs) { fprintf(stderr, "cannot open %s\n", argv[1]); return 2; }
    CTRNN c;
    ifs >> c;
    const int n = c.CircuitSize();
    const double dt = atof(argv[2]);
    const long steps = atol(argv[3]);
    const bool rk4 = strcmp(argv[4], "rk4") == 0;
    if (!rk4 && strcmp(argv[4], "euler") != 0) { fprintf(stderr, "method must be euler or rk4\n"); return 2; }
    if (argc != 5 + n) { fprintf(stderr, "need %d initial states, got %d\n", n, argc - 5); return 2; }
    for (int i = 1; i <= n; i++) c.SetNeuronState(i, atof(argv[4 + i]));
    for (long s = 0; s <= steps; s++) {
        if (s > 0) { if (rk4) c.RK4Step(dt); else c.EulerStep(dt); }
        printf("%ld", s);
        for (int i = 1; i <= n; i++) printf(" %.17g", c.NeuronState(i));
        for (int i = 1; i <= n; i++) printf(" %.17g", c.NeuronOutput(i));
        printf("\n");
    }
    return 0;
}
