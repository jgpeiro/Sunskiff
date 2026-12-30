/*
 * video_out - shows an RGB565 picture from external memory on a VGA monitor.
 *
 * hvsync_generator (pixel clock domain) makes the timing. One line ahead of the
 * beam the system clock side reads 640 pixels (10 bursts of 16 beats) into one
 * half of a line buffer; the beam reads the other half. The picture address is
 * taken over at the start of vertical blanking, so pictures never tear.
 *
 *   00 RW  picture address      04 R  number of vertical blanks
 *
 * Outputs: 8 bits per colour, and the Tiny Tapeout VGA Pmod with 2 bits per
 * colour and ordered dithering.
 */
`default_nettype none
module video_out (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        clk_pix,                     // 25 MHz
    output reg         hsync, vsync, de,
    output reg  [7:0]  r, g, b,
    output reg  [7:0]  vga_pmod,                    // {hsync, B0, G0, R0, vsync, B1, G1, R1}
    // AXI4-Lite
    input  wire        s_awvalid, output wire s_awready, input wire [31:0] s_awaddr,
    input  wire        s_wvalid,  output wire s_wready,  input wire [31:0] s_wdata, input wire [3:0] s_wstrb,
    output wire        s_bvalid,  input  wire s_bready,
    input  wire        s_arvalid, output wire s_arready, input wire [31:0] s_araddr,
    output wire        s_rvalid,  input  wire s_rready,  output wire [31:0] s_rdata,
    // AXI4 read master
    output reg         m_arvalid, input wire m_arready, output reg [31:0] m_araddr, output wire [7:0] m_arlen,
    input  wire        m_rvalid,  output wire m_rready, input wire [63:0] m_rdata, input wire m_rlast
);
    // ---------------------------------------------------------- registers
    wire        wr;
    wire [3:0]  waddr, raddr;
    wire [31:0] wdata;
    reg  [31:0] rdata, fb_next, fb_now, blanks;
    axil_regs #(.AW(4)) regs (
        .clk(clk), .rst_n(rst_n),
        .s_awvalid(s_awvalid), .s_awready(s_awready), .s_awaddr(s_awaddr), .s_wvalid(s_wvalid), .s_wready(s_wready),
        .s_wdata(s_wdata), .s_wstrb(s_wstrb), .s_bvalid(s_bvalid), .s_bready(s_bready),
        .s_arvalid(s_arvalid), .s_arready(s_arready), .s_araddr(s_araddr), .s_rvalid(s_rvalid), .s_rready(s_rready), .s_rdata(s_rdata),
        .wr(wr), .waddr(waddr), .wdata(wdata), .wstall(1'b0), .rd(), .raddr(raddr), .rdata(rdata));

    // ---------------------------------------------------------- pixel domain
    reg  [1:0] prst;                                // reset, synchronised to clk_pix
    always @(posedge clk_pix or negedge rst_n)
        if (!rst_n) prst <= 2'b00;
        else        prst <= {prst[0], 1'b1};
    wire       hs, vs, active;
    wire [9:0] hpos, vpos;
    hvsync_generator timing (.clk(clk_pix), .reset(!prst[1]), .hsync(hs), .vsync(vs), .display_on(active), .hpos(hpos), .vpos(vpos));

    // Requests cross to the system clock as toggles; the line number is stable long before and after.
    reg        line_tgl, blank_tgl;
    reg  [8:0] want;
    wire       next_visible = vpos == 10'd524 || vpos < 10'd479;
    always @(posedge clk_pix) begin
        if (!prst[1]) begin line_tgl <= 1'b0; blank_tgl <= 1'b0; end
        else begin
            if (hpos == 10'd8 && next_visible) begin
                want     <= vpos == 10'd524 ? 9'd0 : vpos[8:0] + 9'd1;
                line_tgl <= !line_tgl;
            end
            if (hpos == 10'd0 && vpos == 10'd480) blank_tgl <= !blank_tgl;
        end
    end

    reg [63:0] lines [0:511];                       // {line[0], word 0..159}
    reg [63:0] word;
    reg [1:0]  sel;
    reg        act1, hs1, vs1;
    reg [1:0]  bx, by;
    wire [15:0] px = word[16*sel +: 16];
    wire [7:0]  r8 = {px[15:11], px[15:13]}, g8 = {px[10:5], px[10:9]}, b8 = {px[4:0], px[4:2]};

    function [3:0] bayer(input [1:0] y, x);
        case ({y, x})
            4'h0: bayer = 4'd0;  4'h1: bayer = 4'd8;  4'h2: bayer = 4'd2;  4'h3: bayer = 4'd10;
            4'h4: bayer = 4'd12; 4'h5: bayer = 4'd4;  4'h6: bayer = 4'd14; 4'h7: bayer = 4'd6;
            4'h8: bayer = 4'd3;  4'h9: bayer = 4'd11; 4'hA: bayer = 4'd1;  4'hB: bayer = 4'd9;
            4'hC: bayer = 4'd15; 4'hD: bayer = 4'd7;  4'hE: bayer = 4'd13; 4'hF: bayer = 4'd5;
        endcase
    endfunction
    function [1:0] two(input [7:0] v, input [3:0] d);               // 8 bits -> 2 bits, dithered
        reg [9:0] s;
        begin s = {2'd0, v} * 10'd3 + {2'd0, d, 4'd8}; two = s[9:8]; end
    endfunction
    wire [3:0] dt = bayer(by, bx);
    wire [1:0] r2 = act1 ? two(r8, dt) : 2'd0, g2 = act1 ? two(g8, dt) : 2'd0, b2 = act1 ? two(b8, dt) : 2'd0;

    always @(posedge clk_pix) begin
        word <= lines[{vpos[0], hpos[9:2]}];        // hsync/vsync are one clock behind hpos: same delay
        sel <= hpos[1:0]; act1 <= active; bx <= hpos[1:0]; by <= vpos[1:0];
        hsync <= hs; vsync <= vs; de <= act1;
        r <= act1 ? r8 : 8'd0; g <= act1 ? g8 : 8'd0; b <= act1 ? b8 : 8'd0;
        vga_pmod <= {hs, b2[0], g2[0], r2[0], vs, b2[1], g2[1], r2[1]};
    end

    // ---------------------------------------------------------- system domain
    reg [2:0]  ls, bs;                              // toggle synchronisers
    wire       line_go = ls[2] ^ ls[1], blank_go = bs[2] ^ bs[1];
    reg        fetching, waiting, half;
    reg [3:0]  burst;
    reg [7:0]  pos;
    wire [19:0] offset = want * 11'd1280;
    assign m_arlen  = 8'd15;
    assign m_rready = 1'b1;

    always @(posedge clk) begin
        if (m_rvalid) lines[{half, pos}] <= m_rdata;
        rdata <= raddr[2] ? blanks : fb_next;
        if (!rst_n) begin
            ls <= 3'd0; bs <= 3'd0; fetching <= 1'b0; waiting <= 1'b0; m_arvalid <= 1'b0;
            fb_next <= 32'd0; fb_now <= 32'd0; blanks <= 32'd0;
        end else begin
            ls <= {ls[1:0], line_tgl}; bs <= {bs[1:0], blank_tgl};
            if (wr && waddr == 4'd0) fb_next <= wdata;
            if (blank_go) begin fb_now <= fb_next; blanks <= blanks + 32'd1; end

            if (line_go) begin
                fetching <= 1'b1; burst <= 4'd0; pos <= 8'd0; half <= want[0];
                m_araddr <= fb_now + {12'd0, offset};
            end else if (fetching && !waiting) begin
                m_arvalid <= 1'b1; waiting <= 1'b1;
            end
            if (m_arvalid && m_arready) m_arvalid <= 1'b0;
            if (m_rvalid) begin
                pos <= pos + 8'd1;
                if (m_rlast) begin
                    waiting <= 1'b0; burst <= burst + 4'd1; m_araddr <= m_araddr + 32'd128;
                    if (burst == 4'd9) fetching <= 1'b0;
                end
            end
        end
    end
endmodule
`default_nettype wire
