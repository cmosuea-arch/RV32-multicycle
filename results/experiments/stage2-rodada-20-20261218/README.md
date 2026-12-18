# 20ª síntese

A rodada retomou do checkpoint anterior ao reparo pós-GRT. Usou fio de 65 µm, margem de slew de 27%, margem de capacitância de 20%, GRT_ADJUSTMENT de 0,30 no reparo inicial e 0,20 no timing e no roteamento detalhado. Os nove guias de clk_i da 19ª foram reaplicados após a conferência dos terminais.

O fluxo e a simulação da netlist passaram em 3h14min01,528s, conforme o tempo informado no terminal. DRC, LVS, antena e conectividade tiveram zero erros. Setup e hold passaram nos nove cantos, com folgas mínimas de +16,429 ns e +143 ps. O slew passou de 681 para 609 violações e o fanout ficou zerado. A violação de capacitância em _64476_/Y atingiu 17,368 fF para um limite de 15,574 fF no pior canto. A capacitância de clk_i ficou aprovada. A análise de IR drop mantém a limitação registrada de VSRC_LOC_FILES.

## Decisão de entrega

A 19ª é a candidata escolhida no encerramento das sínteses porque preservou capacitância e fanout zerados, com maior folga de hold. A 20ª apresentou o menor número de violações de slew das rodadas registradas.

[Resumo](summary.json) · [Comparação com a 19ª](comparison.json) · [Candidata final](../stage2-rodada-19-20261217/README.md)
