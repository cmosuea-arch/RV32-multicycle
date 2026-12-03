# cmos_stage2

## Objetivo

Fixar um top para a rodada física da Fase 2 e permitir verificar, pelos pinos,
a execução do firmware oficial da revisão `edc7d599`. A configuração reúne
core multiciclo, memórias e monitor de término. O software permanece na ROM.

## Entradas e saídas

| Porta | Direção | Comportamento |
|---|---|---|
| `clk_i` | Entrada | Clock do núcleo na borda de subida |
| `rst_i` | Entrada | Reset síncrono ativo em nível alto. Reinicia o PC e limpa o monitor |
| `done_o` | Saída | Indica término observado pelo monitor. Retém até reset |
| `success_o` | Saída | Indica sucesso quando `done_o=1`. Retém até reset |
| `fault_o` | Saída | Sinaliza falha ou trap terminal do core |

Clock e reset usam os nomes da Tabela 5 do Block Guide (páginas físicas 9–10).
As três saídas são uma decisão CMOS para observar a rodada física. A Figura 1
também indica `rx_i`, `tx_o` e `pins_io[7:0]`. A tabela e o mapa de memória do
guia disponível especificam clock, reset e regiões de memória, mas deixam em
aberto comportamento, registradores e protocolo dos periféricos. A aceitação da
interface de cinco sinais para submissão depende dessa confirmação com a
organização. [Questões oficiais](../architecture/official_questions.md).

## Comportamento e dependências

O módulo parametriza `riscv_top` com `IMEM_WORDS=512`, `DMEM_WORDS=256` e
`IMEM_FILE=ROM_FILE`. O parâmetro `ROM_FILE` aponta por padrão para
`build/official.hex`, preparado pelo conversor com SHA-256 da revisão oficial.

| Região | Intervalo da rodada física | Implementação da configuração |
|---|---|---|
| IMEM | `0x00400000` a `0x004007ff` (2 KiB) | ROM combinacional inicializada com 259 palavras oficiais e preenchimento NOP |
| DMEM | `0x10010000` a `0x100103ff` (1 KiB) | RAM síncrona inferida, com byte enables e sem inicialização por reset |

A Tabela 6 descreve capacidades de até 4 MB e 8 kB. As bases permanecem as do
guia. A imagem oficial completou a execução com a RAM reduzida. Os acessos de
palavra à DMEM em uma execução monitorada foram de `0x10010000` a `0x10010018`.
A configuração física usa a inferência de memória em células padrão, sem macro
SRAM. A síntese e o fluxo físico vão medir o custo dessa escolha. As capacidades
de referência seguem nos parâmetros de `riscv_top` para outras validações.

O monitor espera o commit que escreve `x4=0` em `0x004003e8` e três commits do
loop em `0x004003ec`. Em caso de escrita inválida em x4, quebra da sequência
de loop ou falha/trap do núcleo, indica `done_o=1` com `success_o=0`. Um
travamento sem evento de término é detectado pelo timeout da bancada.

## Diagrama

```mermaid
flowchart LR
    IO["clk_i e rst_i"] --> SOC["riscv_top: core e memórias"]
    IO --> MON["Monitor de x4 e do loop"]
    ROM["Imagem oficial na ROM de 2 KiB"] --> SOC
    SOC -->|"PC, instrução, rd e valor do commit"| MON
    SOC -->|"Falha ou trap"| MON
    MON --> DONE["done_o e success_o"]
    SOC --> FAULT["fault_o"]
```

## Testbench e casos especiais

`make stage2-rtl` usa `tb_stage2`. A bancada verifica dois boots consecutivos
com sucesso em 1026 ciclos cada, retenção das saídas, reset, caminho oficial de
falha, loop incorreto e propagação de instrução ilegal. Com `STAGE2_NETLIST`, verifica os dois
boots por pinos, sem referências internas. O caso oficial separado
`tb_official_firmware` confere os 44 tipos da imagem. A matriz de 47/47 resulta
da regressão RTL, que também cobre as instruções ausentes da imagem oficial.

## Resultado, integração e commit

A bancada faz parte das integrações de `make regression`. A configuração dos
comandos, evidências e etapas do usuário está no roteiro da rodada física.
Síntese da revisão e validação física ainda precisam dos resultados do usuário.
[Roteiro da Fase 2](../../openlane/cmos_stage2/README.md).

## Pendências

Confirmar interface da submissão com a organização, incorporar os diagramas
ChipInventor e revisar os resultados de síntese e fluxo físico. Os resultados
medirão este top, este firmware e estas capacidades de memória.
