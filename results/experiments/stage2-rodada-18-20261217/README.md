# 18ª síntese

Rodada de 65 µm com margem de slew de 25%. A primeira tentativa atingiu `GRT-0116` no reroteamento do reparo de timing. Com `GRT_ADJUSTMENT=0,20`, o primeiro roteamento detalhado terminou. O segundo, após o ECO inicial, atingiu `DRT-1231`. O fluxo final retomou do primeiro roteamento detalhado e, após a queda de energia, do checkpoint anterior ao DRC do Magic.

O resultado final registrou **666 violações de slew**, uma de capacitância em `clk_i` e fanout zero. Setup e hold passaram com folgas de +15,729 ns e +55 ps. DRC, LVS, antena e conectividade ficaram zerados. A netlist passou nos dois boots. [Métricas](run/final/metrics.json)
