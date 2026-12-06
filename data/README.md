# data/

## raw/ — student-por.csv (READ-ONLY — never modify anything in data/raw/)

### 1. Provenance and file description

- **Dataset:** Student Performance (UCI Machine Learning Repository, dataset 320).
- **Original source:** https://archive.ics.uci.edu/dataset/320/student+performance
- **Downloaded via:** https://huggingface.co/datasets/DElmazi/Student_Performance (a mirror;
  equality with the official UCI file has NOT been verified byte-for-byte).
- **Creators / citation:** Cortez, P. (2008). Student Performance [Dataset].
  UCI Machine Learning Repository. https://doi.org/10.24432/C5TG7T
  Paper: Cortez, P., & Silva, A. M. G. (2008), "Using data mining to predict secondary
  school student performance."
- **License:** CC BY 4.0 (credit required).
- **Subject:** student achievement in secondary education of two Portuguese schools
  (Gabriel Pereira 'GP' and Mousinho da Silveira 'MS').
- **Unit of observation:** one student enrolled in the Portuguese-language (por) course.
- **File format:** plain-text CSV, semicolon (`;`) delimiter, one header row.
  Verified locally: 649 rows × 33 columns; no NA cells; no placeholder strings;
  no exact duplicate rows; values seen in category sets are clean ASCII.
- **Column count:** the 33 columns are the 30 documented features plus the 3
  grade columns G1, G2, G3 (30 features + 3 grade columns = 33 columns).
- **Status of numbers in this README:** observed values quoted below come from a
  read-only inspection of this file (2026-11-05). They have now been regenerated
  by the saved numbered script `src/01_inspect_prepare.py`, whose reproducible
  outputs are `results/workflow/01_inspection_stats.csv` and
  `results/workflow/01_validation_checks.txt` (run 2026-11-16, all checks PASSED).
  The prepared dataset, including `parent_tertiary`, is
  `data/derived/workflow/student_por_prepared.csv`.

### 2. Data dictionary (all 33 original columns, in file order)

| # | Column | Meaning | Type | Units / scale | Codes (documented) |
|---|--------|---------|------|----------------|--------------------|
| 1 | school | student's school | nominal | — | GP = Gabriel Pereira, MS = Mousinho da Silveira |
| 2 | sex | student's sex | nominal | — | F = female, M = male |
| 3 | age | student's age | numeric | years | documented range 15–22 |
| 4 | address | home address type | nominal | — | U = urban, R = rural |
| 5 | famsize | family size | nominal | — | LE3 = ≤3 persons, GT3 = >3 |
| 6 | Pstatus | parents' cohabitation status | nominal | — | T = living together, A = apart |
| 7 | Medu | mother's education | ordinal | education level | 0 = none, 1 = primary (4th grade), 2 = 5th–9th grade, 3 = secondary, 4 = higher education |
| 8 | Fedu | father's education | ordinal | education level | same codes as Medu |
| 9 | Mjob | mother's job | nominal | — | teacher, health, services, at_home, other |
| 10 | Fjob | father's job | nominal | — | teacher, health, services, at_home, other |
| 11 | reason | reason to choose this school | nominal | — | home, reputation, course, other |
| 12 | guardian | student's guardian | nominal | — | mother, father, other |
| 13 | traveltime | home-to-school travel time | ordinal | time bracket | 1 = <15 min, 2 = 15–30 min, 3 = 30 min–1 h, 4 = >1 h |
| 14 | studytime | weekly study time | ordinal | hours/week bracket | 1 = <2 h, 2 = 2–5 h, 3 = 5–10 h, 4 = >10 h |
| 15 | failures | recorded discrete variable: past class failures | discrete count | exact coding unresolved | documented wording: "n if 1<=n<3, else 4"; observed values 0–3 (see notes) |
| 16 | schoolsup | extra educational support | nominal | — | yes / no |
| 17 | famsup | family educational support | nominal | — | yes / no |
| 18 | paid | extra paid classes in the course subject | nominal | — | yes / no |
| 19 | activities | extra-curricular activities | nominal | — | yes / no |
| 20 | nursery | attended nursery school | nominal | — | yes / no |
| 21 | higher | wants to take higher education | nominal | — | yes / no |
| 22 | internet | internet access at home | nominal | — | yes / no |
| 23 | romantic | with a romantic relationship | nominal | — | yes / no |
| 24 | famrel | quality of family relationships | ordinal | 1–5 | 1 = very bad … 5 = excellent |
| 25 | freetime | free time after school | ordinal | 1–5 | 1 = very low … 5 = very high |
| 26 | goout | going out with friends | ordinal | 1–5 | 1 = very low … 5 = very high |
| 27 | Dalc | workday alcohol consumption | ordinal | 1–5 | 1 = very low … 5 = very high |
| 28 | Walc | weekend alcohol consumption | ordinal | 1–5 | 1 = very low … 5 = very high |
| 29 | health | current health status | ordinal | 1–5 | 1 = very bad … 5 = very good |
| 30 | absences | number of school absences | numeric (count) | count of recorded school absences; whether these represent days or lessons is not specified in the consulted documentation. | documented range 0–93; observed 0–32 |
| 31 | G1 | first period grade | numeric | grade points 0–20 | observed 0–19 |
| 32 | G2 | second period grade | numeric | grade points 0–20 | observed 0–19 |
| 33 | G3 | final grade (period 3; the outcome) | numeric | grade points 0–20 | documented 0–20; observed values 0, 1 and 5–19; 15 rows have G3 = 0 |

### 3. Derived variable (NOT an original column)

**parent_tertiary** — created by the numbered analysis scripts from Medu and Fedu,
as defined in plan.md. It does not exist in data/raw/student-por.csv.
- Value 1 if Medu = 4 OR Fedu = 4 (at least one parent with documented code
  4 = higher education); value 0 otherwise.
- Binary 0/1. Code 0 (no education) is a valid category, distinct from missing;
  the file contains no missing values, so no missing-code handling is expected —
  but scripts must check for missing or unexpected codes before creating it.
- Per plan.md, derived data goes in data/derived/, never into data/raw/.

### 4. Interpretation notes

- **Category codes are not quantities.** Medu/Fedu codes are education levels,
  studytime/traveltime codes are time brackets, and famrel…health codes are
  Likert-type ratings. None of them are years or hours.
- **Documented vs observed ranges.** The table distinguishes what the UCI page
  documents from what we actually observe in this file: absences documented 0–93
  but observed 0–32; grades documented 0–20 but observed at most 19. Use observed
  ranges when describing this file.
- **`failures` coding is unresolved.** The documented wording "n if 1<=n<3, else 4"
  and the observed values 0–3 do not reconcile; the exact coding rule is unknown
  from the consulted documentation. No cap at 4 is confirmed for this file.
- **G3 = 0 must not automatically be treated as missing or dropout.** 15 rows have
  G3 = 0. The repository page consulted does not establish their meaning; plan.md
  requires retaining them unless an exclusion is reported and justified first.
- **Other documentation quirks, flagged rather than guessed:**
  - The variables table on the UCI page numbers G1 and G2 both as 31 and G3 as 32
    although there are 33 columns — a numbering typo in the documentation.
  - The page text contains mojibake ("2 â€“ 5th to 9th grade"); the plain-text
    mapping above is the reading we rely on.
  - The collection period (school year) is not stated on the repository page.

### 5. Sources and unresolved questions

Sources:
- UCI repository page: https://archive.ics.uci.edu/dataset/320/student+performance
- DOI: https://doi.org/10.24432/C5TG7T
- Introductory paper: https://www.semanticscholar.org/paper/61d468d5254730bbecf822c6b60d7d6595d9889c
- Download mirror: https://huggingface.co/datasets/DElmazi/Student_Performance

Unresolved questions:
1. Does the HF mirror file match the official UCI file exactly?
2. What do the 15 G3 = 0 rows represent? (No established meaning; not dropout by assumption.)
3. What is the exact intended coding rule for `failures`?
4. Which school year were the data collected in? (Not stated on the page.)
5. Is the file encoding strictly ASCII/UTF-8 end to end? (Category values check clean; full-file check not yet done.)

## derived/
Everything written by the numbered scripts in src/. Nothing here is hand-edited.
