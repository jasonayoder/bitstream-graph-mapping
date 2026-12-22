// ctrnn_core: one time-multiplexed CTRNN datapath, bit for bit equal to ctrnn_fp/fixed.py (default formats).
//
// What it is: a small state machine around ONE 16 x 16 multiplier (a DSP block) and four block RAMs. Each time `go`
// is high while the core is `ready`, it updates one neuron: the weighted sum of the old outputs, the Euler update of
// the state, and the new output through the sigmoid table. After the last neuron the old/new output banks swap, so
// every neuron of a step sees the outputs of the previous step (Beer's EulerStep order).
//
// Why it matters: this is the circuit the compiler configures. All network parameters are memory contents
// (tools/build_net.py writes them), so changing weights, biases or time constants never changes the logic.
//
// Memories (256 x 16 each, loaded from hex files = block RAM initial contents):
//   P parameters : weight from j to i at i*N + j;  bias of i at N*N + i;  rate k_i = dt/tau_i at N*N + N + i
//   S state      : y_i low word at i, high word at 16 + i;  outputs at 32 + i and 48 + i (old/new banks alternate)
//   T, D sigmoid : T[idx] = (sigma - 1/2) * 2^17 at idx/16;  D[idx] = T[idx+1] - T[idx]
// Formats: weights/biases Q5.11 signed, outputs 12 fraction bits unsigned, state Q12.20 signed 32 bits,
//          rate k unsigned 16 bits with scale 2^-KS. Limits of this first version: N <= 14, no external inputs.
//
// Run-time loading: the number of neurons and the rate scale are registers, and the P and S memories have a load
// port. So ONE bitstream runs any network of up to 14 neurons: halt (run = 0), wait until `ready`, write the P and S
// words, write the configuration (cfg_we with N, KS, run = 1). Writing the configuration restarts at neuron 0.
module ctrnn_core #(
    parameter N = 2,                 // number of neurons at start (the network in the bitstream)
    parameter KS = 22,               // its rate scale: k = word * 2^-KS (16..31)
    parameter TB = 8,                // sigmoid table size: 2^TB entries over [0, 16) (8, 9 or 10)
    parameter P_HEX = "p.hex", parameter S_HEX = "s.hex", parameter T_HEX = "t.hex", parameter D_HEX = "d.hex"
) (
    input             clk,
    input             go,            // start the next neuron (sampled while ready and running)
    input             ld_pwe,        // load port: write ld_data to P[ld_addr]
    input             ld_swe,        //            write ld_data to S[ld_addr] (only while halted and ready)
    input      [7:0]  ld_addr,
    input      [15:0] ld_data,
    input             cfg_we,        // set N = ld_data[3:0], KS - 16 = ld_data[7:4], run = ld_data[15]; restart at neuron 0
    output            ready,         // waiting for go
    output reg        nvalid,        // one-cycle pulse: ny/no/nidx hold the neuron just updated
    output reg [31:0] ny,            // its new state
    output reg [15:0] no,            // its new output
    output reg [3:0]  nidx
);
    reg [3:0] nreg = N;
    reg [3:0] ks = KS - 16;          // rate scale minus 16
    reg       run = 1;
    wire [7:0] TH_BASE = nreg * nreg, K_BASE = TH_BASE + nreg;
    localparam [4:0] W = 0, M0 = 1, Y0 = 4, Y1 = 5, Y2 = 6, Y3 = 7, E0 = 8, E1 = 9, E2 = 10,
                     E3 = 11, E4 = 12, E5 = 13, E6 = 14, G0 = 15, G1 = 16, G2 = 17;

    reg [15:0] pmem [0:255];
    reg [15:0] smem [0:255];
    reg [15:0] tmem [0:(1 << TB) - 1];
    reg [15:0] dmem [0:(1 << TB) - 1];
    initial begin
        $readmemh(P_HEX, pmem); $readmemh(S_HEX, smem); $readmemh(T_HEX, tmem); $readmemh(D_HEX, dmem);
    end

    reg [4:0]  st = W;
    reg [3:0]  i = 0;
    reg [4:0]  j = 0;                // position in the pipelined sum: 0 .. N+1
    reg        phase = 0;            // 0: old outputs at 32, new at 48; 1: swapped
    reg [7:0]  wp = 0;               // weight pointer, runs through P during a step
    reg signed [31:0] acc = 0;       // weighted sum, 23 fraction bits, wraps like the model
    reg signed [31:0] y = 0;
    reg [15:0] ylo = 0;
    reg signed [32:0] diff = 0;      // net - y
    reg signed [51:0] eacc = 0;      // k * diff, built from three partial products
    reg signed [15:0] th = 0;
    reg        neg = 0;
    reg [32:0] m = 0;                // |y + bias| in state format
    reg [15:0] treg = 0;
    reg signed [15:0] a = 0;         // multiplier operand A (signed)
    reg [15:0] b = 0;                // multiplier operand B (unsigned)

    // The one multiplier: signed A times unsigned B, 32-bit two's-complement product.
    wire [31:0] prod_u;
    wire signed [31:0] prod = prod_u;
    SB_MAC16 #(
        .TOPOUTPUT_SELECT(2'b11), .BOTOUTPUT_SELECT(2'b11), .A_SIGNED(1'b1), .B_SIGNED(1'b0)
    ) mul (
        .CLK(clk), .CE(1'b1), .A(a), .B(b), .C(16'b0), .D(16'b0),
        .AHOLD(1'b0), .BHOLD(1'b0), .CHOLD(1'b0), .DHOLD(1'b0),
        .IRSTTOP(1'b0), .IRSTBOT(1'b0), .ORSTTOP(1'b0), .ORSTBOT(1'b0),
        .OLOADTOP(1'b0), .OLOADBOT(1'b0), .ADDSUBTOP(1'b0), .ADDSUBBOT(1'b0),
        .OHOLDTOP(1'b0), .OHOLDBOT(1'b0), .CI(1'b0), .ACCUMCI(1'b0), .SIGNEXTIN(1'b0),
        .O(prod_u)
    );

    wire [7:0] obase = phase ? 8'd48 : 8'd32;
    wire [7:0] nbase = phase ? 8'd32 : 8'd48;

    // memory addresses and the state write, chosen by the state
    reg [7:0]  paddr, saddr, swaddr;
    reg [15:0] swdata;
    reg        swe;
    // (eacc + half) >> KS, computed as ((eacc >> (KS-1)) + 1) >> 1 with KS-1 = 15 + ks: no variable constant
    wire signed [36:0] esh = $signed(eacc[51:15]) >>> ks;
    wire signed [36:0] ernd = (esh + 37'sd1) >>> 1;
    wire signed [37:0] ysum = y + ernd;
    wire signed [31:0] ysat = (ysum > 38'sd2147483647) ? 32'sh7fffffff :
                              (ysum < -38'sd2147483648) ? 32'sh80000000 : ysum[31:0];
    wire signed [32:0] xs = y + (th <<< 9);
    wire [16:0] h  = (|m[32:24]) ? 17'd65535 : {1'b0, treg} + prod_u[24:8];
    wire [TB-1:0] tidx = m[23:24-TB];
    wire [7:0] tfrac = m[23-TB:16-TB];
    wire [16:0] hr = (h + 17'd16) >> 5;
    wire [15:0] onew = neg ? 16'd2048 - hr[15:0] : 16'd2048 + hr[15:0];
    always @* begin
        paddr = wp; saddr = obase + j[3:0]; swe = 0; swaddr = i; swdata = y[15:0];
        case (st)
            Y0: saddr = i;
            Y1: saddr = 8'd16 + i;
            Y2: paddr = K_BASE + i;
            E4: paddr = TH_BASE + i;
            E5: begin swe = 1; swaddr = i;           swdata = y[15:0];  end
            E6: begin swe = 1; swaddr = 8'd16 + i;   swdata = y[31:16]; end
            G2: begin swe = 1; swaddr = nbase + i;   swdata = onew;     end
            default: ;
        endcase
    end
    reg [15:0] pq, sq, tq, dq;
    always @(posedge clk) begin
        pq <= pmem[paddr];
        sq <= smem[saddr];
        if (swe) smem[swaddr] <= swdata;
        else if (ld_swe) smem[ld_addr] <= ld_data;
        if (ld_pwe) pmem[ld_addr] <= ld_data;
        tq <= tmem[tidx];
        dq <= dmem[tidx];
    end

    assign ready = (st == W);
    always @(posedge clk) begin
        nvalid <= 0;
        case (st)
            W:  if (go & run) begin acc <= 0; j <= 0; if (i == 0) wp <= 0; st <= M0; end
            // weighted sum, pipelined: in cycle j the address of term j goes out, the operands of term j-1 are
            // registered and the product of term j-2 is added. N + 2 cycles for N terms.
            M0: begin
                a <= pq; b <= sq;
                if (j >= 2) acc <= acc + prod;
                if (j < nreg) wp <= wp + 1;
                j <= j + 1;
                if (j == nreg + 1) st <= Y0;
            end
            // fetch the state and the rate
            Y0: st <= Y1;
            Y1: begin ylo <= sq; st <= Y2; end
            Y2: begin y <= {sq, ylo}; st <= Y3; end
            Y3: begin b <= pq; diff <= (acc >>> 3) - y; st <= E0; end
            // Euler update: k * diff from 15-bit slices of diff (each fits the signed operand), plus half an LSB
            E0: begin a <= {1'b0, diff[14:0]}; st <= E1; end
            E1: begin eacc <= prod; a <= {1'b0, diff[29:15]}; st <= E2; end
            E2: begin eacc <= eacc + (prod <<< 15); a <= {{13{diff[32]}}, diff[32:30]}; st <= E3; end
            E3: begin eacc <= eacc + (prod <<< 30); st <= E4; end
            E4: begin y <= ysat; st <= E5; end
            E5: begin th <= pq; st <= E6; end
            // sigmoid of y + bias: mirror, table, interpolate
            E6: begin neg <= xs[32]; m <= xs[32] ? -xs : xs; st <= G0; end
            G0: st <= G1;
            G1: begin a <= dq; b <= {8'b0, tfrac}; treg <= tq; st <= G2; end
            G2: begin
                ny <= y; no <= onew; nidx <= i; nvalid <= 1;
                if (i == nreg - 1) begin i <= 0; phase <= ~phase; end else i <= i + 1;
                st <= W;
            end
            default: st <= W;
        endcase
        if (cfg_we) begin nreg <= ld_data[3:0]; ks <= ld_data[7:4]; run <= ld_data[15]; i <= 0; phase <= 0; end
    end
endmodule
