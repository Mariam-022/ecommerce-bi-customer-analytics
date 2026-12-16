# Contributing Guidelines

Thank you for your interest in contributing to **E-Commerce BI & Customer Analytics**.

This document outlines the workflow, coding practices, and expectations for contributing to the project. All contributions should be focused, documented, and aligned with the project's scope.

## Contribution Workflow

1. Make sure your local `main` branch is up to date.
2. Create a focused branch using one of the approved prefixes: `feature/`, `fix/`, `docs/`, or `test/`.
3. Keep changes limited to the scope of the intended issue or improvement.
4. Follow the existing project structure and coding conventions.
5. Run the relevant tests and code quality checks.
6. Review your changes using `git diff` before committing.
7. Commit your changes using a descriptive conventional commit message.
8. Push your branch and open a pull request targeting `main`.
9. Request a review from the project maintainer.
10. Merge only after the required reviews and automated checks have passed.

## Branch Naming Convention

Use descriptive branch names with the appropriate prefix.

Examples:

| Prefix | Purpose | Example |
|---|---|---|
| `feature/` | New functionality or enhancements | `feature/customer-segmentation` |
| `fix/` | Bug fixes and corrections | `fix/date-normalization` |
| `docs/` | Documentation updates | `docs/data-dictionary` |
| `test/` | New or updated tests | `test/forecast-validation` |

## Commit Message Convention

Use conventional commit prefixes to make the project history clear and consistent.

Examples:

- `feat: add customer segmentation workflow`
- `fix: handle missing transaction dates`
- `docs: document warehouse grain`
- `test: validate profiling output`
- `refactor: improve data preprocessing`
- `chore: update project dependencies`

Keep commit messages concise and focused on the change being introduced.

## Coding and Documentation Standards

### Python

- Follow the existing project structure and naming conventions.
- Write clear, readable, and maintainable code.
- Use meaningful variable and function names.
- Avoid unnecessary duplication.
- Add or update tests when modifying analytical logic or application behavior.
- Run Ruff before submitting Python changes.

### SQL

- Use consistent SQL formatting and descriptive object names.
- Preserve the existing database schema conventions.
- Document important assumptions, dependencies, and query behavior.
- Validate changes against the expected warehouse structure.

### Documentation

- Keep documentation consistent with the actual implementation.
- Update relevant README files when functionality, dependencies, or execution instructions change.
- Document important assumptions, limitations, and changes to analytical methodology.

## Testing and Quality Checks

Before submitting a pull request, run the relevant checks from the project root.

**Automated tests:**

```bash
python -m pytest -v
```

**Code quality:**

```bash
ruff check .
```

Also verify that:

- Modified scripts execute as expected.
- Generated outputs are reviewed when applicable.
- Documentation and implementation remain consistent.
- No unrelated or unintended files are included in the changes.

## Pull Request Guidelines

Every pull request should include:

- **Purpose:** Why the change is needed.
- **Summary:** What was modified and which components were affected.
- **Testing:** Tests and validation performed, including relevant results.
- **Documentation:** Whether documentation, data definitions, or dependencies were updated.
- **Limitations:** Any known issues, assumptions, or outstanding work.

Keep pull requests focused and provide sufficient context for reviewers to understand and evaluate the changes.

## Data and Security Guidelines

- Never commit passwords, API keys, access tokens, or other credentials.
- Do not expose restricted, confidential, or personally identifiable data.
- Avoid committing temporary files, unnecessary generated outputs, or local environment files.
- Do not modify source datasets without documenting the reason and impact.
- Keep dependencies and configuration changes explicit.

## Review and Merge Policy

Pull requests should be reviewed before being merged into `main`.

Changes should only be merged after:

- The implementation has been reviewed.
- Relevant automated checks have passed.
- Requested changes have been addressed.
- Documentation has been updated where necessary.

## Questions and Improvements

For questions, suggestions, bug reports, or proposed enhancements, use the repository's GitHub Issues section.

Thank you for helping improve the project!