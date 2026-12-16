# 16ª síntese com limite de 75 µm

A rodada foi retomada antes do reparo pós-roteamento global, com margem de slew de 25%. O roteamento global terminou com overflow zero após inserir 29.507 buffers.

| Métrica | 15ª · 100 µm | 16ª · 75 µm |
|---|---:|---:|
| Slew | 2.548 | 674 |
| Capacitância | 0 | 1 |
| Fanout | 0 | 0 |
| Setup | +37,876 ns | +26,167 ns |
| Hold | +89 ps | +129 ps |

Setup e hold passaram nos nove cantos. DRC, LVS, antena e conectividade ficaram zerados. Os dois boots passaram na netlist final. A violação de capacitância ficou em `wire37493/X`. [Métricas](run/final/metrics.json) · [Log do terminal](terminal.log)
