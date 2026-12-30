/*
 * gpu_project - perspective projection of one view-space point.
 *
 *   sx = 640*16 + x*10240/z     sy = 480*16 - y*10240/z     zi = 2^34/z
 *
 * Inputs have 12 fraction bits, z >= 0.5 m. Results: sx, sy in 1/16 sample, zi
 * is the depth value (larger = nearer). 25 clocks; done pulses with the result.
 */
`default_nettype none
module gpu_project (
    input  wire               clk,
    input  wire               rst_n,
    input  wire               start,
    input  wire signed [27:0] x, y, z,
    output reg                done,
    output wire signed [15:0] sx, sy,
    output wire [23:0]        zi
);
    wire [27:0] ax = x[27] ? -x : x;
    wire [27:0] ay = y[27] ? -y : y;
    wire [41:0] nx = {1'b0, ax, 13'd0} + {3'b0, ax, 11'd0};     // * 10240
    wire [41:0] ny = {1'b0, ay, 13'd0} + {3'b0, ay, 11'd0};
    wire [16:0] qx, qy;
    wire        busy, bx, by;
    reg         sgx, sgy, was;

    gpu_div #(.NW(42), .DW(28), .QW(17)) dx (.clk(clk), .rst_n(rst_n), .start(start), .num(nx), .den(z), .busy(bx), .quot(qx));
    gpu_div #(.NW(42), .DW(28), .QW(17)) dy (.clk(clk), .rst_n(rst_n), .start(start), .num(ny), .den(z), .busy(by), .quot(qy));
    gpu_div #(.NW(35), .DW(28), .QW(24)) dz (.clk(clk), .rst_n(rst_n), .start(start), .num(35'h4_0000_0000), .den(z), .busy(busy), .quot(zi));

    assign sx = 16'd10240 + (sgx ? -qx[15:0] : qx[15:0]);
    assign sy = 16'd7680  - (sgy ? -qy[15:0] : qy[15:0]);

    always @(posedge clk) begin
        if (start) begin sgx <= x[27]; sgy <= y[27]; end
        was  <= rst_n & busy;
        done <= rst_n & was & !busy & !start;
    end
    wire _unused = &{1'b0, bx, by, qx[16], qy[16]};
endmodule
`default_nettype wire
