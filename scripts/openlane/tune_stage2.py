#!/usr/bin/env python3
"""Testa ajustes de reparo pós-roteamento e guarda a melhor rodada medida."""

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import fcntl
import gzip
import hashlib
import json
from math import isfinite
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic

import run_simple as flow


VIOLATIONS = (
    'antenna__violating__nets',
    'antenna__violating__pins',
    'design__max_slew_violation__count',
    'design__max_cap_violation__count',
    'design__max_fanout_violation__count',
)
REQUIRED_ZERO = (
    'timing__setup_vio__count', 'timing__hold_vio__count',
    'route__drc_errors', 'magic__drc_error__count', 'klayout__drc_error__count',
    'design__lvs_error__count', 'design__disconnected_pin__count',
    'design__power_grid_violation__count', 'timing__unannotated_net_filtered__count',
)
SLACK = ('timing__setup__ws', 'timing__hold__ws')
CORNERS = tuple(
    f'{rc}_{pvt}' for rc in ('min', 'nom', 'max')
    for pvt in ('ff_n40C_1v95', 'ss_100C_1v60', 'tt_025C_1v80')
)
FINAL_PATH = Path('design/runs/run/final')
LAYOUT = Path('gds/cmos_stage2.gds')
NETLIST = Path('nl/cmos_stage2.nl.v')
TESTBENCH = 'tb/integration/tb_stage2.sv'
GL_PASS = 'PASS stage2: two official boots, 1026 cycles each, x4 and terminal loop verified by pins'
RUNS = Path('build/openlane-stage2')
SEARCH = Path('build/openlane-stage2-tune')
REPAIR_KEYS = {'DRT_ANTENNA_REPAIR_ITERS', 'DRT_ANTENNA_REPAIR_MARGIN',
               'GRT_DESIGN_REPAIR_MAX_SLEW_PCT', 'GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH',
               'GRT_DESIGN_REPAIR_MAX_CAP_PCT'}


def read_json(path):
    return json.loads(path.read_text())


def write_json(path, obj):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + '\n')
    temp.replace(path)


def verify_hash(path, expected):
    opener = gzip.open if path.suffix == '.gz' else open
    digest = hashlib.sha256()
    with opener(path, 'rb') as file:
        for block in iter(lambda: file.read(1024 * 1024), b''):
            digest.update(block)
    if digest.hexdigest() != expected:
        raise ValueError(f'hash divergente em {path}')


def validated_counts(metrics):
    # Métrica ausente nunca representa zero. Verifica também os nove cantos.
    for key in REQUIRED_ZERO:
        if type(metrics.get(key)) is not int or metrics[key] != 0:
            raise ValueError(f'verificação final exige {key}=0, recebido {metrics.get(key)}')
    for key in VIOLATIONS:
        if type(metrics.get(key)) is not int or metrics[key] < 0:
            raise ValueError(f'contador ausente ou inválido: {key}')
    for corner in CORNERS:
        for key in (*REQUIRED_ZERO[:2], *SLACK, *VIOLATIONS[2:]):
            value = metrics.get(f'{key}__corner:{corner}')
            if type(value) not in (int, float) or not isfinite(value) or value < 0:
                raise ValueError(f'métrica ausente ou inválida: {key} em {corner}')
            if key in REQUIRED_ZERO[:2] and value != 0:
                raise ValueError(f'violação de timing em {corner}: {key}')
    for key in VIOLATIONS[2:]:
        if metrics[key] != max(metrics[f'{key}__corner:{corner}'] for corner in CORNERS):
            raise ValueError(f'contador do pior canto diverge do agregado: {key}')
    return tuple(metrics[key] for key in VIOLATIONS)


def check_config(config, current, allowed):
    changed = {key for key in config.keys() | current.keys()
               if key not in config or key not in current
               or json.dumps(config[key], sort_keys=True) != json.dumps(current[key], sort_keys=True)}
    if changed - allowed:
        raise ValueError(f'configuração altera parâmetros protegidos: {sorted(changed - allowed)}')


@dataclass(frozen=True)
class Result:
    summary: Path
    run_id: str
    image_id: str
    sources: dict
    config: dict
    final: Path
    hashes: dict
    metrics: dict
    counts: tuple

    def artifact(self, relative):
        path = self.final / relative
        return path if path.is_file() else path.with_suffix(path.suffix + '.gz')

    def verify_artifacts(self):
        for relative in (LAYOUT, NETLIST, Path('metrics.json')):
            verify_hash(self.artifact(relative), self.hashes[str(FINAL_PATH / relative)])

    def evidence(self):
        keys = (*VIOLATIONS, *SLACK, 'design__instance__utilization')
        return {
            'run_id': self.run_id,
            'summary': str(self.summary),
            'gdsii': str(self.artifact(LAYOUT)),
            'netlist': str(self.artifact(NETLIST)),
            'metrics_file': str(self.final / 'metrics.json'),
            'metrics': {key: self.metrics.get(key) for key in keys},
        }


def load_result(path):
    summary = read_json(path)
    expected = ('PASS', 'full', 'cmos_stage2', 'sky130A')
    fields = ('status', 'stage_requested', 'top', 'pdk')
    if tuple(summary.get(key) for key in fields) != expected or not summary.get('image_id'):
        raise ValueError('esperado resumo PASS completo do cmos_stage2 em SKY130A com imagem identificada')
    parent = path.parent
    sources = summary['source_sha256'].copy()
    source_hash = sources.pop(str(flow.STAGE2_CONFIG))
    config_path = parent / 'config-input.json'
    final = parent / FINAL_PATH
    if (parent / 'config/source.json').is_file():
        config_path = parent / 'config/source.json'
        final = parent / 'run/final'
    if not config_path.is_file():
        # As rodadas locais antigas guardam a configuração com o ROM_FILE injetado.
        config_path = parent / 'design' / flow.STAGE2_CONFIG
        source_hash = summary['resolved_config_sha256']
    verify_hash(config_path, source_hash)
    config = read_json(config_path)
    if config_path == parent / 'design' / flow.STAGE2_CONFIG:
        expected_rom = flow.MOUNT / summary['work'] / 'design/build/official.hex'
        if config.pop('SYNTH_PARAMETERS', None) != [f'ROM_FILE="{expected_rom}"']:
            raise ValueError('parâmetros de síntese não correspondem à ROM oficial')
    current = read_json(flow.ROOT / flow.STAGE2_CONFIG)
    # CTS já variou nas rodadas manuais. A busca só modifica REPAIR_KEYS.
    check_config(config, current, REPAIR_KEYS | {'CTS_SINK_CLUSTERING_SIZE'})
    for name, expected_hash in sources.items():
        verify_hash(flow.ROOT / name, expected_hash)
    if 'build/official.hex' not in sources or not any(name.endswith('.sdc') for name in sources):
        raise ValueError('manifesto sem ROM ou SDC')
    for key in ('VERILOG_FILES', 'PNR_SDC_FILE', 'SIGNOFF_SDC_FILE'):
        paths = config[key] if isinstance(config[key], list) else [config[key]]
        if not all(name.removeprefix('dir::') in sources for name in paths):
            raise ValueError(f'manifesto incompleto para {key}')
    metrics = read_json(final / 'metrics.json')
    if metrics != summary.get('metrics'):
        raise ValueError('métricas finais divergem do resumo da rodada')
    counts = validated_counts(metrics)
    result = Result(path, Path(summary['work']).name, summary['image_id'],
                    sources, config, final, summary['final_artifacts'], metrics, counts)
    for relative in (LAYOUT, NETLIST, Path('metrics.json')):
        if not result.artifact(relative).is_file() or str(FINAL_PATH / relative) not in result.hashes:
            raise ValueError(f'artefato final ausente: {relative}')
    return result


def find_results():
    paths = sorted((flow.ROOT / 'results/experiments').glob('stage2-*/summary.json'))
    paths += sorted((flow.ROOT / RUNS).glob('*/summary.json'))
    promoted = {attempt.get('result', {}).get('run_id') for attempt in past_attempts()
                if attempt.get('status') == 'PROMOTED' and attempt.get('logic', {}).get('status') == 'PASS'}
    results = []
    for path in paths:
        try:
            if read_json(path).get('tuning_attempt') and path.parent.name not in promoted:
                continue
            results.append(load_result(path))
        except (OSError, KeyError, TypeError, ValueError):
            continue
    return results


def past_attempts():
    for checkpoint in sorted((flow.ROOT / SEARCH).glob('*/summary.json')):
        try:
            yield from read_json(checkpoint)['attempts']
        except (OSError, KeyError, TypeError, ValueError):
            continue


def previous_configs(best):
    configs = []
    for report in (flow.ROOT / SEARCH).glob('*/attempt-*/summary.json'):
        try:
            run = read_json(report)
            if run['status'] not in ('PASS', 'FAIL') or run['image_id'] != best.image_id:
                continue
            if not (flow.ROOT / run['work'] / FINAL_PATH / 'metrics.json').is_file():
                continue
            sources = run['source_sha256'].copy()
            checksum = sources.pop(str(flow.STAGE2_CONFIG))
            if sources == best.sources:
                config = report.with_name('config.json')
                verify_hash(config, checksum)
                configs.append(read_json(config))
        except (OSError, KeyError, TypeError, ValueError):
            continue
    return configs


def snapshot_project(best, session):
    project = session / 'project'
    inputs = (*best.sources, str(flow.STAGE2_CONFIG), *flow.DRIVERS,
              'scripts/openlane/tune_stage2.py', TESTBENCH)
    manifest = {}
    for name in inputs:
        copy = project / name
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(flow.ROOT / name, copy)
        manifest[name] = flow.sha256(copy)
        if name in best.sources and manifest[name] != best.sources[name]:
            raise ValueError(f'a fonte mudou durante a cópia: {name}')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=flow.ROOT, text=True)
    changes = subprocess.check_output(['git', 'status', '--porcelain'], cwd=flow.ROOT, text=True)
    version = session / 'version.json'
    write_json(version, {'base_commit': revision.strip(), 'dirty': bool(changes),
                         'pdk': 'sky130A', 'image_id': best.image_id, 'sha256': manifest})
    return manifest


def check_logic(result, folder, bench):
    folder.mkdir(exist_ok=True)
    checksum = result.hashes[str(FINAL_PATH / NETLIST)]
    netlist = folder / NETLIST.name
    source = result.artifact(NETLIST)
    opener = gzip.open if source.suffix == '.gz' else open
    with opener(source, 'rb') as original, netlist.open('wb') as target:
        shutil.copyfileobj(original, target)
    verify_hash(netlist, checksum)
    log = folder / 'gate-level.log'
    runner = flow.ROOT / 'scripts/openlane/environment.sh'
    command = ['bash', str(runner), 'stage2-gl']
    command += [str(flow.MOUNT / path.relative_to(flow.ROOT)) for path in (netlist, bench)]
    with log.open('w') as output:
        process = subprocess.run(command, cwd=flow.ROOT, stdout=output, stderr=subprocess.STDOUT,
                                 env=dict(os.environ, UNICCASS_DOCKER_IMAGE=result.image_id))
    with log.open() as output:
        passed = process.returncode == 0 and any(line.rstrip() == GL_PASS for line in output)
    evidence = {'status': 'PASS' if passed else 'FAIL', 'run_id': result.run_id,
                'image_id': result.image_id, 'command': command, 'returncode': process.returncode,
                'netlist_sha256': checksum, 'testbench_sha256': flow.sha256(bench),
                'log': str(log), 'log_sha256': flow.sha256(log)}
    write_json(folder / 'gate-level.json', evidence)
    netlist.unlink()
    return evidence


@dataclass(frozen=True)
class Plan:
    focus: str
    change: dict
    evidence: tuple = ()


def repair_steps(best):
    nets, pins, slew, cap, fanout = best.counts
    config = best.config
    antenna, antenna_pins, transition, capacitance, load_count = VIOLATIONS
    antenna_focus = antenna if nets else antenna_pins
    wire_focus = transition if slew else capacitance if cap else load_count
    # Limites são do espaço de busca. SDC, clock e checagens continuam na base.
    wire = config.get('GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH', 0)
    minimum_wire = 125
    candidates = [
        (nets or pins, antenna_focus, 'DRT_ANTENNA_REPAIR_ITERS',
         config.get('DRT_ANTENNA_REPAIR_ITERS', 3) + 2, 9),
        (nets or pins, antenna_focus, 'DRT_ANTENNA_REPAIR_MARGIN',
         config.get('DRT_ANTENNA_REPAIR_MARGIN', 10) + 5, 20),
        (slew, transition, 'GRT_DESIGN_REPAIR_MAX_SLEW_PCT',
         config.get('GRT_DESIGN_REPAIR_MAX_SLEW_PCT', 10) + 5, 45),
        ((slew or cap or fanout) and (wire == 0 or wire > minimum_wire),
         wire_focus, 'GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH',
         max(wire - 25, minimum_wire) if wire else 300, 300),
        (cap, capacitance, 'GRT_DESIGN_REPAIR_MAX_CAP_PCT',
         config.get('GRT_DESIGN_REPAIR_MAX_CAP_PCT', 10) + 5, 40),
    ]
    for count, focus, key, value, limit in candidates:
        if count and value <= limit:
            yield Plan(focus, {key: value})


def proposal(best, tried):
    return next((plan for plan in repair_steps(best) if (best.config | plan.change) not in tried), None)


def combined_proposal(best, tried, attempts):
    electrical = VIOLATIONS[2:]
    allowed = [plan.change for plan in repair_steps(best) if plan.focus in electrical]
    # Só usa resultados físicos comparáveis de ajustes isolados na mesma referência.
    observations = [attempt for attempt in attempts
                    if attempt.get('compared_to') == best.run_id and attempt.get('tradeoff')
                    and attempt['change'] in allowed
                    and all(attempt['delta'][key] <= 0 for key in VIOLATIONS[:2])]
    for focus in electrical:
        for primary in observations:
            if primary['delta'][focus] >= 0:
                continue
            worsened = [key for key in electrical if primary['delta'][key] > 0]
            for secondary in observations:
                change = primary['change'] | secondary['change']
                if len(change) != 2 or (best.config | change) in tried:
                    continue
                if any(secondary['delta'][key] < 0 for key in worsened):
                    evidence = (primary['result']['summary'], secondary['result']['summary'])
                    return Plan(focus, change, evidence)
    return None


def next_plan(best, tried, attempts, stalls, args, history):
    if stalls < args.max_stalls:
        plan = proposal(best, tried)
        if plan is not None:
            return plan
    pairs_used = sum(len(attempt['change']) == 2 for attempt in attempts)
    if pairs_used < args.max_pairs:
        return combined_proposal(best, tried, [*history, *attempts])
    return None


def improves(candidate, reference):
    # Mantém correções já obtidas, sem trocar uma violação por outra.
    return candidate.counts != reference.counts and all(
        after <= before for after, before in zip(candidate.counts, reference.counts))


def run_attempt(args, best, folder, attempt):
    run_summary = folder / 'summary.json'
    try:
        run = flow.run_flow('stage2', 'full', args.jobs, config_source=folder / 'config.json',
                            report_path=run_summary, expected_image_id=best.image_id,
                            expected_sources=best.sources)
    except RuntimeError as error:
        # Uma falha de checagem pode deixar relatórios finais para diagnóstico.
        failed = read_json(run_summary)
        metrics = flow.ROOT / failed.get('work', '') / FINAL_PATH / 'metrics.json'
        if not failed.get('work') or not metrics.is_file():
            raise
        attempt.update(status='REJECTED', reason=str(error), metrics_file=str(metrics))
        return None
    try:
        candidate = load_result(flow.ROOT / run['work'] / 'summary.json')
        attempt['result'] = candidate.evidence()
        verify_hash(folder / 'config.json', attempt['config_sha256'])
        check_config(candidate.config, read_json(folder / 'config.json'), set())
        if (candidate.sources, candidate.image_id) != (best.sources, best.image_id):
            raise ValueError('a tentativa mudou as fontes ou a imagem Docker')
        candidate.verify_artifacts()
        differences = (after - before for after, before in zip(candidate.counts, best.counts))
        delta = dict(zip(VIOLATIONS, differences))
        attempt['delta'] = delta
        if not improves(candidate, best):
            attempt['tradeoff'] = min(delta.values()) < 0 < max(delta.values())
            raise ValueError('contagens sem melhora ou com regressão')
        attempt['logic'] = check_logic(candidate, folder, folder.parent / 'project' / TESTBENCH)
        if attempt['logic']['status'] != 'PASS':
            raise ValueError('a netlist mapeada falhou no teste dos dois boots')
    except (EOFError, OSError, KeyError, TypeError, ValueError) as error:
        attempt.update(status='REJECTED', reason=str(error))
        return None
    return candidate


def tune(args, best, tried, session):
    history = list(past_attempts()) if args.max_pairs else []
    report = {'status': 'RUNNING', 'baseline': best.evidence(), 'best': None,
              'version': str(session / 'version.json'), 'attempts': [], 'consecutive_stalls': 0,
              'max_runs': args.max_runs, 'max_stalls': args.max_stalls, 'max_pairs': args.max_pairs,
              'jobs': args.jobs}
    progress = session / 'summary.json'
    write_json(progress, report)
    print(f'Relatório da busca: {progress}', flush=True)
    try:
        project = snapshot_project(best, session)
        logic = check_logic(best, session / 'baseline-check', session / 'project' / TESTBENCH)
        report['baseline']['logic'] = logic
        if logic['status'] != 'PASS':
            raise ValueError('a netlist de referência falhou no teste dos dois boots')
        report['best'] = report['baseline']
        write_json(session / 'best-config.json', best.config)
        write_json(progress, report)
        while any(best.counts):
            if args.max_runs and len(report['attempts']) >= args.max_runs:
                report['status'] = 'LIMIT'
                break
            stalls = report['consecutive_stalls']
            plan = next_plan(best, tried, report['attempts'], stalls, args, history)
            if plan is None:
                report['status'] = 'PLATEAU' if stalls >= args.max_stalls else 'NO_CANDIDATE'
                break
            updated = best.config | plan.change
            check_config(updated, best.config, REPAIR_KEYS)
            for name, checksum in project.items():
                verify_hash(flow.ROOT / name, checksum)
            tried.append(updated)
            folder = session / f"attempt-{len(report['attempts']) + 1:02}"
            folder.mkdir()
            config_file = folder / 'config.json'
            run_summary = folder / 'summary.json'
            write_json(config_file, updated)
            attempt = {'change': plan.change, 'focus': plan.focus, 'compared_to': best.run_id,
                       'evidence': list(plan.evidence), 'executor_summary': str(run_summary),
                       'config': str(config_file), 'config_sha256': flow.sha256(config_file),
                       'status': 'RUNNING'}
            report['attempts'].append(attempt)
            write_json(progress, report)
            change = ', '.join(f'{key}={value}' for key, value in plan.change.items())
            print(f'Tentativa {len(report["attempts"])} [{plan.focus}]: {change}', flush=True)
            started = monotonic()
            candidate = run_attempt(args, best, folder, attempt)
            attempt['elapsed_seconds'] = round(monotonic() - started, 3)
            if candidate is None:
                report['consecutive_stalls'] += 1
                print(f"Tentativa rejeitada: {attempt['reason']}", flush=True)
            else:
                best = candidate
                attempt['status'] = 'PROMOTED'
                report['best'] = {**attempt['result'], 'logic': attempt['logic']}
                report['consecutive_stalls'] = 0
                write_json(session / 'best-config.json', best.config)
            write_json(progress, report)
        else:
            report['status'] = 'ZERO_VIOLATIONS'
    except KeyboardInterrupt:
        report['status'] = 'INTERRUPTED'
        raise
    except (EOFError, OSError, KeyError, RuntimeError, TypeError, ValueError) as error:
        report.update(status='ERROR', error=str(error))
        raise
    finally:
        if report['attempts'] and report['attempts'][-1]['status'] == 'RUNNING':
            report['attempts'][-1]['status'] = report['status']
        write_json(progress, report)
        if report['best']:
            print(f"{report['status']}: melhor rodada {best.run_id}, métricas em {best.final}")
        else:
            print(f"{report['status']}: nenhuma rodada validada nesta sessão")
    return 0 if report['status'] == 'ZERO_VIOLATIONS' else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, help='Resumo da rodada física a usar como referência.')
    parser.add_argument('--max-runs', type=int, default=3,
                        help='Limite total de rodadas. Zero usa os limites de progresso e parâmetros.')
    parser.add_argument('--max-stalls', type=int, default=3, help='Limite de rodadas consecutivas sem melhora.')
    parser.add_argument('--max-pairs', type=int, default=1,
                        help='Limite de rodadas combinadas por sessão. Zero desativa combinações.')
    parser.add_argument('--jobs', type=int, default=2, help='Paralelismo do LibreLane por rodada.')
    parser.add_argument('--dry-run', action='store_true', help='Mostra a referência e o primeiro ajuste sem executar.')
    args = parser.parse_args()
    if args.max_runs < 0 or args.jobs < 1 or args.max_stalls < 1 or args.max_pairs < 0:
        parser.error('use --max-runs >= 0, --max-stalls >= 1, --max-pairs >= 0 e --jobs >= 1')

    if args.dry_run:
        return start_search(args)
    output = flow.ROOT / SEARCH
    output.mkdir(parents=True, exist_ok=True)
    with (output / '.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError('Já existe uma busca automática neste clone.') from error
        return start_search(args)


def start_search(args):
    results = find_results()
    if args.baseline:
        best = load_result(args.baseline.resolve())
    elif results:
        best = min(results, key=lambda result: result.counts)
    else:
        raise ValueError('nenhuma rodada comparável encontrada. Confira a ROM oficial ou use --baseline.')
    best.verify_artifacts()
    tried = [result.config for result in results
             if (result.sources, result.image_id) == (best.sources, best.image_id)]
    tried.append(best.config)
    tried.extend(previous_configs(best))
    print(f'Referência: {best.run_id} (antena redes/pinos, slew, cap, fanout: {best.counts})')
    if args.dry_run:
        history = list(past_attempts()) if args.max_pairs else []
        plan = next_plan(best, tried, [], 0, args, history)
        change = ', '.join(f'{key}={value}' for key, value in plan.change.items()) if plan else None
        print(f'Próxima tentativa [{plan.focus}]: {change}' if plan else 'Sem nova tentativa proposta.')
        return 0

    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    session = flow.ROOT / SEARCH / stamp
    session.mkdir()
    return tune(args, best, tried, session)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, KeyError, RuntimeError, TypeError, ValueError) as error:
        sys.exit(str(error))
    except KeyboardInterrupt:
        sys.exit(130)
