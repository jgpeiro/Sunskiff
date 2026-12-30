/*
 * gpu_mesh_fetch - reads a mesh from external memory (AXI4 read master).
 *
 * The first 64-bit word holds the counts; the following words go to the vertex
 * stream, the rest to the triangle stream. Triangles are held back until the
 * vertex unit is idle, because they refer to transformed vertices.
 * Bursts never cross a 128-byte boundary.
 */
`default_nettype none
module gpu_mesh_fetch (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,
    input  wire [31:0] addr,
    output wire        busy,
    // streams
    output wire        v_valid,
    input  wire        v_ready,
    input  wire        v_idle,                      // all vertices are stored
    output wire        t_valid,
    input  wire        t_ready,
    output wire [63:0] data,
    // AXI4 read channel
    output reg         arvalid,
    input  wire        arready,
    output reg  [31:0] araddr,
    output reg  [7:0]  arlen,
    input  wire        rvalid,
    output wire        rready,
    input  wire [63:0] rdata,
    input  wire        rlast
);
    reg         active, have_head, reading;
    reg  [16:0] total, got, asked;                  // words including the header
    reg  [15:0] nvert, v_left, t_left;

    // ---- request side
    reg  [31:0] next;
    wire [4:0]  chunk = 5'd16 - {1'b0, next[6:3]};  // up to the 128-byte boundary
    wire [6:0]  used;
    wire        room  = used <= 7'd47;
    wire        more  = !have_head ? asked == 17'd0 : asked < total;

    always @(posedge clk) begin
        if (!rst_n) begin
            arvalid <= 1'b0; reading <= 1'b0;
        end else if (start) begin
            next <= addr; asked <= 17'd0; reading <= 1'b0; arvalid <= 1'b0;
        end else begin
            if (active && !arvalid && !reading && more && room) begin
                arvalid <= 1'b1;
                araddr  <= next;
                arlen   <= {3'd0, chunk} - 8'd1;
                next    <= next + {24'd0, chunk, 3'd0};
                asked   <= asked + {12'd0, chunk};
                reading <= 1'b1;
            end
            if (arvalid && arready) arvalid <= 1'b0;
            if (rvalid && rready && rlast) reading <= 1'b0;
        end
    end

    // ---- receive side: header is taken out, surplus words are dropped
    wire beat   = rvalid && rready;
    wire is_hdr = got == 17'd0;
    wire store  = beat && !is_hdr && got < total;
    assign rready = 1'b1;                           // room was checked before asking

    // ---- small FIFO
    reg [63:0] mem [0:63];
    reg [6:0]  wp, rp;
    assign used = wp - rp;
    assign data = mem[rp[5:0]];
    wire avail = wp != rp;
    assign v_valid = avail && v_left != 16'd0;
    assign t_valid = avail && v_left == 16'd0 && v_idle;
    wire take = (v_valid && v_ready) || (t_valid && t_ready);

    assign busy = active;

    always @(posedge clk) begin
        if (store) mem[wp[5:0]] <= rdata;
        if (!rst_n) begin
            active <= 1'b0; wp <= 7'd0; rp <= 7'd0; have_head <= 1'b0; got <= 17'd0;
            v_left <= 16'd0; t_left <= 16'd0; total <= 17'd0;
        end else if (start) begin
            active <= 1'b1; have_head <= 1'b0; got <= 17'd0; wp <= 7'd0; rp <= 7'd0;
            total <= 17'd0; v_left <= 16'd1; t_left <= 16'd1;       // until the header is here
        end else if (active) begin
            if (beat) got <= got + 17'd1;
            if (beat && is_hdr) begin
                have_head <= 1'b1;
                nvert  <= rdata[15:0];
                v_left <= rdata[15:0];
                t_left <= rdata[31:16];
                total  <= 17'd1 + {1'b0, rdata[15:0]} + {1'b0, rdata[31:16]};
            end
            if (store) wp <= wp + 7'd1;
            if (take) begin
                rp <= rp + 7'd1;
                if (v_left != 16'd0) v_left <= v_left - 16'd1; else t_left <= t_left - 16'd1;
            end
            if (have_head && v_left == 16'd0 && t_left == 16'd0 && !reading && !arvalid) active <= 1'b0;
        end
    end
    wire _unused = &{1'b0, nvert};
endmodule
`default_nettype wire
