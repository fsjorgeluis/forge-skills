---
name: pr-writer
description: Creates or updates GitHub Pull Requests consistently in English, strictly following the repository's PR template and verification standards. Use when asked to create, update, or write a GitHub pull request.
---

# Pull Request Writer

## Core Rules
1. **Language**: ALWAYS write the PR title and body in **English**, regardless of the user's conversation language.
2. **Template Fidelity**:
   - Before drafting, search for a PR template in `.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE.md`, or `docs/pull_request_template.md`.
   - Keep **all** headings and checklist items from the template intact and in the exact same order.
   - If a section does not apply (e.g., no database changes), write `N/A` or a brief reason instead of deleting the section (unless an HTML comment in the template explicitly says it can be removed).
3. **Evidence Over Claims**:
   - Only check a verification box `[x]` if you actually ran the command in the current session and it passed.
   - Leave unrun checks unchecked `[ ]` and briefly note why (e.g., `Not run — no DB migrations touched`).
4. **Conciseness**: Use bullet points. Focus on *what* changed and *why* (trade-offs, design decisions), not a line-by-line narration of the diff.

## Labels
- Before creating or updating a PR, inspect the repository's existing labels using `gh label list`.
- Apply **only** existing labels that clearly match the PR's scope (e.g., `bug`, `enhancement`, `documentation`). Usually 1 type label is enough; add more only if clearly relevant.
- **Never** invent or create new labels automatically.
- If the repository has no relevant labels, skip `--label` and mention it briefly in your final message.

## Workflow
1. Inspect the branch context (`git status`, `git diff <base>...HEAD`, `git log <base>..HEAD`).
2. Read the repository's PR template (if none exists, fall back to: `Summary`, `Design notes`, `How to test`, `Verification`).
3. Map the real changes and executed test commands into the template.
4. Inspect existing labels (`gh label list`) and select matching ones without creating new labels.
5. Draft the PR body and submit/update it via `gh pr create` / `gh pr edit` using `--body-file` (or heredoc) to preserve formatting and `--label` for any matched labels.
