/*
 * gpu_resolve - averages 2 x 2 samples per pixel, dithers to RGB565 and writes
 * finished tiles to the picture in external memory (AXI4 write master).
 *
 * One pixel row of a tile (32 pixels) is one burst of 8 beats. Two row buffers
 * take turns: one is filled from the tile while the other is sent.
 */
`default_nettype none
module gpu_resolve (
    input  wire         clk,
    input  wire         rst_n,
    input  wire [31:0]  fb_addr,
    input  wire         tile_done,                  // pulse from the raster unit
    input  wire         tile_bank,
    input  wire [4:0]   tile_x,
    input  wire [3:0]   tile_y,
    output reg  [1:0]   bank_full,
    output wire         busy,
    // tile memory
    output wire         bank,
    output wire [9:0]   raddr,
    input  wire [191:0] rdata,
    // AXI4 write channel
    output reg          awvalid,
    input  wire         awready,
    output reg  [31:0]  awaddr,
    output wire [7:0]   awlen,
    output wire         wvalid,
    input  wire         wready,
    output wire [63:0]  wdata,
    output wire [7:0]   wstrb,
    output wire         wlast,
    input  wire         bvalid,
    output wire         bready
);
    // tile positions wait here until their bank is written
    reg [8:0]  pos [0:1];                           // {y, x}
    reg        cur;
    assign bank = cur;
    assign busy = bank_full != 2'b00 || line_full != 2'b00 || pending != 6'd0;

    reg        reading, fill;                       // row buffer being filled
    reg [1:0]  line_full;
    reg        sbuf, sending;                       // row buffer being sent
    reg [31:0] laddr [0:1];
    reg [5:0]  pending;                             // bursts without response
    reg [4:0]  row;
    reg [5:0]  rd;                                  // {word pair, lower sample row}, 32 = finished
    reg [2:0]  beat;
    assign raddr = {row, rd[0], rd[4:1]};

    // ---- read pipeline: upper samples first, then lower
    reg        v1, low1, v2;
    reg [3:0]  col1, col2;
    reg [29:0] sum [0:1];
    reg [15:0] line [0:63];                         // {buffer, pixel}

    function [7:0] ch(input [191:0] w, input [1:0] s, input [1:0] c);
        ch = w[48*s + 8*c +: 8];
    endfunction
    function [3:0] bayer(input [1:0] y, x);
        case ({y, x})
            4'h0: bayer = 4'd0;  4'h1: bayer = 4'd8;  4'h2: bayer = 4'd2;  4'h3: bayer = 4'd10;
            4'h4: bayer = 4'd12; 4'h5: bayer = 4'd4;  4'h6: bayer = 4'd14; 4'h7: bayer = 4'd6;
            4'h8: bayer = 4'd3;  4'h9: bayer = 4'd11; 4'hA: bayer = 4'd1;  4'hB: bayer = 4'd9;
            4'hC: bayer = 4'd15; 4'hD: bayer = 4'd7;  4'hE: bayer = 4'd13; 4'hF: bayer = 4'd5;
        endcase
    endfunction
    function [15:0] pack(input [29:0] s, input [3:0] d);              // s = {r, g, b} sums, 10 bits each
        reg [10:0] r, g, b;
        begin
            r = {1'b0, s[29:20]} + {6'd0, d, 1'b0};
            g = {1'b0, s[19:10]} + {7'd0, d};
            b = {1'b0, s[9:0]}   + {6'd0, d, 1'b0};
            pack = {r[10] ? 5'd31 : r[9:5], g[10] ? 6'd63 : g[9:4], b[10] ? 5'd31 : b[9:5]};
        end
    endfunction

    reg [53:0] up;                                  // two pixels x three channels, 9-bit pair sums
    wire [53:0] pair;
    genvar p, c;
    generate for (p = 0; p < 2; p = p + 1) begin : px
        for (c = 0; c < 3; c = c + 1) begin : ch3
            assign pair[27*p + 9*c +: 9] = ch(rdata, 2*p, c) + {1'b0, ch(rdata, 2*p + 1, c)};
            always @(posedge clk) sum[p][10*c +: 10] <= {1'b0, up[27*p + 9*c +: 9]} + {1'b0, pair[27*p + 9*c +: 9]};
        end
    end endgenerate

    always @(posedge clk) begin
        v1 <= reading && !rd[5]; low1 <= rd[0]; col1 <= rd[4:1];
        if (v1 && !low1) up <= pair;
        v2 <= v1 && low1; col2 <= col1;
        if (v2) begin
            line[{fill, col2, 1'b0}] <= pack(sum[0], bayer(row[1:0], {col2[0], 1'b0}));
            line[{fill, col2, 1'b1}] <= pack(sum[1], bayer(row[1:0], {col2[0], 1'b1}));
        end
    end

    // ---- AXI
    assign awlen  = 8'd7;
    assign wstrb  = 8'hFF;
    assign wvalid = sending;
    assign wlast  = beat == 3'd7;
    assign wdata  = {line[{sbuf, beat, 2'd3}], line[{sbuf, beat, 2'd2}], line[{sbuf, beat, 2'd1}], line[{sbuf, beat, 2'd0}]};
    assign bready = 1'b1;

    wire [8:0]  y = {pos[cur][8:5], row};
    wire [18:0] pix = y * 10'd640 + {9'd0, pos[cur][4:0], 5'd0};

    wire line_done = reading && rd[5] && !v1 && !v2;
    wire sent      = sending && wready && wlast;

    always @(posedge clk) begin
        if (tile_done) pos[tile_bank] <= {tile_y, tile_x};
        if (line_done) laddr[fill] <= fb_addr + {12'd0, pix, 1'b0};
        if (!rst_n) begin
            bank_full <= 2'b00; line_full <= 2'b00; cur <= 1'b0; awvalid <= 1'b0; pending <= 6'd0;
            reading <= 1'b0; sending <= 1'b0; fill <= 1'b0; sbuf <= 1'b0; row <= 5'd0;
        end else begin
            if (tile_done) bank_full[tile_bank] <= 1'b1;

            // ---- fill side
            if (!reading) begin
                if (bank_full[cur] && !line_full[fill]) begin reading <= 1'b1; rd <= 6'd0; end
            end else if (!rd[5]) rd <= rd + 6'd1;
            else if (line_done) begin
                reading <= 1'b0; line_full[fill] <= 1'b1; fill <= !fill; row <= row + 5'd1;
                if (row == 5'd31) begin bank_full[cur] <= 1'b0; cur <= !cur; end
            end

            // ---- send side
            if (awvalid && awready) awvalid <= 1'b0;
            if (!sending && line_full[sbuf]) begin
                awvalid <= 1'b1; awaddr <= laddr[sbuf]; sending <= 1'b1; beat <= 3'd0;
            end else if (sending && wready) begin
                beat <= beat + 3'd1;
                if (wlast) begin sending <= 1'b0; line_full[sbuf] <= 1'b0; sbuf <= !sbuf; end
            end
            pending <= pending + {5'd0, sent} - {5'd0, bvalid};
        end
    end
endmodule
`default_nettype wire
