/*
 * gpu_sky - background colour for four neighbouring samples per clock.
 *
 * The level sky0 + dx*i + dy*j selects a place in a table of 64 colours; two
 * entries are mixed. Following the camera, the level is a tilted plane, so the
 * horizon rolls and pitches with the view. Latency: 3 clocks.
 */
`default_nettype none
module gpu_sky (
    input  wire        clk,
    input  wire        we,
    input  wire [5:0]  waddr,
    input  wire [23:0] wdata,
    input  wire [31:0] level,
    output reg  [23:0] rgb
);
    reg [23:0] lut [0:63];
    reg [23:0] c0, c1;
    reg [5:0]  idx;
    reg [7:0]  f, f1;
    localparam signed [31:0] TOP = (63 << 16) - 1;
    wire signed [31:0] l = level;
    integer k;

    always @(posedge clk) begin
        if (we) lut[waddr] <= wdata;
        idx <= l < 0 ? 6'd0 : l > TOP ? 6'd62 : l[21:16];
        f   <= l < 0 ? 8'd0 : l > TOP ? 8'd255 : l[15:8];
        c0  <= lut[idx];
        c1  <= lut[idx + 6'd1];
        f1  <= f;
        for (k = 0; k < 3; k = k + 1)
            rgb[8*k +: 8] <= mix(c0[8*k +: 8], c1[8*k +: 8], f1);
    end

    function [7:0] mix(input [7:0] a, b, input [7:0] t);
        reg [16:0] s;
        begin
            s   = a * (9'd256 - {1'b0, t}) + b * t;
            mix = s[15:8];
        end
    endfunction
endmodule
`default_nettype wire
