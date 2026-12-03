#!/usr/bin/env python3
"""Síntese lógica genérica e teste da netlist; não executa fluxo físico/GDSII."""
# Entrada: RTL + build/simple.hex. Saída: netlist Verilog/JSON, logs e manifesto.
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]


def run(args,log):
    # Limita o tempo e registra stdout/stderr antes de propagar erros ao Makefile.
    try:
        p=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,timeout=180)
    except subprocess.TimeoutExpired as error:
        log.write_text('TIMEOUT: '+' '.join(args)+'\n')
        raise RuntimeError(f'timeout: {log}') from error
    log.write_text('$ '+' '.join(args)+'\n'+p.stdout+p.stderr)
    if p.returncode:
        raise RuntimeError(f'command failed: see {log}')
    return p.stdout+p.stderr


def main(design):
    logs=ROOT/'results/logs'
    logs.mkdir(parents=True,exist_ok=True)
    for tool in ('yosys','iverilog','vvp'):
        if not shutil.which(tool):
            raise RuntimeError(f'{tool} ausente; execute scripts/setup/install.sh')
    if design == 'stage2':
        top_name = 'cmos_stage2'
        rom = 'build/official.hex'
        bench = 'tb_stage2'
        bench_source = 'tb/integration/tb_stage2.sv'
        bench_defines = ['-DSTAGE2_NETLIST']
        # Revalida a imagem fixada, inclusive se já houver um .hex em build/.
        run([sys.executable, 'scripts/sim/build_official.py'], logs/'stage2_image.log')
        inputs = ['scripts/sim/build_official.py', 'scripts/sim/isa.py',
                  'firmware/official/source.json', 'docs/isa/enabled.json']
    else:
        top_name = 'simple_system'
        rom = 'build/simple.hex'
        bench = 'tb_simple_netlist'
        bench_source = 'scripts/synth/tb_simple_netlist.sv'
        bench_defines = []
        inputs = []
        if not (ROOT/rom).is_file():
            raise RuntimeError('execute make simple-firmware primeiro')

    stem = f'{design}_netlist'
    netlist = f'build/{stem}.v'
    netlist_json = f'build/{stem}.json'
    rtl=sorted(str(p.relative_to(ROOT)) for p in (ROOT/'rtl').glob('*.sv'))
    # Lê módulos sem elaborar, escolhe o top, sintetiza/achata hierarquia e exporta.
    # As células são genéricas: este comando não fornece PDK, placement ou routing.
    flow='; '.join([
        'read_verilog -sv -defer '+' '.join(rtl),
        f'hierarchy -check -top {top_name}',
        f'synth -top {top_name} -flatten',
        'check -assert', 'stat',
        f'write_verilog -noattr {netlist}',
        f'write_json {netlist_json}'])
    run(['yosys','-p',flow],logs/f'{design}_synth.log')
    # Inspeciona a estrutura produzida: memórias mapeadas e ausência de estado inicial.
    top=json.loads((ROOT/netlist_json).read_text())['modules'][top_name]
    cells=top.get('cells',{})
    if top.get('memories') or any('$mem' in c['type'] for c in cells.values()):
        raise RuntimeError('memória não mapeada na netlist')
    if any('init' in net.get('attributes',{}) for net in top['netnames'].values()):
        raise RuntimeError('netlist depende de inicialização de registrador')
    counts={}
    for cell in cells.values():
        counts[cell['type']]=counts.get(cell['type'],0)+1
    if not any('DFF' in kind for kind in counts):
        raise RuntimeError('circuito sequencial ausente')
    for name in ('done_o','success_o','fault_o'):
        if not all(isinstance(bit,int) for bit in top['ports'][name]['bits']):
            raise RuntimeError(f'saída constante inesperada: {name}')
    # Compila somente a netlist com seu TB; os arquivos RTL originais não entram aqui.
    executable = f'build/tb_{stem}'
    run(['iverilog','-g2012',*bench_defines,'-s',bench,'-o',executable,
         netlist,bench_source],logs/f'{stem}.compile.log')
    output=run(['vvp',executable],logs/f'{stem}.log')
    if 'PASS' not in output:
        raise RuntimeError('netlist sem PASS')
    version_log = 'yosys_version.log' if design == 'simple' else 'stage2_yosys_version.log'
    version=run(['yosys','-V'],logs/version_log).strip()
    files=rtl+[rom,netlist,'scripts/synth/simple.py',bench_source,*inputs]
    # O manifesto vincula os resultados aos hashes desta ROM, RTL e netlist.
    summary={'status':'PASS','scope':'generic synthesis; no PDK/timing/physical signoff','top':top_name,
             'yosys':version,'cells':len(cells),'cell_types':counts,'netlist_simulation':'PASS',
             'sha256':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files}}
    if design == 'stage2':
        image = json.loads((ROOT/'build/official_image.json').read_text())
        summary['firmware'] = {key: image[key] for key in ('commit', 'source_sha256', 'image_sha256')}
    (logs/f'{design}_synth.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(output.strip())
    print(f'PASS {design} synthesis: {len(cells)} generic cells, mapped memories, no register init')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--design', choices=('simple', 'stage2'), default='simple')
    args = parser.parse_args()
    path=ROOT/f'results/logs/{args.design}_synth.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps({'status':'RUNNING'},indent=2)+'\n')
    try:
        main(args.design)
    except (RuntimeError,OSError,ValueError,KeyError) as error:
        # Uma execução falha não deixa manifesto PASS antigo para esta etapa.
        path.write_text(json.dumps({'status':'FAIL','error':str(error)},indent=2)+'\n')
        sys.exit(str(error))
