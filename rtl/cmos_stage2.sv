`timescale 1ns/1ps
// Top da rodada física da Fase 2. Executa a imagem oficial fixada no repositório.
module cmos_stage2 #(
    parameter ROM_FILE = "build/official.hex"
)(
    input  wire clk_i,
    input  wire rst_i,
    output reg  done_o,
    output reg  success_o,
    output wire fault_o
);
    // Endereços da revisão edc7d599. A bancada confere com official_meta.hex.
    localparam [31:0] PASS_PC = 32'h004003e8;
    localparam [31:0] LOOP_PC = 32'h004003ec;

    wire core_fault, core_trap, valid, trap_ebreak;
    wire [31:0] pc, instr, data, trap_pc;
    wire [4:0] rd;
    reg final_write;
    reg [1:0] loop_commits;

    riscv_top #(.IMEM_WORDS(512), .DMEM_WORDS(256), .IMEM_FILE(ROM_FILE)) soc (
        .clk_i(clk_i), .rst_i(rst_i),
        .fault_o(core_fault), .commit_valid_o(valid), .commit_pc_o(pc),
        .commit_instr_o(instr), .commit_data_o(data), .commit_rd_o(rd),
        .trap_o(core_trap), .trap_ebreak_o(trap_ebreak), .trap_pc_o(trap_pc)
    );

    assign fault_o = core_fault || core_trap;

    // O x4 do reset vale zero. Só a escrita no PC final e três voltas do loop aprovam.
    always @(posedge clk_i) begin
        if (rst_i) begin
            done_o <= 1'b0;
            success_o <= 1'b0;
            final_write <= 1'b0;
            loop_commits <= 2'd0;
        end else if (!done_o) begin
            if (fault_o) begin
                done_o <= 1'b1;
            end else if (valid) begin
                if (final_write) begin
                    if (pc == LOOP_PC && instr == 32'h0000006f && rd == 0) begin
                        if (loop_commits == 2'd2) begin
                            done_o <= 1'b1;
                            success_o <= 1'b1;
                        end else begin
                            loop_commits <= loop_commits + 2'd1;
                        end
                    end else begin
                        done_o <= 1'b1;
                    end
                end else if (rd == 5'd4) begin
                    if (pc == PASS_PC && instr == 32'h00000213 && data == 0)
                        final_write <= 1'b1;
                    else
                        done_o <= 1'b1;
                end
            end
        end
    end
endmodule
