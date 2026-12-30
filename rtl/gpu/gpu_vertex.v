/*
 * gpu_vertex - transforms and projects vertices, stores them for the primitive unit.
 *
 * Stage A multiplies the position with the 3x4 matrix, one column per clock on
 * three multipliers. Stage B classifies the point against the clip planes and
 * projects it. The stages overlap: about 27 clocks per visible vertex.
 *
 * Stored word: {outcode[4:0], zi[23:0], sy[15:0], sx[15:0], a[7:0], z, y, x (28 bits each)}
 */
`default_nettype none
module gpu_vertex (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         start,                      // new mesh: restart numbering
    input  wire         flat,                       // screen-space mesh
    input  wire [161:0] matrix,
    input  wire [95:0]  trans,
    input  wire         v_valid,
    output wire         v_ready,
    input  wire [63:0]  v_data,
    output wire         idle,
    // read port of the vertex memory, one clock latency
    input  wire [7:0]   raddr,
    output reg  [152:0] rdata
);
    // ---- stage A: matrix * position + translation
    reg                a_busy;
    reg  [1:0]         col;
    reg  [15:0]        vx, vy, vz;
    reg  [7:0]         va;
    reg  signed [35:0] acc [0:2];
    wire signed [15:0] comp = col == 2'd0 ? vx : col == 2'd1 ? vy : vz;
    wire               a_done = a_busy && col == 2'd3;
    wire               b_take;

    assign v_ready = !a_busy || b_take;

    genvar r;
    generate for (r = 0; r < 3; r = r + 1) begin : row
        wire [53:0]        m3   = matrix[54*r +: 54];
        wire signed [17:0] coef = col == 2'd0 ? m3[17:0] : col == 2'd1 ? m3[35:18] : m3[53:36];
        wire signed [33:0] prod = coef * comp;
        always @(posedge clk)
            if (a_busy && col != 2'd3)
                acc[r] <= (col == 2'd0 ? 36'sd0 : acc[r]) + {{2{prod[33]}}, prod};
    end endgenerate

    wire signed [27:0] ex = {{2{acc[0][35]}}, acc[0][35:10]} + trans[27:0];
    wire signed [27:0] ey = {{2{acc[1][35]}}, acc[1][35:10]} + trans[59:32];
    wire signed [27:0] ez = {{2{acc[2][35]}}, acc[2][35:10]} + trans[91:64];

    always @(posedge clk) begin
        if (v_valid && v_ready) {va, vz, vy, vx} <= v_data[55:0];
        if (!rst_n || start) begin a_busy <= 1'b0; col <= 2'd0; end
        else if (v_valid && v_ready) begin a_busy <= 1'b1; col <= 2'd0; end
        else if (b_take) a_busy <= 1'b0;
        else if (a_busy && col != 2'd3) col <= col + 2'd1;
    end

    // ---- stage B: outcode, projection, store
    localparam B_IDLE = 2'd0, B_CODE = 2'd1, B_WAIT = 2'd2;
    reg  [1:0]         bs;
    reg  signed [27:0] x, y, z;
    reg  [7:0]         a, idx;
    wire signed [28:0] g2 = {z, 1'b0};              // 2z
    wire signed [29:0] xl = g2 + x, xr = g2 - x, yb = g2 + y, yt = g2 - y;
    wire [4:0]         oc = {yt[29], yb[29], xr[29], xl[29], z < 28'sd2048};
    wire               p_done;
    wire signed [15:0] psx, psy;
    wire [23:0]        pzi;
    wire               go = bs == B_CODE && !flat && oc == 5'd0;

    assign b_take = a_done && bs == B_IDLE;
    assign idle   = !a_busy && bs == B_IDLE;

    gpu_project project (.clk(clk), .rst_n(rst_n), .start(go), .x(x), .y(y), .z(z),
                         .done(p_done), .sx(psx), .sy(psy), .zi(pzi));

    reg [152:0] mem [0:255];
    wire        we = (bs == B_CODE && !go) || (bs == B_WAIT && p_done);
    wire [60:0] proj = flat ? {5'd0, 24'h800000, y[22:7], x[22:7]} : {oc, pzi, psy, psx};

    always @(posedge clk) begin
        if (we) mem[idx] <= {proj, a, z, y, x};
        rdata <= mem[raddr];
        if (b_take) begin x <= ex; y <= ey; z <= ez; a <= va; end
        if (!rst_n || start) begin bs <= B_IDLE; idx <= 8'd0; end
        else begin
            case (bs)
                B_IDLE:  if (b_take) bs <= B_CODE;
                B_CODE:  bs <= go ? B_WAIT : B_IDLE;
                default: if (p_done) bs <= B_IDLE;
            endcase
            if (we) idx <= idx + 8'd1;
        end
    end
    wire _unused = &{1'b0, v_data[63:56], trans};
endmodule
`default_nettype wire
