/*
 * gpu_setup - turns a screen-space triangle into edge and plane equations.
 *
 *   edges   E(i,j) = 16*(A*i + B*j) + C >= 0 inside, for sample (i, j)
 *   planes  depth and vertex value `a`: P(i,j) = P0 + Px*i + Py*j, 10 fraction bits
 *
 * Back faces, empty and off-screen triangles are dropped after 4-5 clocks. The
 * others take about 50, most of it in four dividers that run in parallel.
 *
 * Record (REC bits, msb first):
 *   A0 B0 C0 A1 B1 C1 A2 B2 C2 (17,17,35) Zx Zy Z0 (35,35,40) Ax Ay A0 (21,21,28)
 *   rgb(24) alpha(8) flags{noz,decal,nofog,blend}(5) minx maxx(11) miny maxy(10)
 */
`default_nettype none
module gpu_setup #(
    parameter REC = 466
) (
    input  wire           clk,
    input  wire           rst_n,
    input  wire           i_valid,
    output wire           i_ready,
    input  wire [63:0]    i_v0, i_v1, i_v2,         // {a, zi, sy, sx}
    input  wire [23:0]    i_rgb,
    input  wire [7:0]     i_alpha,
    input  wire [6:0]     i_flags,
    output wire           o_valid,
    input  wire           o_ready,
    output wire [REC-1:0] o_rec,
    output wire           idle
);
    localparam IDLE = 4'd0, DIFF = 4'd1, MUL = 4'd2, AREA = 4'd3, CULL = 4'd4,
               NUM = 4'd5, WAIT = 4'd6, PZ = 4'd7, PZ2 = 4'd8, PA = 4'd9, PA2 = 4'd10, OUT = 4'd11;
    reg [3:0] st;
    reg [2:0] k;
    assign i_ready = st == IDLE;
    assign idle    = st == IDLE;
    assign o_valid = st == OUT;

    reg signed [15:0] X [0:2], Y [0:2];
    reg [23:0] Z [0:2];
    reg [7:0]  V [0:2];
    reg [23:0] rgb; reg [7:0] alpha; reg [6:0] flags;

    // ---- differences against vertex 0, area, bounding box
    reg signed [16:0] dx1, dx2, dy1, dy2;
    reg signed [24:0] dz1, dz2;
    reg signed [8:0]  da1, da2;
    reg signed [33:0] p1, p2;
    reg signed [34:0] area;
    reg signed [15:0] lx, hx, ly, hy;               // min/max
    reg [10:0] minx, maxx; reg [9:0] miny, maxy; reg empty;

    function signed [15:0] min2(input signed [15:0] a, b); min2 = a < b ? a : b; endfunction
    function signed [15:0] max2(input signed [15:0] a, b); max2 = a > b ? a : b; endfunction
    wire signed [16:0] bx0 = (lx + 17'sd7) >>> 4, bx1 = (hx - 17'sd8) >>> 4;     // first/last sample centre
    wire signed [16:0] by0 = (ly + 17'sd7) >>> 4, by1 = (hy - 17'sd8) >>> 4;

    // ---- edges: computed one per two clocks while the dividers run
    reg signed [16:0] A [0:2], B [0:2];
    reg signed [34:0] C [0:2];
    reg signed [31:0] m1, m2;
    reg [2:0] e;                                    // edge step 0..5
    wire [1:0] ei = e[2:1], en = ei == 2'd2 ? 2'd0 : ei + 2'd1;
    wire signed [16:0] ea = Y[ei] - Y[en], eb = X[en] - X[ei];
    wire incl = A[ei] > 0 || (A[ei] == 0 && B[ei] > 0);                          // fill rule

    // ---- gradient numerators, two multipliers shared by the four gradients
    reg signed [24:0] f1, f2;
    reg signed [16:0] g1, g2;
    always @* case (k[1:0])
        2'd0:    begin f1 = dz1; g1 = dy2; f2 = dz2; g2 = dy1; end
        2'd1:    begin f1 = dz2; g1 = dx1; f2 = dz1; g2 = dx2; end
        2'd2:    begin f1 = {{16{da1[8]}}, da1}; g1 = dy2; f2 = {{16{da2[8]}}, da2}; g2 = dy1; end
        default: begin f1 = {{16{da2[8]}}, da2}; g1 = dx1; f2 = {{16{da1[8]}}, da1}; g2 = dx2; end
    endcase
    reg  signed [41:0] n1, n2;
    wire signed [42:0] num = n1 - n2;
    wire [42:0]        mag = num[42] ? -num : num;
    reg  [42:0]        nmag [0:3];
    reg  [3:0]         neg;
    reg                div_go;
    wire               busy_zx, busy_zy, busy_ax, busy_ay;
    wire [33:0]        qzx, qzy;
    wire [19:0]        qax, qay;
    gpu_div #(.NW(57), .DW(34), .QW(34)) dzx (.clk(clk), .rst_n(rst_n), .start(div_go), .num({nmag[0], 14'd0}), .den(area[33:0]), .busy(busy_zx), .quot(qzx));
    gpu_div #(.NW(57), .DW(34), .QW(34)) dzy (.clk(clk), .rst_n(rst_n), .start(div_go), .num({nmag[1], 14'd0}), .den(area[33:0]), .busy(busy_zy), .quot(qzy));
    gpu_div #(.NW(57), .DW(34), .QW(20)) dax (.clk(clk), .rst_n(rst_n), .start(div_go), .num({nmag[2], 14'd0}), .den(area[33:0]), .busy(busy_ax), .quot(qax));
    gpu_div #(.NW(57), .DW(34), .QW(20)) day (.clk(clk), .rst_n(rst_n), .start(div_go), .num({nmag[3], 14'd0}), .den(area[33:0]), .busy(busy_ay), .quot(qay));
    wire signed [34:0] zx = neg[0] ? -{1'b0, qzx} : {1'b0, qzx};
    wire signed [34:0] zy = neg[1] ? -{1'b0, qzy} : {1'b0, qzy};
    wire signed [20:0] ax = neg[2] ? -{1'b0, qax} : {1'b0, qax};
    wire signed [20:0] ay = neg[3] ? -{1'b0, qay} : {1'b0, qay};

    // ---- plane constants at sample (0, 0)
    wire signed [16:0] xc = X[0] - 17'sd8, yc = Y[0] - 17'sd8;
    wire signed [34:0] gx = st == PZ ? zx : {{14{ax[20]}}, ax};
    wire signed [34:0] gy = st == PZ ? zy : {{14{ay[20]}}, ay};
    reg  signed [51:0] s1, s2;
    wire signed [52:0] sum = s1 + s2;
    wire signed [48:0] shifted = sum[52:4];
    reg  [39:0] z0; reg [27:0] a0;

    assign o_rec = {A[0], B[0], C[0], A[1], B[1], C[1], A[2], B[2], C[2], zx, zy, z0, ax, ay, a0,
                    rgb, alpha, flags[6], flags[5], flags[4], flags[1:0], minx, maxx, miny, maxy};

    wire [1:0] kq = k[1:0] - 2'd1;                  // result of the previous step
    always @(posedge clk) begin
        div_go <= 1'b0;
        m1 <= X[ei] * Y[en];
        m2 <= X[en] * Y[ei];
        if (!rst_n) begin st <= IDLE; e <= 3'd6; end
        else begin
            if (e != 3'd6) begin                    // edge equations run beside the dividers
                e <= e + 3'd1;
                if (!e[0]) begin A[ei] <= ea; B[ei] <= eb; end
                else C[ei] <= m1 - m2 - (incl ? 35'sd0 : 35'sd1) + ((A[ei] + 35'sd0 + B[ei]) <<< 3);
            end
            case (st)
                IDLE: if (i_valid) begin
                    {V[0], Z[0], Y[0], X[0]} <= i_v0;
                    {V[1], Z[1], Y[1], X[1]} <= i_v1;
                    {V[2], Z[2], Y[2], X[2]} <= i_v2;
                    rgb <= i_rgb; alpha <= i_alpha; flags <= i_flags;
                    st <= DIFF;
                end
                DIFF: begin
                    dx1 <= X[1] - X[0]; dx2 <= X[2] - X[0];
                    dy1 <= Y[1] - Y[0]; dy2 <= Y[2] - Y[0];
                    dz1 <= {1'b0, Z[1]} - {1'b0, Z[0]}; dz2 <= {1'b0, Z[2]} - {1'b0, Z[0]};
                    da1 <= {1'b0, V[1]} - {1'b0, V[0]}; da2 <= {1'b0, V[2]} - {1'b0, V[0]};
                    lx <= min2(X[0], min2(X[1], X[2])); hx <= max2(X[0], max2(X[1], X[2]));
                    ly <= min2(Y[0], min2(Y[1], Y[2])); hy <= max2(Y[0], max2(Y[1], Y[2]));
                    st <= MUL;
                end
                MUL: begin
                    p1 <= dx1 * dy2; p2 <= dx2 * dy1;
                    minx <= bx0 < 0 ? 11'd0 : bx0[10:0];
                    miny <= by0 < 0 ? 10'd0 : by0[9:0];
                    maxx <= bx1 > 17'sd1279 ? 11'd1279 : bx1[10:0];
                    maxy <= by1 > 17'sd959  ? 10'd959  : by1[9:0];
                    empty <= bx1 < 0 || by1 < 0 || bx0 > 17'sd1279 || by0 > 17'sd959 || bx0 > bx1 || by0 > by1;
                    st <= AREA;
                end
                AREA: begin area <= p1 - p2; st <= CULL; end
                CULL: begin
                    k <= 3'd0; e <= 3'd6;
                    if (empty || area == 0 || (area < 0 && !flags[3])) st <= IDLE;
                    else begin
                        if (area < 0) begin         // seen from behind: swap vertices 1 and 2
                            area <= -area;
                            X[1] <= X[2]; X[2] <= X[1]; Y[1] <= Y[2]; Y[2] <= Y[1];
                            dx1 <= dx2; dx2 <= dx1; dy1 <= dy2; dy2 <= dy1;
                            dz1 <= dz2; dz2 <= dz1; da1 <= da2; da2 <= da1;
                        end
                        e  <= 3'd0;
                        st <= NUM;
                    end
                end
                NUM: begin                          // three-stage: select, multiply, magnitude
                    n1 <= f1 * g1; n2 <= f2 * g2;
                    k  <= k + 3'd1;
                    if (k != 3'd0) begin
                        nmag[kq] <= mag; neg[kq] <= num[42];
                    end
                    if (k == 3'd4) begin div_go <= 1'b1; st <= WAIT; end
                end
                WAIT: if (!div_go && !busy_zx) st <= PZ;
                PZ:   begin s1 <= gx * xc; s2 <= gy * yc; st <= PZ2; end
                PZ2:  begin z0 <= {6'd0, Z[0], 10'd0} - shifted[39:0]; st <= PA; end
                PA:   begin s1 <= gx * xc; s2 <= gy * yc; st <= PA2; end
                PA2:  begin a0 <= {10'd0, V[0], 10'd0} - shifted[27:0]; st <= OUT; end
                OUT:  if (o_ready) st <= IDLE;
                default: st <= IDLE;
            endcase
        end
    end
    wire _unused = &{1'b0, busy_zy, busy_ax, busy_ay, flags[2], shifted[48:40], area[34]};
endmodule
`default_nettype wire
