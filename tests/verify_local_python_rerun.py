"""Verify the user's preserved Python rerun against the original project results."""
from pathlib import Path
import csv, hashlib, re

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/final_review/local_python_rerun'
RUN=OUT/'results/autonomous'
checks=[]
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def check(name,ok,detail=''): checks.append({'check':name,'status':'PASS' if ok else 'FAIL','detail':detail})

manifest=list(csv.DictReader((RUN/'04_output_manifest.csv').open()))
missing=[];verified=0
for row in manifest:
    if not row['sha256']:continue
    p=OUT/row['path']
    if not p.exists():
        missing.append(row['path'])
        continue
    verified+=1
    check('Uploaded file hash: '+row['path'],digest(p)==row['sha256'])
check('Only omitted manifest file is the derived dataset',missing==['data/derived/autonomous/student_por_analysis_sample.csv'],str(missing))
for name in ['04_group_descriptives.csv','04_welch_test.csv','04_internal_consistency_check.csv','04_sample_flow.csv','04_available_models.csv','04_figure_g3_by_parent_tertiary.png']:
    check('Byte-identical to original: '+name,(RUN/name).read_bytes()==(ROOT/'results/autonomous'/name).read_bytes())
env=(RUN/'04_environment.txt').read_text()
rawsha=digest(ROOT/'data/raw/student-por.csv')
scriptsha=digest(ROOT/'src/04_autonomous_analysis.py')
check('Recorded script hash matches supplied script',f'script_sha256  : {scriptsha}' in env)
check('Recorded raw before/after hashes match original',
      f'sha256 (before): {rawsha}' in env and f'sha256 (after) : {rawsha}' in env)
cc=(RUN/'04_completion_check.txt').read_text()
check('Completion reports 13/13 outputs',bool(re.search(r'Promised outputs\s*:\s*13\b',cc)) and bool(re.search(r'Present and non-empty\s*:\s*13\b',cc)))
check('Completion reports successful checks',all(x in cc for x in ['Validation FAIL checks    : 0','Internal consistency agree: True','Raw file unchanged        : True']))
ic=list(csv.DictReader((RUN/'04_internal_consistency_check.csv').open()))
check('13 internal consistency quantities agree',len(ic)==13 and all(x['agrees']=='YES' for x in ic))
validation=(RUN/'04_validation_checks.txt').read_text()
check('12 validation checks pass',bool(re.search(r'Checks:\s*12\s+PASS:\s*12\s+WARN:\s*0\s+FAIL:\s*0',validation)))
# This verifies only the recorded hash against the old supplied dataset, not new bytes.
row=next(x for x in manifest if x['path']=='data/derived/autonomous/student_por_analysis_sample.csv')
check('Recorded derived hash equals original derived dataset',row['sha256']==digest(ROOT/row['path']))
with (OUT/'verification_checks.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['check','status','detail']);w.writeheader();w.writerows(checks)
fail=[x for x in checks if x['status']=='FAIL']
summary=f'''# Local Python rerun verified — 27 November 2026

The researcher executed the existing autonomous script directly with Python in
an isolated verification folder on her Windows computer, outside OpenCode.
The run is recorded at 12:43:40 UTC (13:43:40 Europe/Rome). Its environment
records Python 3.13.2 and statsmodels 0.15.0. The researcher reported the terminal
message `RUN COMPLETE: SUCCESS`; the uploaded completion file supports that
report with zero validation failures and successful internal consistency.

## Verification of the uploaded files

- {len(checks)-len(fail)} of {len(checks)} follow-up checks passed; {len(fail)} failed.
- The script hash recorded by the new run matches the preserved autonomous script.
- The recorded raw-file hashes before and after match the project's original input.
- Group descriptives, Welch results, internal-consistency CSV, sample-flow CSV,
  model-catalog CSV and figure are byte-identical to the original saved versions.
- The uploaded files support 12 passing validation checks and 13 agreeing internal
  consistency quantities. The completion file reports 13 of 13 promised outputs.
- {verified} uploaded files with recorded hashes were re-hashed and matched.

## Scope and provenance

The new derived CSV was not part of the uploaded results-only ZIP. Its recorded
hash matches the original derived CSV, but its new bytes were not inspected.
This is the only manifest-listed, hash-bearing file omitted from the upload.
The manifest's own hash is intentionally not self-recorded.

This closes the outstanding full-script execution check through a user-run
Python reproduction. It is not a new agent session or a third independent
implementation. No AI model was called during this execution. The unchanged
script embeds historical OpenCode/DeepSeek metadata, including the label
'executing model'; that text describes original development provenance and must
not be interpreted as an AI model participating in this Python-only rerun.
The earlier environment limitation on the assistant's machine remains a
historical fact, but the script has now run successfully on the researcher's
machine. Historical T1/T2/T3 fault-injection tests were not repeated here.

Original outputs remain in results/autonomous/. The newly uploaded results
and original results-only ZIP are retained under results/final_review/local_python_rerun/.
The report's headline estimates do not change.
'''
(OUT/'verification_summary.md').write_text(summary)
print(f'{len(checks)-len(fail)}/{len(checks)} PASS; manifest files verified: {verified}; omitted: {missing}')
raise SystemExit(bool(fail))
