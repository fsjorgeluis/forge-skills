# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `pr-address-feedback` skill to evaluate unresolved inline review comments on a GitHub pull request, apply valid fixes, reply in each review thread in English, and resolve completed threads.
- `pr-review` skill to review code changes in PRs, branches, commits, or uncommitted diffs and report only evidence-backed defects in English using fixed severity levels.
- `scripts/validate_skills.py` to validate skill frontmatter, trigger descriptions, single-file layout, placeholders, links, secrets, and README/CHANGELOG references.
- `scripts/run_skill_evals.py` and `evals/` with fixture-based functional eval cases for all skills, mocked GitHub CLI tools, and on-demand agent execution.
- GitHub Actions workflow to run skill validation, eval definition validation, and unit tests on pull requests.
- `pr-writer` skill to create or update GitHub Pull Requests in English while following the repository PR template, using only existing labels, and checking only verification items that were actually run.
- `review-openspec-change` skill to audit OpenSpec changes before implementation and report only verified blockers with code evidence, or approve with a single line.
- `README.md` with per-skill installation instructions, including the `skills` CLI (`npx skills add`), raw GitHub download commands for OpenCode and Claude Code, and verification/update guidance.
- `CONTRIBUTOR.md` with skill format requirements, local testing steps, and the pull request checklist.
- `CHANGELOG.md` to track notable project changes.
- `.github/pull_request_template.md` adapted from the Forge repository template, with `Summary`, `Design notes`, `How to test`, and `Verification` sections using the repository's validation commands.

### Changed

- `pr-review` now requires inline GitHub comments to reproduce each finding from the final response verbatim, including its heading and all four fields.

- Clarified trigger conditions in the `pr-writer` and `review-openspec-change` descriptions and documented validation commands in `README.md` and `CONTRIBUTOR.md`.
- Synced `pr-review` with the version in the Forge repository: records the reviewed commit SHA, publishes reports as a PR review comment in PR mode, and moves the output format into the bundled `references/output-template.md`.
- Updated `scripts/validate_skills.py`, `scripts/run_skill_evals.py`, and the documentation to support bundled skill files (such as `references/output-template.md`) and verify that referenced paths exist and stay inside the skill folder.
- Documented manual installation of bundled reference files and confirmed `npx skills add` installs the complete skill folder.
- Updated `pr-address-feedback` so scoped `APPLY` fixes are committed and pushed to the PR head branch before replying or resolving threads, while excluding unrelated working-tree changes.
- Updated `pr-review` to bound reviews and prevent endless finding loops: added a one-pass stopping rule, a "What to Ignore" list (test/dev-only tooling, contrived races, hardening, scope creep, prior-round findings), a materiality gate, deterministic verdict thresholds, and re-review convergence rules.
