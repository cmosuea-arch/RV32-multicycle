#!/usr/bin/env python3
"""Executa o fluxo do laboratório ou da Fase 2 com entradas congeladas."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path('openlane/simple_system/config.json')
STAGE2_CONFIG = Path('openlane/cmos_stage2/config.json')
MOUNT = Path('/home/designer/shared/cmos-riscv')
DRIVERS = ('Makefile', 'scripts/openlane/run_simple.py',
           'scripts/openlane/environment.sh', 'scripts/openlane/librelane.sh')
STAGES = {'synth': 'Checker.NetlistAssignStatements',
          'floorplan': 'OpenROAD.Floorplan', 'full': None}
# Etapas parciais podem terminar com PASS sem produzir GDSII; conferir stage_requested.


def sha256(path):
    # Vincula o run aos bytes exatos de cada entrada, inclusive seus comentários.
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(design_name='simple', config_source=None):
    stage2 = design_name == 'stage2'
    config_path = STAGE2_CONFIG if stage2 else CONFIG
    rom = Path('build/official.hex' if stage2 else 'build/simple.hex')
    # Exige a síntese genérica e os dois boots da MESMA ROM/RTL antes de mapear no PDK.
    proof_path = ROOT / f'results/logs/{design_name}_synth.json'
    if not proof_path.is_file():
        raise RuntimeError(f'Execute make {design_name}-synth antes de iniciar o fluxo físico.')
    proof = json.loads(proof_path.read_text())
    if proof.get('status') != 'PASS' or proof.get('netlist_simulation') != 'PASS':
        raise RuntimeError('A síntese genérica/netlist anterior não possui PASS.')
    if not isinstance(proof.get('sha256'), dict) or not proof['sha256']:
        raise RuntimeError(f'Manifesto genérico incompleto. Execute make {design_name}-synth.')
    for name, expected in proof['sha256'].items():
        path = ROOT / name
        if not path.is_file() or sha256(path) != expected:
            raise RuntimeError(f'Evidência desatualizada: {name}. Execute make {design_name}-synth.')
    # O explorador fornece uma configuração por tentativa, no mesmo formato.
    config_bytes = (config_source or ROOT / config_path).read_bytes()
    config = json.loads(config_bytes)
    if stage2 and (proof.get('top') != 'cmos_stage2' or config.get('DESIGN_NAME') != 'cmos_stage2'):
        raise RuntimeError('A configuração e a síntese genérica da Fase 2 devem usar cmos_stage2.')
    # Copia apenas os arquivos usados. O run não depende de edições posteriores no RTL.
    sources = [rom]
    for key in ('VERILOG_FILES', 'PNR_SDC_FILE', 'SIGNOFF_SDC_FILE'):
        values = config[key] if isinstance(config[key], list) else [config[key]]
        for value in values:
            if not value.startswith('dir::'):
                raise RuntimeError(f'{key}: esperado caminho dir:: relativo ao projeto')
            name = Path(value.removeprefix('dir::'))
            if name.is_absolute() or '..' in name.parts:
                raise RuntimeError(f'Caminho fora do projeto: {name}')
            sources.append(name)
    required = {str(rom), *(str(name) for name in sources if name.suffix == '.sv')}
    if not required.issubset(proof.get('sha256', {})):
        raise RuntimeError(f'Manifesto genérico incompleto. Execute make {design_name}-synth.')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    work = ROOT / f'build/openlane-{design_name}' / stamp
    design = work / 'design'
    design.mkdir(parents=True)
    hashes = {str(config_path): hashlib.sha256(config_bytes).hexdigest()}
    (work / 'config-input.json').write_bytes(config_bytes)
    for name in dict.fromkeys(sources):
        destination = design / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)
        hashes[str(name)] = sha256(destination)
        if str(name) in proof['sha256'] and hashes[str(name)] != proof['sha256'][str(name)]:
            raise RuntimeError(f'Fonte mudou durante a cópia: {name}')
    # O Yosys roda em outro diretório: a ROM usa um caminho absoluto DENTRO da montagem.
    container_design = MOUNT / design.relative_to(ROOT)
    config['SYNTH_PARAMETERS'] = [f'ROM_FILE="{container_design / rom}"']
    (design / config_path).parent.mkdir(parents=True, exist_ok=True)
    (design / config_path).write_text(json.dumps(config, indent=2) + '\n')
    if stage2:
        shutil.copyfile(proof_path, work / 'stage2_synth.json')
    return work, container_design, hashes


def run_flow(design, stage, jobs, config_source=None, report_path=None,
             expected_image_id=None, expected_sources=None):
    logs = ROOT / 'results/logs'
    logs.mkdir(parents=True, exist_ok=True)
    stage2 = design == 'stage2'
    config = STAGE2_CONFIG if stage2 else CONFIG
    report_path = report_path or logs / f'{design}_openlane.json'
    summary = {'status': 'RUNNING',
               'top': 'cmos_stage2' if stage2 else 'simple_system',
               'scope': 'Phase 2 physical candidate with pinned official firmware' if stage2
                        else 'experimental simple_system; own firmware; official Xicrc contract',
               'stage_requested': stage, 'stop_after': STAGES[stage],
               'utc': datetime.now(timezone.utc).isoformat(),
               'responsible': os.environ.get('USER', 'unknown'),
               'image': os.environ.get('UNICCASS_DOCKER_IMAGE', 'isaiassh/unic-cass-tools:1.1.0'),
               'pdk': 'sky130A',
               'signoff_complete': False}
    if config_source is not None:
        summary['tuning_attempt'] = True
    work = None
    try:
        report_path.write_text(json.dumps(summary, indent=2) + '\n')
        work, container_design, hashes = prepare(design, config_source)
        summary.update(work=str(work.relative_to(ROOT)), source_sha256=hashes,
                       resolved_config_sha256=sha256(work / 'design' / config))
        if expected_sources is not None and expected_sources != {
                name: digest for name, digest in hashes.items() if name != str(config)}:
            raise RuntimeError('RTL, ROM ou SDC mudou desde a rodada de referência.')
        if stage2:
            generic_proof = work / 'stage2_synth.json'
            summary['generic_synthesis_sha256'] = sha256(generic_proof)
            summary['firmware'] = json.loads(generic_proof.read_text()).get('firmware')
        commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT,
                                capture_output=True, text=True)
        summary['base_commit'] = commit.stdout.strip() if commit.returncode == 0 else None
        summary['driver_sha256'] = {name: sha256(ROOT / name) for name in DRIVERS}
        image = subprocess.run(['docker', 'image', 'inspect', summary['image'],
                                '--format', '{{.Id}}'], capture_output=True, text=True)
        summary['image_id'] = image.stdout.strip() if image.returncode == 0 else None
        if expected_image_id and summary['image_id'] != expected_image_id:
            raise RuntimeError('A imagem Docker não corresponde à rodada de referência. '
                               'Confira make openlane-env-check e o digest.')
        command = ['bash', str(ROOT / 'scripts/openlane/environment.sh'), 'flow',
                   '--design-dir', str(container_design), '--run-tag', 'run', '--jobs', str(jobs),
                   '--hide-progress-bar', '--log-level', 'INFO']
        if STAGES[stage]:
            command += ['--to', STAGES[stage]]
        command += [str(container_design / config)]
        summary['command'] = command
        report_path.write_text(json.dumps(summary, indent=2) + '\n')
        print(f'Entradas e resultados isolados: {work.relative_to(ROOT)}', flush=True)
        # Mantém a saída visível no terminal e um log completo no diretório do run.
        with (work / 'console.log').open('w') as output:
            env = dict(os.environ, UNICCASS_DOCKER_IMAGE=expected_image_id) if expected_image_id else None
            process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, text=True, env=env)
            for line in process.stdout:
                print(line, end='', flush=True)
                output.write(line)
                output.flush()
            if process.wait():
                raise RuntimeError(f'LibreLane falhou; consulte {work.relative_to(ROOT)}/console.log')
        final_dir = work / 'design/runs/run/final'
        metrics_path = final_dir / 'metrics.json'
        summary['metrics'] = json.loads(metrics_path.read_text()) if metrics_path.is_file() else {}
        if stage2:
            summary['final_artifacts'] = {
                str(path.relative_to(work)): sha256(path)
                for path in sorted(final_dir.rglob('*'))
                if path.is_file() and path.name.endswith(('.gds', '.gds.gz', '.nl.v', 'metrics.json'))
            }
            if stage == 'full':
                gds = any(Path(name).name.endswith(('.gds', '.gds.gz'))
                          for name in summary['final_artifacts'])
                netlist = any(Path(name).name.endswith('.nl.v')
                              for name in summary['final_artifacts'])
                if not (gds and netlist and summary['metrics']):
                    raise RuntimeError('A rodada completa não exportou GDSII, netlist ou métricas. '
                                       f'Confira {work.relative_to(ROOT)}/console.log.')
        summary['status'] = 'PASS'
        print(f'PASS fluxo {design}: etapa {stage}. Confira as métricas do run.')
    except (OSError, RuntimeError, ValueError) as error:
        summary.update(status='FAIL', error=str(error))
        raise
    except KeyboardInterrupt:
        summary.update(status='INTERRUPTED', error='Execução interrompida pelo usuário.')
        raise
    finally:
        # Um PASS parcial é sempre identificado pela etapa, sem declarar signoff final.
        content = json.dumps(summary, indent=2) + '\n'
        report_path.write_text(content)
        if work is not None:
            (work / 'summary.json').write_text(content)
    return summary


def main():
    # Preflight e cópia vêm antes do Docker; o fluxo só usa as entradas congeladas.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--design', choices=('simple', 'stage2'), default='simple')
    parser.add_argument('--stage', choices=STAGES, default='synth')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs deve ser positivo')
    run_flow(args.design, args.stage, args.jobs)


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(str(error))
