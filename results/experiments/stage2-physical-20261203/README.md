# Rodada de síntese do `cmos_stage2` em 03/12/2026

- O RTL validado corresponde ao commit `b161d6458a0e24ff892b47b42d81e9c88e992ff8`.
- A ROM usa o firmware oficial `edc7d5990d2185942081ee8a6899aa603cc91569`, com SHA-256 conferido na preparação.
- O Intel NUC11TNHi7 roda Ubuntu 24.04.5 LTS x86-64 e tem um Intel Core i7-1165G7 (4 núcleos e 8 threads), 31 GiB de RAM visíveis e 8 GiB de swap. [Inventário e `make doctor`](environment/host.log).

## Validação RTL e síntese genérica

`make regression` aprovou 34 bancadas e lint dos três módulos de topo, com cobertura de 47/47 instruções. O firmware oficial exercitou 44 tipos e atingiu o loop terminal após 252 aposentadorias e 1026 ciclos. Consulte o [manifesto da regressão](regression/regression.json) e o [resultado do firmware](regression/official_firmware.json).

`make stage2-rtl` aprovou dois boots e os casos negativos da interface. `make stage2-synth` gerou 33.751 células genéricas com Yosys 0.33. A simulação da netlist confirmou dois boots completos do firmware oficial, cada um com 1026 ciclos e término verificado pelos pinos. O [manifesto](generic/stage2_synth.json) vincula a [netlist](generic/stage2_netlist.v) à ROM e ao RTL por SHA-256. Consulte o [log de síntese](generic/stage2_synth.log) e o [log da bancada da netlist](generic/stage2_netlist.log).

## Ambiente físico e síntese mapeada

O Docker 29.10.1 executou a imagem `isaiassh/unic-cass-tools:1.1.0` com digest `sha256:09365f902699b6d4549ab51b5542bbcaa1d2b5f2a008228e40c6baa20b45f73f`. O ambiente informou LibreLane v3.0.0rc1 e SKY130A. O Yosys efetivamente usado pelo fluxo mapeado foi o 0.62 (`7326bb7d6641500ecb285c291a54a662cb1e76cf`). Consulte a [checagem do ambiente](environment/stage2-openlane-env-check-terminal.log) e o [smoke no circuito de exemplo](environment/stage2-openlane-env-smoke-terminal.log).

`make stage2-openlane-synth` passou com `DELAY 0` na rodada `20261203T130822983445Z`. A configuração fixou clock de 100 ns, ocupação inicial de 35% e densidade alvo de placement de 45%. A netlist conta 42.737 instâncias, área de células de 560.865,4144 µm² e zero células sem mapeamento, latches inferidos ou erros do verificador de síntese. Consulte o [resumo](synth/summary.json), a [netlist mapeada](synth/run/final/nl/cmos_stage2.nl.v), a [configuração da rodada](synth/config/config.json) e o [log do LibreLane](synth/console.log).

## Implementação física

Na rodada `20261203T130935906351Z`, `make stage2-openlane` exportou GDSII, netlist e métricas. A execução durou cerca de 3h53 e terminou às 13h02 de Manaus com código de erro por violações de hold em sete dos nove cantos. O layout é uma evidência da rodada e o signoff físico permanece pendente. [Resumo original](full/summary.json) · [Log do LibreLane](full/console.log).

| Medida pós-roteamento | Resultado |
|---|---|
| Área do die e do core | 1,64424 mm² e 1,60055 mm² |
| Área de células padrão e ocupação do core | 0,804584 mm² e 50,27% |
| Pior folga de setup a 100 ns | +46,196 ns, no canto `max_ss_100C_1v60` |
| Pior folga de hold | −0,301 ns, no canto `max_tt_025C_1v80`. TNS agregado de −1,508 ns conforme `metrics.json` |
| DRC do roteador, Magic e KLayout | Zero nos três verificadores |
| LVS e antena | Zero erros de LVS e zero nets ou pinos com violações de antena |
| Avisos elétricos | Até 22.298 violações de slew e 235 de capacitância por canto |

A primeira passada do roteador zerou suas violações internas na iteração 16. A checagem seguinte detectou 288 nets e 337 pinos com violações de antena. O OpenROAD executou três rodadas de reparo até o contador final zerar. O log registra também avisos de regras `LEF58_ENCLOSURE` do roteador e de ausência de `VSRC_LOC_FILES` para o modelo de IR drop.

- [GDSII primário compactado](full/run/final/gds/cmos_stage2.gds.gz), [netlist final em nível de portas](full/run/final/nl/cmos_stage2.nl.v) e [configuração resolvida](full/run/resolved.json).
- [Métricas JSON](full/run/final/metrics.json), [métricas CSV](full/run/final/metrics.csv) e [relatório LVS](full/run/70-netgen-lvs/reports/lvs.netgen.rpt).
- [SHA-256 do pacote](SHA256SUMS). Execute `sha256sum -c SHA256SUMS` neste diretório para conferir os bytes arquivados. A extensão `.gz` preserva o conteúdo original dos arquivos grandes.
