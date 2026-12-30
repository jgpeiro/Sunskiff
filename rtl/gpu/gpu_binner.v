/*
 * gpu_binner - stores triangles and sorts them into 20 x 15 screen tiles.
 *
 * Every tile has a linked list of triangle numbers in drawing order. A triangle
 * is appended to all tiles its bounding box touches, two clocks per tile. When
 * a memory is full the triangle is dropped and counted.
 */
`default_nettype none
module gpu_binner #(
    parameter REC   = 466,
    parameter TRI_W = 13,                           // 2^13 = 8192 triangles
    parameter BIN_W = 15                            // 2^15 = 32768 list entries
) (
    input  wire             clk,
    input  wire             rst_n,
    input  wire             clear,                  // new picture
    input  wire             i_valid,
    output wire             i_ready,
    input  wire [REC-1:0]   i_rec,
    output wire             idle,
    // read side for the raster unit, one clock latency each
    input  wire [8:0]       tile,
    output reg  [BIN_W-1:0] tile_head, tile_tail,
    output reg              tile_used,
    input  wire [BIN_W-1:0] node,
    output reg  [TRI_W-1:0] node_tri,
    output reg  [BIN_W-1:0] node_next,
    input  wire [TRI_W-1:0] tidx,
    output reg  [REC-1:0]   tri_rec,
    // statistics
    output reg  [TRI_W:0]   tris,
    output reg  [BIN_W:0]   entries,
    output reg  [15:0]      dropped
);
    localparam IDLE = 2'd0, CHECK = 2'd1, LOOK = 2'd2, LINK = 2'd3;
    reg [1:0]     st;
    reg [REC-1:0] rec;
    reg [4:0]     tx;
    reg [3:0]     ty;
    wire [4:0]    tx0 = rec[41:37], tx1 = rec[30:26];              // minx/64, maxx/64
    wire [3:0]    ty0 = rec[19:16], ty1 = rec[9:6];
    wire [5:0]    nx = {1'b0, tx1} - {1'b0, tx0} + 6'd1;
    wire [4:0]    ny = {1'b0, ty1} - {1'b0, ty0} + 5'd1;
    wire [BIN_W+1:0] need = entries + nx * ny;

    assign i_ready = st == IDLE;
    assign idle    = st == IDLE;

    reg [REC-1:0]   recs [0:(1<<TRI_W)-1];
    reg [TRI_W-1:0] n_tri  [0:(1<<BIN_W)-1];
    reg [BIN_W-1:0] n_next [0:(1<<BIN_W)-1];
    reg [BIN_W-1:0] head [0:299];
    reg [BIN_W-1:0] tail [0:299];
    reg [299:0]     used;

    wire [8:0]       wtile = ty * 5'd20 + {4'd0, tx};
    wire             store = st == CHECK && !tris[TRI_W] && need <= (1 << BIN_W);
    wire             link  = st == LINK;
    wire [8:0]       rtile = idle ? tile : wtile;                  // the raster only reads when idle
    wire [BIN_W-1:0] ptr   = entries[BIN_W-1:0];

    always @(posedge clk) begin
        if (store) recs[tris[TRI_W-1:0]] <= rec;
        tri_rec <= recs[tidx];
        if (link) n_tri[ptr] <= tris[TRI_W-1:0];
        node_tri <= n_tri[node];
        if (link && tile_used) n_next[tile_tail] <= ptr;
        node_next <= n_next[node];
        if (link && !tile_used) head[wtile] <= ptr;
        tile_head <= head[rtile];
        if (link) tail[wtile] <= ptr;
        tile_tail <= tail[rtile];
        tile_used <= used[rtile];

        if (!rst_n || clear) begin
            st <= IDLE; used <= 300'd0; tris <= 0; entries <= 0; dropped <= 16'd0;
        end else case (st)
            IDLE:  if (i_valid) begin rec <= i_rec; st <= CHECK; end
            CHECK: begin
                tx <= tx0; ty <= ty0;
                if (store) st <= LOOK;
                else begin dropped <= dropped + 16'd1; st <= IDLE; end
            end
            LOOK:  st <= LINK;
            LINK: begin
                used[wtile] <= 1'b1;
                entries <= entries + 1'b1;
                st   <= LOOK;
                if (tx != tx1) tx <= tx + 5'd1;
                else begin
                    tx <= tx0; ty <= ty + 4'd1;
                    if (ty == ty1) begin st <= IDLE; tris <= tris + 1'b1; end
                end
            end
        endcase
    end
endmodule
`default_nettype wire
