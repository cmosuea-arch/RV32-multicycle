# 8 — Ambiente físico e preparação do fluxo OpenLane

[Anterior](07-sintese.md) · [Índice](README.md)

## Objetivo e arquivos

Conectar a netlist estudada na aula de síntese à implementação física, validar
a infraestrutura já configurada e identificar a preparação pendente. Leia
[environment.sh](../../scripts/openlane/environment.sh) e
[o registro do ambiente](../../docs/openlane/environment.md).

## Fluxo físico da Fase 2

Para a rodada de correção na máquina que já executou o fluxo de 09/12, use
o [roteiro de fechamento físico](../../openlane/cmos_stage2/fechamento-fisico.md).

Use a mesma revisão, a mesma ROM e o `PASS` da síntese genérica gerado na máquina nova pela [aula 7](07-sintese.md#fase-2-em-uma-máquina-nova). Execute os alvos `make` no terminal Ubuntu do host, nativo ou WSL2. O wrapper abre o Docker com o PDK `sky130A` e grava os resultados no clone.

### 1. Conferir recursos e Docker

A tentativa de 2 de dezembro de 2026 foi encerrada pelo kernel do WSL por falta de memória. O `yosys-abc` já usava cerca de 4,4 GiB de RAM. Planeje uma máquina com folga para o ABC, o restante do fluxo e o sistema operacional. Use **16 GiB de RAM visíveis ao Ubuntu ou à VM WSL2** como referência de planejamento e mantenha swap disponível. O consumo depende da etapa. A imagem Docker ocupa cerca de 34 GB descompactada, além do espaço para rodadas e arquivos. [Instalação do Docker e do ambiente](../../docs/setup.md#ambiente-openlanelibrelane)

No Windows, habilite a integração do Docker Desktop com a distribuição WSL2. Se houver RAM física suficiente e a VM estiver limitada, ajuste `.wslconfig` no perfil do Windows e reserve memória para o próprio Windows. Por exemplo, em um host com 32 GiB de RAM, configure `memory=16GB` e `swap=8GB` na seção `[wsl2]`. Após salvar os trabalhos no WSL, execute `wsl --shutdown` no PowerShell e reabra o Ubuntu. [Configuração oficial do WSL](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)

No terminal Ubuntu, na raiz do clone, execute um comando por vez.

```bash
uname -m
free -h
swapon --show
df -h .
docker info
make setup-openlane
make openlane-env-check
```

Confira `x86_64`, a RAM e o swap visíveis, acesso ao daemon Docker e `AMBIENTE COMPLETO` para LibreLane e SKY130A. Em uma instalação nova, rode também o smoke do ambiente e confira `Smoke test passed.`

```bash
make openlane-env-smoke
```

### 2. Mapear o top da competição para SKY130A

A configuração de [`cmos_stage2`](../../openlane/cmos_stage2/config.json) usa `SYNTH_STRATEGY=DELAY 0`, escolhida após a falha de memória com `AREA 0`. A netlist genérica da aula 7 serve de evidência funcional. O LibreLane lê o RTL e a ROM oficial para produzir a netlist com células da biblioteca do PDK.

```bash
mkdir -p results/logs
set -o pipefail
make stage2-openlane-synth 2>&1 | tee results/logs/stage2-openlane-synth-delay0-terminal.log
```

Espere `PASS fluxo stage2: etapa synth`. Anote o caminho impresso em `Entradas e resultados isolados` e confira o resumo antes de iniciar outra rodada.

```bash
python3 -m json.tool results/logs/stage2_openlane.json
run_dir=$(python3 -c 'import json; from pathlib import Path; print(json.loads(Path("results/logs/stage2_openlane.json").read_text())["work"])')
find "$run_dir/design/runs/run" -name 'cmos_stage2.nl.v' -print
```

O resumo deve indicar `status: PASS`, `stage_requested: synth` e `pdk: sky130A`. O arquivo `cmos_stage2.nl.v` deve estar no diretório da etapa `06-yosys-synthesis`. Se aparecer `Killed` ou código `137`, preserve o log da etapa e confira o kernel antes de gastar tempo com outra tentativa.

```bash
journalctl -k --no-pager -n 30 -g 'Out of memory|oom-kill|Killed process'
```

### 3. Executar floorplan e fluxo completo

Com o mapeamento aprovado, o floorplan isolado é opcional para inspecionar die, pinos e ocupação inicial.

```bash
make stage2-openlane-floorplan 2>&1 | tee results/logs/stage2-openlane-floorplan-terminal.log
```

Para produzir o layout e os relatórios finais, execute o fluxo completo.

```bash
make stage2-openlane 2>&1 | tee results/logs/stage2-openlane-terminal.log
```

Cada alvo cria uma nova rodada em `build/openlane-stage2/<data-UTC>/` e executa as etapas iniciais necessárias. `PASS fluxo stage2: etapa full` indica que o fluxo exportou GDSII, netlist e métricas. Confira os artefatos e revise timing, DRC, LVS e antena antes de registrar signoff.

```bash
python3 -m json.tool results/logs/stage2_openlane.json
run_dir=$(python3 -c 'import json; from pathlib import Path; print(json.loads(Path("results/logs/stage2_openlane.json").read_text())["work"])')
find "$run_dir/design/runs/run/final" -type f \( -name 'metrics.*' -o -name '*.nl.v' -o -name '*.gds' -o -name '*.gds.gz' \) -print
```

Para levar os resultados de volta, use o `run_dir` da rodada que deseja guardar. Repita a leitura do resumo e faça o arquivo logo após cada etapa de interesse, pois `results/logs/stage2_openlane.json` aponta para a última tentativa. O arquivo guarda a rodada, os logs por etapa, a configuração congelada, os dados da síntese genérica e os artefatos finais disponíveis.

```bash
mkdir -p results/archive
test -f "$run_dir/summary.json" && tar -czf "results/archive/stage2-$(basename "$run_dir").tar.gz" \
  "$run_dir" results/logs/stage2_synth.json results/logs/stage2_netlist.log results/logs/stage2_synth.log
```

Use `summary.json`, `console.log`, as métricas finais e os relatórios de timing, DRC, LVS e antena da mesma rodada para montar o relatório. [Mapa dos arquivos da Fase 2](../../openlane/cmos_stage2/README.md#o-que-enviar-para-o-relatório)

## O que muda ao ir para o fluxo físico

Na simulação verificamos a função do RTL. No fluxo físico, a síntese mapeia o RTL
para células do PDK e as etapas seguintes organizam células e fios em um layout.

```mermaid
flowchart LR
    A[RTL e restrições] --> B[Síntese]
    B --> C[Floorplan e alimentação]
    C --> D[Placement]
    D --> E[CTS]
    E --> F[Routing]
    F --> G[Extração e timing]
    G --> H[GDSII e verificações]
```

| Etapa | O que observar |
|---|---|
| Síntese | células, área estimada, latches e sinais sem uso |
| Floorplan/PDN | área do die, pinos, linhas de células e alimentação |
| Placement | posições legais, densidade e congestionamento |
| CTS | distribuição do clock e seu efeito no timing |
| Routing | fios/vias e violações de geometria |
| Extração/STA | atrasos considerando parasitas e restrições |
| DRC/LVS/antena | regras geométricas, equivalência layout/netlist e checagem de antena |

Testbenches não entram na lista de fontes sintetizadas. O fluxo requer um top
sintetizável, clock, restrições, área e PDK. GDSII gerado sozinho não significa
verificações aprovadas; é necessário ler os relatórios finais.

## Entenda o wrapper existente

O Makefile chama `scripts/openlane/environment.sh`. O script verifica Docker e usa
a imagem `isaiassh/unic-cass-tools:1.1.0`, com `PDK=sky130A` e `PDK_ROOT=/opt/pdks`.
Na instalação atual a imagem contém LibreLane, derivado do OpenLane 2.

O clone atual é montado em `/home/designer/shared/cmos-riscv`, mesmo que tenha outro
nome no host. Os scripts auxiliares estão neste repositório, em `scripts/openlane/`.
Com Docker disponível, `make setup-openlane` baixa a imagem com ferramentas e PDK.
Veja [a instalação completa](../../docs/setup.md).

`--rm` remove o contêiner temporário após sair. Arquivos gravados na montagem
compartilhada persistem; arquivos de `/tmp` do contêiner não persistem.
O script usa um array Bash para preservar cada argumento do Docker.

## Prática executável agora

No terminal do host, na raiz do projeto, com Docker disponível:

```bash
make -n openlane-env-check
make openlane-env-check
make openlane-env-smoke
```

O verificador deve terminar com `AMBIENTE COMPLETO`. O smoke deve terminar com
`Smoke test passed.`. O registro anterior obteve 80/80 etapas com DRC, LVS e antena
PASS; duração e mensagens podem variar no ambiente.

Esse smoke usa o circuito embutido do LibreLane. Seus resultados temporários
não são o GDSII do RISC-V e não são conservados pelo wrapper atual. Leia a saída
final, inclusive os avisos; falha no Docker/PDK é um problema de ambiente a resolver
antes de investigar RTL.

Para explorar o ambiente sem iniciar um projeto físico:

```bash
make openlane-shell
```

Dentro do contêiner:

```bash
pwd
bash scripts/openlane/librelane.sh --version
bash scripts/openlane/librelane.sh --help
exit
```

## Do sistema sintetizado ao próximo experimento físico

O sistema mínimo já tem ROM 2 KiB, RAM 1 KiB, Xicrc, firmware e saídas
done/success/fault. Consulte o [contrato](../../docs/modules/simple_system.md):

```bash
make simple-system
make simple-synth
```

Esses comandos foram estudados na [aula 7](07-sintese.md): o segundo faz síntese
genérica e executa firmware na netlist. A configuração LibreLane do sistema
está em [openlane/simple_system](../../openlane/simple_system/README.md), preparada
para você executar. Ela ainda não tem rodada mapeada concluída/validada.
Os contratos abaixo orientam o avanço (itens 1–4 já tratados no experimento):

1. **Top e interface:** clock, reset, sucesso/falha e quais sinais de observação
   ficam só no TB. As saídas precisam observar trabalho real do processador para
   que a síntese não elimine o circuito por falta de efeito externo.
2. **Memórias:** tamanhos, inicialização, latência, byte enables e forma física.
   Preservar bases IMEM `0x00400000` e DMEM `0x10010000`, registrando qualquer
   diferença de capacidade em relação ao sistema de referência.
3. **Firmware:** linker, pilha e assinatura compatíveis com as memórias escolhidas.
   O smoke atual usa assinatura em `0x10011ff0`; reduzir a RAM exige adaptar e
   documentar software e teste, sem apenas diminuir um parâmetro.
4. **Teste autoverificável:** boot, cálculo, assinatura, timeout, reset e falha.
   No experimento atual, a ROM é resolvida em constantes e a RAM é inicializada
   pelo software. Preservar esses contratos ao preparar o fluxo físico.
5. **Configuração física:** arquivos RTL explícitos, top, clock, restrições e área.
   Primeiro validar a síntese e a presença do circuito esperado na netlist.
6. **Execução progressiva:** floorplan, PDN, placement, CTS, routing e verificações;
   registrar configuração, commit, avisos, erros, área, densidade e etapa alcançada.

A IMEM padrão representa 4 MiB. Seu modelo comportamental não oferece automaticamente
uma macro ROM/SRAM física; mapear memórias grandes em células pode inviabilizar o
fluxo. Memórias pequenas inferidas ou macros precisam ser escolhidas e verificadas.

O experimento serve ao aprendizado autorizado nesta sequência. A entrega
final continua seguindo [AGENTS.md](../../AGENTS.md): ISA 47/47, firmware oficial,
interface final e regressão antes de declarar os marcos físicos da competição.

## Preparação para sua execução

Leia [config.json](../../openlane/simple_system/config.json),
[constraints.sdc](../../openlane/simple_system/constraints.sdc) e
[run_simple.py](../../scripts/openlane/run_simple.py). A configuração começa
com clock de 100 ns e ocupação de 35%, como escolhas de exploração. O reset
síncrono permanece temporizado; os testes funcionais não definem a frequência
máxima física.

No WSL, veja as receitas sem iniciar síntese:

```bash
make -n simple-openlane-synth
make -n simple-openlane-floorplan
make -n simple-openlane
```

Quando decidir executar, comece com `make simple-openlane-synth`. Ele verifica
primeiro a netlist genérica e depois inicia uma cópia identificada dos arquivos
no Docker. Após ler o resultado, as próximas receitas permitem chegar ao
floorplan ou solicitar uma rodada completa. Cada receita inicia uma rodada nova.
O [roteiro da configuração](../../openlane/simple_system/README.md) explica as
saídas, a conferência de hashes e os limites de cada PASS.

O experimento usa o [contrato Xicrc validado com o firmware oficial](../../docs/architecture/crc.md).

## Exercício e critério de conclusão

Explique a diferença entre `make smoke` e `make openlane-env-smoke`.
O primeiro simula quatro integrações do nosso RTL; o segundo executa fisicamente
um circuito de exemplo do ambiente. `make simple-synth` sintetiza nosso sistema
experimental e testa a netlist, conforme a aula anterior. Ao terminar, identifique
qual circuito e qual propriedade cada um dos três comandos valida.
Antes de iniciar o experimento mapeado, explique também quais fontes entram no
config.json, onde está a ROM e por que um PASS na etapa synth não aprova layout/signoff.
