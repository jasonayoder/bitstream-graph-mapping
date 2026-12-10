// Tool probe (plan T0.2b): one DSP block as a plain 16 x 16 multiplier behind a serial shell.
// 64-cycle frames, free running. Cycles 0..31: operand bits on din, LSB first, A then B. The product of the
// operands of frame n leaves on dout during cycles 0..31 of frame n+1, LSB first. sync is high in cycle 0.
module probe_mac16 #(parameter A_SIGNED = 1, parameter B_SIGNED = 0) (input clk, input din, output dout, output sync);
    reg [5:0]  cnt = 0;
    reg [31:0] sin = 0, sout = 0;
    reg [15:0] a = 0, b = 0;
    wire [31:0] p;
    always @(posedge clk) begin
        cnt <= cnt + 1;
        if (cnt < 32) sin <= {din, sin[31:1]};
        if (cnt == 32) begin a <= sin[15:0]; b <= sin[31:16]; end
        if (cnt == 63) sout <= p; else sout <= {1'b0, sout[31:1]};
    end
    assign dout = sout[0];
    assign sync = (cnt == 0);
    SB_MAC16 #(
        .NEG_TRIGGER(1'b0), .C_REG(1'b0), .A_REG(1'b0), .B_REG(1'b0), .D_REG(1'b0),
        .TOP_8x8_MULT_REG(1'b0), .BOT_8x8_MULT_REG(1'b0),
        .PIPELINE_16x16_MULT_REG1(1'b0), .PIPELINE_16x16_MULT_REG2(1'b0),
        .TOPOUTPUT_SELECT(2'b11), .TOPADDSUB_LOWERINPUT(2'b00), .TOPADDSUB_UPPERINPUT(1'b0),
        .TOPADDSUB_CARRYSELECT(2'b00),
        .BOTOUTPUT_SELECT(2'b11), .BOTADDSUB_LOWERINPUT(2'b00), .BOTADDSUB_UPPERINPUT(1'b0),
        .BOTADDSUB_CARRYSELECT(2'b00),
        .MODE_8x8(1'b0), .A_SIGNED(A_SIGNED), .B_SIGNED(B_SIGNED)
    ) mac (
        .CLK(clk), .CE(1'b1), .A(a), .B(b), .C(16'b0), .D(16'b0),
        .AHOLD(1'b0), .BHOLD(1'b0), .CHOLD(1'b0), .DHOLD(1'b0),
        .IRSTTOP(1'b0), .IRSTBOT(1'b0), .ORSTTOP(1'b0), .ORSTBOT(1'b0),
        .OLOADTOP(1'b0), .OLOADBOT(1'b0), .ADDSUBTOP(1'b0), .ADDSUBBOT(1'b0),
        .OHOLDTOP(1'b0), .OHOLDBOT(1'b0), .CI(1'b0), .ACCUMCI(1'b0), .SIGNEXTIN(1'b0),
        .O(p)
    );
endmodule
