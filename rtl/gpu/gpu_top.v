/*
 * gpu_top - the Sunskiff GPU: AXI4-Lite control port, AXI4 memory port.
 *
 * Registers (word access):
 *   00 R  identification "SKF1"
 *   04 R  status {16'b0, 13'b0, fifo_empty, tiles_busy, busy}
 *   08 W  command FIFO; the write waits while the FIFO is full
 *   10 R  pictures finished             1C R  clocks: geometry
 *   14 R  triangles stored              20 R  clocks: tiles
 *   18 R  tile list entries             24 R  triangles dropped (memory full)
 */
`default_nettype none
module gpu_top (
    input  wire        clk,
    input  wire        rst_n,
    // AXI4-Lite slave
    input  wire        s_awvalid, output wire s_awready, input wire [31:0] s_awaddr,
    input  wire        s_wvalid,  output wire s_wready,  input wire [31:0] s_wdata, input wire [3:0] s_wstrb,
    output wire        s_bvalid,  input  wire s_bready,
    input  wire        s_arvalid, output wire s_arready, input wire [31:0] s_araddr,
    output wire        s_rvalid,  input  wire s_rready,  output wire [31:0] s_rdata,
    // AXI4 read master (meshes)
    output wire        m_arvalid, input wire m_arready, output wire [31:0] m_araddr, output wire [7:0] m_arlen,
    input  wire        m_rvalid,  output wire m_rready, input wire [63:0] m_rdata, input wire m_rlast,
    // AXI4 write master (picture)
    output wire        m_awvalid, input wire m_awready, output wire [31:0] m_awaddr, output wire [7:0] m_awlen,
    output wire        m_wvalid,  input wire m_wready,  output wire [63:0] m_wdata, output wire [7:0] m_wstrb, output wire m_wlast,
    input  wire        m_bvalid,  output wire m_bready
);
    localparam REC = 466, TRI_W = 13, BIN_W = 15;

    // ------------------------------------------------------------- registers
    wire        wr, rd;
    wire [7:0]  waddr, raddr;
    wire [31:0] wdata;
    reg  [31:0] rdata;
    wire        fifo_full, fifo_empty;
    wire        is_fifo = waddr[7:2] == 6'h02;
    axil_regs #(.AW(8)) regs (
        .clk(clk), .rst_n(rst_n),
        .s_awvalid(s_awvalid), .s_awready(s_awready), .s_awaddr(s_awaddr), .s_wvalid(s_wvalid), .s_wready(s_wready),
        .s_wdata(s_wdata), .s_wstrb(s_wstrb), .s_bvalid(s_bvalid), .s_bready(s_bready),
        .s_arvalid(s_arvalid), .s_arready(s_arready), .s_araddr(s_araddr), .s_rvalid(s_rvalid), .s_rready(s_rready), .s_rdata(s_rdata),
        .wr(wr), .waddr(waddr), .wdata(wdata), .wstall(is_fifo && fifo_full), .rd(rd), .raddr(raddr), .rdata(rdata));

    // ------------------------------------------------------------- commands
    wire         begin_frame, end_frame, draw, mat_we, sky_we;
    wire [23:0]  arg, ambient, sun, fog_rgb;
    wire [31:0]  word0, word1, fb_addr, sky0, sky_dx, sky_dy;
    wire [161:0] matrix;
    wire [95:0]  trans;
    wire [47:0]  light;
    wire [11:0]  fog_k;
    wire [7:0]   fog_min;
    wire         fetch_busy, vtx_idle, prim_idle, setup_idle, bin_idle, raster_busy, resolve_busy;
    wire         draw_busy  = fetch_busy || !vtx_idle || !prim_idle;
    wire         geom_busy  = draw_busy || !setup_idle || !bin_idle;
    wire         tiles_busy = raster_busy || resolve_busy;

    gpu_cmd cmd (
        .clk(clk), .rst_n(rst_n), .push(wr && is_fifo), .push_data(wdata), .full(fifo_full), .empty(fifo_empty),
        .draw_busy(draw_busy), .geom_busy(geom_busy), .tiles_busy(tiles_busy),
        .begin_frame(begin_frame), .end_frame(end_frame), .draw(draw), .mat_we(mat_we), .sky_we(sky_we),
        .arg(arg), .word0(word0), .word1(word1), .matrix(matrix), .trans(trans), .light(light), .ambient(ambient), .sun(sun),
        .fb_addr(fb_addr), .sky0(sky0), .sky_dx(sky_dx), .sky_dy(sky_dy), .fog_rgb(fog_rgb), .fog_k(fog_k), .fog_min(fog_min));

    // ------------------------------------------------------------- geometry
    wire         v_valid, v_ready, t_valid, t_ready;
    wire [63:0]  f_data;
    wire [7:0]   vr_addr;
    wire [152:0] vr_data;
    gpu_mesh_fetch fetch (
        .clk(clk), .rst_n(rst_n), .start(draw), .addr(word0), .busy(fetch_busy),
        .v_valid(v_valid), .v_ready(v_ready), .v_idle(vtx_idle), .t_valid(t_valid), .t_ready(t_ready), .data(f_data),
        .arvalid(m_arvalid), .arready(m_arready), .araddr(m_araddr), .arlen(m_arlen),
        .rvalid(m_rvalid), .rready(m_rready), .rdata(m_rdata), .rlast(m_rlast));

    gpu_vertex vertex (
        .clk(clk), .rst_n(rst_n), .start(draw), .flat(arg[8]), .matrix(matrix), .trans(trans),
        .v_valid(v_valid), .v_ready(v_ready), .v_data(f_data), .idle(vtx_idle), .raddr(vr_addr), .rdata(vr_data));

    wire         s_valid, s_ready;
    wire [63:0]  s_v0, s_v1, s_v2;
    wire [23:0]  s_rgb;
    wire [7:0]   s_alpha;
    wire [6:0]   s_flags;
    gpu_primitive prims (
        .clk(clk), .rst_n(rst_n), .mat_we(mat_we), .mat_waddr(arg[7:0]), .mat_wdata({word1[6:0], word0}),
        .mat_base(arg[7:0]), .light(light), .ambient(ambient), .sun(sun),
        .t_valid(t_valid), .t_ready(t_ready), .t_data(f_data), .v_raddr(vr_addr), .v_rdata(vr_data),
        .o_valid(s_valid), .o_ready(s_ready), .o_v0(s_v0), .o_v1(s_v1), .o_v2(s_v2),
        .o_rgb(s_rgb), .o_alpha(s_alpha), .o_flags(s_flags), .idle(prim_idle));

    wire           b_valid, b_ready;
    wire [REC-1:0] b_rec;
    gpu_setup #(.REC(REC)) setup (
        .clk(clk), .rst_n(rst_n), .i_valid(s_valid), .i_ready(s_ready), .i_v0(s_v0), .i_v1(s_v1), .i_v2(s_v2),
        .i_rgb(s_rgb), .i_alpha(s_alpha), .i_flags(s_flags), .o_valid(b_valid), .o_ready(b_ready), .o_rec(b_rec), .idle(setup_idle));

    // ------------------------------------------------------------- tiles
    wire [8:0]       tile;
    wire [BIN_W-1:0] t_head, t_tail, node, n_next;
    wire             t_used;
    wire [TRI_W-1:0] n_tri, tidx;
    wire [REC-1:0]   tri_rec;
    wire [TRI_W:0]   st_tris;
    wire [BIN_W:0]   st_bins;
    wire [15:0]      st_drop;
    gpu_binner #(.REC(REC), .TRI_W(TRI_W), .BIN_W(BIN_W)) binner (
        .clk(clk), .rst_n(rst_n), .clear(begin_frame), .i_valid(b_valid), .i_ready(b_ready), .i_rec(b_rec), .idle(bin_idle),
        .tile(tile), .tile_head(t_head), .tile_tail(t_tail), .tile_used(t_used),
        .node(node), .node_tri(n_tri), .node_next(n_next), .tidx(tidx), .tri_rec(tri_rec),
        .tris(st_tris), .entries(st_bins), .dropped(st_drop));

    wire         dbank, bank_done, rbank;
    wire [1:0]   bank_full;
    wire [4:0]   tx;
    wire [3:0]   ty;
    wire         clr_we;
    wire [9:0]   clr_addr, p_addr, px_raddr, px_waddr, rs_raddr;
    wire [23:0]  clr_rgb, p_rgb;
    wire         p_valid, p_ready, p_empty;
    wire [3:0]   p_mask, px_wec, px_wez;
    wire [39:0]  p_z;
    wire [27:0]  p_a;
    wire [34:0]  p_zx;
    wire [20:0]  p_ax;
    wire [7:0]   p_alpha;
    wire [4:0]   p_flags;
    wire [191:0] px_wdata, bank_q0, bank_q1;

    gpu_raster #(.REC(REC), .TRI_W(TRI_W), .BIN_W(BIN_W)) raster (
        .clk(clk), .rst_n(rst_n), .start(end_frame), .busy(raster_busy), .sky0(sky0), .sky_dx(sky_dx), .sky_dy(sky_dy),
        .sky_we(sky_we), .sky_waddr(arg[5:0]), .sky_wdata(word0[23:0]),
        .tile(tile), .tile_head(t_head), .tile_tail(t_tail), .tile_used(t_used), .node(node), .node_tri(n_tri), .node_next(n_next),
        .tidx(tidx), .tri_rec(tri_rec), .bank(dbank), .bank_full(bank_full), .bank_done(bank_done), .tx(tx), .ty(ty),
        .clr_we(clr_we), .clr_addr(clr_addr), .clr_rgb(clr_rgb),
        .p_valid(p_valid), .p_ready(p_ready), .p_addr(p_addr), .p_mask(p_mask), .p_z(p_z), .p_a(p_a), .p_zx(p_zx), .p_ax(p_ax),
        .p_rgb(p_rgb), .p_alpha(p_alpha), .p_flags(p_flags), .p_empty(p_empty));

    gpu_pixel pixel (
        .clk(clk), .rst_n(rst_n), .fog_rgb(fog_rgb), .fog_k(fog_k), .fog_min(fog_min),
        .i_valid(p_valid), .i_ready(p_ready), .i_addr(p_addr), .i_mask(p_mask), .i_z(p_z), .i_a(p_a), .i_zx(p_zx), .i_ax(p_ax),
        .i_rgb(p_rgb), .i_alpha(p_alpha), .i_flags(p_flags), .empty(p_empty),
        .raddr(px_raddr), .rdata(dbank ? bank_q1 : bank_q0), .we_c(px_wec), .we_z(px_wez), .waddr(px_waddr), .wdata(px_wdata));

    // two banks: one is drawn while the other is written out. A full bank belongs to
    // the resolve unit until it is empty, even if the raster unit already waits for it.
    wire [3:0]   wec = clr_we ? 4'hF : px_wec, wez = clr_we ? 4'hF : px_wez;
    wire [9:0]   wad = clr_we ? clr_addr : px_waddr;
    wire [191:0] wda = clr_we ? {4{24'd0, clr_rgb}} : px_wdata;
    gpu_tilebuf bank0 (.clk(clk), .we_c(dbank ? 4'd0 : wec), .we_z(dbank ? 4'd0 : wez), .waddr(wad), .wdata(wda),
                       .raddr(bank_full[0] ? rs_raddr : px_raddr), .rdata(bank_q0));
    gpu_tilebuf bank1 (.clk(clk), .we_c(dbank ? wec : 4'd0), .we_z(dbank ? wez : 4'd0), .waddr(wad), .wdata(wda),
                       .raddr(bank_full[1] ? rs_raddr : px_raddr), .rdata(bank_q1));

    gpu_resolve resolve (
        .clk(clk), .rst_n(rst_n), .fb_addr(fb_addr), .tile_done(bank_done), .tile_bank(dbank), .tile_x(tx), .tile_y(ty),
        .bank_full(bank_full), .busy(resolve_busy), .bank(rbank), .raddr(rs_raddr), .rdata(rbank ? bank_q1 : bank_q0),
        .awvalid(m_awvalid), .awready(m_awready), .awaddr(m_awaddr), .awlen(m_awlen),
        .wvalid(m_wvalid), .wready(m_wready), .wdata(m_wdata), .wstrb(m_wstrb), .wlast(m_wlast), .bvalid(m_bvalid), .bready(m_bready));

    // ------------------------------------------------------------- statistics
    reg [31:0] frames, geom_clk, tile_clk, geom_cnt, tile_cnt;
    reg        tiles_was, counting;
    always @(posedge clk) begin
        tiles_was <= tiles_busy;
        if (!rst_n) begin frames <= 0; geom_clk <= 0; tile_clk <= 0; counting <= 1'b0; tiles_was <= 1'b0; end
        else begin
            if (begin_frame) begin geom_cnt <= 0; counting <= 1'b1; end
            else if (end_frame) begin geom_clk <= geom_cnt; tile_cnt <= 0; counting <= 1'b0; end
            else begin
                if (counting) geom_cnt <= geom_cnt + 1;
                if (tiles_busy) tile_cnt <= tile_cnt + 1;
            end
            if (tiles_was && !tiles_busy) begin frames <= frames + 1; tile_clk <= tile_cnt; end
        end
        case (raddr[7:2])
            6'h00: rdata <= 32'h534B4631;
            6'h01: rdata <= {29'd0, fifo_empty, tiles_busy, !fifo_empty || geom_busy || tiles_busy || end_frame};
            6'h04: rdata <= frames;
            6'h05: rdata <= {{(31-TRI_W){1'b0}}, st_tris};
            6'h06: rdata <= {{(31-BIN_W){1'b0}}, st_bins};
            6'h07: rdata <= geom_clk;
            6'h08: rdata <= tile_clk;
            6'h09: rdata <= {16'd0, st_drop};
            default: rdata <= 32'd0;
        endcase
    end
    wire _unused = &{1'b0, rd, word1[31:7]};
endmodule
`default_nettype wire
