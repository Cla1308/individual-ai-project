# Research plan

Agreed plan — follow it and ask before changing anything in it.
List every analysis choice made.

# Research question
Do students with at least one tertiary-educated parent have
higher average final Portuguese grades?

# Dataset and unit of analysis
Use data/raw/student-por.csv.
The unit of analysis is one student in the Portuguese-language
dataset, drawn from two Portuguese secondary schools.

# Theory
More educated parents may provide greater educational support,
familiarity with schooling and cultural resources.
These are possible mechanisms, not mechanisms directly established
by this dataset.

# Variables
Outcome: G3, the final Portuguese grade on a 0–20 scale.

Explanatory variable: parent_tertiary.
Set it to 1 if Medu = 4 OR Fedu = 4, and to 0 otherwise.
Code 4 means higher education; code 0 means no education.
Check for missing or unexpected codes before creating this variable.

# Sample
Use all observations with valid values for these variables.
Retain G3 = 0: there is no established justification for excluding it.
Report and justify any proposed exclusions before applying them.

# Hypothesis
The mean G3 for parent_tertiary = 1 is higher than for
parent_tertiary = 0.

# Main analysis
Report each group's size, mean G3 and sample standard deviation.
Calculate the difference:
mean(G3 | parent_tertiary = 1)
minus mean(G3 | parent_tertiary = 0).

Use Welch's two-sample t-test and its two-sided 95% confidence
interval, allowing unequal group variances.

# Interpretation
An interval entirely above zero supports the predicted positive
association.
An interval entirely below zero contradicts the prediction.
An interval containing zero is inconclusive, not proof of no association.

# Independent verification
Recompute both group means and their difference in Excel.
Check that group counts reconcile with the analysis sample.

# Limitations
This is an observational association, not a causal effect.
It does not establish the proposed mechanisms or justify
generalizing to all Portuguese students.

# Reproducibility
Save numbered analysis scripts in src/ and their outputs in results/.
Document any proposed changes to this plan before implementing them.
