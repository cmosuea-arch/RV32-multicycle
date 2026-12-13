# AGENTS.md — CMOS RISC-V RTL

## 1. Objetivo deste arquivo

Este arquivo define a rota operacional para desenvolvimento, verificação e integração da parte RTL do processador RISC-V da CMOS para a Fase 2 da ChampionCHIP.

A regra principal é:

> **Atacar um bloco por vez até ele estar completamente especificado, implementado, testado, documentado e integrado antes de avançar para o próximo.**

O processador deve crescer de forma incremental, mantendo regressão contínua e evitando uma integração “big bang” no final.

---

## 2. Fontes de verdade

A ordem de prioridade para decisões técnicas é:

1. **ChampionCHIP — Block Guide oficial**
   - Define a arquitetura de referência.
   - Define os blocos obrigatórios.
   - Define o comportamento esperado do processador.
   - Define interfaces, mapa de memória e organização multiciclo.

2. **ChampionCHIP — Guia de Submissão da Fase 2**
   - Define os entregáveis.
   - Define a cobertura exigida da ISA.
   - Define testbenches, datapath, firmware demo, OpenLane, GDSII, relatório e vídeo.

3. **Especificação oficial RISC-V**
   - Usar para conferir semântica de instruções, campos, imediatos e comportamento arquitetural.

4. **Ibex oficial isolado**
   - Usar apenas como **referência técnica auxiliar**.
   - Não usar como arquitetura-base do projeto.
   - Não copiar diretamente pipeline, controle, fetch, debug, CSRs, PMP ou interfaces externas sem necessidade.

5. **Decisões internas CMOS**
   - Devem ser registradas em documentação própria quando o material oficial deixar liberdade de implementação.

### Regra

Se houver conflito entre Ibex e ChampionCHIP, **ChampionCHIP vence**.

---

## 3. Arquitetura-alvo

A arquitetura de referência da ChampionCHIP é um processador:

- RISC-V de 32 bits;
- multiciclo;
- baseado em RV32I;
- com extensão Zmmul;
- com extensão customizada Xicrc;
- com execução organizada em estados equivalentes a:
  - Fetch;
  - Decode;
  - Execute;
  - Write Back.

Blocos principais:

- ALU;
- Register File;
- Program Counter;
- Instruction Register;
- Immediate Extension;
- Branch Comparator;
- Multiplicador;
- CRC;
- LSU;
- Control Unit / FSM;
- IMEM;
- DMEM;
- Address Decoder;
- Top-level.

---

## 4. Estratégia global

A implementação deve seguir esta ordem:

```text
BASELINE ARQUITETURAL
        ↓
ALU
        ↓
REGISTER FILE
        ↓
IMMEDIATE EXTENSION
        ↓
PROGRAM COUNTER
        ↓
INSTRUCTION REGISTER
        ↓
IMEM
        ↓
FSM MÍNIMA
        ↓
ARITHMETIC REGISTER
        ↓
ARITHMETIC IMMEDIATE
        ↓
UPPER IMMEDIATE
        ↓
BRANCH COMPARATOR
        ↓
BRANCH
        ↓
JUMP
        ↓
LSU
        ↓
DMEM
        ↓
ADDRESS DECODER
        ↓
LOAD / STORE
        ↓
MULTIPLICADOR
        ↓
CRC
        ↓
SISTEMA / SINCRONIZAÇÃO
        ↓
TOP-LEVEL
        ↓
47 / 47
        ↓
FIRMWARE OFICIAL
        ↓
OPENLANE
        ↓
GDSII
```

---

# 5. Fase 0 — Baseline arquitetural

Antes do primeiro RTL, congelar a primeira versão dos contratos entre os blocos.

## 5.1 Definir

- largura de todos os barramentos;
- convenção de nomes;
- política de reset;
- polaridade do reset;
- comportamento do clock;
- interface da ALU;
- interface do Register File;
- interface do PC;
- interface do IR;
- interface da extensão de imediatos;
- interface do comparador de branch;
- interface da LSU;
- interface da IMEM;
- interface da DMEM;
- interface do Address Decoder;
- sinais principais da FSM;
- sinais de write enable;
- sinais de output enable;
- byte write;
- seleção de writeback;
- seleção de operandos;
- mapa de memória.

## 5.2 Mapa de memória de referência

- IMEM: base `0x00400000`
- DMEM: base `0x10010000`

Não alterar sem decisão arquitetural explícita.

## 5.3 Saída da fase

Criar:

```text
docs/architecture/
├── block_diagram.md
├── interfaces.md
├── memory_map.md
└── decisions.md
```

---

# 6. Critério universal de conclusão de bloco

Um bloco NÃO está concluído quando apenas compila.

Um bloco só pode receber status `DONE` quando atender todos os itens:

```text
[ ] especificação entendida
[ ] interface definida
[ ] RTL implementado
[ ] compilação limpa
[ ] testbench autoverificável
[ ] casos normais testados
[ ] casos de borda testados
[ ] todos os testes PASS
[ ] diagrama do módulo criado
[ ] documentação curta atualizada
[ ] commit identificado
[ ] integração realizada
[ ] regressão anterior continua PASS
```

Se qualquer item falhar:

```text
status = NOT DONE
```

---

# 7. Bloco 1 — ALU

## 7.1 Objetivo

Implementar a unidade aritmética e lógica usada pelo datapath.

Operações do guia:

- PASS_B
- ADD
- SUB
- AND
- OR
- XOR
- SLL
- SRL
- SRA
- SLT
- SLTU

## 7.2 Verificação mínima

Testar:

- zero;
- valores positivos;
- valores negativos;
- overflow aritmético natural de 32 bits;
- shift 0;
- shift 31;
- signed vs unsigned;
- comparações iguais;
- comparações limite;
- padrões `0x00000000`;
- `0xFFFFFFFF`;
- `0x80000000`;
- `0x7FFFFFFF`.

## 7.3 Uso do Ibex

Pode consultar:

- implementação das operações;
- tratamento signed/unsigned;
- lógica de shift;
- comparações.

Não copiar interface sem necessidade.

---

# 8. Bloco 2 — Register File

## 8.1 Requisitos

- 32 registradores de 32 bits;
- `x0` fixo em zero;
- duas leituras;
- uma escrita;
- escrita sincronizada;
- leitura conforme arquitetura definida pela CMOS.

## 8.2 Verificação

Testar:

- escrita em x1–x31;
- leitura simultânea;
- tentativa de escrita em x0;
- leitura de x0;
- escrita/leitura consecutiva;
- reset, se aplicável.

## 8.3 Uso do Ibex

Consultar apenas:

- comportamento de x0;
- organização de leitura/escrita;
- corner cases.

---

# 9. Bloco 3 — Immediate Extension

## 9.1 Formatos

Validar imediatos:

- I;
- S;
- B;
- U;
- J.

## 9.2 Verificação

Para cada formato:

- imediato positivo;
- imediato negativo;
- menor valor;
- maior valor;
- reconstrução dos bits;
- extensão de sinal.

## 9.3 Uso do Ibex

O decoder do Ibex pode ser usado como referência de montagem dos formatos.

A implementação final deve seguir a arquitetura CMOS.

---

# 10. Bloco 4 — Program Counter

## 10.1 Funções

- manter endereço atual;
- PC + 4;
- carregar endereço de branch;
- carregar endereço de jump;
- resetar para endereço inicial definido.

## 10.2 Testes

- sequência normal;
- reset;
- branch tomado;
- branch não tomado;
- jump;
- alvos para frente;
- alvos para trás.

---

# 11. Bloco 5 — Instruction Register

## 11.1 Função

Capturar a instrução recebida da IMEM no ciclo de Fetch.

## 11.2 Testes

- captura com enable;
- retenção sem enable;
- sequência de instruções;
- reset, se aplicável.

---

# 12. Bloco 6 — IMEM

## 12.1 Função

Fornecer as instruções executadas pelo processador.

## 12.2 Testes

- leitura no endereço base;
- leitura sequencial;
- alinhamento de 4 bytes;
- leitura de diferentes posições;
- conteúdo conhecido por testbench.

## 12.3 Primeiro milestone arquitetural

Após:

```text
PC + IMEM + IR
```

validar:

```text
PC = BASE
PC = BASE + 4
PC = BASE + 8
PC = BASE + 12
...
```

e confirmar que a instrução correta chega ao IR.

---

# 13. Bloco 7 — FSM mínima

Não iniciar a FSM completa antes dos blocos básicos existirem.

## 13.1 Primeira versão

Implementar inicialmente:

```text
RESET
  ↓
FETCH
  ↓
DECODE
  ↓
EXEC_ALU
  ↓
WRITEBACK
  ↓
FETCH
```

## 13.2 Primeiro objetivo

Executar um programa mínimo contendo operações simples de ALU.

O primeiro milestone real do processador é:

> **buscar, decodificar, executar e escrever o resultado de uma instrução corretamente.**

---

# 14. Primeira cobertura funcional da ISA

Após ALU + Register File + Immediate + PC + IR + IMEM + FSM mínima:

## 14.1 Arithmetic and Logic — Register

Meta:

```text
10 / 10
```

## 14.2 Arithmetic and Logic — Immediate

Meta:

```text
9 / 9
```

## 14.3 Upper Immediate

Meta:

```text
2 / 2
```

Acumulado esperado:

```text
21 / 47
```

Não avançar apenas por contagem.

Cada instrução deve possuir:

- teste individual;
- teste integrado;
- regressão;
- evidência;
- commit.

---

# 15. Bloco 8 — Branch Comparator

## 15.1 Objetivo

Comparar `rs1` e `rs2` conforme a condição de branch.

Cobrir comparações:

- igualdade;
- desigualdade;
- menor que signed;
- maior/igual signed;
- menor que unsigned;
- maior/igual unsigned.

## 15.2 Testes

Incluir:

- iguais;
- positivo vs positivo;
- negativo vs negativo;
- negativo vs positivo;
- signed vs unsigned;
- limites de 32 bits.

---

# 16. Branch e Jump

Após o comparador:

## 16.1 Branch

Meta:

```text
6 / 6
```

Testar cada instrução em dois cenários:

```text
branch_taken = 1
branch_taken = 0
```

## 16.2 Jump

Meta:

```text
2 / 2
```

Testar:

- cálculo do alvo;
- atualização do PC;
- valor escrito em `rd`;
- offsets positivos;
- offsets negativos.

Acumulado esperado:

```text
29 / 47
```

---

# 17. Bloco 9 — LSU

A LSU deve ser tratada como um bloco crítico.

## 17.1 Loads

Cobrir:

- LB;
- LH;
- LW;
- LBU;
- LHU.

Requisitos:

- byte;
- halfword;
- word;
- extensão de sinal;
- extensão de zeros;
- seleção pelos bits inferiores do endereço;
- posicionamento correto.

## 17.2 Stores

Cobrir:

- SB;
- SH;
- SW.

Requisitos:

- posicionamento do dado;
- geração de byte write;
- escrita parcial da palavra.

## 17.3 Testes mínimos

```text
LB  offsets 0,1,2,3
LBU offsets 0,1,2,3
LH  offsets válidos
LHU offsets válidos
LW  alinhado

SB  offsets 0,1,2,3
SH  offsets válidos
SW  alinhado
```

Também testar:

- valores com MSB = 1;
- valores com MSB = 0;
- sign extension;
- zero extension.

## 17.4 Uso do Ibex

Ibex é particularmente útil aqui como referência para:

- byte enable;
- alinhamento;
- máscaras;
- sign extension;
- zero extension;
- organização de loads/stores.

Não copiar a interface de memória do Ibex.

---

# 18. Bloco 10 — DMEM

## 18.1 Função

Memória de dados usada pelas instruções de load/store.

## 18.2 Testes

- leitura;
- escrita;
- escrita por byte;
- escrita por halfword;
- escrita por word;
- conteúdo preservado em bytes não selecionados;
- acesso sequencial.

---

# 19. Bloco 11 — Address Decoder

## 19.1 Função

Selecionar o destino da operação conforme endereço.

Referência:

```text
IMEM → 0x00400000
DMEM → 0x10010000
```

## 19.2 Validar

- seleção correta do dispositivo;
- roteamento de endereço;
- roteamento de `oe`;
- roteamento de `we`;
- roteamento de `bw`;
- retorno de dados;
- IMEM não recebe escrita.

---

# 20. Fechamento de Load/Store

Após:

```text
LSU + DMEM + Address Decoder
```

validar no processador integrado:

```text
Load  = 5 / 5
Store = 3 / 3
```

Acumulado esperado:

```text
37 / 47
```

---

# 21. Bloco 12 — Multiplicador

## 21.1 Extensão Zmmul

Cobrir:

- MUL;
- MULH;
- MULHSU;
- MULHU.

## 21.2 Verificação

Testar combinações:

- signed × signed;
- signed × unsigned;
- unsigned × unsigned;
- zero;
- um;
- -1;
- limites;
- parte alta;
- parte baixa.

## 21.3 Integração

Após TB isolado:

```text
RTL
 ↓
decode
 ↓
datapath
 ↓
FSM
 ↓
writeback
 ↓
regressão completa
```

Meta:

```text
4 / 4
```

Acumulado:

```text
41 / 47
```

---

# 22. Bloco 13 — CRC

## 22.1 Extensão Xicrc

Cobrir as três instruções definidas oficialmente pela ChampionCHIP.

Meta:

```text
3 / 3
```

## 22.2 Processo

```text
TB isolado
 ↓
integração datapath
 ↓
decode
 ↓
controle
 ↓
writeback
 ↓
regressão
```

Acumulado:

```text
44 / 47
```

---

# 23. Sistema / Sincronização

Meta:

```text
3 / 3
```

Usar exclusivamente:

- nomes oficiais;
- codificações oficiais;
- comportamento oficial.

Não preencher lacunas por suposição.

Após esta etapa:

```text
47 / 47
```

---

# 24. Matriz obrigatória por instrução

Manter uma planilha ou arquivo rastreável com:

| Campo | Conteúdo |
|---|---|
| Categoria | grupo oficial |
| Instrução | nome oficial |
| Opcode | oficial |
| Funct3 | quando aplicável |
| Funct7 | quando aplicável |
| Módulo principal | RTL responsável |
| Teste unitário | PASS/FAIL |
| Teste integrado | PASS/FAIL |
| Regressão | PASS/FAIL |
| Firmware | PASS/FAIL |
| Commit | hash/tag |
| Evidência | waveform/log |
| Observação | erro, limitação ou nota |

Mostrar sempre:

```text
implementadas / 47
```

e cobertura percentual total e por categoria.

---

# 25. Regressão contínua

A partir do primeiro bloco integrado, todo novo commit funcional deve preservar os testes anteriores.

Exemplo:

```text
ALU                  PASS
Register File        PASS
Immediate            PASS
PC                   PASS
IR                   PASS
IMEM                 PASS
R-type               PASS
I-type               PASS
```

Após adicionar branch:

```text
TODOS ANTERIORES     PASS
Branch Comparator    PASS
Branch               PASS
Jump                 PASS
```

Após adicionar memória:

```text
TODOS ANTERIORES     PASS
LSU                  PASS
DMEM                 PASS
Address Decoder      PASS
Load                 PASS
Store                PASS
```

Nunca aceitar:

> “o bloco novo funciona, mas quebrou três testes antigos”.

Isso é regressão falha.

---

# 26. Uso correto do Ibex

O Ibex deve permanecer isolado do RTL oficial da CMOS.

Estrutura sugerida:

```text
cmos-riscv/
├── rtl/
├── tb/
├── firmware/
├── docs/
├── scripts/
├── results/
└── external/
    └── ibex/
```

Preferencialmente:

```text
external/ibex
```

como submodule ou clone de referência.

## 26.1 Consultar Ibex para

- ALU;
- Register File;
- Immediate Decode;
- Branch Compare;
- Load/Store;
- semântica de instruções;
- corner cases;
- ideias de verificação.

## 26.2 Não usar Ibex como modelo direto para

- pipeline;
- Control Unit;
- Fetch;
- stalls;
- flush;
- CSRs;
- debug;
- PMP;
- exceções complexas;
- interface de memória;
- top-level.

A FSM da CMOS deve refletir a arquitetura multiciclo exigida pela ChampionCHIP.

---

# 27. Organização do repositório

Estrutura recomendada:

```text
cmos-riscv/
├── AGENTS.md
├── README.md
├── rtl/
│   ├── alu.sv
│   ├── regfile.sv
│   ├── imm_ext.sv
│   ├── pc.sv
│   ├── ir.sv
│   ├── branch_comp.sv
│   ├── lsu.sv
│   ├── multiplier.sv
│   ├── crc.sv
│   ├── control_unit.sv
│   ├── imem.sv
│   ├── dmem.sv
│   ├── address_decoder.sv
│   └── riscv_top.sv
│
├── tb/
│   ├── unit/
│   ├── integration/
│   └── regression/
│
├── firmware/
│   ├── smoke/
│   └── official/
│
├── docs/
│   ├── architecture/
│   ├── modules/
│   ├── isa/
│   └── decisions/
│
├── scripts/
│   ├── sim/
│   └── regression/
│
├── results/
│   ├── waveforms/
│   ├── logs/
│   ├── openlane/
│   └── gds/
│
└── external/
    └── ibex/
```

---

# 28. Regra para commits

Cada commit relevante deve responder:

```text
O que mudou?
Qual bloco?
Qual requisito?
Qual teste prova?
Que regressão foi executada?
```

Exemplos:

```text
feat(alu): implement ADD SUB AND OR XOR
test(alu): add signed and unsigned corner cases
feat(regfile): implement 32x32 register file with x0 hardwired
fix(lsu): correct LBU byte selection for address offset 2
test(regression): validate 29/47 instructions
```

---

# 29. Documentação por bloco

Cada módulo deve possuir:

```text
docs/modules/<modulo>.md
```

Conteúdo mínimo:

```text
# Nome do módulo

## Objetivo
## Entradas
## Saídas
## Comportamento
## Dependências
## Casos especiais
## Testbench
## Casos testados
## Resultado
## Integração
## Commit validado
## Pendências
```

---

# 30. Milestones

## M0 — Baseline

```text
Arquitetura + interfaces + mapa de memória definidos
```

## M1 — Datapath básico

```text
ALU
Register File
Immediate
PC
IR
IMEM
```

## M2 — Primeira instrução executada

```text
Fetch → Decode → Execute → Writeback
```

## M3 — Operações básicas completas

```text
21 / 47
```

## M4 — Controle de fluxo completo

```text
29 / 47
```

## M5 — Memória completa

```text
37 / 47
```

## M6 — Zmmul

```text
41 / 47
```

## M7 — Xicrc

```text
44 / 47
```

## M8 — ISA completa

```text
47 / 47
```

## M9 — Firmware oficial

```text
execução completa sem erros
```

## M10 — RTL congelado

```text
regressão completa PASS
```

## M11 — OpenLane

```text
fluxo físico válido
```

## M12 — GDSII

```text
GDSII gerado e versionado
```

---

# 31. Smoke tests

Antes de regressões longas, manter testes rápidos.

## Smoke 1

```text
ADD
SUB
ADDI
```

## Smoke 2

```text
branch simples
jump simples
```

## Smoke 3

```text
store
load
```

## Smoke 4

```text
MUL
CRC
```

Objetivo:

```text
detectar quebra estrutural em segundos
```

---

# 32. Firmware

Após a ISA estar funcional:

1. executar firmware mínimo próprio;
2. executar smoke firmware;
3. executar firmware oficial da ChampionCHIP;
4. registrar ponto de falha;
5. capturar waveform;
6. identificar instrução;
7. identificar módulo;
8. corrigir;
9. executar regressão;
10. repetir.

Meta final:

```text
Firmware oficial = 100%
```

---

# 33. OpenLane

OpenLane só entra depois que:

```text
RTL funcional
+
regressão PASS
+
firmware validado
```

## 33.1 Rodada da Fase 2 em outra máquina

Se a máquina já executou a rodada de 03/12, siga a [seção de correção física](#332-rodada-de-correção-física-na-máquina-de-0312).

Use `cmos_stage2`, a ROM oficial fixada por revisão e SHA-256 e a configuração em `openlane/cmos_stage2/config.json`. Em um clone novo, confirme que o top, o testbench e os alvos `stage2-*` estão disponíveis antes de instalar. A aula 7 descreve como aplicar o patch de transferência quando a revisão ainda estiver local. Recrie dependências e resultados na máquina de destino. [Preparação do clone e síntese genérica](labs/rtl-to-gds/07-sintese.md#fase-2-em-uma-máquina-nova)

Na raiz do projeto, no terminal Ubuntu 24.04 nativo ou WSL2, execute um comando por vez. Avance para a próxima etapa quando a anterior passar. A síntese genérica roda no Ubuntu. Os alvos OpenLane iniciam o Docker com a imagem UNIC-CASS e o PDK SKY130A.

```bash
bash scripts/setup/install.sh
make doctor
make official-fetch
make regression
make stage2-rtl
make stage2-synth
free -h
swapon --show
df -h .
docker info
make setup-openlane
make openlane-env-check
make openlane-env-smoke
mkdir -p results/logs
set -o pipefail
make stage2-openlane-synth 2>&1 | tee results/logs/stage2-openlane-synth-delay0-terminal.log
```

Depois de `PASS fluxo stage2: etapa synth`, execute o floorplan se precisar inspecionar o resultado intermediário. Execute o fluxo completo para obter o layout e as verificações.

```bash
make stage2-openlane-floorplan 2>&1 | tee results/logs/stage2-openlane-floorplan-terminal.log
make stage2-openlane 2>&1 | tee results/logs/stage2-openlane-terminal.log
```

Confira a RAM visível dentro do Ubuntu ou WSL2 e o swap antes da síntese mapeada. A rodada com `AREA 0` de 2 de dezembro de 2026 foi encerrada por falta de memória no ABC. A configuração atual usa `DELAY 0`. Se o processo voltar a registrar `Killed` ou código `137`, preserve os logs da rodada e confirme a causa com `journalctl -k --no-pager -g 'Out of memory|oom-kill|Killed process'`. [Recursos, execução e coleta dos arquivos](labs/rtl-to-gds/08-introducao-openlane.md#fluxo-físico-da-fase-2)

## 33.2 Rodada de correção física na máquina de 03/12

Na máquina que já concluiu a rodada de 09/12, use a
[seção de antena e limites elétricos](#333-antena-e-limites-elétricos-após-a-rodada-de-0912).

A rodada `20261203T130935906351Z` gerou GDSII, com DRC, LVS e antena zerados.
O STA pós-roteamento registrou hold negativo em sete dos nove cantos, com
pior folga de −0,301 ns. As 50 ocorrências somadas entre cantos partiram de
`rst_i`. A pior folga de setup a 100 ns foi +46,196 ns. O máximo por canto foi
22.298 violações de slew e 235 de capacitância.
[Resultados e relatórios de referência](results/experiments/stage2-physical-20261203/README.md)

A configuração em `openlane/cmos_stage2/config.json` habilita
`RUN_POST_GRT_DESIGN_REPAIR` para slew e capacitância e
`RUN_POST_GRT_RESIZER_TIMING` para timing após o roteamento global. A margem
`GRT_RESIZER_HOLD_SLACK_MARGIN=0.35` ns é o alvo inicial de folga positiva no
reparo, escolhido na ordem de grandeza da pior folga negativa medida. O
critério de validação é o STA com parasitas extraídos depois do roteamento
detalhado. Preserve o clock de 100 ns, o SDC de 03/12 e as checagens ativas
para comparar as rodadas.
[Fechamento de timing no LibreLane](https://librelane.readthedocs.io/en/stable/usage/timing_closure/index.html)

Na máquina da rodada anterior, aplique a revisão com essa configuração e
execute na raiz do clone, em Bash. Use a mesma imagem UNIC-CASS e o PDK SKY130A.
O alvo completo já inclui síntese mapeada e implementação física. Para um
clone novo, siga primeiro a preparação da seção 33.1. Se a checagem indicar
que a imagem está ausente, execute `make setup-openlane`.

```bash
git rev-parse --short HEAD
make openlane-env-check
mkdir -p results/logs
set -o pipefail
make stage2-openlane 2>&1 | tee "results/logs/stage2-post-grt-$(date -u +%Y%m%dT%H%M%SZ)-terminal.log"
```

O executor reaproveita o PASS genérico se os hashes do manifesto ainda
corresponderem ao RTL, à ROM e à netlist locais. Caso a preparação informe que
a evidência está ausente ou desatualizada, execute `make stage2-synth`, confira
o PASS dos dois boots e repita o comando físico. Se faltar o firmware no
cache, execute `make official-fetch` antes da síntese genérica.

Use o caminho impresso em `Entradas e resultados isolados` para conferir a
execução. Em `design/runs/run/`, verifique `resolved.json` e os logs de
`OpenROAD.RepairDesignPostGRT` e `OpenROAD.ResizerTimingPostGRT`. Compare
`final/metrics.json` e o `summary.rpt` do STA pós-roteamento com a rodada de
03/12. Para fechar a rodada, confirme zero violações de setup e hold em todos
os cantos, zero violações de slew e capacitância e DRC, LVS e antena zerados.
Use o GDSII e a netlist final da mesma rodada.

Se hold persistir, abra os `min.rpt` nos cantos com falha e confira se
`rst_i` ainda é a origem. Use o log do reparo pós-GRT para verificar se ele
atingiu a margem ou esgotou os recursos de reparo. Se atingiu a margem e a
folga voltou a ficar negativa após a extração, teste uma margem maior em uma
rodada isolada e compare setup, área e ocupação. Se ainda houver slew ou
capacitância, use `checks.rpt` para localizar as redes e ajustar as margens
`GRT_DESIGN_REPAIR_MAX_SLEW_PCT` e `GRT_DESIGN_REPAIR_MAX_CAP_PCT` em função
das violações medidas. Qualquer mudança no atraso externo de `rst_i` exige
um contrato que descreva como o reset chega ao chip. Se uma etapa abortar
antes do STA final, preserve os logs e diagnostique o primeiro erro antes de
repetir o fluxo.

## 33.3 Antena e limites elétricos após a rodada de 09/12

Use a rodada `20261209T150508425023Z` como referência. Ela exportou o
GDSII e a GL e aprovou setup, hold, DRC e LVS. O signoff segue pendente
com duas redes de antena em `met2`, 21.105 violações de slew e 163 de
capacitância no pior canto. O STA também registrou 237 violações de fanout.
[Registro da rodada](results/experiments/stage2-grt20-20261209/README.md)

1. Na máquina da rodada de referência, confirme o ambiente e o manifesto
   genérico. Parta da configuração com margens elétricas de 20%. O primeiro
   teste é `DRT_ANTENNA_REPAIR_ITERS=5`. Execute `make stage2-openlane` com
   o log da tentativa e confira o relatório final de antena.
2. Se antena persistir, localize as redes e pinos na rodada atual. Use a
   contagem por iteração, a camada e a regra do PDK para escolher entre
   reforçar o reparo automático, inserir diodo ou testar um salto de camada.
3. Trate slew, capacitância e fanout pelo `checks.rpt` pós-roteamento.
   Localize os drivers e as cargas das redes com maior excesso. Compare
   cada ajuste com a rodada de referência, mantendo as restrições de timing
   e limites elétricos. Investigue novamente qualquer regressão em setup,
   hold, DRC, LVS, conectividade ou antena.
4. Confira os avisos de parasitas, conectividade e fontes de alimentação
   com os relatórios finais. Registre o escopo da análise de IR drop.
   Arquive a configuração, os relatórios, o GDSII e a GL da mesma rodada.

O roteiro apresenta os comandos, a ordem dos experimentos e as opções
condicionadas ao diagnóstico de cada falha. [Roteiro de fechamento físico](openlane/cmos_stage2/fechamento-fisico.md)

### Efeito do reparo de antena nas demais violações

As rodadas completas de 09 e 10/12 mostram por que a decisão de aceitar
um ajuste precisa considerar todas as violações juntas.

| Rodada | Tempo total | Redes com antena | Slew | Capacitância | Fanout |
|---|---:|---:|---:|---:|---:|
| [09/12 · referência](results/experiments/stage2-grt20-20261209/summary.json) | 2 h 53 min 46 s | 2 | 21.105 | 163 | 237 |
| [10/12 · mais iterações de reparo de antena](results/experiments/stage2-drt5-20261210/summary.json) | 3 h 04 min 36 s | 0 | 21.107 | 164 | 237 |
| [10/12 · ajuste de comprimento de fio](results/experiments/stage2-wire300-20261210/summary.json) | 2 h 37 min 28 s | 0 | 17.734 | 49 | 199 |

O ajuste de antena zerou as redes afetadas e elevou slew e capacitância.
Pelo critério atual, essa tentativa ficaria no histórico para diagnóstico.
A rodada com ajuste de comprimento de fio reduziu as três contagens
elétricas e preservou o zero de antena. A promoção ainda depende das
checagens físicas e da simulação da netlist dessa mesma rodada.

Há também o relato de uma rodada de aproximadamente cinco horas que zerou
antena e piorou outras violações. Para confirmar a duração e o ponto de
partida dessa rodada, associe ao relato o `console.log`, o `summary.json`
e a configuração da execução correspondente.

### Execução automática no NUC

O alvo `stage2-openlane-tune` do Makefile chama
[scripts/openlane/tune_stage2.py](scripts/openlane/tune_stage2.py).
**Decisão para a entrega.** Mantenha a automação atual. Use os relatórios
de uma rodada completa para escolher o próximo ajuste, teste um parâmetro
enquanto houver progresso e combine dois somente quando as medições
isoladas justificarem o par. Valide toda candidata no fluxo completo.
O script chama [run_simple.py](scripts/openlane/run_simple.py) com a etapa
`full`, cria um diretório novo e roda o LibreLane desde a síntese mapeada
até o roteamento e as checagens finais. O manifesto da síntese genérica
serve de pré-requisito enquanto os hashes das entradas e da netlist
conferirem. O checkpoint da busca guarda a configuração, as métricas e os
caminhos dos artefatos da melhor rodada. `--baseline` usa esse registro
para comparar novas execuções completas.

#### Preparar o NUC

Use a raiz do clone no terminal Linux do NUC. Confirme que a revisão da
automação está aplicada, que o disco tem espaço para as rodadas e o pacote
final e que a máquina tem RAM e swap disponíveis. Se uma rodada manual
estiver ativa, acompanhe-a até gravar seu `summary.json` antes de iniciar a
busca. Mantenha uma execução física por vez no NUC.

```bash
git rev-parse --short HEAD
git status --short
test -f scripts/openlane/tune_stage2.py
free -h
swapon --show
df -h .
docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
make openlane-env-check
docker image inspect "${UNICCASS_DOCKER_IMAGE:-isaiassh/unic-cass-tools:1.1.0}" --format '{{.Id}}'
```

Use a imagem com o mesmo `image_id` da referência e o PDK SKY130A. Se o
check informar que falta a imagem, execute `make setup-openlane` e confira
o ID antes de avançar. Se faltar a ROM oficial local, execute
`make official-fetch`. Se o manifesto genérico estiver ausente, inválido
ou desatualizado, execute `make stage2-synth` uma vez e confira o PASS dos
dois boots e `results/logs/stage2_synth.json`. Se for um clone novo, use a
preparação da [aula de síntese](labs/rtl-to-gds/07-sintese.md#fase-2-em-uma-máquina-nova).

Confira a referência escolhida antes de ocupar o NUC. Em 13/12/2026, o
`--dry-run` neste clone reconheceu a sétima rodada, com 0 redes e 0 pinos
de antena, 13.217 violações de slew, 4 de capacitância e 4 de fanout. O
primeiro ajuste sugerido foi a margem de slew de 25% para 30%. Se o NUC
já tiver uma rodada posterior completa e comparável, confira seu resumo
antes de fixar a referência. O `image_id` esperado consta no resumo da
rodada escolhida. [Resumo da sétima rodada](results/experiments/stage2-cts5-wire200-slew25-20261211/summary.json)

```bash
make stage2-openlane-tune TUNE_ARGS=--dry-run
```

#### Executar e acompanhar

Se já existir a sessão, use `tmux attach -t stage2-tune`. Para abrir uma
sessão nova a partir da raiz do clone, execute:

```bash
tmux new -s stage2-tune
```

Dentro da sessão, execute uma vez e preserve o log do terminal.

```bash
mkdir -p results/logs
set -o pipefail
tune_log="results/logs/stage2-tune-$(date -u +%Y%m%dT%H%M%SZ).log"
make stage2-openlane-tune TUNE_ARGS='--max-runs 4 --max-stalls 3 --max-pairs 1' 2>&1 | tee "$tune_log"
```

Use `Ctrl+B` seguido de `D` para sair da visualização e
`tmux attach -t stage2-tune` para voltar. O comando permite até quatro
rodadas, incluindo até uma tentativa combinada. `--max-runs 0` usa os
limites de progresso e o espaço de ajustes previstos. Sem argumentos, o
limite total é de três rodadas. Para esta entrega, escolha um limite
finito que caiba na janela disponível. A 3 horas por rodada, quatro
tentativas representam cerca de 12 horas de fluxo. Se houver tempo para
uma única tentativa, use `--max-runs 1` e preserve a janela de preparação
do pacote, revisão do relatório e envio até o prazo informado de 20/12/2026.

A busca começa com ajustes isolados. Após três rejeições consecutivas
ou quando os ajustes isolados se esgotarem, ela pode combinar dois
ajustes elétricos se as medições na mesma referência mostrarem que um
reduz a contagem que o outro piorou. `--max-pairs 0` desativa essa etapa.
O `summary.json` guarda o foco, as diferenças por métrica, a duração e
as rodadas que justificaram cada combinação.

Use o SDC, o clock de 100 ns, a ROM oficial e as checagens da configuração
de referência. Cada promoção exige redução de alguma contagem sem aumento
nas demais, setup e hold aprovados nos nove cantos, DRC, LVS,
conectividade, parasitas e dois boots do firmware oficial na netlist
mapeada da própria rodada, com o PDK e a imagem Docker fixados.

O terminal informa o caminho em `build/openlane-stage2-tune/<data-UTC>/`.
Consulte o `summary.json` para ver o status e o campo `best` com a melhor
rodada validada. O `best-config.json` guarda sua configuração e `version.json`
registra o commit Git, a imagem do Docker e os hashes dos arquivos copiados
em `project/`. Cada `attempt-NN/summary.json` aponta para a rodada em
`build/openlane-stage2/`, com logs, configuração, netlist e GDSII quando
exportados. Para acompanhar uma rodada longa, observe o `console.log` e o
log da etapa atual em `design/runs/run/`. No roteamento detalhado, acompanhe
as passagens e as contagens de violações no log do TritonRoute.

#### Encerrar a busca e preparar a entrega

`ZERO_VIOLATIONS` indica que as verificações automáticas passaram e a rodada
está pronta para revisão de signoff. `PLATEAU` indica que a busca atingiu
o limite de rejeições consecutivas e ficou sem combinações elegíveis.
`LIMIT` indica o limite total e `NO_CANDIDATE` indica que os ajustes
previstos acabaram. Nesses três últimos casos, prepare a entrega com o
resultado em `best`. Se a busca registrar `ERROR`, confira o primeiro erro
no `console.log` ou no `gate-level.log` antes de repetir. Se a sessão SSH
cair, consulte o `tmux` e o Docker para confirmar o estado da execução.
Depois de uma interrupção, use o caminho de `best.summary` com `--baseline`
para iniciar uma nova busca completa caso ainda haja tempo. Se `best`
estiver vazio, preserve a referência que já estava documentada e confira
a validação que impediu a promoção.

Preserve a pasta da sessão, o log do terminal e a pasta da rodada escolhida
em `best.summary`, inclusive se ela vier do arquivo em `results/experiments/`.
Separe o GDSII, a netlist final, as métricas, os relatórios de STA nos nove
cantos, DRC, LVS e antena, a configuração resolvida, o SDC e a prova da
simulação da GL. Confira o mesmo ID em todos os artefatos. Faça a cópia
enquanto a busca roda, se já houver uma rodada validada, e atualize o
pacote se uma melhor for promovida. No limite de tempo, feche com a melhor
rodada concluída e registre as contagens remanescentes e o status de
signoff no relatório.
[Arquivos da rodada](openlane/cmos_stage2/README.md#o-que-enviar-para-o-relatório) · [Critérios da decisão de entrega](openlane/cmos_stage2/fechamento-fisico.md#decisão-de-entrega-em-11122026)

## 33.4 Evidências da rodada

Cada alvo físico cria uma rodada em `build/openlane-stage2/<data-UTC>/`. Use o `summary.json`, o `console.log`, o snapshot da configuração e os resultados dessa mesma rodada. Preserve também o manifesto da síntese genérica com os hashes da ROM, RTL e netlist. Antes de declarar signoff, confira GDSII, netlist mapeada, métricas, timing, DRC, LVS e antena na rodada completa. [Locais dos artefatos](openlane/cmos_stage2/README.md#o-que-enviar-para-o-relatório)

Cada run deve registrar:

- data;
- responsável;
- commit RTL;
- configuração;
- warnings;
- erros;
- área;
- densidade;
- etapa alcançada;
- GDSII gerado ou não;
- ação seguinte.

---

# 34. Definition of Done da parte RTL

A parte RTL somente pode ser considerada concluída quando:

```text
[ ] todos os módulos possuem RTL
[ ] todos os módulos possuem TB
[ ] todos os módulos possuem documentação
[ ] todos os módulos possuem evidência
[ ] todos os módulos foram integrados
[ ] datapath está versionado
[ ] FSM está versionada
[ ] interfaces estão versionadas
[ ] mapa de memória está versionado
[ ] 47/47 instruções passam
[ ] regressão completa passa
[ ] firmware oficial executa até o final
[ ] versão RTL final possui tag
```

Tag sugerida:

```text
rtl-v1.0-championchip
```

---

# 35. Regra de trabalho para agentes e colaboradores

Ao receber uma tarefa RTL:

1. identificar o bloco;
2. localizar a especificação oficial correspondente;
3. verificar dependências;
4. consultar Ibex apenas se útil;
5. não alterar interfaces sem justificativa;
6. implementar a menor mudança necessária;
7. criar/atualizar TB;
8. executar teste unitário;
9. executar integração;
10. executar regressão;
11. documentar;
12. registrar commit;
13. atualizar cobertura;
14. só então marcar como concluído.

Nunca:

- implementar vários blocos ao mesmo tempo sem necessidade;
- alterar arquitetura silenciosamente;
- aceitar waveform visual como único critério de teste;
- copiar arquitetura do Ibex para substituir a especificação ChampionCHIP;
- avançar com regressão quebrada;
- assumir codificação de instrução não confirmada;
- deixar documentação para o final.

---

# 36. Prioridade operacional

Sempre priorizar nesta ordem:

```text
1. CORREÇÃO FUNCIONAL
2. VERIFICAÇÃO
3. INTEGRAÇÃO
4. REGRESSÃO
5. DOCUMENTAÇÃO
6. FIRMWARE
7. FLUXO FÍSICO
8. OTIMIZAÇÃO
```

Não otimizar área, timing ou estilo antes de existir uma versão funcional e verificável.

---

# 37. Resultado esperado

Ao seguir este AGENTS.md, o processador não deve surgir como um conjunto de módulos isolados.

Ele deve evoluir assim:

```text
bloco correto
      ↓
bloco integrado
      ↓
nova família de instruções
      ↓
regressão preservada
      ↓
processador progressivamente mais completo
      ↓
47 / 47
      ↓
firmware oficial
      ↓
OpenLane
      ↓
GDSII
```

Esse é o caminho principal da frente RTL da CMOS.
