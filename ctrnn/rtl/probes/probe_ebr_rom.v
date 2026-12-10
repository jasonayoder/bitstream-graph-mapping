// Tool probe (plan T0.2a): one block RAM used as a pre-loaded 256 x 16 ROM, read out serially.
// Every 16 clock cycles the next word appears on dout, LSB first; sync is high during bit 0 of each word.
// The contents come from build/probes/ebr_init.vh (tools/probe_flow.sh): word[a] = (a * 16'h9E37) ^ 16'h5A5A.
module probe_ebr_rom (input clk, input din, output dout, output sync);
    reg [11:0] cnt = 0;                    // [11:4] word address, [3:0] bit index
    reg [3:0]  bit_q = 0;                  // bit index delayed by the RAM's registered read
    wire [15:0] rdata;
    always @(posedge clk) begin
        cnt   <= cnt + 1;
        bit_q <= cnt[3:0];
    end
    SB_RAM40_4K #(
        .READ_MODE(0), .WRITE_MODE(0),
`include "ebr_init.vh"
    ) rom (
        .RDATA(rdata), .RADDR({3'b000, cnt[11:4]}), .RCLK(clk), .RCLKE(1'b1), .RE(1'b1),
        .WADDR(11'b0), .WCLK(clk), .WCLKE(1'b0), .WE(1'b0), .WDATA(16'b0), .MASK(16'b0)
    );
    assign dout = rdata[bit_q];
    assign sync = (bit_q == 0);
endmodule
