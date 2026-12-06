# Individual AI Project - Reflection

*Parental education and final Portuguese grades*

## Analysis: question, method and interpretation

I investigated whether students with at least one tertiary-educated parent had higher average final Portuguese grades. I used the Student Performance dataset, defined the exposure from the documented parental-education codes, and followed the question and decision rule recorded in `plan.md`. Welch's two-sample test was appropriate for comparing the group means without assuming equal variances. All 649 students were retained, including zero grades whose meaning was unresolved. The estimated difference was 1.55 grade points, with a 95% confidence interval of [1.02, 2.07]. This supports the predicted association, not a causal effect. Confounding, possible dependence within schools and data from only two schools limit interpretation. Educational support remained a theoretical explanation, not a mechanism demonstrated by the analysis.

## Verification: what I checked, how and against what

I checked the agent's initial claims in Excel: the overall mean grade, the number of zero grades and the sample standard deviation of maternal education. I then reconstructed the parental-education indicator and the headline group counts, means and difference in Excel. ChatGPT helped supply the formulas; I entered and executed them. These checks used calculations separate from the Python scripts, but did not independently verify the p-value or confidence interval.

The project also compared a guided GLM workflow with a fresh-session DeepSeek autonomous implementation. Their numerical agreement provided implementation evidence, although shared data, assumptions and SciPy functions could reproduce shared errors. Because model and execution mode changed together, the comparison cannot isolate either factor's effect. ChatGPT-assisted code review and deliberately invalid test inputs examined whether checks actually rejected errors. Finally, I ran the autonomous script directly with Python in a separate folder on my computer. Comparison of the uploaded outputs confirmed identical numerical results and figure. This was a reproduction of existing code, not a third independent agent analysis.

## Reflection: what went wrong, why and what I would change

The main lesson was that correct estimates and confident completion messages do not guarantee a reliable process. Some scripts reported logs as produced without writing them to disk. Other success outputs were written before a failing check could stop execution. These were implementation and ordering defects, so reviewing the final numbers alone would not reveal them.

Validation could also conceal mistakes: the workflow converted education codes to integers before checking them, allowing a fractional code such as 3.5 to pass. Testing deliberately invalid inputs exposed the problem; checking original values before conversion corrected it. The report generator likewise joined formatted counts as text instead of adding numbers. These examples show why the label of a check, or a script running without crashing, is insufficient evidence of correctness. By contrast, the original cause of the incorrect maternal-education standard deviation remains unverified; I should not invent an explanation for missing evidence.

Next time, I would preserve failed logs before rerunning, test failure paths, and check that every reported output exists and traces to saved results. `AGENTS.md`, `plan.md` and clear file names helped connect prompt and context engineering to reproducibility, but instructions still required enforcement and testing. When free-model limits interrupted work, executing the saved script with Python demonstrated the distinction between OpenCode's agent harness and the deterministic code it produced. My responsibility is to choose appropriate questions, examine evidence and qualify conclusions; an agent's confidence cannot replace those judgments.

*Evidence: `results/final/06_project_report.md` (A-C, E.4-E.5); `mistakes.md`; Excel workbooks and verification records under `results/`.*
