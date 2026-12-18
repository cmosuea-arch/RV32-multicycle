# Relatório da Fase 2 — versão de trabalho

- [Relatório editável](relatorio.md): redação técnica nos seis tópicos do guia.
- [Prévia PDF](relatorio-preliminar.pdf): versão preliminar, não pronta para submissão.
- [Conferência dos requisitos](conformidade.md): exigência, página de origem e pendência.
- [Vídeo de apresentação no YouTube](https://youtu.be/ySyDUqWoMPE): entregável do item 7 do guia (5–7 min).

## Figura F19 da candidata final (18/12/2026)

A [imagem da 19ª rodada](cmos-stage2-f19-rodada19.png) foi exportada
diretamente do [GDSII da candidata](../../results/experiments/stage2-rodada-19-20261217/run/final/gds/cmos_stage2.gds.gz)
do commit `0a4cb6d`, no KLayout 0.30.5. A imagem tem 1800 × 1815 pixels
e mostra todo o die de 1.276,93 × 1.287,65 µm, com a hierarquia completa
e os metais met1 a met5 (68/20 a 72/20). Os metais inferiores estão em tons
de azul e os superiores em dourado. Textos e grade foram desabilitados.

Use esta imagem como F19 na revisão final do relatório, identificando a
19ª rodada e a área total de 1,64424 mm². A origem foi conferida pelo
SHA-256 do GDSII registrado no
[resumo da rodada](../../results/experiments/stage2-rodada-19-20261217/summary.json).
A prévia v0.10 e a figura da sétima rodada continuam registrando os
resultados da revisão de 13/12.

## Situação em 13/12/2026

**Versão 0.10 · 14 de 20 páginas.** O relatório reúne os resultados das
sete rodadas físicas disponíveis. A [sétima rodada](../../results/experiments/stage2-cts5-wire200-slew25-20261211/summary.json)
é a referência desta revisão. Houve aprovação de setup e hold nos nove
cantos, DRC, LVS e antena. O signoff segue aberto com 13.217 violações de
slew, quatro de capacitância e quatro de fanout no pior caso de cada métrica.
A [simulação funcional da netlist mapeada](../../results/experiments/stage2-gl-20261213/gate-level.log)
confirmou dois boots do firmware oficial com atraso zero, sem SDF.

A [figura F19](cmos-stage2-f19.png) foi exportada no KLayout 0.30.14 a
partir do [GDSII da rodada de 11/12](../../results/experiments/stage2-cts5-wire200-slew25-20261211/run/final/gds/cmos_stage2.gds.gz).
A vista cobre todo o die de `cmos_stage2` com hierarquia completa, apenas
os metais met1 a met5 (68/20 a 72/20), sem textos ou grade. As cores
diferenciam os níveis de metal. O arquivo original está preservado.

Ao trocar a candidata, conferir o manifesto SHA-256 e atualizar as seções
1, 5 e 6, a figura F19, a simulação da GL e as referências da mesma rodada.
Manter os registros anteriores e conferir a [lista de entrega](conformidade.md).

## Histórico de revisões

**Versão 0.9, 08/12.** A seção 5 registra a transição de `AREA 0`, interrompida
no ABC, para a síntese mapeada aprovada com `DELAY 0` no NUC. Registra também
o diagnóstico de hold em `rst_i` e os ajustes pós-roteamento global,
com nova execução em SKY130A pendente.

**Versão 0.8, 03/12.** A seção 5 reúne as medições e os artefatos do
`cmos_stage2` em SKY130A, vinculados ao RTL `b161d64` e à ROM oficial.
[Relatório da rodada e arquivos](../../results/experiments/stage2-physical-20261203/README.md).

**Versão 0.7, 27/10:** 47/47 sob o EEI CMOS, 33 TBs/lint e firmware
oficial PASS. FENCE, ECALL e EBREAK passaram sob o [EEI CMOS](../architecture/system.md).
A imagem oficial exercitou 44 tipos. O PDF inclui a figura F21 real, conferida com log/VCD, mantendo
12 páginas e espaço para diagramas/resultados físicos.
[Evidências da rodada](../../results/experiments/isa-47-20261027/README.md).
Os comentários e as aulas receberam uma
[revisão editorial posterior](../../results/experiments/documentation-20261027/README.md),
sem alterar a implementação, as figuras ou o PDF v0.7. O guia detalhado para
acompanhar os arquivos fica em [code_guide.md](../code_guide.md).

**Versão 0.6.** Correção do CRC, nova regressão e execução oficial no RTL.

**Versão 0.5, 20/10/2026.** A organização indicou CCITT-FALSE para CRCB,
CRCH e CRCW e testes assembly carregados na IMEM. À época, os operandos,
a ordem dos bytes e o firmware ainda aguardavam confirmação.
[Registro original](../architecture/clarifications_20261020.md).

## Fonte normativa consultada

Foi lido o [PDF local da competição](../../Champion-chip-guia-fase-2.pdf),
versão 1.0/2026, 24 páginas: Guia de Submissão nas páginas físicas 2–4 e Block
Guide nas páginas 6–23. O guia exige tópicos 1–6, PDF e no máximo 20 páginas.
A consulta inicial ocorreu em 15/10/2026. A revisão de 13/12/2026
reconferiu as páginas 2–4. O hash do arquivo está na
[conferência](conformidade.md).

Este é o documento normativo disponível no repositório. Não há aqui um
regulamento geral separado nem comprovação de ausência de retificações na
plataforma. Antes de enviar, a equipe deve conferir eventuais instruções
adicionais da organização. Não se atribuem ao guia regras de fonte, margem ou
capa que ele não especifica.

## Atualizar e exportar

Edite `relatorio.md` e atualize a versão e a data do rodapé em `scripts/report/build.py`. As marcações `<!-- pagebreak -->` organizam a paginação;
não aparecem como conteúdo no PDF. A exportação aceita os elementos usados no
rascunho: títulos, parágrafos, tabelas, código, links, negrito, itálico e imagens
PNG/JPEG locais em parágrafos próprios. A proporção das imagens é preservada.
Confira novamente paginação e legibilidade após incorporar novas figuras.

As dependências de edição ficam separadas do ambiente de simulação. Na raiz:

```bash
# Ambiente opcional, sem alterar o requirements.txt dos scripts RTL.
python3 -m venv build/report-venv
build/report-venv/bin/python -m pip install -r scripts/report/requirements.txt
build/report-venv/bin/python scripts/report/figures.py
build/report-venv/bin/python scripts/report/waveforms.py \
  --vcd results/experiments/firmware-wave/smoke.vcd.gz \
  --log results/experiments/firmware-wave/tb_firmware.wave.log
build/report-venv/bin/python scripts/report/build.py
```

Para reexportar a figura oficial a partir da captura identificada:

```bash
build/report-venv/bin/python scripts/report/official_waveforms.py \
  --vcd results/experiments/isa-47-20261027/official.vcd.gz \
  --log results/experiments/isa-47-20261027/logs/tb_official_firmware.wave.log \
  --output results/experiments/isa-47-20261027
```

A geração das figuras usa Ghostscript (`gs`); a fonte editável e a conferência
com o RTL estão em [architecture/figures](../architecture/figures/README.md).
O exportador usa fontes DejaVu em `/usr/share/fonts/truetype/dejavu` (pacote
Ubuntu `fonts-dejavu-core`). Se necessário, use `--font-dir /caminho/das/fontes`.
Também aceita `--source` e `--output`. Ele incorpora as fontes, conta páginas
com pypdf e só substitui o PDF de destino se o total for no máximo 20. Formatos
Markdown ainda não suportados causam erro explícito, evitando perda silenciosa
de conteúdo. Cabeçalho/rodapé identificam esta versão como preliminar.

O PDF é versionado e deve ser regenerado após editar o texto. A versão 0.4
reduziu o relatório de 19 para **12 páginas**, mantendo os seis tópicos exigidos,
44 codificações (41 baseline + 3 experimentais), os 17 módulos, o datapath e o
waveform de término. O corpo e as tabelas mantêm os tamanhos de fonte anteriores.
Comandos detalhados, aulas, inventários e evidências completas ficam referenciados
no repositório. As imagens próprias F20-A/B permanecem no repositório; o PDF v0.6 usa F21 oficial.

## Reserva editorial para a entrega

O PDF ocupa 14 páginas. Das seis restantes, a equipe prevê até cinco
para os diagramas ChipInventor dos 18 módulos, incluindo o experimento
`simple_system` e o top físico `cmos_stage2`, e uma para ajustes finais.
Inserir os painéis nas seções 4.1 e 4.2 quando o colaborador responsável
entregar as figuras. Conferir pinos, larguras e paginação após a montagem.

As figuras F20-A/B e seus logs/VCD/hashes estão em
[results/experiments/firmware-wave](../../results/experiments/firmware-wave/README.md).
Reexportar o arquivo arquivado mantém a origem da evidência. Para obter dados
do RTL atual, execute `make wave` e use `scripts/report/waveforms.py` sem opções;
essa execução atualiza build/logs conforme o fluxo de testes existente.

## Fechamento editorial

Confirmar autoria, instituição, orientação e a interface de submissão.
Revisar os diagramas, a matriz ISA, a escolha da rodada, as pendências
elétricas e os arquivos do pacote. Retirar a marcação de preliminar após a
revisão final do PDF. A [conferência](conformidade.md) inclui o vídeo e
os demais itens de entrega.
