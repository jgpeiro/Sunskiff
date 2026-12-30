/*
 * gpu_pixel - pixel pipeline, four samples per clock.
 *
 *   P1 interpolate depth and vertex value      P5 fog mix, finish opacity
 *   P2 clamp, depth bias; read tile memory     P6 weight source and destination
 *   P3 depth test, fog factor                  P7 add, saturate, write back
 *   P4 shade
 *
 * Input stops (ready = 0) when the same tile word is still in the pipeline.
 */
`default_nettype none
module gpu_pixel (
    input  wire         clk,
    input  wire         rst_n,
    // picture state
    input  wire [23:0]  fog_rgb,
    input  wire [11:0]  fog_k,
    input  wire [7:0]   fog_min,
    // four samples from the raster unit
    input  wire         i_valid,
    output wire         i_ready,
    input  wire [9:0]   i_addr,
    input  wire [3:0]   i_mask,
    input  wire [39:0]  i_z,                        // plane values at the first sample
    input  wire [27:0]  i_a,
    input  wire [34:0]  i_zx,                       // steps to the next sample
    input  wire [20:0]  i_ax,
    input  wire [23:0]  i_rgb,
    input  wire [7:0]   i_alpha,
    input  wire [4:0]   i_flags,                    // {noz, decal, nofog, blend[1:0]}
    output wire         empty,
    // tile memory
    output wire [9:0]   raddr,
    input  wire [191:0] rdata,
    output wire [3:0]   we_c, we_z,
    output wire [9:0]   waddr,
    output wire [191:0] wdata
);
    // ---- control pipeline: valid, address and flags travel along
    reg  [7:1]  v;
    reg  [9:0]  ad [1:7];
    reg  [4:0]  fl [1:7];
    reg  [23:0] col [1:3];
    reg  [7:0]  alp [1:3];
    wire hit = (v[1] && ad[1] == i_addr) || (v[2] && ad[2] == i_addr) || (v[3] && ad[3] == i_addr) ||
               (v[4] && ad[4] == i_addr) || (v[5] && ad[5] == i_addr) || (v[6] && ad[6] == i_addr) ||
               (v[7] && ad[7] == i_addr);
    assign i_ready = !hit;
    assign empty   = v == 7'd0;
    assign raddr   = ad[2];
    assign waddr   = ad[7];

    integer s;
    always @(posedge clk) begin
        v <= rst_n ? {v[6:1], i_valid && !hit} : 7'd0;
        ad[1] <= i_addr; fl[1] <= i_flags; col[1] <= i_rgb; alp[1] <= i_alpha;
        for (s = 2; s <= 7; s = s + 1) begin ad[s] <= ad[s-1]; fl[s] <= fl[s-1]; end
        for (s = 2; s <= 3; s = s + 1) begin col[s] <= col[s-1]; alp[s] <= alp[s-1]; end
    end

    genvar k, c;
    generate for (k = 0; k < 4; k = k + 1) begin : lane
        // P1 interpolate
        reg [3:1]  m;                               // sample covered
        reg [29:0] z1;                              // integer part, signed
        reg [17:0] a1;
        wire [39:0] zs = {{5{i_zx[34]}}, i_zx}, zsum = i_z + zs * k;
        wire [27:0] as = {{7{i_ax[20]}}, i_ax}, asum = i_a + as * k;
        // P2 clamp and bias
        wire [23:0] zc = z1[29] ? 24'd0 : (z1[28:24] != 0) ? 24'hFFFFFF : z1[23:0];
        wire [24:0] zb = {1'b0, zc} + (fl[1][3] ? {10'd0, zc[23:9]} : 25'd0);
        reg [23:0] z2;
        reg [7:0]  a2;
        // P3 depth test (tile memory was addressed in P2, data arrives now)
        reg [23:0] z3;
        reg [8:0]  a3;
        reg [35:0] fog3;
        wire [23:0] dz = rdata[48*k+24 +: 24], dc = rdata[48*k +: 24];
        // P4 fog factor and opacity
        reg        w4, w5, w6, w7;
        reg [23:0] z4, z5, z6, z7, d4, d5;
        reg [8:0]  t4, al5;
        reg [7:0]  al4;
        wire [19:0] fq = fog3[35:16];
        wire [8:0]  fc = fq > 20'd256 ? 9'd256 : fq[8:0];
        wire [16:0] alm = alp[3] * a3;
        always @(posedge clk) begin
            m  <= {m[2:1], i_mask[k]};
            z1 <= zsum[39:10]; a1 <= asum[27:10];
            z2 <= zb[24] ? 24'hFFFFFF : zb[23:0];
            a2 <= a1[17] ? 8'd0 : (a1[16:8] != 0) ? 8'd255 : a1[7:0];
            z3 <= z2;
            a3 <= {1'b0, a2} + {8'd0, a2[7]};
            fog3 <= z2 * fog_k;
            w4 <= v[3] && m[3] && (fl[3][4] || z3 >= dz);
            z4 <= z3; d4 <= dc;
            t4 <= fl[3][2] ? 9'd256 : (fc < {1'b0, fog_min}) ? {1'b0, fog_min} : fc;
            al4 <= alm[15:8];
            w5 <= w4; z5 <= z4; d5 <= d4; al5 <= {1'b0, al4} + {8'd0, al4[7]};
            w6 <= w5; z6 <= z5;
            w7 <= w6; z7 <= z6;
        end
        wire [23:0] res;
        for (c = 0; c < 3; c = c + 1) begin : chan
            reg [7:0]  c4, c5, r7;
            reg [16:0] sc6;
            reg [16:0] dst6;
            wire [7:0]  src  = col[3][8*c +: 8];
            wire [16:0] shd  = src * a3;
            wire [16:0] mixd = c4 * t4 + (fl[4][1] ? 17'd0 : fog_rgb[8*c +: 8] * (9'd256 - t4));
            wire [16:0] sum  = dst6 + (fl[6][1] ? {8'd0, sc6[16:8]} : sc6);
            always @(posedge clk) begin
                c4   <= fl[3][1:0] == 2'd0 ? shd[15:8] : src;
                c5   <= mixd[15:8];
                sc6  <= c5 * (fl[5][1:0] == 2'd0 ? 9'd256 : al5);
                dst6 <= fl[5][1:0] == 2'd0 ? 17'd0 : fl[5][1] ? {9'd0, d5[8*c +: 8]} : d5[8*c +: 8] * (9'd256 - al5);
                r7   <= fl[6][1] ? (sum[8] ? 8'd255 : sum[7:0]) : sum[15:8];
            end
            assign res[8*c +: 8] = r7;
        end
        assign we_c[k] = w7;
        assign we_z[k] = w7 && fl[7][1:0] == 2'd0;
        assign wdata[48*k +: 48] = {z7, res};
    end endgenerate
endmodule
`default_nettype wire
