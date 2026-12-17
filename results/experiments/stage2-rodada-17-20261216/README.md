# 17ª síntese

Rodada ECO a partir do banco de 75 µm da 16ª. O limite de fio ficou em 75 µm, a margem de slew em 25% e a de hold em 0,35 ns. O buffer em `wire37493/X` resolveu a violação original de capacitância. As redes de `fanout104` e `fanout10672` zeraram as violações locais de slew.

O resultado final registrou **709 violações de slew**, uma de capacitância em `wire32687/X` e uma de fanout em `wire22025/X`. Setup e hold passaram, DRC, LVS, antena e conectividade ficaram zerados e a netlist passou nos dois boots. A 16ª segue como referência para a comparação. [Métricas](run/final/metrics.json)
