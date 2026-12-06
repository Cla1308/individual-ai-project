"""Targeted regressions using synthetic inputs only; no project data required."""
import ast
import contextlib
import importlib.util
import io
import math
from pathlib import Path
import shutil
import tempfile
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    spec = importlib.util.spec_from_file_location('review_module', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class SubmissionFixTests(unittest.TestCase):
    def setUp(self):
        self.report = load(ROOT / 'src/06_build_report.py')

    def test_group_total_in_actual_report_template(self):
        tree = ast.parse((ROOT / 'src/06_build_report.py').read_text())
        values = []
        for node in ast.walk(tree):
            if isinstance(node, ast.JoinedStr):
                for i, part in enumerate(node.values[:-1]):
                    if isinstance(part, ast.Constant) and str(part.value).endswith('which sum to '):
                        expr = ast.Expression(node.values[i + 1].value)
                        values.append(eval(compile(expr, '<report-total>', 'eval'),
                                           {'fint': self.report.fint, 'wf1': {'n': '208'}, 'wf0': {'n': '441'}}))
        self.assertEqual(values, ['649'])

    def test_workflow_absolute_tolerance_small_p_value(self):
        self.assertTrue(self.report.absolute_agreement(1e-8, 1.01e-8, 1e-9))
        self.assertFalse(self.report.absolute_agreement(1e-8, 1e-7, 1e-9))

    def test_workflow_absolute_tolerance_large_value(self):
        self.assertFalse(self.report.absolute_agreement(400, 400 + 1e-8, 1e-9))

    def test_autonomous_scaled_tolerance(self):
        row = {'primary_value_statsmodels_pandas': 400,
               'check_value_csv_math': 400 + 1e-8, 'tolerance': 1e-10}
        self.assertTrue(self.report.consistency_agreement(row))
        row['check_value_csv_math'] = 400 + 1e-6
        self.assertFalse(self.report.consistency_agreement(row))

    def test_nonfinite_values_rejected(self):
        for value in [math.nan, math.inf, -math.inf]:
            self.assertFalse(self.report.absolute_agreement(value, value, 1e-9))

    def run_inspection(self, source, column=None, value=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'src').mkdir()
            (root / 'data/raw').mkdir(parents=True)
            script = root / 'src/01_inspect_prepare.py'
            shutil.copyfile(source, script)
            df = pd.DataFrame({'Medu': [i % 5 for i in range(649)],
                               'Fedu': [(i + 1) % 5 for i in range(649)],
                               'G3': [0] * 15 + [10 + i % 8 for i in range(634)],
                               'studytime': [2] * 649, 'absences': [1] * 649})
            if column:
                df[column] = df[column].astype(float)
                df.loc[20, column] = value
            raw = root / 'data/raw/student-por.csv'
            df.to_csv(raw, sep=';', index=False)
            raw_before = raw.read_bytes()
            module = load(script)
            stopped = False
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    module.main()
                except SystemExit as exc:
                    self.assertEqual(exc.code, 1)
                    stopped = True
            self.assertEqual(raw.read_bytes(), raw_before)
            outputs = {str(p.relative_to(root)): p.read_bytes()
                       for folder in ['data/derived', 'results']
                       for p in (root / folder).rglob('*.csv')}
            return stopped, outputs

    def test_fractional_education_codes_are_rejected(self):
        for col in ['Medu', 'Fedu']:
            for value in [-0.5, 3.5, 4.5]:
                with self.subTest(column=col, value=value):
                    stopped, outputs = self.run_inspection(ROOT / 'src/01_inspect_prepare.py', col, value)
                    self.assertTrue(stopped)
                    self.assertEqual(outputs, {})

    def test_original_defect_is_reproduced(self):
        stopped, outputs = self.run_inspection(
            ROOT / 'src/archive/01_inspect_prepare_before_review_2026-11-27.py', 'Medu', 3.5)
        self.assertFalse(stopped)
        self.assertTrue(outputs)

    def test_valid_synthetic_outputs_unchanged(self):
        before = self.run_inspection(ROOT / 'src/archive/01_inspect_prepare_before_review_2026-11-27.py')
        after = self.run_inspection(ROOT / 'src/01_inspect_prepare.py')
        self.assertFalse(after[0])
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main(verbosity=2)
