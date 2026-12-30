/*
 * axil_to_axi - lets the 32-bit AXI4-Lite CPU reach the 64-bit AXI4 memory.
 * Every access becomes a burst of one beat on the matching half of the bus.
 */
`default_nettype none
module axil_to_axi (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        s_awvalid, output wire s_awready, input wire [31:0] s_awaddr,
    input  wire        s_wvalid,  output wire s_wready,  input wire [31:0] s_wdata, input wire [3:0] s_wstrb,
    output reg         s_bvalid,  input  wire s_bready,
    input  wire        s_arvalid, output wire s_arready, input wire [31:0] s_araddr,
    output reg         s_rvalid,  input  wire s_rready,  output reg [31:0] s_rdata,
    output reg         m_awvalid, input  wire m_awready, output reg [31:0] m_awaddr, output wire [7:0] m_awlen,
    output reg         m_wvalid,  input  wire m_wready,  output wire [63:0] m_wdata, output wire [7:0] m_wstrb, output wire m_wlast,
    input  wire        m_bvalid,  output wire m_bready,
    output reg         m_arvalid, input  wire m_arready, output reg [31:0] m_araddr, output wire [7:0] m_arlen,
    input  wire        m_rvalid,  output wire m_rready,  input  wire [63:0] m_rdata
);
    reg [31:0] data;
    reg [3:0]  strb;
    reg        wbusy, rbusy;

    assign s_awready = s_awvalid && s_wvalid && !wbusy;
    assign s_wready  = s_awready;
    assign s_arready = !rbusy;
    assign m_awlen = 8'd0;
    assign m_arlen = 8'd0;
    assign m_wlast = 1'b1;
    assign m_wdata = {data, data};
    assign m_wstrb = m_awaddr[2] ? {strb, 4'd0} : {4'd0, strb};
    assign m_bready = 1'b1;
    assign m_rready = 1'b1;

    always @(posedge clk) begin
        if (!rst_n) begin
            wbusy <= 1'b0; rbusy <= 1'b0; s_bvalid <= 1'b0; s_rvalid <= 1'b0;
            m_awvalid <= 1'b0; m_wvalid <= 1'b0; m_arvalid <= 1'b0;
        end else begin
            if (s_awready) begin
                wbusy <= 1'b1; m_awvalid <= 1'b1; m_wvalid <= 1'b1;
                m_awaddr <= s_awaddr; data <= s_wdata; strb <= s_wstrb;
            end
            if (m_awvalid && m_awready) m_awvalid <= 1'b0;
            if (m_wvalid && m_wready) m_wvalid <= 1'b0;
            if (m_bvalid && wbusy) s_bvalid <= 1'b1;
            if (s_bvalid && s_bready) begin s_bvalid <= 1'b0; wbusy <= 1'b0; end

            if (s_arvalid && s_arready) begin rbusy <= 1'b1; m_arvalid <= 1'b1; m_araddr <= s_araddr; end
            if (m_arvalid && m_arready) m_arvalid <= 1'b0;
            if (m_rvalid) begin s_rvalid <= 1'b1; s_rdata <= m_araddr[2] ? m_rdata[63:32] : m_rdata[31:0]; end
            if (s_rvalid && s_rready) begin s_rvalid <= 1'b0; rbusy <= 1'b0; end
        end
    end
endmodule
`default_nettype wire
