/*
 * gpu_primitive - assembles triangles, lights them and clips them.
 *
 * For each triangle word: read the three vertices and the material, light the
 * colour with the sun and the ambient light, drop triangles that are completely
 * outside, clip those that cross the near plane or the guard band (|x|,|y| <= 2z)
 * and send screen-space triangles to the setup unit.
 *
 * Output vertex: {a[7:0], zi[23:0], sy[15:0], sx[15:0]}
 */
`default_nettype none
module gpu_primitive (
    input  wire         clk,
    input  wire         rst_n,
    // material memory
    input  wire         mat_we,
    input  wire [7:0]   mat_waddr,
    input  wire [38:0]  mat_wdata,                  // {flags[6:0], alpha[7:0], rgb[23:0]}
    // drawing state
    input  wire [7:0]   mat_base,
    input  wire [47:0]  light,
    input  wire [23:0]  ambient, sun,
    // triangle stream
    input  wire         t_valid,
    output wire         t_ready,
    input  wire [63:0]  t_data,
    // vertex memory
    output reg  [7:0]   v_raddr,
    input  wire [152:0] v_rdata,
    // to the setup unit
    output wire         o_valid,
    input  wire         o_ready,
    output wire [63:0]  o_v0, o_v1, o_v2,
    output wire [23:0]  o_rgb,
    output wire [7:0]   o_alpha,
    output wire [6:0]   o_flags,
    output wire         idle
);
    localparam IDLE = 4'd0, R1 = 4'd1, R2 = 4'd2, R3 = 4'd3, R4 = 4'd4, SEND = 4'd5,
               C_PLANE = 4'd6, C_DIST = 4'd7, C_EMIT = 4'd8, C_DIV = 4'd9, C_LERP = 4'd10, C_PUSH = 4'd11,
               C_PROJ = 4'd12, C_PWAIT = 4'd13, C_FAN = 4'd14, C_LOAD = 4'd15;
    reg [3:0] st;
    reg [63:0] tword;
    assign t_ready = st == IDLE;
    assign idle    = st == IDLE;

    // ------------------------------------------------------------- materials
    reg [38:0] mats [0:255];
    reg [38:0] mat;
    always @(posedge clk) begin
        if (mat_we) mats[mat_waddr] <= mat_wdata;
        if (st == IDLE) mat <= mats[t_data[31:24] + mat_base];
    end
    assign o_flags = mat[38:32];
    assign o_alpha = mat[31:24];

    // ------------------------------------------------------------- vertex read
    always @* case (st)
        IDLE:    v_raddr = t_data[7:0];
        R1:      v_raddr = tword[15:8];
        default: v_raddr = tword[23:16];
    endcase
    reg  [152:0] v0, v1, v2;
    wire [4:0]   oc_all = v0[152:148] & v1[152:148] & v_rdata[152:148];
    reg  [4:0]   any;

    // ------------------------------------------------------------- lighting
    reg  signed [25:0] nx, ny, nz;
    reg  signed [13:0] d;                           // n . l, 256 = 1.0
    wire signed [27:0] dsum = nx + ny + nz;
    reg  [8:0]  inten [0:2];
    reg  [7:0]  lit   [0:2];
    assign o_rgb = {lit[0], lit[1], lit[2]};
    genvar c;
    generate for (c = 0; c < 3; c = c + 1) begin : chan
        wire [7:0] am = ambient[23-8*c -: 8], su = sun[23-8*c -: 8], base = mat[23-8*c -: 8];
        wire signed [22:0] prod = $signed({1'b0, d[13] ? am : su}) * d;
        wire signed [14:0] part = d[13] ? {{1{prod[22]}}, prod[22:9]} : prod[22:8];
        wire signed [15:0] sum  = $signed({8'd0, am}) + part;
        wire [16:0] scaled = base * inten[c];
        always @(posedge clk) begin
            if (st == R3) inten[c] <= sum[15] ? 9'd0 : (sum > 16'sd511) ? 9'd511 : sum[8:0];
            if (st == R4) lit[c]   <= mat[34] ? base : (scaled[16:15] != 2'd0) ? 8'd255 : scaled[14:7];
        end
    end endgenerate

    always @(posedge clk) begin
        nx <= $signed(tword[41:32]) * $signed(light[15:0]);
        ny <= $signed(tword[51:42]) * $signed(light[31:16]);
        nz <= $signed(tword[61:52]) * $signed(light[47:32]);
        d  <= dsum[27:14];
    end

    // ------------------------------------------------------------- clipper
    // Sutherland-Hodgman: polygon buffer `cur` is cut by one plane into the other.
    localparam PW = 92;                             // {a, z, y, x}
    reg [PW-1:0] poly [0:31];                       // {buffer, index}
    reg          cur;
    reg [3:0]    n, m, i;
    reg [2:0]    pl;
    reg [PW-1:0] pa, pb;
    reg signed [29:0] da, db;
    wire [3:0]   inext = (i + 4'd1 == n) ? 4'd0 : i + 4'd1;
    wire [PW-1:0] ra = poly[{cur, i}], rb = poly[{cur, inext}];

    function signed [29:0] side(input [PW-1:0] p, input [2:0] plane);
        reg signed [29:0] x, y, z;
        begin
            x = {{2{p[27]}}, p[27:0]}; y = {{2{p[55]}}, p[55:28]}; z = {{2{p[83]}}, p[83:56]};
            case (plane)
                3'd0:    side = z - 30'sd2048;
                3'd1:    side = (z <<< 1) + x;
                3'd2:    side = (z <<< 1) - x;
                3'd3:    side = (z <<< 1) + y;
                default: side = (z <<< 1) - y;
            endcase
        end
    endfunction

    wire a_in = !da[29], b_in = !db[29];
    wire [PW-1:0] pin = a_in ? pa : pb, pout = a_in ? pb : pa;       // always from inside to outside
    wire signed [29:0] din = a_in ? da : db, dout = a_in ? db : da;
    wire         div_busy;
    wire [16:0]  frac;
    gpu_div #(.NW(46), .DW(30), .QW(17)) div (.clk(clk), .rst_n(rst_n), .start(st == C_EMIT && (a_in != b_in)),
        .num({din, 16'd0}), .den(din - dout), .busy(div_busy), .quot(frac));

    wire [PW-1:0] cut;
    genvar k;
    generate
        for (k = 0; k < 3; k = k + 1) begin : lerp
            wire signed [27:0] p = pin[28*k +: 28], q = pout[28*k +: 28];
            wire signed [28:0] diff = q - p;
            reg  signed [46:0] prod;
            always @(posedge clk) prod <= diff * $signed({1'b0, frac});
            assign cut[28*k +: 28] = p + prod[43:16];
        end
    endgenerate
    wire signed [8:0]  diff_a = {1'b0, pout[91:84]} - {1'b0, pin[91:84]};
    reg  signed [26:0] prod_a;
    always @(posedge clk) prod_a <= diff_a * $signed({1'b0, frac});
    assign cut[91:84] = pin[91:84] + prod_a[23:16];

    // projection of the clipped polygon
    wire         pj_done;
    wire [31:0]  pj_xy;
    wire [23:0]  pj_zi;
    gpu_project project (.clk(clk), .rst_n(rst_n), .start(st == C_PROJ), .x(ra[27:0]), .y(ra[55:28]), .z(ra[83:56]),
                         .done(pj_done), .sx(pj_xy[15:0]), .sy(pj_xy[31:16]), .zi(pj_zi));
    reg [63:0] pv [0:15];

    // ------------------------------------------------------------- output
    function [63:0] screen(input [152:0] v);
        screen = {v[91:84], v[147:124], v[123:92]};
    endfunction
    assign o_valid = st == SEND || st == C_FAN;
    assign o_v0 = st == SEND ? screen(v0) : pv[0];
    assign o_v1 = st == SEND ? screen(v1) : pv[i];
    assign o_v2 = st == SEND ? screen(v2) : pv[i + 4'd1];

    // ------------------------------------------------------------- control
    always @(posedge clk) begin
        if (!rst_n) st <= IDLE;
        else case (st)
            IDLE: if (t_valid) begin tword <= t_data; st <= R1; end
            R1: begin v0 <= v_rdata; st <= R2; end
            R2: begin v1 <= v_rdata; st <= R3; end
            R3: begin
                v2  <= v_rdata;
                any <= v0[152:148] | v1[152:148] | v_rdata[152:148];
                st  <= oc_all != 5'd0 ? IDLE : R4;
            end
            R4: begin i <= 4'd0; st <= any == 5'd0 ? SEND : C_LOAD; end
            SEND: if (o_ready) st <= IDLE;

            C_LOAD: begin                           // copy the triangle to buffer 0
                poly[{1'b0, i}] <= i == 4'd0 ? v0[PW-1:0] : i == 4'd1 ? v1[PW-1:0] : v2[PW-1:0];
                i <= i + 4'd1; cur <= 1'b0; n <= 4'd3; pl <= 3'd0; m <= 4'd0;
                if (i == 4'd2) begin i <= 4'd0; st <= C_PLANE; end
            end
            C_PLANE: begin                          // next plane that is needed
                i <= 4'd0; m <= 4'd0;
                if (pl == 3'd5) st <= C_PROJ;
                else if (any[pl]) st <= C_DIST;
                else pl <= pl + 3'd1;
            end
            C_DIST: begin pa <= ra; pb <= rb; da <= side(ra, pl); db <= side(rb, pl); st <= C_EMIT; end
            C_EMIT: begin
                if (a_in) begin poly[{!cur, m}] <= pa; m <= m + 4'd1; end
                st <= a_in != b_in ? C_DIV : C_PUSH;
            end
            C_DIV:  if (!div_busy) st <= C_LERP;
            C_LERP: begin poly[{!cur, m}] <= cut; m <= m + 4'd1; st <= C_PUSH; end
            C_PUSH: begin                           // next edge or next plane
                i <= i + 4'd1; st <= C_DIST;
                if (i + 4'd1 == n) begin
                    cur <= !cur; n <= m; pl <= pl + 3'd1;
                    st  <= m < 4'd3 ? IDLE : C_PLANE;
                end
            end
            C_PROJ:  st <= C_PWAIT;
            C_PWAIT: if (pj_done) begin
                pv[i] <= {ra[91:84], pj_zi, pj_xy};
                i  <= i + 4'd1; st <= C_PROJ;
                if (i + 4'd1 == n) begin i <= 4'd1; st <= C_FAN; end
            end
            C_FAN: if (o_ready) begin
                i <= i + 4'd1;
                if (i + 4'd2 == n) st <= IDLE;
            end
        endcase
    end
    wire _unused = &{1'b0, tword[63:62], tword[31:24], tword[7:0], v2, mat[34], frac};
endmodule
`default_nettype wire
