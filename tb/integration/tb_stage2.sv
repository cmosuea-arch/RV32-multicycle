`timescale 1ns/1ps
// A mesma prova por pinos roda no RTL e na netlist. O RTL também testa as falhas.
module tb_stage2;
    reg clk = 0;
    reg rst = 1;
    wire done, success, fault;
    integer boot, cycles;

    always #5 clk = ~clk;
    cmos_stage2 dut (.clk_i(clk), .rst_i(rst), .done_o(done),
                     .success_o(success), .fault_o(fault));

    task reset_top;
        begin
            @(negedge clk); rst = 1;
            @(posedge clk); #1;
            if ({done, success, fault} !== 3'b000) $fatal(1, "stage2 reset");
        end
    endtask

    task run_to_done(input expected_success, input expected_fault);
        begin
            @(negedge clk); rst = 0;
            begin : waiting
                for (cycles = 1; cycles <= 20000; cycles = cycles + 1) begin
                    @(posedge clk); #1;
                    if (done !== 1'b1 && success !== 1'b0)
                        $fatal(1, "stage2 success asserted before done");
                    if (fault === 1'b1 && !expected_fault)
                        $fatal(1, "stage2 unexpected fault");
                    if (done === 1'b1) begin
                        if ({success, fault} !== {expected_success, expected_fault})
                            $fatal(1, "stage2 expected success=%b fault=%b got %b %b",
                                   expected_success, expected_fault, success, fault);
                        if (expected_success && cycles != 1026)
                            $fatal(1, "stage2 premature or late completion: %0d cycles", cycles);
                        repeat (12) begin
                            @(posedge clk); #1;
                            if ({done, success, fault} !== {1'b1, expected_success, expected_fault})
                                $fatal(1, "stage2 terminal outputs changed");
                        end
                        disable waiting;
                    end
                end
                $fatal(1, "stage2 timeout");
            end
        end
    endtask

`ifndef STAGE2_NETLIST
    reg [31:0] meta [0:5];
    reg [31:0] saved_word;
    integer loop_index;
`endif

    initial begin
`ifndef STAGE2_NETLIST
        $readmemh("build/official_meta.hex", meta);
        if (dut.PASS_PC !== meta[0] || dut.LOOP_PC !== meta[1])
            $fatal(1, "stage2 monitor does not match pinned firmware");
        loop_index = (meta[1] - 32'h00400000) >> 2;
`endif
        for (boot = 0; boot < 2; boot = boot + 1) begin
            reset_top();
            run_to_done(1'b1, 1'b0);
        end
`ifndef STAGE2_NETLIST
        // Simula erros com a ROM de teste. A imagem usada para síntese não é alterada.
        reset_top();
        // Diverge os operandos do primeiro BNE, que leva ao caminho oficial de falha.
        saved_word = dut.soc.instruction_memory.mem[0];
        dut.soc.instruction_memory.mem[0] = 32'h000002b7;
        run_to_done(1'b0, 1'b0);
        reset_top();
        dut.soc.instruction_memory.mem[0] = saved_word;
        // Uma escrita correta em x4 seguida da instrução errada continua sendo falha.
        saved_word = dut.soc.instruction_memory.mem[loop_index];
        dut.soc.instruction_memory.mem[loop_index] = 32'h00000293;
        run_to_done(1'b0, 1'b0);
        reset_top();
        dut.soc.instruction_memory.mem[loop_index] = saved_word;
        dut.soc.instruction_memory.mem[0] = 32'hffffffff;
        run_to_done(1'b0, 1'b1);
        $display("PASS stage2 negative: official failure path, incorrect loop, illegal instruction");
`endif
        $display("PASS stage2: two official boots, 1026 cycles each, x4 and terminal loop verified by pins");
        $finish;
    end
endmodule
