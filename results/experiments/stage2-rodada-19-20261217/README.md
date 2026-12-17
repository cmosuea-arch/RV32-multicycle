# 19ª síntese

A primeira tentativa falhou com DRT-1231 em _65857_/S0 ao repetir o roteamento detalhado. A rodada concluída retomou do checkpoint de 65 µm antes do roteamento detalhado. Trocou apenas os guias de clk_i pelos da rodada de 75 µm e refez o roteamento detalhado do chip inteiro.

O fluxo e os dois boots na netlist final passaram. DRC, LVS, antena e conectividade ficaram zerados. Setup e hold tiveram folgas de +15.902 ns e +163.3 ps. As maiores contagens nos nove cantos foram 681 violações de slew, 0 de capacitância e 0 de fanout.

[Resumo](summary.json) · [Comparação com a 18ª](comparison.json) · [Log da primeira tentativa](tentativas/segundo-roteamento/terminal.log)
