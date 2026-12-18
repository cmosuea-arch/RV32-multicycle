# Conferência do relatório e da submissão

Consulta inicial em **15/10/2026**, revisada em **13/12/2026** com base no [Champion-chip-guia-fase-2.pdf](../../Champion-chip-guia-fase-2.pdf),
versão 1.0/2026, 24 páginas. Referências abaixo usam páginas físicas do arquivo
combinado. SHA-256:

```text
3107f22f7153aca25ea8f472be4dff7474b5c6b9b5b1f0d490da190f5e85ab41
```

O Guia de Submissão foi lido integralmente (pp. 2–4), junto ao Block Guide que
o acompanha. Esta lista distingue exigências expressas do guia de escolhas
editoriais e critérios internos CMOS. Não certifica atendimento a regulamento
geral ou retificações que não estejam nesse arquivo.

## Requisitos expressos do guia

| ID | Origem | Exigência | Local no relatório | Situação da versão 0.10 |
|---|---|---|---|---|
| R01 | §1, p. 2 | Objetivo, arquitetura, módulos, funcionamento e funcionalidades | §1 | Redigido para o escopo atual |
| R02 | §2, pp. 2–3 | Quantidades esperadas/implementadas e percentual por categoria | §2.1 | 47/47; CRC e sistema integrados; EEI CMOS documentado |
| R03 | §2, p. 3 | Lista de instruções por categoria | §2.1 | Incluída junto à tabela de cobertura; FENCE, ECALL e EBREAK sob o EEI CMOS |
| R04 | §2, p. 3 | Tabela opcode/funct3/funct7 das instruções implementadas | §§2.3–2.6 | 47 implementadas; conferidas com CSV |
| R05 | §3, p. 3 | Desenho completo do datapath com unidade de controle | §3 | Três painéis SVG/PNG incluídos, conferidos com o RTL atual; rever se houver alteração funcional |
| R06 | §4, p. 3 | Explicação de cada módulo desenvolvido | §§4.1–4.2 | 18 módulos descritos, incluindo `simple_system` e `cmos_stage2` |
| R07 | §4, p. 3 | Diagrama por módulo feito no ChipInventor | §§4.1–4.2 | F02–F18 e F18-B pendentes, sob responsabilidade de outro colaborador |
| R08 | §4, p. 3 | Testbenches individuais | §4 e código da entrega | 14 unitários e 20 de integração passaram em 03/12. Incluir os fontes no pacote |
| R09 | §5, p. 4 | Área total e densidade após fluxo OpenLane | §5 | Die de 1,64424 mm² e ocupação final de 58,11% na sétima rodada |
| R10 | §5, p. 4 | Imagem do GDSII final | §5 | [F19 da 19ª rodada](cmos-stage2-f19-rodada19.png) exportada em 18/12. Falta substituir a figura da 7ª no PDF |
| R11 | §6, p. 4 | Waveforms comprovando execução do firmware de validação | §6 | F21 oficial no PDF; F20-A/B próprios preservados no repositório |
| R12 | §6, p. 4 | Logs do TB mostrando conclusão sem erros | §6 | RTL com x4=0 e 252 commits. A GL de 11/12 completou dois boots de 1.026 ciclos cada |
| R13 | §7, p. 4 | Vídeo de 5–7 min no YouTube cobrindo os seis temas indicados | Entregável separado | Publicado em 18/12/2026: [youtu.be/ySyDUqWoMPE](https://youtu.be/ySyDUqWoMPE), 5 min 31 s |
| R14 | §8, p. 4 | Relatório PDF contendo tópicos 1–6, máximo 20 páginas | PDF preliminar | 14/20 páginas com os seis tópicos. Faltam diagramas e revisão final |
| R15 | §9, p. 4 | Relatório, GDSII, GL, config.json e todo o código, incluindo TBs | Pacote de submissão | Candidata final: 19ª rodada. GDSII, GL e config.json no [pacote de entrega](../../results/experiments/stage2-rodada-19-20261217/entrega/README.md). Falta o relatório final |

O guia menciona `results/final/verilog/gl`. No LibreLane usado na sétima
rodada (`20261211T144510194176Z`), a [GL mapeada](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/nl/cmos_stage2.nl.v)
fica em `run/final/nl/`. Reunir a GL com o [GDSII](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/gds/cmos_stage2.gds.gz)
e a [configuração de entrada](../../results/experiments/stage2-cts5-wire200-slew25-20261211/config/source.json)
como `config.json`. Descompactar o GDSII para a entrega, preservando também o SDC correspondente. Conferir o
[manifesto SHA-256](../../results/experiments/stage2-cts5-wire200-slew25-20261211/SHA256SUMS) antes de extrair os arquivos.

## Figuras e evidências a produzir

| Identificador | Conteúdo | Critério de revisão |
|---|---|---|
| F01-A/B/C | Datapath completo + controle | Incluídos nas páginas 5–7; fontes em architecture/figures/ |
| F02–F08 | ALU, RF, Immediate, PC, IR, IMEM, Branch Comparator | Exportação ChipInventor, pinos legíveis, correspondência ao RTL |
| F09–F13 | LSU, DMEM, Address Decoder, Decoder, FSM | Incluir controles, máscaras, latência e erros |
| F14–F18 | Multiplicador, CRC, Core, Top, simple_system | Identificar CRC e sistema experimental; alinhar top final |
| F18-B | Top físico `cmos_stage2` | Identificar ROM, RAM, monitor de término e cinco pinos |
| F19 | [GDSII da candidata](cmos-stage2-f19.png) | Vista met1–met5 do die da sétima rodada. Substituir se mudar a candidata |
| F20-A/B | Waveform do firmware próprio | F20-A/B próprios preservados como apoio, com VCD/logs/hashes |
| F21 | Waveform do firmware oficial | Protocolo oficial, etapa final e ausência de erros, acompanhados de log |

As figuras podem ser agrupadas em painéis legíveis. A numeração é uma escolha
editorial, não uma exigência da organização. Este rascunho não contém imagens
simuladas ou ilustrativas apresentadas como waveforms reais.

## Controle dos resultados citados

| Afirmação | Evidência principal | Limite |
|---|---|---|
| 47/47 e codificações | `docs/isa/coverage.csv` | Contagem funcional sob EEI CMOS; imagem oficial exercita 44 tipos |
| 33 TBs e lint PASS | `results/experiments/isa-47-20261027/logs/regression.json` | Campanha de outubro anterior ao top físico |
| 34 TBs e lint PASS | [Regressão de 03/12](../../results/experiments/stage2-physical-20261203/regression/regression.json) | Inclui `tb_stage2` e lint de três tops |
| Setup e hold em nove cantos, DRC, LVS e antena aprovados | [Métricas da sétima rodada](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/metrics.json) | Signoff aberto por slew, capacitância e fanout |
| Simulação funcional da GL aprovada | [Log](../../results/experiments/stage2-gl-20261213/gate-level.log) e [hashes](../../results/experiments/stage2-gl-20261213/gate-level.json) | Atraso zero, sem SDF. Análise temporal por STA |
| CRC e firmware oficial PASS | `results/experiments/isa-47-20261027/` | Fonte edc7d599; 16 CRCs, 44 tipos e término em x4/loop |
| 598 aposentadorias, 2579 ciclos e SW em 25795 ns | `results/experiments/firmware-wave/` | Smoke próprio reexecutado; VCD e TB conferem a escrita; não é benchmark geral |
| 32922 células e dois boots na netlist | `results/experiments/simple/simple_synth.json`, `simple_netlist.log` | Histórico antes do CRC corrigido; sem PDK/timing/área física |
| Ambiente físico aprovado | `results/openlane/environment-smoke.md` | Somente circuito de exemplo LibreLane |

Manifestos de rodadas anteriores não comprovam automaticamente o estado de
arquivos modificados depois. A redação usa evidências históricas identificadas;
o fechamento da entrega deve registrar uma rodada nova no commit final.

## Organização das páginas

A versão 0.10 ocupa **14 páginas**, com seis disponíveis. A revisão 0.4 removeu
repetições e detalhes didáticos do PDF; descrições de módulos e testes foram
concentradas em tabelas. Os tamanhos de fonte foram preservados.

| Parte | Páginas do rascunho |
|---|---|
| Visão geral, arquitetura e método | 1 |
| Cobertura, lista e codificações | 2–4 |
| Datapath e controle | 5–7 |
| Módulos e testbenches | 8–9 |
| Resultados físicos e evolução das sete rodadas | 10 |
| GDSII e pendências elétricas | 11 |
| Firmware e testes em RTL e netlists | 12 |
| Waveform oficial de término | 13 |
| Referências e histórico | 14 |

A reserva prevê até cinco páginas para diagramas ChipInventor e uma de margem.
As figuras devem ser legíveis, com grupos por função próximos à descrição dos
módulos. O responsável pelos diagramas é outro colaborador, conforme informado
pelo usuário. Rever a paginação depois de receber as imagens reais.
O limite considera tudo, inclusive identificação e referências.

A4, fonte DejaVu, margens, referências e esta distribuição são escolhas de
edição. O guia consultado não determina template, ABNT, fonte ou margens.
Revisar paginação após incorporar imagens e resultados; não reduzir fontes
a ponto de comprometer a leitura para manter a contagem.

## Antes de submeter

- [ ] Conferir eventuais atualizações e regras adicionais da plataforma.
- [ ] Preencher integrantes, instituição e orientador e revisar autoria.
- [x] Registrar P01 e P03 com o firmware publicado e P02 com os testes do EEI CMOS.
- [ ] Confirmar com a organização a interface do top físico, em especial UART e GPIO ([P04](../architecture/official_questions.md)).
- [ ] Conferir tabelas ISA com o RTL final, testes e firmware oficial.
- [x] Incorporar datapath/controle da versão atual (três painéis, revisados em 17/10/2026).
- [ ] Rever as figuras após mudanças de RTL e incorporar diagramas ChipInventor de cada módulo.
- [x] Incluir área, ocupação e imagem F19 da candidata de 11/12.
- [x] Conferir setup e hold nos nove cantos, DRC, LVS, conectividade e antena.
- [x] Vincular o teste funcional de dois boots à GL pelos hashes da netlist, bancada e log.
- [ ] Revisar 13.217 violações de slew, 4 de capacitância e 4 de fanout. Registrar as pendências da rodada escolhida e o alcance da análise de queda de tensão.
- [x] Incluir waveform de término/log do firmware próprio e arquivar boot, VCD e hashes (17/10/2026).
- [x] Incluir waveform e logs oficiais: simulação RTL completa em 27/10, sem declaração de timing físico.
- [ ] Vincular relatório, RTL, testes, firmware e resultados físicos ao commit de entrega.
- [ ] Gerar PDF final, contar no máximo 20 páginas e revisar visualmente todas elas.
- [x] Produzir vídeo de 5–7 minutos no YouTube: arquitetura, funcionamento, simulação, firmware, OpenLane e layout. Publicado em 18/12/2026: [youtu.be/ySyDUqWoMPE](https://youtu.be/ySyDUqWoMPE).
- [ ] Reunir relatório, GDSII, GL, config.json e todo o código/testbenches da mesma versão.

DRC/LVS, timing, hashes, regressão contínua e tag de fechamento são controles de
engenharia internos documentados em AGENTS.md. São úteis para a validade técnica,
mas não foram inventados como critérios de pontuação no Guia de Submissão.

## Histórico de conferências

**13/12/2026 · v0.10.** Atualização das evidências físicas até a sétima
rodada e inclusão da simulação funcional da GL. O histórico das versões
anteriores está no [registro de revisões](README.md#histórico-de-revisões).

Revisão editorial de 17/10/2026: figuras F01-A/B/C incorporadas e PDF conferido
com 17 páginas. O usuário informou que a organização ainda não enviou as
definições nem o firmware oficial; essa dependência estava aberta naquela data.

Revisão da captura em 17/10/2026: `make wave` executado em cópia isolada;
figuras F20-A/B incorporadas; PDF com 19 páginas. Apenas o TB do firmware próprio
foi reexecutado, sem nova regressão completa ou implementação física.

Revisão editorial 0.4: texto reduzido e tabelas consolidadas, PDF de 19 para
12 páginas; janela de boot preservada no repositório. Nenhum teste ou fluxo
físico foi reexecutado. Diagramas ChipInventor a cargo do colaborador responsável.

Revisão editorial 0.5, 20/10/2026: incorporadas as mensagens encaminhadas pelo
usuário. A variante CRC e a forma geral do firmware estão identificadas; faltam
contrato dos operandos/bytes e arquivo/protocolo oficial. Registro rastreável em
[clarifications_20261020.md](../architecture/clarifications_20261020.md).
Sem alteração RTL, nova regressão ou fluxo físico nesta revisão.
