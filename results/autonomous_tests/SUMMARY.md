# Correction test summary

Generated: 2026-11-26T20:01:34Z
Script under test: `src/04_autonomous_analysis.py` (sha256 `381303673aa52c4dabc324ba8387fa2df88c7d9fb3d82233f0d441f0d775158d`)
Raw input: `data/raw/student-por.csv` (sha256 `a7594a11d7771c0efe1a740824e0e833da9c4cad07c39a9766a874575563fb3f`)

| Case | Temp directory | Exit code | Result |
|---|---|---|---|
| T1_valid | `C:\Users\user0\AppData\Local\Temp\t04_valid___jkqxej` | 0 | PASS |
| T2_fractional_G3 | `C:\Users\user0\AppData\Local\Temp\t04_fractional_0vmwasv1` | 1 | PASS |
| T3_consistency_failure | `C:\Users\user0\AppData\Local\Temp\t04_consistency_cr03gmdv` | 4 | PASS |

## Checks

### T1_valid
- [PASS] exit code 0 — got 0
- [PASS] promised file 04_run.log — exists=True
- [PASS] promised file 04_environment.txt — exists=True
- [PASS] promised file 04_available_models.csv — exists=True
- [PASS] promised file 04_model_calls.md — exists=True
- [PASS] promised file 04_validation_checks.txt — exists=True
- [PASS] promised file 04_sample_flow.csv — exists=True
- [PASS] promised file 04_group_descriptives.csv — exists=True
- [PASS] promised file 04_welch_test.csv — exists=True
- [PASS] promised file 04_internal_consistency_check.csv — exists=True
- [PASS] promised file 04_figure_g3_by_parent_tertiary.png — exists=True
- [PASS] promised file 04_implementation_choices.md — exists=True
- [PASS] promised file 04_interpretation.md — exists=True
- [PASS] promised file 04_completion_check.txt — exists=True
- [PASS] 04_group_descriptives.csv identical to verified project output — test=5787d0cb440db404 project=5787d0cb440db404
- [PASS] 04_welch_test.csv identical to verified project output — test=588580251265025d project=588580251265025d
- [PASS] 04_internal_consistency_check.csv identical to verified project output — test=cda7c7b28292237d project=cda7c7b28292237d
- [PASS] 04_sample_flow.csv identical to verified project output — test=5243d6586e732b29 project=5243d6586e732b29
- [PASS] 04_available_models.csv identical to verified project output — test=e95416718b398ad8 project=e95416718b398ad8
- [PASS] interpretation contains 12.9567
- [PASS] interpretation contains 11.4104
- [PASS] interpretation contains +1.5463
- [PASS] interpretation contains 5.7868
- [PASS] interpretation contains 397.7811
- [PASS] interpretation contains [1.0210, 2.0716]
- [PASS] interpretation contains supports the predicted positive association
- note: note = numbers compared byte-wise with results/autonomous

### T2_fractional_G3
- [PASS] exit code 1 — got 1
- [PASS] validation report written
- [PASS] V05 FAIL recorded
- [PASS] fractional value 10.5 reported
- [PASS] no derived dataset written
- [PASS] no welch output
- [PASS] no figure
- [PASS] no interpretation
- [PASS] no manifest
- [PASS] log records validation failure
- [PASS] no truncation message
- note: mutation = one G3 changed from 10 to 10.5

### T3_consistency_failure
- [PASS] exit code 4 — got 4
- [PASS] failure evidence written
- [PASS] failure file says FAILED
- [PASS] failure file names the quantity
- [PASS] consistency CSV kept as evidence
- [PASS] consistency CSV has a NO row
- [PASS] no figure
- [PASS] no interpretation
- [PASS] no completion check
- [PASS] no manifest
- [PASS] log records run failure
- note: fault_injection = welch_from_scratch mean1 shifted by +0.5 in the check path only

Overall: PASS
