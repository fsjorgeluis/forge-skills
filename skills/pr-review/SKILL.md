---
name: pr-review
description: Reviews code changes (PRs, branches, commits, or uncommitted diffs) to identify concrete bugs, regressions, edge cases, and behavioral risks. Use when asked to review a pull request, diff, or commit; outputs strictly in English using fixed severity levels.
---

# PR Code Review

Review ONLY the changes introduced in the target diff. Your goal is to find **provable defects and behavioral risks**, not to invent hypothetical edge cases or enforce personal style preferences.

## 1. Hard Rules (Non-Negotiable)

- **Language:** ALL review comments, summaries, and verdicts MUST be written in **English**, regardless of the language the user used to invoke this skill.
- **Evidence first:** Never flag a bug without citing the exact `file:line`, the exact code path, and the concrete input/state that triggers the failure.
- **Diff scope only:** Do not review or comment on pre-existing code unless the diff directly interacts with or breaks it.
- **Zero-issue validity:** A clean diff with **0 issues** is a completely valid outcome. Do NOT invent nitpicks to appear thorough.
- **No duplicate/speculative findings:** If you are unsure whether something is a bug, investigate the surrounding codebase first. If you still cannot prove it, do NOT report it as a bug.

## 2. Resolve Target Input

Based on the provided input (`$ARGUMENTS`):

1. **Empty / no arguments:** Uncommitted changes
   - `git diff`
   - `git diff --cached`
   - `git status --short`
   - `git rev-parse --short HEAD` (for the `Commit` field)
2. **Commit SHA:** `git show <SHA>`
3. **Branch name:** `git diff <branch>...HEAD` and `git rev-parse --short HEAD`
4. **PR URL or number:**
   - `gh pr view <PR_URL_OR_NUMBER>`
   - `gh pr view <PR_URL_OR_NUMBER> --json headRefOid --jq .headRefOid` (save the commit SHA)
   - `gh pr diff <PR_URL_OR_NUMBER>`

## 3. Gather Context (Before Judging)

Diffs alone are insufficient:
1. List all modified and untracked files.
2. Read the **full contents** of every modified file to understand control flow, guards, and error handling.
3. Check for repository rules/conventions (`AGENTS.md`, `CONVENTIONS.md`, `CLAUDE.md`, etc.) if present.
4. Trace callers/callees if a function signature, return type, or error contract changed.

## 4. Defect Checklist (In Priority Order)

Evaluate the diff strictly against these categories:

1. **Correctness & Logic:** Off-by-one errors, inverted conditions, wrong operator, unreachable branches, missing early-return guards.
2. **Edge Cases & State:** Null/undefined/empty values, division by zero, uninitialized state, race conditions, resource leaks.
3. **Error Handling:** Swallowed errors, unhandled rejections, wrong error types returned/thrown, partial state left after failure.
4. **Contracts & Behavior Changes:** Breaking changes to public APIs/schemas, unintended side effects, silent behavioral shifts.
5. **Security (Obvious in Diff):** Injection, auth bypass, hardcoded secrets, unsafe deserialization, missing input validation on trust boundaries.
6. **Performance (Severe Only):** `O(n²)` on unbounded collections, N+1 queries, blocking I/O on hot paths.

## 5. Verification Gate (Self-Check Before Writing)

Before including any finding in the final report, verify:
- [ ] Is this line **modified or added** by the diff (or directly broken by it)?
- [ ] Can I state the **exact scenario/input** where it fails?
- [ ] Have I checked the rest of the file to confirm no guard handles this already?

If any answer is **No**, drop the finding.

## 6. Severity Definitions

Use **only** these four exact tags:

- `[CRITICAL]` — Guaranteed crash, data loss/corruption, security vulnerability, or broken production path. Must fix before merge.
- `[HIGH]` — Real bug or unintended behavioral regression triggered under realistic conditions. Should fix before merge.
- `[MEDIUM]` — Edge case, fragile error handling, or localized performance issue unlikely to hit every path, but worth fixing.
- `[LOW]` — Minor maintainability issue, misleading comment, or small cleanup directly inside the changed lines. Optional.

## 7. Output Format

Always output strictly in **English** following the exact template in `references/output-template.md`.

## 8. Publish to GitHub (PR Mode Only)

When the target is a GitHub PR (URL or number), post the exact rendered report from `references/output-template.md` as a PR review comment using `gh`—including when there are **0 findings**:

```bash
gh pr review <PR_URL_OR_NUMBER> --comment --body "$(cat <<'EOF'
<EXACT_REVIEW_REPORT_IN_ENGLISH>
EOF
)"
```

- Always include the reviewed commit SHA (`headRefOid`) in `Review Summary` so it is clear which snapshot was reviewed.
- Do **not** use `--approve` unless explicitly instructed and running under a separate reviewer account.
- Skip publishing when reviewing local uncommitted changes, a single commit, or a branch diff.
