// Seed design: a 5-bit counter.
// With arachne-pnr this lands entirely in ONE logic tile (PLB): 5 LUT+DFF
// cells plus carry logic, fed only by the global clock network. The counter
// MSB reaches the pin through the IO tile directly above (neigh_op), so the
// logic tile itself uses no span (long) wires at all.
module top(input clk, output q);
  reg [4:0] cnt = 0;
  always @(posedge clk) cnt <= cnt + 1;
  assign q = cnt[4];
endmodule
