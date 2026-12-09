# Terceira síntese do `cmos_stage2` no NUC

A rodada de 09/12/2026 ocorreu no Intel NUC11TNHi7 e usou o fluxo completo `make stage2-openlane` no LibreLane/SKY130A. A execução `20261209T150508425023Z` começou com `HEAD` em `5906ae5`. Os hashes confirmam que a configuração usada, com as duas margens de reparo em 20%, é a mesma posteriormente versionada em `bdf8baf`. A ROM oficial e o RTL foram vinculados à síntese genérica aprovada, com 33.751 células. [Resumo da execução](summary.json) · [Manifesto da síntese genérica](stage2_synth.json) · [Configuração de entrada](config/source.json) · [Configuração resolvida](run/resolved.json).

## Resultado pós-roteamento

O fluxo retornou `PASS`, exportou o GDSII e a netlist e durou 2h53min46s, das 11h05min08s às 13h58min54s no horário de Manaus. DRC do roteador, Magic e KLayout e LVS ficaram zerados. A área do die foi de 1,64424 mm², com 55,94% de ocupação do core. [Log do terminal](stage2-post-grt-margens20-20261209T150508Z-terminal.log) · [Métricas finais](run/final/metrics.json) · [Relatório LVS](run/72-netgen-lvs/reports/lvs.netgen.rpt).

O período de clock permaneceu em 100 ns, e o alvo de reparo de hold pós-GRT em 0,35 ns. O relatório STA registra zero violações de setup e hold nos nove cantos. A segunda rodada, usada como referência, é `20261209T121336920174Z`, com margens de slew e capacitância de 10%. [STA da terceira rodada](run/57-openroad-stapostpnr/summary.rpt) · [Métricas da segunda rodada](comparison/metrics.json).

| Medida | Segunda rodada, 10% | Terceira rodada, 20% |
|---|---:|---:|
| Pior folga de setup | +47,960 ns | +48,428 ns |
| Pior folga de hold | +0,184 ns | +0,152 ns |
| Violações de slew no pior canto | 21.633 | 21.105 |
| Violações de capacitância no pior canto | 193 | 163 |
| Redes com violações de antena | 2 | 2 |
| Tempo de roteamento detalhado | 1h33min09s | 1h41min53s |
| Tempo total do fluxo | 2h42min07s | 2h53min46s |

O reparo pós-GRT redimensionou 1.332 instâncias e inseriu 40 buffers. As duas redes de antena desta rodada são `net4347` (`_40464_/C`) e `net7852` (`_55266_/A0`), ambas em `met2`. O aceite físico segue pendente por slew, capacitância e antena. [Reparo pós-GRT](run/41-openroad-repairdesignpostgrt/openroad-repairdesignpostgrt.log) · [Relatório de antena](run/48-openroad-checkantennas-1/reports/antenna_summary.rpt).

Para a próxima tentativa, compare as redes do pior canto e trate a antena a partir dos pinos do layout que será reroteado. A validação deve preservar as folgas de setup e hold e repetir as checagens do layout.

- [GDSII primário compactado](run/final/gds/cmos_stage2.gds.gz) e [netlist final em nível de portas](run/final/nl/cmos_stage2.nl.v).
- [Métricas CSV](run/final/metrics.csv) e [tempo medido do roteamento detalhado](run/46-openroad-detailedrouting/runtime.txt).
- [Manifesto SHA-256 do pacote](SHA256SUMS). Execute `sha256sum -c SHA256SUMS` neste diretório para verificar os arquivos. Os GDSII primário e `mag_gds` têm o mesmo hash no resumo, e a cópia primária representa ambos.
