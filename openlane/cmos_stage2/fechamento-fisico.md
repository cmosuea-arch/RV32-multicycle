# Roteiro de fechamento físico do `cmos_stage2`

Execute no host Ubuntu da rodada de 09/12, na raiz do clone, com a imagem
UNIC-CASS e o PDK SKY130A usados no NUC. Este roteiro cobre as violações
medidas e os avisos que podem afetar a validação. Cada ajuste proposto precisa
ser avaliado em uma rodada própria. [Preparação do ambiente](../../AGENTS.md#331-rodada-da-fase-2-em-outra-máquina)

## Referência de comparação

A referência para a próxima tentativa é a [rodada de 300 µm](#melhor-rodada-disponível-em-11122026), `20261210T172620232807Z`. As medições de 09/12 abaixo permanecem como histórico dos testes de antena e reparo elétrico.

A rodada `20261209T150508425023Z` concluiu o fluxo completo com clock de
100 ns, estratégia de síntese `DELAY 0`, margens de reparo de slew e
capacitância de 20% e alvo de hold pós-GRT de 0,35 ns. O commit `bef1083`
arquiva a configuração efetivamente usada, os relatórios e o layout.
Use o mesmo RTL, ROM, SDC, imagem e PDK ao comparar os primeiros ajustes.
[Registro da rodada de 20%](../../results/experiments/stage2-grt20-20261209/README.md)

| Medida final | Referência |
|---|---:|
| Menor folga de setup entre os nove cantos | +48,428 ns |
| Menor folga de hold entre os nove cantos | +0,152 ns |
| Violações no pior canto de slew, capacitância e fanout | 21.105, 163 e 237 |
| Redes e pinos com violação de antena | 2 e 2 |
| Erros de DRC no roteador, Magic e KLayout | 0, 0 e 0 |
| Erros de LVS e pinos desconectados | 0 e 0 |
| Área do die e ocupação do core | 1,64424 mm² e 55,94% |

## Executar e medir uma tentativa

1. Confirme a revisão com `git rev-parse --short HEAD`, confira o ambiente
   com `make openlane-env-check` e veja o espaço em disco com `df -h .`.
   Para um clone novo, prepare também a ROM oficial e o ambiente de simulação.
2. Aplique a alteração da tentativa em `openlane/cmos_stage2/config.json`.
   Confira o arquivo com `python3 -m json.tool openlane/cmos_stage2/config.json`
   e confira a diferença com `git diff -- openlane/cmos_stage2/config.json`.
   Use a melhor configuração já medida como base e mude um ajuste por vez
   para poder atribuir as diferenças ao ajuste testado.
3. Execute o bloco abaixo. O alvo completo já inclui a síntese mapeada.
   Se o executor apontar que falta o manifesto ou que um hash diverge, faça
   `make stage2-synth`, espere o PASS dos dois boots e repita. Para um cache
   sem o firmware oficial, faça `make official-fetch` antes de sintetizar.

```bash
mkdir -p results/logs
set -o pipefail
tentativa=cts5-wire200-slew25
log="results/logs/stage2-${tentativa}-$(date -u +%Y%m%dT%H%M%SZ)-terminal.log"
make stage2-openlane 2>&1 | tee "$log"
```

Troque `tentativa` nas execuções seguintes. Use o diretório impresso em
`Entradas e resultados isolados`. Enquanto estiver analisando a última
execução, o comando abaixo recupera esse caminho do resumo do executor.
Se a preparação falhar antes de criar o diretório, trate o erro exibido
no terminal. Se o fluxo abortar mais tarde, preserve o diretório e abra
o log da primeira etapa com falha.

```bash
run_dir=$(python3 -c 'import json; from pathlib import Path; print(json.loads(Path("results/logs/stage2_openlane.json").read_text())["work"])')
run="$run_dir/design/runs/run"
python3 -m json.tool "$run_dir/summary.json"
rg -n 'DRT_ANTENNA_REPAIR|GRT_ANTENNA_REPAIR|GRT_DESIGN_REPAIR|GRT_RESIZER_HOLD' "$run/resolved.json"
find "$run" \( -name antenna_summary.rpt -o -name summary.rpt -o -name checks.rpt \) -print
```

Se a execução exportou `final/metrics.json`, compare os resultados com os
da rodada de 300 µm. Use o `summary.rpt` do STA **pós-roteamento** para
conferir cada canto e o último relatório de antena de
`OpenROAD.CheckAntennas` para localizar as redes restantes. Os prefixos
numéricos das pastas das etapas podem mudar com a configuração.

```bash
referencia=results/experiments/stage2-wire300-20261210/run/final/metrics.json
python3 - "$referencia" "$run/final/metrics.json" <<'PY'
import json
from pathlib import Path
import sys

baseline, candidate = (json.loads(Path(path).read_text()) for path in sys.argv[1:])
metrics = [
    ('Folga mínima de setup (ns)', 'timing__setup__ws'),
    ('Folga mínima de hold (ns)', 'timing__hold__ws'),
    ('Violações de setup', 'timing__setup_vio__count'),
    ('Violações de hold', 'timing__hold_vio__count'),
    ('Slew no pior canto', 'design__max_slew_violation__count'),
    ('Capacitância no pior canto', 'design__max_cap_violation__count'),
    ('Fanout no pior canto', 'design__max_fanout_violation__count'),
    ('Redes com antena', 'antenna__violating__nets'),
    ('Pinos com antena', 'antenna__violating__pins'),
    ('DRC roteador', 'route__drc_errors'),
    ('DRC Magic', 'magic__drc_error__count'),
    ('DRC KLayout', 'klayout__drc_error__count'),
    ('Erros de LVS', 'design__lvs_error__count'),
    ('Pinos desconectados', 'design__disconnected_pin__count'),
    ('Redes sem parasitas após filtro', 'timing__unannotated_net_filtered__count'),
    ('Área do die (µm²)', 'design__die__area'),
    ('Fração ocupada do core', 'design__instance__utilization'),
]
print(f'{"Medida":40} {"Referência":>14} {"Tentativa":>14}')
for label, key in metrics:
    before = baseline.get(key, 'ausente')
    after = candidate.get(key, 'ausente')
    if isinstance(before, float):
        before = f'{before:.6f}'
    if isinstance(after, float):
        after = f'{after:.6f}'
    print(f'{label:40} {before:>14} {after:>14}')
PY
```

Encare campo ausente como verificação pendente. Registre o ID da rodada,
as entradas, as alterações, o tempo, as métricas e o próximo passo. O
executor aponta para a última tentativa em `results/logs/stage2_openlane.json`.
Guarde o caminho de cada rodada para consultar as anteriores.
[Coleta das evidências](README.md#o-que-enviar-para-o-relatório)

### Busca automática

Para a operação no NUC e o corte da busca antes do envio, siga o
[roteiro atualizado no AGENTS.md](../../AGENTS.md#execução-automática-no-nuc).

No NUC, espere a execução manual em andamento gravar seu `summary.json`
antes de iniciar a busca. A própria busca encontra rodadas completas em
`build/openlane-stage2/` e em `results/experiments/`. Um resultado local
pode servir de referência assim que o resumo e os artefatos estiverem
prontos. A análise de STA precisa cobrir os nove cantos e o RTL, a ROM e
o SDC precisam conferir com o clone. Confira o ambiente e veja o primeiro
ajuste antes de começar.

```bash
make openlane-env-check
make stage2-openlane-tune TUNE_ARGS=--dry-run
```

Para manter a execução no host após desconectar do SSH, abra uma sessão
do `tmux` já na raiz do projeto. Execute o alvo dentro dela e use
`Ctrl+B` seguido de `D` para sair da visualização. Reconecte com
`tmux attach -t stage2-tune`.

```bash
tmux new -s stage2-tune
# Dentro da sessão tmux
make stage2-openlane-tune TUNE_ARGS='--max-runs 4 --max-stalls 3 --max-pairs 1'
```

O limite padrão é de três rodadas novas. O comando acima permite até
quatro, com até uma tentativa combinada (`--max-pairs 1`). A 3 horas por
rodada, quatro tentativas representam cerca de 12 horas de fluxo físico.
Com `--max-runs 0`, a busca segue os limites de progresso, combinações e
ajustes inéditos. Para escolher a referência, passe
`--baseline caminho/summary.json` em `TUNE_ARGS`. Use o caminho
`best.summary` para retomar da melhor execução de uma busca anterior. A
busca consulta as tentativas com métricas finais e entradas correspondentes
para evitar repetições. Se faltar o PASS genérico local, gere-o com
`make stage2-synth` e repita.

Os primeiros testes mudam um parâmetro por rodada. Para antena, o alvo
testa o limite de iterações do reparo detalhado com incrementos de dois até nove e,
se necessário, eleva a margem de reparo em cinco pontos até 20%.
Para slew, testa incrementos de cinco pontos até 45%. Se houver slew,
capacitância ou fanout, testa encurtar o limite de fio em passos de até 25 µm, com piso de 125 µm,
ou parte de 300 µm se faltar um limite. Para capacitância, testa
incrementos de cinco pontos de margem até 40%. Esses intervalos delimitam
o experimento e podem ser insuficientes para eliminar todas as violações.
A configuração de cada tentativa fica isolada. A busca valida que clock,
SDC, limites e checagens continuam de acordo com a configuração do
projeto. RTL, ROM, SDC e imagem Docker precisam corresponder à referência.
[Variáveis de reparo no LibreLane](https://librelane.readthedocs.io/en/latest/reference/step_config_vars.html)

Quando os ajustes isolados se esgotam ou acumulam três rejeições seguidas
(`--max-stalls 3`), a busca pode testar um par. Os dois ajustes precisam
ter resultados comparáveis contra a mesma referência. Por exemplo, uma
margem maior de slew pode reduzir violações de slew e aumentar as de
capacitância, enquanto o encurtamento do fio pode reduzir a capacitância
e piorar slew. Esse par é elegível se as duas rodadas passaram nas checagens
físicas obrigatórias e preservaram as contagens de antena. A combinação é
avaliada no fluxo físico completo, com todas as contagens medidas
juntas. Uma promoção reinicia o contador de rejeições. Use `--max-pairs 0`
para limitar a busca a ajustes isolados.

A referência automática prioriza menos redes e pinos com antena e
depois menos violações de slew, capacitância e fanout no pior canto. Uma
tentativa só substitui a referência da sessão quando reduz pelo menos
uma dessas contagens e preserva ou reduz todas as demais. Setup, hold,
DRC, LVS, conectividade final, malha de alimentação e anotação de parasitas
filtrada precisam continuar aprovados. A referência e cada candidata à
promoção passam pelo testbench `tb_stage2` na netlist mapeada da própria
rodada. A simulação funcional usa os modelos SKY130A da mesma imagem e
confere dois boots de 1.026 ciclos, com o resultado e o laço terminal
observados pelos pinos. O STA pós-roteamento é a evidência de timing.
A busca para em caso de erro de execução sem relatórios finais disponíveis.

O terminal imprime o caminho da sessão em `build/openlane-stage2-tune/`.
O `summary.json` é atualizado antes e depois de cada tentativa, com o foco,
as diferenças por métrica, a duração e a evidência dos dois ajustes quando
houver combinação. O campo `best` identifica a melhor rodada validada e
`best-config.json` guarda sua configuração. Em `version.json` ficam o
commit Git, o estado da árvore de
trabalho, o ID da imagem e os hashes do RTL, ROM, SDC, testbench e scripts
copiados em `project/`. Os diretórios `baseline-check/` e `attempt-NN/`
guardam o `gate-level.log` e o `gate-level.json` das netlists testadas.
O `attempt-NN/summary.json` do executor aponta para a rodada completa em
`build/openlane-stage2/`, onde ficam as entradas congeladas, o manifesto
da síntese genérica, os relatórios de etapas e os artefatos exportados.
Preserve a sessão e os diretórios das rodadas correspondentes para
comparar ou recuperar os resultados após a limpeza do `build/`.

`ZERO_VIOLATIONS` confirma os contadores monitorados zerados, as checagens
físicas aprovadas e o teste funcional da GL aprovado. Use esses registros
para a revisão final de signoff. `LIMIT`, `PLATEAU` e `NO_CANDIDATE`
preservam a melhor rodada validada quando a busca termina com pendências.

## 1. Antena

Na referência, `net4347` em `_40464_/C` e `net7852` em `_55266_/A0`
excederam a razão parcial de 400 em `met2`. A primeira apresentou 756,50
e a segunda 492,17. O roteamento detalhado usou três iterações de reparo
e o contador ainda caía nas últimas iterações.
[Relatório final de antena](../../results/experiments/stage2-grt20-20261209/run/48-openroad-checkantennas-1/reports/antenna_summary.rpt)
· [Log do roteamento detalhado](../../results/experiments/stage2-grt20-20261209/run/46-openroad-detailedrouting/openroad-detailedrouting.log)

1. **Primeiro teste:** adicione `"DRT_ANTENNA_REPAIR_ITERS": 5` ao
   `config.json`. Preserve a margem de antena de 10% da referência.
   Confirme o limite efetivo em `resolved.json` e as iterações executadas
   no log de `OpenROAD.DetailedRouting`. O teste passa quando o relatório
   final aponta zero redes e pinos com violação.
2. **Se as violações ainda caírem até o limite de iterações:** avalie
   mais uma tentativa com limite maior. Se novas violações aparecerem
   durante o roteamento detalhado, teste uma margem de reparo maior
   em rodada própria. `DRT_ANTENNA_REPAIR_MARGIN=15` é um ponto de teste
   para o reparo detalhado. Se o relatório **antes** do roteamento detalhado
   ainda trouxer violações, avalie `GRT_ANTENNA_REPAIR_ITERS` ou
   `GRT_ANTENNA_REPAIR_MARGIN` na etapa global.
3. **Se as mesmas redes persistirem:** identifique os pinos no relatório
   da rodada escolhida. Inspecione a rota e a regra da camada no OpenDB da
   máquina que executou o fluxo. Se o diodo puder reduzir a razão, avalie
   sua colocação perto dos pinos. O aviso `GRT-0243` indica que o reparo
   com diodo encontrou uma limitação. Confirme a regra e o pino antes de
   escolher a técnica. Um salto para camada superior próximo ao pino pode
   encurtar o trecho exposto em `met2`. `DRT_ANTENNA_REPAIR_JUMPER_ONLY`
   permite testar saltos no fluxo. A opção aplica a técnica a todo o
   reparo detalhado e exige nova conferência das demais redes.
4. **Se as violações ficarem espalhadas em redes longas:** compare o
   roteamento e a posição dos pinos. Avalie `RUN_HEURISTIC_DIODE_INSERTION`
   em uma tentativa separada quando a biblioteca e as regras favorecerem
   diodos. Confira o espaço para posicionar células e o efeito sobre
   capacitância, setup, hold e congestionamento.

Para uma correção localizada, use uma cópia do banco físico da rodada
escolhida, antes da inserção das células de preenchimento, e registre a
mudança como ECO. Relegalize se houver células novas, reroteie, reponha as células
de preenchimento e repita extração e verificações. Exporte o GDSII e a
netlist do banco corrigido. Use os nomes de rede daquela rodada, pois
o resizer pode renumerá-los.
[Reparo de antena no OpenROAD](https://openroad.readthedocs.io/en/latest/main/openroad/grt/README.html#repair-antennas)
· [Variáveis do LibreLane](https://librelane.readthedocs.io/en/latest/reference/step_config_vars.html)
· [Regras de antena SKY130](https://skywater-pdk.readthedocs.io/en/main/rules/antenna.html)

## 2. Slew, capacitância e fanout

Abra os grupos `max slew`, `max capacitance` e `max fanout` do
`checks.rpt` de `max_ss_100C_1v60`. Comece pelos maiores excessos e
pelos drivers que aparecem em várias violações. No OpenDB, levante
tipo de célula, pinos de carga, ramificações e geometria da rota.
O relatório de comprimento ajuda a distinguir cargas concentradas de fios
longos. A passagem de 10% para 20% reduziu os piores contadores de slew e
capacitância, mas 140 dos 163 pinos que ainda violam capacitância pertencem
a instâncias `fanout*`.
[Violações por pino](../../results/experiments/stage2-grt20-20261209/run/57-openroad-stapostpnr/max_ss_100C_1v60/checks.rpt)
· [Comprimentos das redes](../../results/experiments/stage2-grt20-20261209/run/52-odb-reportwirelength/wire_lengths.csv)

```bash
checks=$(find "$run" -path '*-openroad-stapostpnr/max_ss_100C_1v60/checks.rpt' -print -quit)
rg -n '^(max slew|max capacitance|max fanout)$' "$checks"
```

Abra o arquivo nas linhas indicadas. As primeiras linhas com
`(VIOLATED)` de cada grupo dão os pinos com pior folga naquela checagem.

| Diagnóstico confirmado | Ajuste a testar em rodada própria |
|---|---|
| Ramo concentra muitas entradas de células | Redistribuir as cargas em ramos com buffers. Conferir também o driver comum aos ramos. |
| Driver fraco para a carga local | Redimensionar para uma célula equivalente com maior capacidade de acionamento. Conferir a carga adicional no estágio anterior. |
| Trecho longo após o roteamento | Encurtar o trajeto ou limitar o comprimento que dispara inserção de buffers com `GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH`, usando o comprimento em µm das redes afetadas para orientar o teste. |
| Reparo pós-GRT deixa transições ou cargas próximas ao limite | Testar primeiro uma das margens `GRT_DESIGN_REPAIR_MAX_SLEW_PCT` ou `GRT_DESIGN_REPAIR_MAX_CAP_PCT`, de 20 para 25 como ponto de comparação. Manter a alteração se melhorar o STA final. |
| Violações concentradas em ramos do clock propagado | Inspecionar `OpenROAD.CTS`, `clock.rpt` e os pinos afetados. Avaliar agrupamento de cargas ou comprimento dos segmentos em CTS e repetir a medição de skew, setup e hold. |
| Congestionamento impede buffers ou provoca detours | Medir a região e tentar menor densidade de placement ou mais área no floorplan, em ajuste separado. Conferir área final, comprimento dos fios e DRC. |
| As mesmas redes do datapath continuam dominando | Mapear a lógica sintetizada ao RTL. Avaliar uma mudança estrutural localizada com evidência de ganho. Se o RTL ou a ROM mudar, repetir regressão, firmware oficial e síntese genérica antes do fluxo físico. |

Compare o pior canto e o canto nominal após cada tentativa. O objetivo
para slew e capacitância é chegar a zero em todos os cantos. Registre a
evolução de fanout e valide a restrição aplicada aos pinos que ainda falham.
Preserve as restrições elétricas da biblioteca e as folgas positivas de
setup e hold. O reparo elétrico pode mudar as rotas e reintroduzir antena.
[Reparo de redes no OpenROAD](https://openroad.readthedocs.io/en/latest/main/openroad/rsz/README.html#repair-design)
· [Síntese da árvore de clock](https://openroad.readthedocs.io/en/latest/main/openroad/cts/README.html)

## 3. Se setup ou hold voltar a falhar

- **Hold:** abra `min.rpt` nos cantos com folga negativa. Identifique se
  a origem voltou a ser `rst_i` ou passou a ser interna ao núcleo. Compare
  a estimativa pós-GRT com o STA após extração. Se a folga do resizer se
  perdeu na extração, teste margem maior em `GRT_RESIZER_HOLD_SLACK_MARGIN`.
  Se o log mostrar esgotamento do limite de buffers ou da ocupação, avalie
  a capacidade disponível antes de ampliar esse limite. Mudar o atraso
  externo do reset exige evidência do contrato de interface.
- **Setup:** abra `max.rpt` e identifique o trecho dominante. Use
  redimensionamento, divisão de carga ou ajuste de rota conforme o caminho.
  Se a análise apontar profundidade lógica do datapath, trate como mudança
  RTL com regressão completa. Preserve o clock de 100 ns para comparar as
  rodadas físicas.

Confirme setup e hold sem violações nos nove cantos extraídos, mantendo a
definição do clock e as restrições reais da interface. Compare as métricas
de slew, capacitância, área e ocupação quando inserir ou redimensionar
buffers. [Fechamento de timing no LibreLane](https://librelane.readthedocs.io/en/stable/usage/timing_closure/index.html)

## 4. Outros avisos e falhas que podem aparecer

| Sinal observado | Verificação e correção |
|---|---|
| `RSZ-0020` ou `EST-0026` | Na referência, houve aviso de duas redes flutuantes durante o repair e de rotas estimadas ausentes. Confira pinos desconectados, LVS e parasitas não anotados após o filtro no STA final. Se houver falha final, identifique fonte e cargas no OpenDB, corrija a conexão ou a rota e repita extração e LVS. |
| `STA-1140` sobre biblioteca duplicada | Compare os arquivos Liberty e os cantos carregados. O log de referência carrega a mesma biblioteca para cantos com parasitas diferentes. Se houver bibliotecas de versões distintas para a mesma célula e o mesmo canto, alinhe a imagem e o PDK antes de repetir o STA. |
| DRC diferente de zero | Localize regra, camada e coordenadas no relatório do roteador, Magic ou KLayout. Corrija a geometria ou o roteamento na etapa que produziu o marcador e reexecute os três checks. O aviso `DRT-0349` de suporte a `LEF58_ENCLOSURE` deve ser rastreado junto aos relatórios dos verificadores e à versão do PDK. |
| LVS diferente de zero | Verifique se netlist, LEF e GDSII são da mesma execução. Localize abertos, curtos, pinos e conexões de alimentação no relatório do Netgen. Corrija no banco físico ou nas entradas e exporte novamente todos os arquivos afetados. |
| `VSRC_LOC_FILES` ausente | Registre a estimativa de IR drop como preliminar. Para validar IR drop do chip integrado, use a posição real das fontes VPWR e VGND e confirme a conectividade da PDN. Incorpore esses arquivos às entradas arquivadas e aos hashes da rodada. O executor atual congela RTL, ROM, configuração e SDC, então confirme também como as fontes ficarão disponíveis no contêiner. |
| `WIRE_LENGTH_THRESHOLD` ausente | Use `wire_lengths.csv` para localizar fios longos. Se houver um limite de projeto definido, configure o verificador com esse limite. Para corrigir uma rede identificada, use o diagnóstico de comprimento e carga da etapa 2. |
| ABC com `Killed` ou código 137 | Preserve o log e confirme falta de memória no log do kernel conforme a seção 33.1 do AGENTS. Refaça com `DELAY 0` e recursos equivalentes aos do NUC. |

[Log de referência](../../results/experiments/stage2-grt20-20261209/console.log)
· [Análise de IR drop no OpenROAD](https://openroad.readthedocs.io/en/latest/main/openroad/psm/README.html)

## 5. Fechamento e entrega

Escolha a rodada que reúne, no mesmo layout, setup e hold aprovados nos
nove cantos, slew e capacitância dentro dos limites, antena zerada, DRC
e LVS aprovados e pinos conectados. Confira e registre fanout, área e
ocupação e documente o escopo da análise de IR drop.

Arquive o `summary.json`, `console.log`, o log do terminal, configuração
congelada, SDC, manifesto da síntese genérica, `resolved.json`, métricas
e relatórios de STA, antena, DRC e LVS. Use o GDSII, a GL e a figura
do layout da mesma rodada para preencher o relatório. Registre as
pendências que ainda apareçam nas evidências antes de declarar signoff.
[Arquivos da rodada para o relatório](README.md#o-que-enviar-para-o-relatório)

### Decisão de entrega em 11/12/2026

Em 11/12, a sétima rodada passou a ser a candidata de entrega entre os
resultados documentados. Use o [roteiro do NUC](../../AGENTS.md#encerrar-a-busca-e-preparar-a-entrega)
para incorporar rodadas posteriores até o corte da busca. Se uma rodada
cumprir os critérios de fechamento físico, use seus artefatos na entrega.
Se restarem violações, prossiga com a melhor rodada documentada para
preparar o pacote e o relatório.

Entre as rodadas completas, dê preferência às que preservam setup e hold
nos nove cantos, DRC e LVS aprovados e conectividade final. Compare as
violações remanescentes de antena, slew e capacitância e registre a razão da
escolha se houver ganhos em uma checagem e perdas em outra.

Registre no relatório as verificações aprovadas, as violações restantes e
o status de signoff da rodada escolhida. Use o mesmo ID para GDSII, GL,
configuração, imagem do layout e métricas.

### Quinta rodada (300 µm)

A rodada `20261210T172620232807Z`, executada em 10/12 no Intel NUC11TNHi7, foi a candidata de entrega até a comparação de 11/12. O fluxo retornou `PASS` em 2h37min32s e exportou GDSII e GL. A configuração de entrada usou 300 µm no reparo pós-GRT, cinco passadas máximas de reparo de antena, clock de 100 ns, margens elétricas de 20% e alvo de hold de 0,35 ns. O commit base `15ac86c` e os hashes da configuração, da ROM, do RTL e da imagem estão no [resumo da rodada](../../results/experiments/stage2-wire300-20261210/summary.json).

| Medida final | Antena zerada, sem limite explícito de 300 µm | Rodada de 300 µm |
|---|---:|---:|
| Pior folga de setup | +48,428 ns | +48,065 ns |
| Pior folga de hold | +0,152 ns | +0,183 ns |
| Violações de slew no pior canto | 21.107 | 17.734 |
| Violações de capacitância no pior canto | 164 | 49 |
| Violações de fanout no pior canto | 237 | 199 |
| Tempo total | 3h04min41s | 2h37min32s |
| Área do die e ocupação do core | 1,64424 mm² e 55,94% | 1,64424 mm² e 56,51% |

Na quinta rodada, setup e hold passaram nos nove cantos. Antena, DRC do roteador, Magic e KLayout, LVS e pinos desconectados ficaram zerados. O reparo pós-GRT inseriu 2.065 buffers. A quinta passada de reparo de antena eliminou a rede restante. O signoff físico segue pendente por slew, capacitância e fanout. A análise de IR drop é preliminar devido à ausência de `VSRC_LOC_FILES`.

[Configuração de entrada](../../results/experiments/stage2-wire300-20261210/config/source.json) · [GDSII compactado](../../results/experiments/stage2-wire300-20261210/run/final/gds/cmos_stage2.gds.gz) · [GL](../../results/experiments/stage2-wire300-20261210/run/final/nl/cmos_stage2.nl.v) · [Imagem exportada](../../results/experiments/stage2-wire300-20261210/run/final/render/cmos_stage2.png) · [Métricas finais](../../results/experiments/stage2-wire300-20261210/run/final/metrics.json) · [SHA-256 do pacote](../../results/experiments/stage2-wire300-20261210/SHA256SUMS).

### Sétima rodada (200 µm, CTS de 5 e margem de slew de 25%)

A rodada `20261211T144510194176Z`, executada em 11/12/2026, é a candidata
de entrega. O fluxo físico completo terminou com `PASS` em 2h25min42,897s
e exportou o GDSII e a netlist mapeada (GL). O commit de referência é
`fd65a45`. Os hashes das entradas confirmam que a sexta e a sétima usaram
o mesmo RTL, ROM, SDC, manifesto da síntese genérica e imagem de execução.
[Resumo da sétima](../../results/experiments/stage2-cts5-wire200-slew25-20261211/summary.json) · [Log do terminal](../../results/experiments/stage2-cts5-wire200-slew25-20261211/stage2-cts5-wire200-slew25-20261211T144510Z-terminal.log)

| Medida final | Sexta (250 µm) | Sétima (200 µm) |
|---|---:|---:|
| Violações de slew no pior canto | 16.155 | 13.217 |
| Violações de capacitância no pior canto | 18 | 4 |
| Violações de fanout no pior canto | 195 | 4 |
| Pior folga de setup | +47,507 ns | +47,045 ns |
| Pior folga de hold | +0,083 ns | +0,196 ns |
| Buffers inseridos no reparo pós-GRT | 3.184 | 5.635 |
| Buffers de clock no layout final | 1.565 | 2.463 |
| Área do die | 1,64424 mm² | 1,64424 mm² |
| Ocupação do core | 56,80% | 58,11% |
| Tempo total | 2h21min06s | 2h25min42,897s |

A sétima reduziu as violações de slew em 18,2%, as de capacitância em
77,8% e as de fanout em 97,9%. O CTS agrupou até cinco cargas por grupo.
As quatro violações de fanout restantes aparecem em saídas de buffers
`fanout*`, com 11 cargas para um limite de 10. As três alterações de
configuração foram testadas em conjunto, então as reduções de slew e
capacitância refletem o ajuste combinado.
[Configuração resolvida](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/resolved.json) · [Log de CTS](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/35-openroad-cts/openroad-cts.log) · [STA do pior canto](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/57-openroad-stapostpnr/max_ss_100C_1v60/checks.rpt)

Setup e hold passaram nos nove cantos. Antena, DRC do roteador, Magic e
KLayout, LVS e pinos desconectados ficaram zerados. O signoff físico segue
pendente por slew, capacitância e fanout. A análise de IR drop permanece
preliminar devido à ausência de `VSRC_LOC_FILES`.
[Métricas da sexta](../../results/experiments/stage2-cts5-wire200-slew25-20261211/comparison/metrics.json) · [Métricas da sétima](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/metrics.json)

[GDSII compactado](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/gds/cmos_stage2.gds.gz) · [GL](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/nl/cmos_stage2.nl.v) · [Imagem do layout](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/render/cmos_stage2.png) · [SHA-256 do pacote](../../results/experiments/stage2-cts5-wire200-slew25-20261211/SHA256SUMS).
