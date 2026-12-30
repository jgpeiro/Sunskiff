/*
 * gpu_tilebuf - one bank of tile memory: 64 x 64 samples, four per word.
 *
 * Each sample is {depth[23:0], rgb[23:0]}. One write port with a write enable
 * per sample, one read port with one clock latency.
 */
`default_nettype none
module gpu_tilebuf (
    input  wire         clk,
    input  wire [3:0]   we_c,                       // colour, per sample
    input  wire [3:0]   we_z,                       // depth, per sample
    input  wire [9:0]   waddr,
    input  wire [191:0] wdata,
    input  wire [9:0]   raddr,
    output wire [191:0] rdata
);
    genvar k;
    generate for (k = 0; k < 4; k = k + 1) begin : lane
        reg [23:0] cmem [0:1023];
        reg [23:0] zmem [0:1023];
        reg [23:0] cq, zq;
        always @(posedge clk) begin
            if (we_c[k]) cmem[waddr] <= wdata[48*k +: 24];
            if (we_z[k]) zmem[waddr] <= wdata[48*k+24 +: 24];
            cq <= cmem[raddr];
            zq <= zmem[raddr];
        end
        assign rdata[48*k +: 48] = {zq, cq};
    end endgenerate
endmodule
`default_nettype wire
