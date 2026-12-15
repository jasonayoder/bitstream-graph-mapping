// bram_loader - writes and reads the FPGA's block RAMs while the design runs, over the board's existing stream pins
// (WORKLOG item 15, measurement M3: "run-time BRAM writes").
//
// Why this design: the lab's ice40_memory_controller does run-time writes over a UART at 115,200 baud on extra pins
// (9, 11, 23) that the RP2350 would have to drive, which would need new interlock entries and new firmware. This
// loader uses only the pins every bgm design already has: the clock on pin 35 and data in on pin 26 (both driven by the
// RP2350, both input-only here) and data out on pin 27. So it runs on the existing clocked-digital-stream firmware
// (one input bit per clock cycle, pin 27 sampled after every cycle), passes the safety checks S3 and S4 like any bgm
// design, and its speed is set only by the stream's clock rate.
//
// Protocol (all bits sampled on the rising clock edge, most significant bit first):
//   write frame: 1 (start), 1 (write), block[4:0], addr[7:0], data[15:0]      = 31 cycles; the next frame may follow
//   read frame:  1 (start), 0 (read),  block[4:0], addr[7:0], then 0s while the word comes back on dout (see frames.py
//                for the exact cycles; the simulation fixes the latency)
// Idle: din = 0. block 0..NB-1 selects one of the 256 x 16-bit block RAMs; dout is 0 except while a word is returned.
module bram_loader #(parameter NB = 30) (input clk, input din, output dout);
    localparam IDLE = 3'd0, HDR = 3'd1, WDATA = 3'd2, RWAIT1 = 3'd3, RWAIT2 = 3'd4, ROUT = 3'd5;
    reg [2:0]  state = IDLE;
    reg [3:0]  cnt = 0;
    reg [13:0] hdr = 0;                    // {write, block[4:0], addr[7:0]}
    reg [15:0] wsh = 0;                    // incoming data word
    reg [15:0] osh = 0;                    // outgoing data word
    reg        we_r = 0;
    reg [4:0]  wblk = 0, rblk = 0;
    reg [7:0]  waddr = 0, raddr = 0;
    reg [15:0] wdata = 0;
    wire [15:0] rdata [0:NB-1];

    always @(posedge clk) begin
        we_r <= 1'b0;
        case (state)
            IDLE: if (din) begin state <= HDR; cnt <= 0; end
            HDR: begin
                hdr <= {hdr[12:0], din};
                cnt <= cnt + 1;
                if (cnt == 13) begin
                    cnt <= 0;
                    if (hdr[12]) begin                       // write bit (first header bit, now at position 13)
                        state <= WDATA;
                        wblk <= hdr[11:7];
                        waddr <= {hdr[6:0], din};
                    end else begin
                        state <= RWAIT1;
                        rblk <= hdr[11:7];
                        raddr <= {hdr[6:0], din};
                    end
                end
            end
            WDATA: begin
                wsh <= {wsh[14:0], din};
                cnt <= cnt + 1;
                if (cnt == 15) begin
                    wdata <= {wsh[14:0], din};
                    we_r <= (wblk < NB);
                    state <= IDLE;
                end
            end
            RWAIT1: state <= RWAIT2;                         // the block RAM registers raddr at this edge
            RWAIT2: begin osh <= (rblk < NB) ? rdata[rblk] : 16'h0000; state <= ROUT; cnt <= 0; end
            ROUT: begin
                osh <= {osh[14:0], 1'b0};
                cnt <= cnt + 1;
                if (cnt == 15) state <= IDLE;
            end
            default: state <= IDLE;
        endcase
    end
    assign dout = (state == ROUT) & osh[15];

    genvar i;
    generate for (i = 0; i < NB; i = i + 1) begin : ram
        SB_RAM40_4K #(.READ_MODE(0), .WRITE_MODE(0)) r (
            .RDATA(rdata[i]), .RADDR({3'b000, raddr}), .RCLK(clk), .RCLKE(1'b1), .RE(1'b1),
            .WADDR({3'b000, waddr}), .WCLK(clk), .WCLKE(1'b1), .WE(we_r && wblk == i), .WDATA(wdata), .MASK(16'h0000)
        );
    end endgenerate
endmodule
