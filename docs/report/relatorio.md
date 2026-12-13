# CMOS RISC-V — Relatório técnico da Fase 2

**Versão preliminar 0.10 — 13 de dezembro de 2026**

**Equipe CMOS** · cmosuea-arch/RV32-multicycle. A equipe ainda precisa
confirmar a lista de integrantes, a instituição e a orientação.

**Situação da entrega.** O processador passou nos testes das 47 instruções.
A sétima rodada gerou o layout e a netlist mapeada. O firmware oficial
completou dois boots nessa netlist. O signoff físico segue pendente por
violações de slew, capacitância e fanout [R10, R11].

## 1. Visão Geral do Projeto

### 1.1 Objetivo e arquitetura

A equipe desenvolveu em SystemVerilog um processador RISC-V multiciclo de
32 bits para a Fase 2 da ChampionCHIP. A arquitetura implementa o perfil
RV32I, Zmmul e Xicrc do Block Guide [R1]. O núcleo é de autoria da equipe.

O `riscv_core` reúne PC, IR, registradores, extensão de imediatos, decodificador,
ALU, comparador de desvios, multiplicador, CRC, LSU e controle. O `riscv_top`
liga o núcleo ao decodificador de endereços e às memórias. O `cmos_stage2`
fixa as capacidades para a implementação física e monitora o término do
firmware oficial [R2].

A sequência básica é `FETCH → DECODE → EXECUTE → WRITEBACK`. Loads e stores
acrescentam o estado MEMORY para a DMEM síncrona. O PC avança na aposentadoria
da instrução. O reset síncrono ativo em nível alto reinicia o PC em
`0x00400000`. Acessos inválidos e instruções ilegais levam a FAULT até o reset.

| Memória | Base | riscv_top padrão | cmos_stage2 físico |
|---|---|---|---|
| IMEM, leitura combinacional | 0x00400000 | 4 MiB | 2 KiB |
| DMEM, acesso síncrono | 0x10010000 | 8 KiB | 1 KiB |

O sistema usa ordem little-endian. A IMEM contém instruções e constantes.
A DMEM admite escrita por byte e preserva os dados durante o reset.
O top físico expõe `clk_i`, `rst_i`, `done_o`, `success_o` e `fault_o`.
A confirmação da interface de submissão quanto a UART e GPIO segue aberta [R2].

### 1.2 Desenvolvimento e ferramentas

O desenvolvimento parte dos contratos de interface, reset e memória. Cada
bloco passa por implementação, TB autoverificável, integração e regressão antes
do próximo incremento. A cobertura chegou a **21/47** (aritmética), **29/47** (controle de
fluxo), **37/47** (memória) e **41/47** (Zmmul). Esses marcos correspondem às tags
`isa-21-v1`, `isa-29-v1`, `isa-37-v1` e `isa-41-v1`.

O Make coordena as ferramentas. Os scripts Python geram referências, vetores
determinísticos e programas de teste. O Icarus simula o RTL e as bancadas.
O Verilator verifica o código por lint. GCC e binutils geram o firmware próprio
para RV32I_Zmmul/ILP32. Logs e hashes SHA-256 identificam as versões testadas [R2, R4].

A regressão de 03/12 aprovou 34 testbenches e o lint de três módulos de topo
[R8]. A equipe verificou o término do firmware em RTL, após a síntese genérica
e na netlist mapeada do layout de 11/12. A seção 6 apresenta as evidências.

<!-- pagebreak -->

## 2. Instruções Suportadas

### 2.1 Cobertura e lista por categoria

| Categoria | Esperadas | Implementadas | Cobertura | Instruções implementadas |
|---|---|---|---|---|
| Arithmetic and Logic (Register) | 10 | 10 | 100% | ADD, SUB, SLL, SLT, SLTU, XOR, SRL, SRA, OR, AND |
| Arithmetic and Logic (Immediate) | 9 | 9 | 100% | ADDI, SLTI, SLTIU, XORI, ORI, ANDI, SLLI, SRLI, SRAI |
| Load | 5 | 5 | 100% | LB, LH, LW, LBU, LHU |
| Store | 3 | 3 | 100% | SB, SH, SW |
| Branch | 6 | 6 | 100% | BEQ, BNE, BLT, BGE, BLTU, BGEU |
| Jump | 2 | 2 | 100% | JAL, JALR |
| Upper Immediate | 2 | 2 | 100% | LUI, AUIPC |
| Sistema / Sincronização | 3 | 3 | 100% | FENCE, ECALL, EBREAK (EEI CMOS) |
| Multiplication | 4 | 4 | 100% | MUL, MULH, MULHSU, MULHU |
| CRC | 3 | 3 | 100% | CRCB, CRCH, CRCW |
| **Total** | **47** | **47** | **100%** | **Perfil integrado e verificado** |

O **firmware oficial** exercitou 44 tipos de instrução e terminou com x4 = 0.
FENCE, ECALL e EBREAK usam testes próprios sob o EEI CMOS. Os nomes vêm do
manual RV32I referenciado pelo Block Guide.

A contagem exige decode, execução integrada e regressão, com evidência por
instrução em [R3]. ECALL/EBREAK geram traps precisos, sem aposentadoria.
O ambiente CMOS encerra a execução até reset, sem implementar CSRs.

### 2.2 Convenções das codificações

Os campos das tabelas seguintes estão em binário. O traço indica campo não
usado como discriminador. Seus bits podem fazer parte do imediato. Em shifts
imediatos, funct7 discrimina a operação e shamt tem cinco bits. PASS_B é uma
operação interna da ALU, sem acrescentar instrução à cobertura.

As 47 codificações implementadas foram conferidas com
`docs/isa/coverage.csv`. A matriz contém testes, firmware oficial, marco Git e
caminho da evidência por instrução. Versões Markdown e Excel acompanham o CSV.

<!-- pagebreak -->

### 2.3 Codificação — aritmética e imediatos

| Instrução | Opcode [6:0] | Funct3 [14:12] | Funct7 [31:25] |
|---|---|---|---|
| ADD | 0110011 | 000 | 0000000 |
| SUB | 0110011 | 000 | 0100000 |
| SLL | 0110011 | 001 | 0000000 |
| SLT | 0110011 | 010 | 0000000 |
| SLTU | 0110011 | 011 | 0000000 |
| XOR | 0110011 | 100 | 0000000 |
| SRL | 0110011 | 101 | 0000000 |
| SRA | 0110011 | 101 | 0100000 |
| OR | 0110011 | 110 | 0000000 |
| AND | 0110011 | 111 | 0000000 |
| ADDI | 0010011 | 000 | — |
| SLTI | 0010011 | 010 | — |
| SLTIU | 0010011 | 011 | — |
| XORI | 0010011 | 100 | — |
| ORI | 0010011 | 110 | — |
| ANDI | 0010011 | 111 | — |
| SLLI | 0010011 | 001 | 0000000 |
| SRLI | 0010011 | 101 | 0000000 |
| SRAI | 0010011 | 101 | 0100000 |
| LUI | 0110111 | — | — |
| AUIPC | 0010111 | — | — |

SLT/SLTI comparam com sinal; SLTU/SLTIU, sem sinal. O imediato I é estendido
com sinal inclusive em SLTIU. Deslocamentos por registrador usam rs2[4:0].
LUI forma o imediato U; AUIPC soma esse imediato ao PC da instrução.

<!-- pagebreak -->

### 2.4 Codificação — memória, controle de fluxo e multiplicação

| Instrução | Opcode [6:0] | Funct3 [14:12] | Funct7 [31:25] |
|---|---|---|---|
| BEQ | 1100011 | 000 | — |
| BNE | 1100011 | 001 | — |
| BLT | 1100011 | 100 | — |
| BGE | 1100011 | 101 | — |
| BLTU | 1100011 | 110 | — |
| BGEU | 1100011 | 111 | — |
| JAL | 1101111 | — | — |
| JALR | 1100111 | 000 | — |
| LB | 0000011 | 000 | — |
| LH | 0000011 | 001 | — |
| LW | 0000011 | 010 | — |
| LBU | 0000011 | 100 | — |
| LHU | 0000011 | 101 | — |
| SB | 0100011 | 000 | — |
| SH | 0100011 | 001 | — |
| SW | 0100011 | 010 | — |
| MUL | 0110011 | 000 | 0000001 |
| MULH | 0110011 | 001 | 0000001 |
| MULHSU | 0110011 | 010 | 0000001 |
| MULHU | 0110011 | 011 | 0000001 |

### 2.5 Codificação — Xicrc

| Instrução | Opcode [6:0] | Funct3 [14:12] | Funct7 [31:25] |
|---|---|---|---|
| CRCB | 0110011 | 000 | 1000000 |
| CRCH | 0110011 | 001 | 1000000 |
| CRCW | 0110011 | 010 | 1000000 |

O firmware oficial usa rs1 para os dados e rs2 para o CRC anterior. O cálculo
começa pelo byte mais significativo dos 8, 16 ou 32 bits selecionados. O
CRC-16/CCITT-FALSE usa polinômio 0x1021 e semente 0xFFFF por software, sem
reflexão ou XOR final. A mensagem 12 34 56 78 90 AB CD EF produz 0x1E82 nos
três tamanhos. A sequência ASCII 123456789 produz 0x29B1 [R3, R7].

### 2.6 Codificação — sistema/sincronização

| Instrução | Opcode [6:0] | Funct3 [14:12] | Palavra / campos adicionais |
|---|---|---|---|
| FENCE | 0001111 | 000 | fm/pred/succ; exemplo 0x0ff0000f |
| ECALL | 1110011 | 000 | Palavra exata 0x00000073 |
| EBREAK | 1110011 | 000 | Palavra exata 0x00100073 |

FENCE preserva a ordem serial sem escrita. Traps expõem trap_o, trap_ebreak_o
(0=ECALL, 1=EBREAK) e trap_pc_o. Não há retorno de trap neste EEI [R2, R3].

<!-- pagebreak -->

## 3. Datapath

### 3.1 Operandos, execução e writeback

Os três painéis foram conferidos com o RTL em 27/10/2026. Nomes iguais
identificam a mesma rede entre blocos/painéis. Fontes vetoriais: [R2].

![Figura F01-A: operandos, execução e writeback](../architecture/figures/datapath-execution.png)

**Figura F01-A.** Muxes selecionam operandos e resultado; result_q captura em
EXECUTE; writeback escolhe resultado ou load. CRC é opcional, habilitado por padrão com o contrato oficial.

<!-- pagebreak -->

### 3.2 Próximo PC, LSU e memórias

![Figura F01-B: próximo PC, LSU e memórias](../architecture/figures/datapath-memory.png)

**Figura F01-B.** O alvo de JALR tem bit 0 zerado. next_pc_q captura o próximo
endereço; PC atualiza em retire. A LSU formata loads/stores e gera byte write.
O decoder seleciona a memória e protege a ROM. Endereço de dados é conservado
em MEMORY e WRITEBACK de load/store; o store não repete escrita em WRITEBACK.

<!-- pagebreak -->

### 3.3 Controle e sincronização

![Figura F01-C: decode, FSM, enables e observação](../architecture/figures/datapath-control.png)

**Figura F01-C.** Decoder gera seleções/classes; FSM e lógica do core geram
enables e oe/we/bw. Instruções sem acesso a dados usam quatro ciclos;
loads/stores, cinco. ECALL/EBREAK entram em TRAP sem commit; trap_* informa
PC/motivo ao EEI. FAULT indica erro. Ambos retêm estado até reset; os sinais
de observação não definem a pinagem final.

<!-- pagebreak -->

## 4. Módulos e Testbenches

### 4.1 Datapath básico e multiplicação

Arquivos: `rtl/<módulo>.sv`, `docs/modules/<módulo>.md` e bancadas em `tb/`.
Dados são de 32 bits; índices RF, de 5 bits. Os testes abaixo passaram na regressão de 03/12 [R8]. Os diagramas ChipInventor por módulo serão
incorporados após sua entrega pelo colaborador responsável.

| Módulo | Função | TB principal | Casos verificados |
|---|---|---|---|
| alu | 11 operações combinacionais; seletor de 4 bits | tb_alu | 18.304 vetores; extremos, overflow modular, shifts e signed/unsigned |
| regfile | 32×32; duas leituras combinacionais, escrita síncrona; x0 fixo | tb_regfile | Escrita/leitura, 1.024 pares, x0, enable e reset |
| imm_ext | Reconstrução e extensão dos formatos I/S/B/U/J | tb_imm_ext | 5.102 vetores; extremos, bits e sinal |
| pc | Endereço atual e PC+4; atualização habilitada e reset | tb_pc | Sequência, retenção, alvos, wrap e reset |
| ir | Captura habilitada em FETCH e retenção da instrução | tb_ir | Captura/retenção, sequência e reset |
| imem | ROM combinacional parametrizável; arquivo completo ou zeros | tb_imem | Conteúdo, enable, alinhamento e limites |
| branch_comp | Igualdade e ordem signed/unsigned conforme funct3 | tb_branch_comp | 9.152 vetores; limites e condições tomadas/não tomadas no core |
| multiplier | Partes baixa/alta de produtos signed, mixed e unsigned | tb_multiplier | 18.304 vetores; zero, -1, extremos e quatro operações Zmmul |

Integrações progressivas: `tb_rf_alu`, `tb_ir_imm`, `tb_fetch`, `tb_pc_alu`,
`tb_branch_pc`, `tb_datapath` e `tb_mult_rf`. Elas verificam conexões e enables
antes da execução completa no core. A especificação detalhada de entradas,
saídas, dependências e casos especiais permanece em [R2].

**Diagramas a inserir nesta seção:** F02–F08 e F14, produzidos no ChipInventor,
com pinos e larguras legíveis. Os painéis podem agrupar módulos relacionados.

<!-- pagebreak -->

### 4.2 Memória, controle e integração

| Módulo | Função | TB principal | Casos verificados |
|---|---|---|---|
| lsu | Seleção/extensão de loads; posicionamento/máscara de stores | tb_lsu | 8.960 vetores; byte/half/word, offsets, sinal e alinhamento |
| dmem | Leitura/escrita síncronas; preserva bytes não selecionados | tb_dmem | 256 combinações posição/máscara, read-first e limites |
| address_decoder | Seleção IMEM/DMEM, retorno, controles e proteção da ROM | tb_address_decoder | 768 combinações faixa/pedido/máscara |
| decoder | Decodifica opcode/funct3/funct7; Xicrc habilitado | tb_decoder | 131.138 palavras por perfil; SYSTEM exatas/vizinhas e demais campos |
| control_unit | FSM multiciclo com FAULT e TRAP terminais | tb_control_unit | Transições, classes, falhas e reset |
| crc | CRC-16 Xicrc combinacional; 1/2/4 bytes | tb_crc | 18.304 vetores e respostas 29B1/1E82 |
| riscv_core | Integra execução, controle e barramento compartilhado | tb_isa; tb_core_system | PC/RF por aposentadoria; FENCE ordenada e traps precisos |
| riscv_top | Liga core, decoder de endereços e memórias | tb_official_firmware; tb_memory_faults | Firmware, acessos e bloqueio de efeitos inválidos |
| simple_system | Sistema pequeno com CRC e saídas de término/sucesso/falha | tb_simple_system | Nove cenários de boot/reset/assinatura/falha/trap |
| cmos_stage2 | Integra o sistema à ROM oficial e ao monitor de término | tb_stage2 | Dois boots, reset, retenção, falha oficial, loop incorreto e instrução ilegal em RTL |

**Regressão de 03/12.** Passaram 14 bancadas unitárias, 20 de integração
e o lint de três módulos de topo [R8]. O teste `tb_stage2` verifica a
sequência final de escrita em x4 e o laço terminal. Na simulação da
netlist mapeada, a bancada observa o resultado pelos pinos [R11].

**Cobertura dirigida.** Na campanha de 27/10, `tb_isa` verificou 88.794
aposentadorias e 46 stores. A integração de CRC executou 2.146 operações
em 32.930 aposentadorias. Os testes de sistema exercitaram 512 FENCE,
256 ECALL e 256 EBREAK [R4, R7].

Os modelos Python geram os valores de referência. Cada bancada compara
as saídas do RTL com os valores esperados. O executor sinaliza erro em
caso de divergência, timeout ou ausência de confirmação de sucesso.
Os manifestos vinculam os resultados às fontes por SHA-256.

**Diagramas pendentes.** F09–F13, F15–F18 e F18-B para o top físico `cmos_stage2`.

<!-- pagebreak -->

## 5. Resultados OpenLane

### 5.1 Implementação física do cmos_stage2

A equipe selecionou a rodada `20261211T144510194176Z`, de 11/12/2026,
para a revisão de entrega. O fluxo Classic do LibreLane v3.0.0rc1 usou
SKY130A, biblioteca `sky130_fd_sc_hd`, período de 100 ns e a ROM oficial
`edc7d599`. A execução partiu do commit `fd65a45` com a configuração
arquivada em [R10]. O fluxo concluiu em cerca de 2 h 26 min.

| Medida da sétima rodada | Resultado pós-roteamento |
|---|---|
| Área total do die | **1,64424 mm²** |
| Área do núcleo físico | 1,60055 mm² |
| Área das células padrão | 0,930072 mm² |
| Ocupação final do núcleo | **58,11%** |
| Pior folga de setup | +47,045 ns em max_ss_100C_1v60 |
| Pior folga de hold | +0,196 ns em max_ff_n40C_1v95 |
| DRC do roteador, Magic e KLayout | 0 violações nos três verificadores |
| LVS, antena e conectividade | 0 erros de LVS, 0 redes e pinos com antena, 0 pinos desconectados |

A ocupação final corresponde à razão entre a área das células padrão e a
área do núcleo. A configuração inicial usou ocupação de 35% no floorplan
e densidade alvo de 45% no posicionamento. O STA com parasitas extraídos
aprovou setup e hold nos nove cantos analisados [R10].

### 5.2 Evolução do fechamento físico

Em 02/12, a síntese com `AREA 0` parou no ABC com código 137. Em 03/12,
a síntese mapeada com `DELAY 0` no Intel NUC gerou 42.737 instâncias e
560.865,4144 µm² de células, sem latches inferidos ou células sem mapeamento.
Após o roteamento, os caminhos de `rst_i` falharam em hold em sete cantos. O reparo pós-roteamento global passou a usar margem de hold de
0,35 ns, com o reset temporizado e o período de 100 ns preservados [R8, R9].

| Rodada e ajuste | Hold (ns) | Antena | Slew | Capacitância | Fanout |
|---|---|---|---|---|---|
| 1 · 03/12 · inicial | −0,301 | 0 | 22.298 | 235 | 213 |
| 2 · 09/12 · margens de 10% | +0,184 | 2 | 21.633 | 193 | 236 |
| 3 · 09/12 · margens de 20% | +0,152 | 2 | 21.105 | 163 | 237 |
| 4 · 10/12 · até 5 reparos de antena | +0,152 | 0 | 21.107 | 164 | 237 |
| 5 · 10/12 · fio de 300 µm | +0,183 | 0 | 17.734 | 49 | 199 |
| 6 · 11/12 · fio de 250 µm | +0,083 | 0 | 16.155 | 18 | 195 |
| **7 · 11/12 · fio de 200 µm e CTS** | **+0,196** | **0** | **13.217** | **4** | **4** |

A tabela mostra a menor folga de hold, o número de redes com antena e o
máximo de violações por canto para cada limite elétrico. O comprimento
indicado é o limite usado pelo reparo pós-roteamento global. Da sexta para a sétima rodada,
a equipe manteve o mesmo RTL, a ROM e as restrições de timing [R8–R10].

<!-- pagebreak -->

### 5.3 Layout da rodada selecionada

![Figura F19 — Metais do cmos_stage2 em SKY130A](cmos-stage2-f19.png)

**Figura F19.** Vista superior do GDSII de `cmos_stage2`, rodada
`20261211T144510194176Z`. A exportação no KLayout mostra as camadas
met1 a met5 na extensão do die, cerca de 1,277 × 1,288 mm [R10].

**Efeito dos ajustes.** Da sexta para a sétima rodada, a equipe reduziu o
limite de fio de 250 para 200 µm, limitou cada grupo da árvore de
clock (CTS) a cinco cargas e elevou a margem de slew para 25%. Em conjunto, os ajustes
reduziram as violações de slew em 18,2%, de capacitância em 77,8% e de
fanout em 97,9%. A ocupação passou de 56,80% para 58,11%.

**Signoff pendente.** O canto `max_ss_100C_1v60` concentrou 13.217 violações
de slew e quatro de capacitância. Quatro saídas de buffers apresentaram
11 cargas para um limite de 10. A análise de queda de tensão é preliminar
pela ausência de posições explícitas das fontes de alimentação [R10].

<!-- pagebreak -->

## 6. Firmware Demo

### 6.1 Firmware próprio e evidência disponível

`start.S` configura a pilha, copia .data, limpa .bss e chama main. O script `link.ld`
posiciona código/dados. GCC/binutils geram RV32I_Zmmul/ILP32. O programa testa
boot, dados, pilha, chamadas, loops, memória e multiplicação. O startup escreve
o retorno em `0x10011ff0`. O TB confere a assinatura e a palavra da RAM.

O log de 17/10/2026 registra a execução no RTL `7ddc6bf` [R6].

```text
PASS firmware: signature 600dc0de, 598 retirements, 2579 cycles
```

O experimento simple_system também executa firmware próprio com os três CRCs.
Usa assinatura em `0x100103f0`, ROM 2 KiB e RAM 1 KiB, e passou nos nove cenários RTL atuais. A netlist de referência é histórica [R4, R5].

### 6.2 Firmware oficial

**PASS na simulação RTL**, revisão upstream edc7d599. Imagem publicada de
259 palavras, incluindo constantes, carregada na IMEM sem remontagem. O TB
exige a escrita final de x4=0 e três commits no loop para distinguir o término do reset.
O log e a captura de 27/10 estão em [R7]. A regressão de 03/12 confirmou
o mesmo resultado [R8].

```text
PASS official_firmware: x4=00000000, 252 retirements, 1026 cycles,
CRC=16, ISA=44, terminal loop verified
```

### 6.3 Verificação após síntese e roteamento

| Nível | Evidência | Resultado |
|---|---|---|
| RTL do sistema | tb_official_firmware | 44 tipos de instrução, 16 CRCs, x4 = 0 e laço final confirmado |
| Netlist genérica | Yosys 0.33, 33.751 células | Dois boots de 1.026 ciclos cada |
| Netlist mapeada da sétima rodada | tb_stage2 e modelos funcionais SKY130A | Dois boots de 1.026 ciclos cada, com sucesso observado pelos pinos |

O monitor de `cmos_stage2` reconhece a escrita de zero em x4 no PC
`0x004003e8` e exige três instruções consecutivas do laço em `0x004003ec`.
A bancada confirma `done_o=1`, `success_o=1` e `fault_o=0` e verifica a
estabilidade dessas saídas por mais 12 bordas de subida antes de concluir.

A simulação conferida em 13/12 usou a netlist `cmos_stage2.nl.v` da rodada de 11/12,
com modelos funcionais de atraso zero, sem anotação de atrasos por SDF. A verificação temporal correspondente
está no STA pós-roteamento da seção 5. O trecho abaixo reproduz a saída da
bancada na simulação em nível de portas [R10, R11].

```text
PASS stage2: two official boots, 1026 cycles each, x4 and terminal loop verified by pins
```

<!-- pagebreak -->

### 6.4 Waveform do firmware oficial

![Figura F21: término real do firmware oficial](../../results/experiments/isa-47-20261027/official-success.png)

**Figura F21 — Janela de 10.090–10.266 ns da captura de 27/10/2026.**
Na borda de **10.145 ns**, WRITEBACK conclui a instrução no PC 004003E8,
escrevendo x4=0. O TB confirma o RF e observa três commits do loop em 004003EC;
fault permanece zero. A execução total tem 252 commits, 1026 ciclos e 16 CRCs.

O traçado vem das mudanças reais do VCD, com escala 1 ps/tick e clock do TB de
10 ns. A conferência usa valores anteriores à borda, antes dos NBAs, e reconcilia
VCD/log em ciclos, commits, CRCs e término. Não mede frequência máxima física.
Captura, logs e verificação estão em [R7]. As figuras e o VCD do firmware próprio
continuam preservados em [R6] como apoio ao vídeo, fora deste PDF.

<!-- pagebreak -->

### 6.5 Referências e evidências

**[R1] ChampionCHIP, 2026, versão 1.0.**
[Guia de Submissão e Block Guide](../../Champion-chip-guia-fase-2.pdf),
páginas físicas 2–4 e 6–23. Limite: PDF de 20 páginas. Hash e conferência dos
requisitos: [conformidade.md](conformidade.md).

**[R2] Arquitetura e método.** [AGENTS.md](../../AGENTS.md),
[interfaces](../architecture/interfaces.md), [mapa](../architecture/memory_map.md),
[decisões](../architecture/decisions.md), [pendências oficiais](../architecture/official_questions.md),
[esclarecimentos de 20/10](../architecture/clarifications_20261020.md),
[módulos](../modules/), [top físico](../modules/cmos_stage2.md), [datapath](../architecture/block_diagram.md) e
[fontes das figuras](../architecture/figures/README.md).

**[R3] ISA.** [Matriz CSV](../isa/coverage.csv), [versão legível](../isa/coverage.md),
[contrato CRC](../architecture/crc.md), [EEI CMOS](../architecture/system.md) e
[matriz experimental](../isa/experimental_crc.md).

**[R4] Verificação.** [Alcance dos testes](../verification.md),
[manifesto da rodada completa](../../results/experiments/isa-47-20261027/logs/regression.json),
[evidências ISA atuais](../../results/experiments/isa-47-20261027/README.md),
[Makefile](../../Makefile), [roteiro](../testing_roadmap.md) e
[laboratório](../../labs/rtl-to-gds/README.md).

**[R5] Síntese e ambiente físico.** [Registro simple_system](../../results/experiments/simple/README.md),
[resumo Yosys](../../results/experiments/simple/simple_synth.json),
[log da netlist](../../results/experiments/simple/simple_netlist.log) e
[smoke do ambiente](../../results/openlane/environment-smoke.md).

**[R6] Captura própria, 17/10/2026.**
[Registro](../../results/experiments/firmware-wave/README.md),
[snapshot/hashes](../../results/experiments/firmware-wave/capture.json),
[verificação do VCD](../../results/experiments/firmware-wave/waveform.json),
[log](../../results/experiments/firmware-wave/tb_firmware.wave.log) e
[VCD comprimido](../../results/experiments/firmware-wave/smoke.vcd.gz).

**[R7] Firmware oficial e validação, 27/10/2026.**
[Origem/revisão/hashes](../../firmware/official/source.json),
[registro da rodada](../../results/experiments/isa-47-20261027/README.md),
[log oficial](../../results/experiments/isa-47-20261027/logs/tb_official_firmware.log),
[verificação do VCD](../../results/experiments/isa-47-20261027/waveform.json) e
[VCD comprimido](../../results/experiments/isa-47-20261027/official.vcd.gz).

**[R8] Regressão, síntese e implementação física do cmos_stage2, 03/12/2026.**
[Regressão](../../results/experiments/stage2-physical-20261203/regression/regression.json) e
[registro da rodada, configurações, relatórios, artefatos e hashes](../../results/experiments/stage2-physical-20261203/README.md).

**[R9] Evolução da implementação física.**
[Segunda e terceira rodadas](../../results/experiments/stage2-grt20-20261209/README.md),
[quarta](../../results/experiments/stage2-drt5-20261210/summary.json),
[quinta](../../results/experiments/stage2-wire300-20261210/summary.json) e
[sexta](../../results/experiments/stage2-cts5-wire200-slew25-20261211/comparison/summary.json).
[Histórico de ajustes](../../openlane/cmos_stage2/fechamento-fisico.md).

**[R10] Rodada selecionada, 11/12/2026.**
[Resumo](../../results/experiments/stage2-cts5-wire200-slew25-20261211/summary.json),
[configuração](../../results/experiments/stage2-cts5-wire200-slew25-20261211/config/source.json),
[métricas](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/metrics.json),
[STA](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/57-openroad-stapostpnr/summary.rpt),
[GDSII](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/gds/cmos_stage2.gds.gz),
[netlist](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/nl/cmos_stage2.nl.v) e
[manifesto SHA-256](../../results/experiments/stage2-cts5-wire200-slew25-20261211/SHA256SUMS).

**[R11] Simulação funcional da netlist mapeada, 13/12/2026.**
[Bancada](../../tb/integration/tb_stage2.sv),
[log dos dois boots](../../results/experiments/stage2-gl-20261213/gate-level.log) e
[identificação da netlist e dos modelos](../../results/experiments/stage2-gl-20261213/gate-level.json).

### 6.6 Histórico de revisões

| Revisão | Data | Principais alterações |
|---|---|---|
| 0.7 | 27/10/2026 | Cobertura de 47 instruções e forma de onda do firmware oficial. |
| 0.8 | 03/12/2026 | Primeira implementação física do `cmos_stage2` em SKY130A. |
| 0.9 | 08/12/2026 | Diagnóstico de hold no reset e plano de reparo após o roteamento global. |
| **0.10** | **13/12/2026** | **Comparação das sete rodadas, vista do GDSII e teste funcional da netlist mapeada.** |

O [histórico do relatório](README.md) preserva as revisões anteriores.
