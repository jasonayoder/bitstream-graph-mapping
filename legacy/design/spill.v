// "Spill" design: an 8-bit counter. It does NOT fit in one tile with
// arachne-pnr, so the main tile ends up reading its low bits from the tile
// below (neigh_op_bot_*) and driving a span-4 wire (sp4_h_r_*).
// That tile is used as a second, non-self-contained pattern.
module top(input clk, output q);
  reg [7:0] cnt = 0;
  always @(posedge clk) cnt <= cnt + 1;
  assign q = cnt[7];
endmodule
