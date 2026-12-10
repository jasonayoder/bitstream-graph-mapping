// Tool probe (plan T0.2c): one single-port RAM block. Phase 0 writes 32 words, phase 1 reads them back serially.
// 1024-cycle period: cnt[9] phase, cnt[8:4] word address, cnt[3:0] bit index. Word a holds (a * 16'h9E37) ^ 16'h5A5A.
module probe_spram (input clk, input din, output dout, output sync);
    reg [9:0] cnt = 0;
    reg [3:0] bit_q = 0;
    reg       rd_q = 0;
    wire [15:0] rdata;
    wire [4:0]  a = cnt[8:4];
    always @(posedge clk) begin
        cnt   <= cnt + 1;
        bit_q <= cnt[3:0];
        rd_q  <= cnt[9];
    end
    SB_SPRAM256KA ram (
        .ADDRESS({9'b0, a}), .DATAIN(({11'b0, a} * 16'h9E37) ^ 16'h5A5A), .MASKWREN(4'b1111),
        .WREN(~cnt[9] & (cnt[3:0] == 0)), .CHIPSELECT(1'b1), .CLOCK(clk),
        .STANDBY(1'b0), .SLEEP(1'b0), .POWEROFF(1'b1), .DATAOUT(rdata)
    );
    assign dout = rd_q & rdata[bit_q];
    assign sync = (bit_q == 0);
endmodule
