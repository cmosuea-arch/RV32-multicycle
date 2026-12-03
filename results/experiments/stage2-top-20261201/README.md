# Validação do top para a rodada física da Fase 2

Em 01/12/2026, o `cmos_stage2` passou em RTL com a imagem oficial fixada em
`edc7d599`. A bancada aprovou dois boots por pinos em 1026 ciclos cada,
reprovou o caminho oficial de erro e um loop final inválido e observou a
propagação de instrução ilegal. Também verificou reset e retenção das saídas.
[Log da bancada](tb_stage2.log) · [Contrato do top](../../../docs/modules/cmos_stage2.md).

`make regression PYTHON=python3` passou em uma cópia temporária com 34 bancadas,
lint dos três tops, 47/47 em RTL e 44 tipos exercitados pelo firmware publicado.
O manifesto contém os hashes do código dessa execução. A configuração física
tem validação de entradas por testes Python e síntese pendente.
[Log completo](regression.log) · [Manifesto](regression.json) · [Roteiro físico](../../../openlane/cmos_stage2/README.md).
