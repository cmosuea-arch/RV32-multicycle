# Pacote de entrega da 19ª síntese

A 19ª rodada é a candidata final da Fase 2 da ChampionCHIP. A execução
aprovada está identificada no commit `0a4cb6d`, com layout, GL e métricas
da rodada de 17/12/2026.

## Arquivos da submissão

- [GDSII comprimido](../run/final/gds/cmos_stage2.gds.gz).
- [Gate-level netlist](../run/final/nl/cmos_stage2.nl.v).
- [config.json](config.json) com os parâmetros efetivos da candidata.
- [SDC](../run/final/sdc/cmos_stage2.sdc), [métricas](../run/final/metrics.json),
  [configuração resolvida](../run/resolved.json), [relatórios e logs](../README.md).
- [Log de validação da GL](../gate-level.log) e [manifesto dos resultados](../SHA256SUMS).

O `config.json` desta pasta aplica o limite de fio de 65 µm, as margens
de slew de 25% e capacitância de 20% e GRT de 0,20 à configuração histórica.
Os caminhos `dir::` referenciam a raiz do clone como `--design-dir`. O
parâmetro da ROM usa a montagem do script `scripts/openlane/environment.sh`.
A ROM convertida está nos snapshots do arquivo integral e também pode ser
obtida pelo alvo `make official-fetch`, com o hash fixado no manifesto.
O fluxo da candidata retomou um checkpoint depois do reparo global de 65 µm
(GRT 0,30) e do timing (GRT 0,20). Os guias de `clk_i` foram reaplicados
antes do primeiro roteamento detalhado. A reprodução por checkpoint e seus
parâmetros constam no [script da rodada 19](../../../../openlane/cmos_stage2/rodada-19/rodar.sh).

A equipe deve reunir ainda o relatório final, o vídeo e os fontes RTL e
testbenches já versionados, conforme a
[decisão registrada no AGENTS.md](../../../../AGENTS.md#335-encerramento-das-20-rodadas-e-entrega-da-fase-2).

## Arquivo integral da rodada

O pacote abaixo contém os quatro diretórios da rodada 19, com a execução
concluída, a tentativa interrompida e os dois preflights. Inclui as vistas
finais completas (GDSII, ODB, DEF, MAG, SPEF, SDF, LEF, SPICE, GL, Liberty,
métricas), estados intermediários, configurações, relatórios, logs, RTL
congelado e entradas do checkpoint referenciadas. O
[catalogo.txt](catalogo.txt) lista todas as entradas do tar, e
[origens.txt](origens.txt) identifica as pastas e arquivos de origem.
A comparação do tar com os arquivos locais passou. Os tamanhos, o número
de partes e o SHA-256 integral estão em [arquivo-integral.json](arquivo-integral.json).

O arquivo TAR compactado com Zstandard foi dividido em partes de até 48 MiB
para transferência pelo Git. Na raiz do clone, use Bash, tar e zstd
para verificar e recuperar o pacote em um diretório novo.

```bash
cd results/experiments/stage2-rodada-19-20261217/entrega
sha256sum --check SHA256SUMS
destino=$(mktemp -d)
cat rodada-19-completa.tar.zst.part-* | zstd -d --long=29 | tar -xf - -C "$destino"
printf 'Rodada restaurada em %s\n' "$destino"
```

Os resultados finais restaurados ficam em
`$destino/build/openlane-stage2-eco/rodada-19.yExmKR/design/runs/run/final/`.
Os arquivos da entrega também podem ser recuperados diretamente dos links
acima. O GDSII descompactado é o arquivo utilizado para a submissão.

O histórico registra 681 violações de slew, zero de capacitância e fanout,
setup e hold aprovados nos nove cantos, DRC, LVS, XOR, antena e conectividade
zerados e dois boots do firmware oficial. O signoff segue pendente por slew
e pela limitação da análise de IR drop sem `VSRC_LOC_FILES`.
