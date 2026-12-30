/*
 * gpu_raster - draws the sorted triangles tile by tile.
 *
 * Three machines work in parallel:
 *   tile    picks a free tile bank, clears it with the sky, waits for the end
 *   loader  follows the tile's list, computes edge and plane values at the
 *           corner of the tile and skips triangles that miss it
 *   walker  scans the triangle in rows of four samples and feeds the pixel pipe
 */
`default_nettype none
module gpu_raster #(
    parameter REC = 466, parameter TRI_W = 13, parameter BIN_W = 15
) (
    input  wire             clk,
    input  wire             rst_n,
    input  wire             start,
    output wire             busy,
    // picture state
    input  wire [31:0]      sky0, sky_dx, sky_dy,
    input  wire             sky_we,
    input  wire [5:0]       sky_waddr,
    input  wire [23:0]      sky_wdata,
    // triangle lists
    output wire [8:0]       tile,
    input  wire [BIN_W-1:0] tile_head, tile_tail,
    input  wire             tile_used,
    output reg  [BIN_W-1:0] node,
    input  wire [TRI_W-1:0] node_tri,
    input  wire [BIN_W-1:0] node_next,
    output wire [TRI_W-1:0] tidx,
    input  wire [REC-1:0]   tri_rec,
    // tile banks
    output reg              bank,                   // bank being drawn
    input  wire [1:0]       bank_full,              // still being resolved
    output reg              bank_done,              // pulse: hand over `bank`
    output reg  [4:0]       tx,
    output reg  [3:0]       ty,
    // clear port
    output wire             clr_we,
    output wire [9:0]       clr_addr,
    output wire [23:0]      clr_rgb,
    // pixel pipe
    output wire             p_valid,
    input  wire             p_ready,
    output wire [9:0]       p_addr,
    output wire [3:0]       p_mask,
    output wire [39:0]      p_z,
    output wire [27:0]      p_a,
    output wire [34:0]      p_zx,
    output wire [20:0]      p_ax,
    output wire [23:0]      p_rgb,
    output wire [7:0]       p_alpha,
    output wire [4:0]       p_flags,
    input  wire             p_empty
);
    // ------------------------------------------------------------ tile machine
    localparam T_IDLE = 3'd0, T_BANK = 3'd1, T_READ = 3'd2, T_CLEAR = 3'd3, T_DRAW = 3'd4, T_NEXT = 3'd5, T_WAIT = 3'd6;
    reg [2:0]  ts;
    reg [10:0] cc;                                  // clear counter
    reg [31:0] lv_row, lv;
    reg        load_go;
    wire       load_idle, walk_idle;

    assign busy = ts != T_IDLE;
    assign tile = ty * 5'd20 + {4'd0, tx};

    always @(posedge clk) begin
        bank_done <= 1'b0; load_go <= 1'b0;
        if (!rst_n) begin ts <= T_IDLE; bank <= 1'b0; end
        else case (ts)
            T_IDLE: if (start) begin tx <= 5'd0; ty <= 4'd0; ts <= T_BANK; end
            T_BANK: if (!bank_full[bank]) begin
                lv_row <= sky0 + sky_dx * {21'd0, tx, 6'd0} + sky_dy * {22'd0, ty, 6'd0};
                ts <= T_READ;
            end
            T_READ: begin lv <= lv_row; cc <= 11'd0; ts <= T_CLEAR; end
            T_CLEAR: begin                          // 1024 words + 3 clocks latency
                cc <= cc + 11'd1;
                if (cc[3:0] == 4'd15) begin lv <= lv_row + sky_dy; lv_row <= lv_row + sky_dy; end
                else lv <= lv + {sky_dx[29:0], 2'b00};
                if (cc == 11'd1026) begin
                    ts <= T_DRAW;
                    load_go <= tile_used;
                end
            end
            T_DRAW: if (!load_go && load_idle && walk_idle && p_empty) ts <= T_NEXT;
            T_NEXT: begin
                bank_done <= 1'b1;
                ts <= T_WAIT;
            end
            default: begin                          // T_WAIT: bank_done is visible now
                bank <= !bank;
                ts   <= T_BANK;
                if (tx != 5'd19) tx <= tx + 5'd1;
                else begin
                    tx <= 5'd0; ty <= ty + 4'd1;
                    if (ty == 4'd14) ts <= T_IDLE;
                end
            end
        endcase
    end

    gpu_sky sky (.clk(clk), .we(sky_we), .waddr(sky_waddr), .wdata(sky_wdata), .level(lv), .rgb(clr_rgb));
    wire [10:0] ca = cc - 11'd3;
    assign clr_we   = ts == T_CLEAR && cc >= 11'd3;
    assign clr_addr = ca[9:0];

    // ------------------------------------------------------------ loader
    localparam L_IDLE = 3'd0, L_NODE = 3'd1, L_TRI = 3'd2, L_BOX = 3'd3, L_CALC = 3'd4, L_TEST = 3'd5, L_GIVE = 3'd6, L_STEP = 3'd7;
    reg [2:0]  ls;
    reg [2:0]  n;
    reg        last;
    assign tidx = node_tri;
    assign load_idle = ls == L_IDLE;

    wire signed [16:0] rA [0:2], rB [0:2];
    wire signed [34:0] rC [0:2];
    wire signed [34:0] rzx, rzy;
    wire signed [20:0] rax, ray;
    wire [39:0] rz0; wire [27:0] ra0;
    wire [23:0] rrgb; wire [7:0] ralpha; wire [4:0] rflags;
    wire [10:0] rminx, rmaxx; wire [9:0] rminy, rmaxy;
    reg  [REC-1:0] rec;
    assign {rA[0], rB[0], rC[0], rA[1], rB[1], rC[1], rA[2], rB[2], rC[2], rzx, rzy, rz0, rax, ray, ra0,
            rrgb, ralpha, rflags, rminx, rmaxx, rminy, rmaxy} = rec;

    // part of the bounding box inside this tile
    reg [10:0] x0, x1; reg [9:0] y0, y1;
    wire [10:0] tlx = {tx, 6'd0}, thx = {tx, 6'd63};
    wire [9:0]  tly = {ty, 6'd0}, thy = {ty, 6'd63};

    // edges have their own small multipliers; depth and vertex value share a wide pair
    wire signed [34:0] ca1 = n == 3'd0 ? rzx : {{14{rax[20]}}, rax};
    wire signed [34:0] cb1 = n == 3'd0 ? rzy : {{14{ray[20]}}, ray};
    reg  signed [46:0] ma, mb;
    wire signed [47:0] msum = ma + mb;
    reg  signed [28:0] ea [0:2], eb [0:2];
    reg  signed [35:0] E [0:2];
    reg  [39:0] z; reg [27:0] a;
    // upper bound of each edge over a whole tile: skip when one is negative
    function miss(input signed [35:0] e, input signed [16:0] aa, bb);
        reg signed [35:0] t;
        begin
            t    = e + (aa > 0 ? {{9{aa[16]}}, aa, 10'd0} : 36'sd0) + (bb > 0 ? {{9{bb[16]}}, bb, 10'd0} : 36'sd0);
            miss = t[35];
        end
    endfunction

    wire give = ls == L_GIVE && walk_idle;
    integer j;
    always @(posedge clk) begin
        ma <= ca1 * $signed({1'b0, x0});
        mb <= cb1 * $signed({1'b0, y0});
        for (j = 0; j < 3; j = j + 1) begin
            ea[j] <= rA[j] * $signed({1'b0, x0});
            eb[j] <= rB[j] * $signed({1'b0, y0});
        end
        if (!rst_n) ls <= L_IDLE;
        else case (ls)
            L_IDLE: if (load_go) begin node <= tile_head; ls <= L_NODE; end
            L_NODE: ls <= L_TRI;                    // list memory reads
            L_TRI:  ls <= L_STEP;                   // record memory reads
            L_STEP: begin rec <= tri_rec; last <= node == tile_tail; ls <= L_BOX; end
            L_BOX: begin
                node <= node_next;                  // the next record is fetched meanwhile
                x0 <= {(rminx > tlx ? rminx[10:2] : tlx[10:2]), 2'b00};
                x1 <= rmaxx < thx ? rmaxx : thx;
                y0 <= rminy > tly ? rminy : tly;
                y1 <= rmaxy < thy ? rmaxy : thy;
                n  <= 3'd0; ls <= L_CALC;
            end
            L_CALC: begin
                n <= n + 3'd1;
                if (n == 3'd1) begin
                    for (j = 0; j < 3; j = j + 1)
                        E[j] <= rC[j] + (36'sd0 + ea[j] + eb[j]) * 36'sd16;
                    z <= rz0 + msum[39:0];
                end
                if (n == 3'd2) begin a <= ra0 + msum[27:0]; ls <= L_TEST; end
            end
            L_TEST: ls <= miss(E[0], rA[0], rB[0]) || miss(E[1], rA[1], rB[1]) || miss(E[2], rA[2], rB[2])
                          ? (last ? L_IDLE : L_STEP) : L_GIVE;
            L_GIVE: if (walk_idle) ls <= last ? L_IDLE : L_STEP;
        endcase
    end

    // ------------------------------------------------------------ walker
    reg walking, seen;
    reg signed [35:0] er [0:2], ec [0:2];           // row start, current
    reg [39:0] zr, zcur; reg [27:0] ar, acur;
    reg signed [16:0] wA [0:2], wB [0:2];
    reg [34:0] wzx, wzy; reg [20:0] wax, way;
    reg [23:0] wrgb; reg [7:0] walpha; reg [4:0] wflags;
    reg [3:0]  wx, wx0, wx1; reg [5:0] wy, wy1;
    assign walk_idle = !walking;

    genvar k;
    generate for (k = 0; k < 4; k = k + 1) begin : cov
        wire [35:0] t0 = ec[0] + ({{19{wA[0][16]}}, wA[0]} * k << 4);
        wire [35:0] t1 = ec[1] + ({{19{wA[1][16]}}, wA[1]} * k << 4);
        wire [35:0] t2 = ec[2] + ({{19{wA[2][16]}}, wA[2]} * k << 4);
        assign p_mask[k] = !(t0[35] | t1[35] | t2[35]);
    end endgenerate

    // Shortcuts for empty blocks. An edge that rises to the right (A > 0) and is still
    // negative 16 or 32 samples ahead allows a jump; a negative edge that does not rise
    // means that nothing follows in this row.
    wire [2:0] far4, far8, over;
    generate for (k = 0; k < 3; k = k + 1) begin : skip
        wire [35:0] e4 = ec[k] + {{11{wA[k][16]}}, wA[k], 8'd0};
        wire [35:0] e8 = ec[k] + {{10{wA[k][16]}}, wA[k], 9'd0};
        wire rises = !wA[k][16] && wA[k] != 17'd0;
        assign far4[k] = rises && e4[35];
        assign far8[k] = rises && e8[35];
        assign over[k] = !rises && ec[k][35];
    end endgenerate

    wire any  = p_mask != 4'd0;
    wire step = walking && (!any || p_ready);
    wire [1:0] jump = any ? 2'd0 : far8 != 3'd0 ? 2'd2 : far4 != 3'd0 ? 2'd1 : 2'd0;
    wire [4:0] wnext = {1'b0, wx} + (jump == 2'd2 ? 5'd8 : jump == 2'd1 ? 5'd4 : 5'd1);
    wire eol  = wnext > {1'b0, wx1} || (!any && (seen || over != 3'd0));   // rows are convex
    assign p_valid = walking && any;
    assign p_addr  = {wy, wx};
    assign p_z = zcur; assign p_a = acur; assign p_zx = wzx; assign p_ax = wax;
    assign p_rgb = wrgb; assign p_alpha = walpha; assign p_flags = wflags;

    wire [1:0] sh = jump == 2'd2 ? 2'd3 : jump == 2'd1 ? 2'd2 : 2'd0;       // blocks = 1 << sh

    integer q;
    always @(posedge clk) begin
        if (!rst_n) walking <= 1'b0;
        else if (give) begin
            walking <= 1'b1; seen <= 1'b0;
            for (q = 0; q < 3; q = q + 1) begin er[q] <= E[q]; ec[q] <= E[q]; wA[q] <= rA[q]; wB[q] <= rB[q]; end
            zr <= z; zcur <= z; ar <= a; acur <= a;
            wzx <= rzx; wzy <= rzy; wax <= rax; way <= ray;
            wrgb <= rrgb; walpha <= ralpha; wflags <= rflags;
            wx <= x0[5:2]; wx0 <= x0[5:2]; wx1 <= x1[5:2]; wy <= y0[5:0]; wy1 <= y1[5:0];
        end else if (step) begin
            if (eol) begin
                seen <= 1'b0; wx <= wx0; wy <= wy + 6'd1;
                for (q = 0; q < 3; q = q + 1) begin
                    er[q] <= er[q] + {{15{wB[q][16]}}, wB[q], 4'd0};
                    ec[q] <= er[q] + {{15{wB[q][16]}}, wB[q], 4'd0};
                end
                zr <= zr + {{5{wzy[34]}}, wzy}; zcur <= zr + {{5{wzy[34]}}, wzy};
                ar <= ar + {{7{way[20]}}, way}; acur <= ar + {{7{way[20]}}, way};
                if (wy == wy1) walking <= 1'b0;
            end else begin
                seen <= seen | any; wx <= wnext[3:0];
                for (q = 0; q < 3; q = q + 1) ec[q] <= ec[q] + ({{13{wA[q][16]}}, wA[q], 6'd0} << sh);
                zcur <= zcur + ({{3{wzx[34]}}, wzx, 2'd0} << sh);
                acur <= acur + ({{5{wax[20]}}, wax, 2'd0} << sh);
            end
        end
    end
endmodule
`default_nettype wire
