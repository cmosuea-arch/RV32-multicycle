# Rodada física do CMOS RISC-V para a Fase 2

Para continuar a partir do layout de 09/12, siga o [roteiro de fechamento físico](fechamento-fisico.md).

A configuração seleciona `cmos_stage2`, com ROM de 2 KiB e RAM de 1 KiB. O
top expõe clock, reset e três sinais de resultado para que a versão sintetizada
possa executar o mesmo firmware oficial verificado no RTL. A interface é uma
escolha CMOS. A aceitação para submissão com GPIO e serial em aberto está
registrada no contrato do top. [Contrato de cmos_stage2](../../docs/modules/cmos_stage2.md).

O firmware é a imagem oficial fixada por SHA-256. O programa completo cabe na
ROM escolhida e permite testar a netlist por pinos. O guia do firmware também
prevê uma ROM menor para testes rápidos no OpenLane.
[Guia oficial de integração](https://github.com/championchip-experience-community/CCX_Brasil_Edition_Firmware_Stage_2/blob/edc7d5990d2185942081ee8a6899aa603cc91569/README.md).

A [configuração](config.json) parte de SKY130A, clock de 100 ns, ocupação
inicial de 35% e densidade alvo de 45%. As [restrições](constraints.sdc)
temporizam reset e as saídas de resultado. Esses valores são entradas da
primeira rodada, e as métricas do relatório virão dos resultados medidos.

## Ponto 2 — síntese genérica e simulação da netlist

No terminal WSL, na raiz do projeto. Se a imagem oficial ainda estiver ausente
no cache deste clone, execute `make official-fetch` uma vez. A preparação e a
simulação seguintes utilizam a cópia local verificada.

```bash
make doctor
make stage2-rtl
mkdir -p results/logs
set -o pipefail
make stage2-synth 2>&1 | tee results/logs/stage2-synth-terminal.log
```

O alvo converte a imagem, sintetiza com Yosys e simula `build/stage2_netlist.v`.
O terminal deve mostrar `PASS stage2` para dois boots de 1026 ciclos e
`PASS stage2 synthesis`. Consulte o manifesto e as saídas do teste:

```bash
python3 -m json.tool results/logs/stage2_synth.json
cat results/logs/stage2_netlist.log
```

Envie `stage2-synth-terminal.log`, `stage2_synth.json`, `stage2_synth.log` e
`stage2_netlist.log`, todos em `results/logs/`. Em caso de falha, envie também
o log indicado pelo terminal, como `stage2_image.log` ou
`stage2_netlist.compile.log`.

## Ponto 3 — síntese mapeada e fluxo físico

Depois da síntese genérica com simulação PASS, confira o ambiente. Se o check
indicar ausência da imagem Docker, execute `make setup-openlane` no WSL.

```bash
make openlane-env-check
set -o pipefail
make stage2-openlane-synth 2>&1 | tee results/logs/stage2-openlane-synth-terminal.log
```

A rodada de 2 de dezembro de 2026 com `AREA 0` foi interrompida por falta de
memória no WSL durante a otimização da lógica pelo ABC. A configuração usa
`DELAY 0` para evitar a sequência `fraig_store` e `fraig_restore` dessa
estratégia. A nova rodada reaproveita a validação genérica da mesma ROM e do
mesmo RTL. Se retornar `Killed` ou código 137, confira o log do kernel com
`journalctl -k --no-pager -g 'Out of memory|oom-kill|Killed process'`.
[Estratégias de síntese no LibreLane](https://librelane.readthedocs.io/en/latest/reference/step_config_vars.html).

Com a etapa mapeada aprovada, o floorplan isolado é opcional para inspecionar
dimensões e timing inicial. Em seguida, execute a rodada completa.

```bash
make stage2-openlane-floorplan 2>&1 | tee results/logs/stage2-openlane-floorplan-terminal.log
make stage2-openlane 2>&1 | tee results/logs/stage2-openlane-terminal.log
```

Execute os comandos um por vez e trate a primeira falha antes de avançar.
Cada etapa inicia uma rodada própria em `build/openlane-stage2/<data-UTC>/`.
O executor verifica que o PASS genérico corresponde à ROM e ao RTL, congela
as entradas e injeta o caminho da ROM acessível no contêiner. Rode
`make stage2-synth` novamente se mudar uma entrada da síntese genérica.
A estrutura de etapas e formatos segue o LibreLane.
[Etapas do fluxo](https://librelane.readthedocs.io/en/latest/reference/flows.html).

## O que enviar para o relatório

Após cada etapa, o terminal imprime o diretório dela. Envie `summary.json`,
`console.log` e `design/openlane/cmos_stage2/config.json` **desse diretório**.
Se falhar, envie também o diretório do primeiro passo com erro dentro de
`design/runs/run/`. O resumo global `results/logs/stage2_openlane.json` é
atualizado a cada tentativa. Para recuperar o diretório da última:

```bash
python3 -m json.tool results/logs/stage2_openlane.json
```

Para a rodada completa, envie também:

| Evidência | Onde procurar dentro de `design/runs/run/` |
|---|---|
| Área e densidade medidas | `final/metrics.json` e `final/metrics.csv` |
| Timing, DRC, LVS e antena | Relatórios dos passos correspondentes no diretório da rodada |
| GDSII, netlist final e configuração | `final/gds/`, `final/nl/` e `resolved.json`, conforme a versão do fluxo |
| Figura do layout | Abrir o GDSII da rodada e exportar uma imagem, ou enviar o GDSII para compor a figura |

Preserve os arquivos da mesma rodada para associar resultados ao top, à ROM e
ao RTL. O PASS do executor indica que a etapa solicitada retornou com sucesso.
O executor mantém `signoff_complete=false`. A aprovação física exige revisar
timing e verificações da rodada. [Arquivos exportados pelo LibreLane](https://librelane.readthedocs.io/en/latest/getting_started/newcomers/index.html).
