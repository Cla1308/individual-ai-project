# Step 3 interpretation — G3 by parent_tertiary

Status: final interpretation of the approved analysis. Written 2026-11-26.
All numbers below are read from saved outputs in results/workflow/ and
rounded only for presentation; full precision is in the source CSVs.

## Research question

Do students with at least one tertiary-educated parent have higher
average final Portuguese grades?

## Hypothesis

The mean G3 for parent_tertiary = 1 is higher than for parent_tertiary = 0.

## Definition of parent_tertiary

parent_tertiary is a derived variable, not an original dataset column:
1 if Medu = 4 OR Fedu = 4 (at least one parent with code 4 = higher
education), and 0 otherwise (plan.md). Medu/Fedu codes are education
levels, not years of schooling.

## Sample

All 649 observations were retained, including 15 observations
with G3 = 0. No filters, merges or drops were applied. Unit of analysis:
one student in the Portuguese-language dataset from two Portuguese
secondary schools.

## Results

| Quantity | Value |
|---|---|
| Group 1 (parent_tertiary = 1): n | 208 |
| Group 1: mean G3 | 12.957 |
| Group 1: sample SD (ddof = 1) | 3.199 |
| Group 0 (parent_tertiary = 0): n | 441 |
| Group 0: mean G3 | 11.410 |
| Group 0: sample SD (ddof = 1) | 3.129 |
| Mean difference (group 1 minus group 0) | 1.546 |
| Standard error of the difference | 0.267 |
| Welch t statistic | 5.787 |
| Welch degrees of freedom | 397.8 |
| Two-sided p-value | 1.46e-08 |
| Two-sided 95% confidence interval | [1.021, 2.072] |

## Interpretation per plan.md

The 95% confidence interval for the mean difference, [1.021, 2.072], lies entirely above zero. Per plan.md, this supports the predicted positive association: students with at least one tertiary-educated parent have a higher mean G3 in this sample.

The Welch test assumes unequal group variances; the manual calculation
and the library routine agree to <= 1e-9 (see 02_welch_test.csv).

## What this result does not establish

This analysis identifies an unadjusted association between parental
tertiary education and final Portuguese grades among students from
two schools. It does not establish causation or test the proposed
family-support mechanisms. Other differences between the groups
may contribute to the observed association, and generalisability
beyond this sample is limited.

## Provenance of each reported number

| Reported value | Saved output | Generating script |
|---|---|---|
| n = 208, n = 441 | results/workflow/02_group_summary.csv | src/02_welch_g3.py |
| means 12.957, 11.410 | results/workflow/02_group_summary.csv | src/02_welch_g3.py |
| sample SDs 3.199, 3.129 | results/workflow/02_group_summary.csv | src/02_welch_g3.py |
| difference 1.546 | results/workflow/02_welch_test.csv (and 02_group_summary.csv) | src/02_welch_g3.py |
| t = 5.787, df = 397.8, p = 1.46e-08 | results/workflow/02_welch_test.csv | src/02_welch_g3.py |
| 95% CI [1.021, 2.072] | results/workflow/02_welch_test.csv | src/02_welch_g3.py |
| G3 = 0 count = 15; 649 rows retained | results/workflow/01_validation_checks.txt | src/01_inspect_prepare.py |
| group definition and data checks | data/derived/workflow/student_por_prepared.csv | src/01_inspect_prepare.py |

Figure: results/workflow/02_group_means_figure.png (src/02_welch_g3.py).
Interpretation status: supports the predicted positive association.
