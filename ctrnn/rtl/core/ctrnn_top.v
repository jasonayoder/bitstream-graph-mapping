// ctrnn_top: the CTRNN core behind a serial read-out and a serial loader, on the pins the stream firmware uses.
//
// Read-out (dout, sync): after each neuron update, its new state (32 bits) then its new output (16 bits) leave on
// dout, least significant bit first, 48 clock cycles; sync is high during the first bit. Neurons come in order
// 0..N-1, step after step, starting with step 1 (the first update).
//
// Loader (din): idle is 0. A frame is a 1 followed by 26 bits, least significant first:
//     op (2 bits), address (8 bits), data (16 bits)
//     op 0: write data to parameter memory P[address]      op 1: write data to state memory S[address]
//     op 2: configuration: N = data[3:0], rate scale - 16 = data[7:4], read-out interval exponent d = data[11:8]
//           (only steps 1, 1 + 2^d, 1 + 2*2^d, ... are sent), run = data[15]; restarts at neuron 0
// To load a network: send op 2 with run = 0, keep din 0 for 128 cycles (the neuron in progress and its read-out
// finish), send the P and S words (ctrnn_fp/image.py gives them), send op 2 with run = 1.
//
// Why: every bit the network computes can be compared with the fixed-point model, in simulation and on a board,
// and one bitstream serves any network. params.vh (tools/build_net.py) holds the network in the bitstream.
`include "params.vh"
module ctrnn_top (input clk, input din, output dout, output sync);
    wire        ready, nvalid;
    wire [31:0] ny;
    wire [15:0] no;
    wire [3:0]  nidx;
    reg  [47:0] sh = 0;
    reg  [5:0]  cnt = 0;                       // read-out bits still to send
    reg  [3:0]  dec = `CTRNN_DEC;              // read-out interval exponent
    reg  [15:0] stepc = 0;                     // steps since the configuration
    wire        first = nvalid & (nidx == 0);
    wire        hit = ((stepc & ((16'd1 << dec) - 16'd1)) == 0);
    reg         emit = 0;                      // the step in progress is sent

    reg  [25:0] rx = 0;                        // loader shift register
    reg  [4:0]  rcnt = 0;                      // loader bits still to receive
    reg         rdone = 0;                     // a frame is complete in rx
    wire [1:0]  op = rx[1:0];
    always @(posedge clk) begin
        rdone <= 0;
        if (rcnt != 0) begin
            rx <= {din, rx[25:1]};
            rcnt <= rcnt - 1;
            rdone <= (rcnt == 1);
        end else if (din) rcnt <= 5'd26;
    end

    wire cfg = rdone & (op == 2);
    ctrnn_core #(.N(`CTRNN_N), .KS(`CTRNN_KS), .TB(`CTRNN_TB)) core (
        .clk(clk), .go(ready & ~nvalid & (cnt == 0)), .ready(ready), .nvalid(nvalid), .ny(ny), .no(no), .nidx(nidx),
        .ld_pwe(rdone & (op == 0)), .ld_swe(rdone & (op == 1)), .cfg_we(cfg),
        .ld_addr(rx[9:2]), .ld_data(rx[25:10])
    );
    always @(posedge clk) begin
        if (nvalid & (first ? hit : emit)) begin sh <= {no, ny}; cnt <= 6'd48; end
        else if (cnt != 0) begin sh <= {1'b0, sh[47:1]}; cnt <= cnt - 1; end
        if (first) begin emit <= hit; stepc <= stepc + 1; end
        if (cfg) begin dec <= rx[21:18]; stepc <= 0; end
    end
    assign dout = sh[0] & (cnt != 0);
    assign sync = (cnt == 6'd48);
endmodule
