# Standing instructions

## Data integrity
- Never modify anything in `data/raw/`.
- After every filter, merge or drop, print the number of rows and the reason.

## Reporting
- Every number in a write-up comes from a file in `results/`; name the script that made it.
- No causal claims unless the design supports them. Say "I am not sure" when you are not.
- Generate reported numerical tables directly from computed results.
  Round only for display, retaining full precision in calculations.

## Plan adherence
- Follow `plan.md`. Ask before changing anything in it, and list every analysis choice you make.

## Reproducibility
- Fix random seeds, and log the prompt, output and model name of every model call.

## Documentation
- Read `data/README.md` before interpreting or processing project data.
- Use documented units and code meanings; flag unresolved ambiguities
  rather than inferring them.
