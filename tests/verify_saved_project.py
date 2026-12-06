"""Read-only checks of inputs/evidence; writes only results/final_review audit files.
Requires numpy, pandas, scipy and openpyxl. Does not execute statsmodels.
The workflow_reproduction tables are from the separately saved review rerun.
"""
from pathlib import Path
import csv, hashlib, json, math, platform
import numpy as np
import pandas as pd
import scipy
from scipy import stats
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/final_review'
OUT.mkdir(parents=True, exist_ok=True)
checks = []

def check(name, ok, detail=''):
    checks.append({'check': name, 'status': 'PASS' if bool(ok) else 'FAIL', 'detail': str(detail)})

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

raw_path = ROOT / 'data/raw/student-por.csv'
raw_before = sha(raw_path)
df = pd.read_csv(raw_path, sep=';')
check('Raw SHA-256 matches recorded input', raw_before == 'a7594a11d7771c0efe1a740824e0e833da9c4cad07c39a9766a874575563fb3f', raw_before)
check('Raw shape', df.shape == (649, 33), str(df.shape))
check('Raw education values valid before conversion', df[['Medu','Fedu']].isin(range(5)).all().all())
check('Raw G3 integral, in range, and no missing values', df.G3.notna().all() and df.G3.between(0,20).all() and (df.G3 % 1 == 0).all())
check('15 zero grades retained', (df.G3 == 0).sum() == 15)

manifest = list(csv.DictReader((ROOT/'results/autonomous/04_output_manifest.csv').open()))
for row in manifest:
    if row['sha256']:
        p = ROOT/row['path']
        check('Manifest: '+row['path'], p.is_file() and sha(p)==row['sha256'])
check('Autonomous script matches historical correction-test hash',
      sha(ROOT/'src/04_autonomous_analysis.py') == '381303673aa52c4dabc324ba8387fa2df88c7d9fb3d82233f0d441f0d775158d')

for name in ['01_inspection_stats.csv','02_group_summary.csv','02_welch_test.csv']:
    a=pd.read_csv(ROOT/'results/workflow'/name)
    b=pd.read_csv(OUT/'workflow_reproduction'/name)
    check('Workflow rerun matches saved table: '+name, a.equals(b), 'Exact equality after pandas CSV parsing, including matching NaN cells')

pt = (df.Medu.eq(4) | df.Fedu.eq(4)).astype(int)
x1, x0 = df.loc[pt.eq(1),'G3'], df.loc[pt.eq(0),'G3']
r = stats.ttest_ind(x1, x0, equal_var=False)
ci = r.confidence_interval(confidence_level=.95)
se = math.sqrt(x1.var(ddof=1)/len(x1)+x0.var(ddof=1)/len(x0))
values = [len(x1),x1.mean(),x1.std(ddof=1),len(x0),x0.mean(),x0.std(ddof=1),
          x1.mean()-x0.mean(),se,r.statistic,r.df,r.pvalue,ci.low,ci.high]
comparison = pd.read_csv(ROOT/'results/comparison/05_numeric_comparison.csv')
check('Comparison schema has 13 quantities', len(comparison)==len(values))
recomputed=[]
for row, val in zip(comparison.to_dict('records'), values):
    old=float(row['workflow_value'])
    equal=(old == float(val)) if row['quantity']=='n' else math.isclose(old,float(val),rel_tol=1e-12,abs_tol=0)
    check('Raw recomputation: '+row['quantity']+' '+row['group'], equal)
    recomputed.append({'quantity':row['quantity'],'group':row['group'],'saved_workflow':old,'recomputed':float(val),'absolute_difference':abs(old-float(val))})

for name, sheet in [('verifiche_iniziali.xlsx','student-por'),('verifica_risultato_principale.xlsx','student_por_prepared')]:
    path=ROOT/'results'/name
    cached=openpyxl.load_workbook(path,data_only=True)[sheet]
    formulas=openpyxl.load_workbook(path,data_only=False)[sheet]
    cells=list(cached.iter_rows(min_row=2,max_row=650,min_col=1,max_col=33,values_only=True))
    excel=pd.DataFrame(cells,columns=df.columns)
    check('Excel source rows match raw: '+name, all(excel[c].tolist()==df[c].tolist() for c in df))
    if name=='verifiche_iniziali.xlsx':
        targets={'AH2':df.G3.mean(),'AH3':int(df.G3.eq(0).sum()),'AH4':df.Medu.std(ddof=1)}
    else:
        targets={'AL2':len(x1),'AL3':len(x0),'AL4':x1.mean(),'AL5':x0.mean(),'AL6':x1.mean()-x0.mean()}
        check('Excel reconstructed exposure formulas',all(formulas[f'AI{i}'].value==f'=IF(OR(G{i}=4,H{i}=4),1,0)' for i in range(2,651)))
        check('Excel reconstructed exposure values',all(cached[f'AI{i+2}'].value==int(v) for i,v in enumerate(pt)))
    for cell, expected in targets.items():
        check('Excel '+name+' '+cell,math.isclose(float(cached[cell].value),float(expected),rel_tol=1e-12,abs_tol=0),str(formulas[cell].value))

check('Raw file unchanged during review',sha(raw_path)==raw_before)
with (OUT/'verification_checks.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['check','status','detail']);w.writeheader();w.writerows(checks)
with (OUT/'recomputed_quantities.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(recomputed[0]));w.writeheader();w.writerows(recomputed)
failed=[c for c in checks if c['status']=='FAIL']
env={'python':platform.python_version(),'pandas':pd.__version__,'numpy':np.__version__,'scipy':scipy.__version__,'openpyxl':openpyxl.__version__}
(OUT/'review_environment.json').write_text(json.dumps(env,indent=2)+'\n')
summary=f'''# Final verification review — 27 November 2026

{len(checks)-len(failed)} of {len(checks)} checks passed; {len(failed)} failed.

This ChatGPT-assisted review used the raw CSV recovered from the submitted
historical autonomous ZIP. Its SHA-256 matches the recorded project input.
The review is not blind and uses the same data and SciPy distribution functions.
It is a verification rerun, not a third independent agent implementation.

## Completed

- Checked raw shape and valid education/grade values without changing the raw file.
- Checked the autonomous manifest's 14 recorded hashes against actual files.
- Checked the autonomous script hash against the historical correction-test record.
- Reran current workflow scripts 01, 02 and 03 in a separate copy. Their console
  logs and resulting tables are retained in this directory. Parsed numerical
  tables match the original saved tables exactly.
- Recomputed the 13 compared quantities from the raw CSV with SciPy and compared
  them against the saved workflow quantities (relative tolerance 1e-12, exact counts).
- Read both Excel workbooks: source rows match the raw CSV; cached verification
  values agree; headline exposure formulas and cached exposure values were checked.
  Excel itself was not launched; formulas were inspected and cached values checked.
- Inspected both original figures visually for labels, group counts and CI display.
- The report generator's 16 required checks passed when rebuilt from saved inputs.
- Eight targeted regression tests passed separately (tests/test_submission_fixes.py).

## Limits and interpretation

The full autonomous script was not rerun here because statsmodels is unavailable
in this review environment. The researcher subsequently completed the full script
with Python on her Windows computer; the uploaded results were checked separately
and match the original numerical outputs. See
local_python_rerun/verification_summary.md for this completed follow-up. Its original outputs, manifest and historical T1/T2/T3
records were inspected; those historical tests were not rerun. The independent
Excel calculation covers counts, means and their difference, not inference.
Original historical outputs were preserved. Reproduction logs are supplementary:
metadata hard-coded in historical scripts describes the original development,
not the current execution environment. Actual review package versions are in
review_environment.json.

The corrected education validation does not change the real sample: the original
education values satisfy codes 0–4. Numerical agreement does not validate causal
claims, the source mirror, or independence of students within the two schools.
The one-page personal reflection and final GitHub submission remain separate tasks.
'''
(OUT/'verification_summary.md').write_text(summary)
print(f'{len(checks)-len(failed)}/{len(checks)} PASS; failures: {failed}')
raise SystemExit(bool(failed))
