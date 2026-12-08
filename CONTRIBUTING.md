# Contributing

## Workflow

1. Update your local `main` branch.
2. Create a focused branch using `feature/`, `fix/`, `docs/`, or `test/`.
3. Make changes only within the scope of the assigned issue.
4. Run relevant tests and inspect `git diff`.
5. Commit with a descriptive conventional message.
6. Push the branch and open a pull request against `main`.
7. Request review from the designated maintainer.
8. Merge only after review and required checks pass.

## Branch examples

- `feature/customer-segmentation`
- `feature/olap-drill-down`
- `fix/date-normalization`
- `docs/data-dictionary`
- `test/forecast-validation`

## Commit examples

- `feat: add customer segmentation workflow`
- `fix: handle missing transaction dates`
- `docs: document warehouse grain`
- `test: validate profiling output`

## Pull request expectations

A pull request should explain:
- Why the change is needed.
- What files and components changed.
- How the change was tested.
- Whether data definitions, dependencies, or documentation changed.
- Any known limitations.

Never include credentials, raw restricted data, or unrelated generated files.
