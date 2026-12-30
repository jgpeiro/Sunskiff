/*
 * gpu_cmd - command FIFO and decoder.
 *
 * Takes command words from the CPU, keeps the drawing state (matrix, light, sky,
 * fog) and starts draws. A packet is only decoded when the geometry units no
 * longer need the old state; BEGIN and SKYLUT also wait for the tile units.
 * Packet layout: docs/02_architecture.md, section 5.
 */
`default_nettype none
module gpu_cmd #(
    parameter AW = 10                               // FIFO depth = 2^AW words
) (
    input  wire         clk,
    input  wire         rst_n,
    // from the CPU
    input  wire         push,
    input  wire [31:0]  push_data,
    output wire         full,
    output wire         empty,
    // state of the units behind
    input  wire         draw_busy,                  // mesh fetch, vertex or primitive unit works
    input  wire         geom_busy,                  // draw_busy or triangles still in setup/binner
    input  wire         tiles_busy,                 // raster or resolve works
    // commands
    output reg          begin_frame,                // pulses
    output reg          end_frame,
    output reg          draw,
    output reg          mat_we,
    output reg          sky_we,
    output reg  [23:0]  arg,
    output reg  [31:0]  word0, word1,               // first two payload words
    // state
    output reg  [161:0] matrix,                     // m22..m00, 18 bits each
    output reg  [95:0]  trans,                      // tz, ty, tx
    output reg  [47:0]  light,                      // lz, ly, lx
    output reg  [23:0]  ambient, sun,
    output reg  [31:0]  fb_addr,
    output reg  [31:0]  sky0, sky_dx, sky_dy,
    output reg  [23:0]  fog_rgb,
    output reg  [11:0]  fog_k,
    output reg  [7:0]   fog_min
);
    localparam OP_BEGIN = 8'd1, OP_MATRIX = 8'd2, OP_LIGHT = 8'd3, OP_MATERIAL = 8'd4,
               OP_DRAW = 8'd5, OP_SKY = 8'd6, OP_END = 8'd7;

    // ---- FIFO (first word appears on q one clock after rd advances)
    reg  [31:0] mem [0:(1<<AW)-1];
    reg  [AW:0] wp, rp;
    reg  [31:0] q;
    reg         q_valid;
    wire        pop;
    wire        load = (wp != rp) && (!q_valid || pop);

    assign full  = (wp[AW-1:0] == rp[AW-1:0]) && (wp[AW] != rp[AW]);
    assign empty = (wp == rp) && !q_valid && state == S_HEAD && !draw && !end_frame && !begin_frame;

    always @(posedge clk) begin
        if (push && !full) mem[wp[AW-1:0]] <= push_data;
        if (load) q <= mem[rp[AW-1:0]];
        if (!rst_n) begin
            wp <= 0; rp <= 0; q_valid <= 1'b0;
        end else begin
            if (push && !full) wp <= wp + 1'b1;
            if (load) rp <= rp + 1'b1;
            if (load) q_valid <= 1'b1; else if (pop) q_valid <= 1'b0;
        end
    end

    // ---- decoder
    localparam S_HEAD = 1'b0, S_PAY = 1'b1;
    reg       state;
    reg [7:0] op;
    reg [3:0] idx, len;

    wire [7:0] h_op = q[31:24];
    // a new packet may start when nobody uses the state it changes
    wire clear = !draw_busy && !draw && !begin_frame && !end_frame && !mat_we &&
                 (h_op != OP_BEGIN || (!tiles_busy && !geom_busy)) &&
                 (h_op != OP_SKY   || !tiles_busy) &&
                 (h_op != OP_END   || (!tiles_busy && !geom_busy));
    assign pop = q_valid && (state == S_PAY || clear);

    always @(posedge clk) begin
        begin_frame <= 1'b0; end_frame <= 1'b0; draw <= 1'b0; mat_we <= 1'b0; sky_we <= 1'b0;
        if (!rst_n) state <= S_HEAD;
        else if (pop && state == S_HEAD) begin
            op <= h_op; arg <= q[23:0]; idx <= 4'd0;
            case (h_op)
                OP_BEGIN:    len <= 4'd6;
                OP_MATRIX:   len <= 4'd12;
                OP_LIGHT:    len <= 4'd5;
                OP_MATERIAL: len <= 4'd2;
                default:     len <= 4'd1;
            endcase
            if (h_op == OP_END) end_frame <= 1'b1;
            else if (h_op >= OP_BEGIN && h_op <= OP_SKY) state <= S_PAY;
        end else if (pop) begin
            idx <= idx + 4'd1;
            if (idx == 4'd0) word0 <= q;
            if (idx == 4'd1) word1 <= q;
            case (op)
                OP_BEGIN: case (idx)
                    4'd0: fb_addr <= q;
                    4'd1: sky0    <= q;
                    4'd2: sky_dx  <= q;
                    4'd3: sky_dy  <= q;
                    4'd4: fog_rgb <= q[23:0];
                    default: begin fog_k <= q[11:0]; fog_min <= q[23:16]; end
                endcase
                OP_MATRIX: if (idx < 4'd9) matrix <= {q[17:0], matrix[161:18]};   // shift in
                           else            trans  <= {q, trans[95:32]};
                OP_LIGHT: if (idx < 4'd3)       light   <= {q[15:0], light[47:16]};
                          else if (idx == 4'd3) ambient <= q[23:0];
                          else                  sun     <= q[23:0];
                default: ;
            endcase
            if (idx + 4'd1 == len) begin
                state       <= S_HEAD;
                begin_frame <= op == OP_BEGIN;
                draw        <= op == OP_DRAW;
                mat_we      <= op == OP_MATERIAL;
                sky_we      <= op == OP_SKY;
            end
        end
    end
endmodule
`default_nettype wire
