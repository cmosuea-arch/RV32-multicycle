"""Exercita a seleção de tentativas e a preservação do melhor resultado."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import tune_stage2 as tuner


def metrics_for(counts):
    metrics = dict.fromkeys(tuner.REQUIRED_ZERO, 0)
    metrics.update(zip(tuner.VIOLATIONS, counts))
    metrics.update(dict.fromkeys(tuner.SLACK, 0.2))
    for corner in tuner.CORNERS:
        for key in (*tuner.REQUIRED_ZERO[:2], *tuner.SLACK, *tuner.VIOLATIONS[2:]):
            metrics[f'{key}__corner:{corner}'] = metrics[key]
    return metrics


class TuneStage2(unittest.TestCase):
    def setUp(self):
        logic = patch.object(tuner, 'check_logic', return_value={'status': 'PASS'})
        snapshot = patch.object(tuner, 'snapshot_project', return_value={})
        self.logic = logic.start()
        snapshot.start()
        self.addCleanup(logic.stop)
        self.addCleanup(snapshot.stop)

    def result(self, path, counts, config=None):
        return tuner.Result(path / 'summary.json', path.name, 'sha256:benchmark', {},
                            config or {'GRT_DESIGN_REPAIR_MAX_SLEW_PCT': 25,
                                       'GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH': 200},
                            path / 'final', {}, metrics_for(counts), counts)

    def args(self, max_runs=0, max_stalls=3, max_pairs=1):
        return argparse.Namespace(max_runs=max_runs, max_stalls=max_stalls, max_pairs=max_pairs, jobs=2)

    def test_protects_clock_sdc_and_checks(self):
        base = {'CLOCK_PERIOD': 100, 'SIGNOFF_SDC_FILE': 'dir::constraints.sdc',
                'RUN_POST_GRT_DESIGN_REPAIR': True}
        for change in ({'CLOCK_PERIOD': 120}, {'SIGNOFF_SDC_FILE': 'dir::other.sdc'},
                       {'RUN_POST_GRT_DESIGN_REPAIR': False}, {'RUN_MAGIC_DRC': False},
                       {'SYNTH_PARAMETERS': []}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'protegidos'):
                tuner.check_config(base | change, base, tuner.REPAIR_KEYS)
        tuner.check_config(base | {'DRT_ANTENNA_REPAIR_ITERS': 5}, base, tuner.REPAIR_KEYS)

    def test_proposes_wire_floor_after_other_adjustments_were_tried(self):
        key = 'GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH'
        config = {key: 140, 'GRT_DESIGN_REPAIR_MAX_SLEW_PCT': 25,
                  'GRT_DESIGN_REPAIR_MAX_CAP_PCT': 20}
        counts = (0, 0, 7313, 1, 0)
        base = self.result(Path('base'), counts, config)
        tried = [config | {'GRT_DESIGN_REPAIR_MAX_SLEW_PCT': 30},
                 config | {'GRT_DESIGN_REPAIR_MAX_CAP_PCT': 25}]

        plan = tuner.next_plan(base, tried, [], 0, self.args(), [])
        self.assertEqual(plan.change, {key: 125})

        at_floor = self.result(Path('floor'), counts, config | plan.change)
        self.assertTrue(all(key not in step.change for step in tuner.repair_steps(at_floor)))

    def test_rejects_incomplete_sta_and_inconsistent_aggregate(self):
        counts = (0, 0, 13217, 4, 4)
        metrics = metrics_for(counts)
        self.assertEqual(tuner.validated_counts(metrics), counts)
        key = 'timing__hold__ws__corner:min_ff_n40C_1v95'
        metrics.pop(key)
        with self.assertRaisesRegex(ValueError, key.split('__corner')[0]):
            tuner.validated_counts(metrics)
        metrics[key] = 0.2
        metrics[tuner.VIOLATIONS[2]] = 0
        with self.assertRaisesRegex(ValueError, 'diverge'):
            tuner.validated_counts(metrics)

    def test_rejects_reopened_antenna_and_preserves_promoted_candidate(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = self.result(root / 'base', (0, 0, 30, 4, 4))
            rejected = self.result(root / 'rejected', (1, 1, 20, 2, 2),
                                   dict(base.config, GRT_DESIGN_REPAIR_MAX_SLEW_PCT=30))
            promoted = self.result(root / 'promoted', (0, 0, 20, 2, 2),
                                   dict(base.config, GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH=175))
            with (
                patch.object(tuner.flow, 'ROOT', root),
                patch.object(tuner.flow, 'run_flow', side_effect=[
                    {'work': rejected.run_id}, {'work': promoted.run_id}]) as run,
                patch.object(tuner, 'load_result', side_effect=[rejected, promoted]) as load,
                patch.object(tuner.Result, 'verify_artifacts'),
            ):
                status = tuner.tune(self.args(max_runs=2, max_stalls=2), base, [base.config], root)
            self.assertEqual(status, 2)
            self.assertEqual([call.args[0] for call in load.call_args_list],
                             [rejected.summary, promoted.summary])
            self.assertEqual(len({call.kwargs['report_path'] for call in run.call_args_list}), 2)
            report = json.loads((root / 'summary.json').read_text())
            self.assertEqual(report['status'], 'LIMIT')
            self.assertEqual(report['best']['run_id'], promoted.run_id)
            self.assertEqual([trial['status'] for trial in report['attempts']], ['REJECTED', 'PROMOTED'])
            self.assertIn('regressão', report['attempts'][0]['reason'])
            self.assertEqual(json.loads((root / 'best-config.json').read_text()), promoted.config)

    def test_zero_baseline_still_runs_logic_test(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            clean = self.result(root / 'clean', (0, 0, 0, 0, 0))
            with patch.object(tuner.flow, 'run_flow') as run:
                code = tuner.tune(self.args(), clean, [], root)
            self.assertEqual(code, 0)
            run.assert_not_called()
            self.logic.assert_called_once()
            self.assertEqual(json.loads((root / 'summary.json').read_text())['status'],
                             'ZERO_VIOLATIONS')

    def test_zero_candidate_after_valid_round_ends_search(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = self.result(root / 'base', (0, 0, 1, 0, 0))
            clean = self.result(root / 'clean', (0, 0, 0, 0, 0),
                                dict(base.config, GRT_DESIGN_REPAIR_MAX_SLEW_PCT=30))
            with (
                patch.object(tuner.flow, 'ROOT', root),
                patch.object(tuner.flow, 'run_flow', return_value={'work': clean.run_id}) as run,
                patch.object(tuner, 'load_result', return_value=clean),
                patch.object(tuner.Result, 'verify_artifacts'),
            ):
                code = tuner.tune(self.args(), base, [], root)
            self.assertEqual(code, 0)
            run.assert_called_once()
            self.assertEqual(json.loads((root / 'summary.json').read_text())['best']['run_id'],
                             clean.run_id)

    def test_no_progress_stops_even_with_unlimited_runs(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = self.result(root / 'base', (0, 0, 30, 4, 4))
            still_bad = self.result(root / 'rejected', base.counts,
                                    dict(base.config, GRT_DESIGN_REPAIR_MAX_SLEW_PCT=30))
            with (
                patch.object(tuner.flow, 'ROOT', root),
                patch.object(tuner.flow, 'run_flow', return_value={'work': still_bad.run_id}) as run,
                patch.object(tuner, 'load_result', return_value=still_bad),
                patch.object(tuner.Result, 'verify_artifacts'),
            ):
                code = tuner.tune(self.args(max_stalls=1), base, [], root)
            report = tuner.read_json(root / 'summary.json')
            run.assert_called_once()
            self.assertEqual(code, 2)
            self.assertEqual(report['status'], 'PLATEAU')
            self.assertEqual(report['best']['run_id'], base.run_id)
            self.assertEqual(report['attempts'][0]['status'], 'REJECTED')

    def test_zero_physical_violations_with_logic_failure_keeps_previous_best(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = self.result(root / 'base', (0, 0, 1, 0, 0))
            clean = self.result(root / 'clean', (0, 0, 0, 0, 0),
                                dict(base.config, GRT_DESIGN_REPAIR_MAX_SLEW_PCT=30))
            self.logic.side_effect = [{'status': 'PASS'}, {'status': 'FAIL'}]
            with (
                patch.object(tuner.flow, 'ROOT', root),
                patch.object(tuner.flow, 'run_flow', return_value={'work': clean.run_id}),
                patch.object(tuner, 'load_result', return_value=clean),
                patch.object(tuner.Result, 'verify_artifacts'),
            ):
                code = tuner.tune(self.args(max_runs=1), base, [], root)
            report = tuner.read_json(root / 'summary.json')
            self.assertEqual(code, 2)
            self.assertEqual(report['status'], 'LIMIT')
            self.assertEqual(report['best']['run_id'], base.run_id)
            self.assertEqual(report['attempts'][0]['logic']['status'], 'FAIL')
            self.assertEqual(tuner.read_json(root / 'best-config.json'), base.config)

    def test_combines_complementary_adjustments_after_stall(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = self.result(root / 'base', (0, 0, 30, 4, 4))
            slew = {'GRT_DESIGN_REPAIR_MAX_SLEW_PCT': 30}
            wire = {'GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH': 175}
            single_slew = self.result(root / 'slew', (0, 0, 15, 6, 4), base.config | slew)
            single_wire = self.result(root / 'wire', (0, 0, 34, 2, 4), base.config | wire)
            pair = self.result(root / 'pair', (0, 0, 0, 0, 0), base.config | slew | wire)
            with (
                patch.object(tuner.flow, 'ROOT', root),
                patch.object(tuner.flow, 'run_flow', side_effect=[
                    {'work': trial.run_id} for trial in (single_slew, single_wire, pair)]),
                patch.object(tuner, 'load_result', side_effect=[single_slew, single_wire, pair]),
                patch.object(tuner.Result, 'verify_artifacts'),
            ):
                code = tuner.tune(self.args(max_stalls=2), base, [base.config], root)
            report = tuner.read_json(root / 'summary.json')
            self.assertEqual(code, 0)
            self.assertEqual(report['best']['run_id'], pair.run_id)
            self.assertEqual([trial['status'] for trial in report['attempts']],
                             ['REJECTED', 'REJECTED', 'PROMOTED'])
            combined = report['attempts'][-1]
            self.assertEqual(combined['change'], slew | wire)
            self.assertEqual(combined['focus'], tuner.VIOLATIONS[2])
            self.assertEqual(combined['evidence'], [str(single_slew.summary), str(single_wire.summary)])
            self.assertEqual(self.logic.call_count, 2)  # Referência e combinação promovida.

    def test_pair_uses_same_baseline_avoids_repeats_and_respects_budget(self):
        base = self.result(Path('base'), (0, 0, 30, 4, 4))
        slew = {'GRT_DESIGN_REPAIR_MAX_SLEW_PCT': 30}
        wire = {'GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH': 175}
        observations = [
            {'change': change, 'delta': dict(zip(tuner.VIOLATIONS, counts)),
             'result': {'summary': name}, 'tradeoff': True, 'compared_to': base.run_id}
            for change, counts, name in ((slew, (0, 0, -15, 2, 0), 'slew'),
                                         (wire, (0, 0, 4, -2, 0), 'wire'))
        ]
        tried = [base.config | slew, base.config | wire]
        plan = tuner.next_plan(base, tried, [], 2, self.args(max_stalls=2), observations)
        self.assertEqual(plan.change, slew | wire)
        self.assertIsNone(tuner.next_plan(base, tried, [], 2,
                                          self.args(max_stalls=2, max_pairs=0), observations))
        self.assertIsNone(tuner.next_plan(base, tried, [{'change': slew | wire}], 2,
                                          self.args(max_stalls=2), observations))
        self.assertIsNone(tuner.next_plan(base, tried + [base.config | slew | wire], [], 2,
                                          self.args(max_stalls=2), observations))
        observations[1]['compared_to'] = 'different'
        self.assertIsNone(tuner.combined_proposal(base, tried, observations))
        observations[1]['compared_to'] = base.run_id
        observations[0]['delta'][tuner.VIOLATIONS[0]] = 1
        self.assertIsNone(tuner.combined_proposal(base, tried, observations))


if __name__ == '__main__':
    unittest.main()
