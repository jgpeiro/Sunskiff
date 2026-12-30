/*
 * cpu_subsystem - PicoRV32 with firmware memory and an AXI4-Lite master port.
 *
 * Addresses below 128 KB hit the tightly coupled memory (no wait states, thanks
 * to the core's look-ahead signals). Everything else becomes an AXI4-Lite access.
 */
`default_nettype none
module cpu_subsystem #(
    parameter FIRMWARE = "",
    parameter AW       = 15                         // 2^15 words = 128 KB
) (
    input  wire        clk,
    input  wire        rst_n,
    output wire        trap,
    output wire        m_awvalid, input wire m_awready, output wire [31:0] m_awaddr,
    output wire        m_wvalid,  input wire m_wready,  output wire [31:0] m_wdata, output wire [3:0] m_wstrb,
    input  wire        m_bvalid,  output wire m_bready,
    output wire        m_arvalid, input wire m_arready, output wire [31:0] m_araddr,
    input  wire        m_rvalid,  output wire m_rready, input wire [31:0] m_rdata
);
    wire        mem_valid, mem_instr, la_read, la_write;
    wire [31:0] mem_addr, mem_wdata, la_addr, la_wdata, axi_rdata;
    wire [3:0]  mem_wstrb, la_wstrb;
    wire        axi_ready;
    wire        in_tcm = mem_addr[31:AW+2] == 0;

    reg [31:0] ram [0:(1<<AW)-1];
    reg [31:0] ram_q;
    initial if (FIRMWARE != "") $readmemh(FIRMWARE, ram);
    wire       la_local = la_addr[31:AW+2] == 0;
    integer k;
    always @(posedge clk) begin
        if (la_read) ram_q <= ram[la_addr[AW+1:2]];
        if (la_write && la_local)
            for (k = 0; k < 4; k = k + 1) if (la_wstrb[k]) ram[la_addr[AW+1:2]][8*k +: 8] <= la_wdata[8*k +: 8];
    end

    picorv32 #(
        .STACKADDR(32'd4 << AW), .PROGADDR_RESET(32'd0), .ENABLE_FAST_MUL(1), .ENABLE_DIV(1), .BARREL_SHIFTER(1),
        .ENABLE_COUNTERS(0), .ENABLE_COUNTERS64(0), .CATCH_MISALIGN(1), .CATCH_ILLINSN(1), .REGS_INIT_ZERO(1)
    ) core (
        .clk(clk), .resetn(rst_n), .trap(trap),
        .mem_valid(mem_valid), .mem_instr(mem_instr), .mem_ready(mem_valid && (in_tcm || axi_ready)),
        .mem_addr(mem_addr), .mem_wdata(mem_wdata), .mem_wstrb(mem_wstrb), .mem_rdata(in_tcm ? ram_q : axi_rdata),
        .mem_la_read(la_read), .mem_la_write(la_write), .mem_la_addr(la_addr), .mem_la_wdata(la_wdata), .mem_la_wstrb(la_wstrb),
        .pcpi_valid(), .pcpi_insn(), .pcpi_rs1(), .pcpi_rs2(), .pcpi_wr(1'b0), .pcpi_rd(32'd0), .pcpi_wait(1'b0), .pcpi_ready(1'b0),
        .irq(32'd0), .eoi(), .trace_valid(), .trace_data());

    picorv32_axi_adapter adapter (
        .clk(clk), .resetn(rst_n),
        .mem_axi_awvalid(m_awvalid), .mem_axi_awready(m_awready), .mem_axi_awaddr(m_awaddr), .mem_axi_awprot(),
        .mem_axi_wvalid(m_wvalid), .mem_axi_wready(m_wready), .mem_axi_wdata(m_wdata), .mem_axi_wstrb(m_wstrb),
        .mem_axi_bvalid(m_bvalid), .mem_axi_bready(m_bready),
        .mem_axi_arvalid(m_arvalid), .mem_axi_arready(m_arready), .mem_axi_araddr(m_araddr), .mem_axi_arprot(),
        .mem_axi_rvalid(m_rvalid), .mem_axi_rready(m_rready), .mem_axi_rdata(m_rdata),
        .mem_valid(mem_valid && !in_tcm), .mem_instr(mem_instr), .mem_ready(axi_ready),
        .mem_addr(mem_addr), .mem_wdata(mem_wdata), .mem_wstrb(mem_wstrb), .mem_rdata(axi_rdata));
endmodule
`default_nettype wire
