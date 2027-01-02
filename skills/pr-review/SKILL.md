---
name: pr-review
description: Reviews code changes (PRs, branches, commits, or uncommitted diffs) to identify concrete bugs, regressions, edge cases, and behavioral risks. Use when asked to review a pull request, diff, or commit. Outputs strictly in English using fixed severity levels.
---

# PR Code Review

Review ONLY the changes introduced in the target diff. Your goal is to find **provable, material defects** — not to keep hunting until something turns up. A review that ends with **0 findings is a complete and successful review**: once the verification gate in §5 passes with nothing remaining, stop and report the result.

## 1. Hard Rules (Non-Negotiable)

- **Language:** ALL review comments, summaries, and verdicts MUST be written in **English**, regardless of the language the user used to invoke this skill.
- **Evidence first:** Never flag a bug without citing the exact `file:line`, the exact code path, and the concrete input/state that triggers the failure.
- **Diff scope only:** Do not review or comment on pre-existing code unless the diff directly interacts with or breaks it.
- **Zero-issue validity:** A clean diff with **0 issues** is a completely valid outcome. Do NOT invent nitpicks, hardening ideas, or contrived edge cases to appear thorough.
- **Bounded review:** One pass over the diff is the review. Do not loop, do not pad findings to justify the round, and do not treat "0 findings" as failure. When nothing survives the gates in §5 and §6, finish.
- **No speculative findings:** If you are unsure whether something is a bug, investigate the surrounding codebase first. If you still cannot prove it, do NOT report it as a bug.
- **Ignore non-material findings:** Apply the exclusions in §6 before writing any finding. A technically true observation that a maintainer would not act on is not a finding.

## 2. Resolve Target Input

Based on the provided input:

1. **Empty / no arguments:** Uncommitted changes
   - `git diff`
   - `git diff --cached`
   - `git status --short`
   - `git rev-parse --short HEAD` (for the `Commit` field)
2. **Commit SHA:** `git show <SHA>`
3. **Branch name:** `git diff <branch>...HEAD` and `git rev-parse --short HEAD`
4. **PR URL or number:**
   - `gh pr view <PR_URL_OR_NUMBER>`
   - `gh pr view <PR_URL_OR_NUMBER> --json headRefOid --jq .headRefOid` (save as `<HEAD_SHA>`)
   - `gh pr diff <PR_URL_OR_NUMBER>`

## 3. Gather Context (Before Judging)

Diffs alone are insufficient:
1. List all modified and untracked files.
2. Read the **full contents** of every modified or untracked file to understand control flow, guards, and error handling.
3. Check for repository rules/conventions (`AGENTS.md`, `CONVENTIONS.md`, `CLAUDE.md`, etc.) if present.
4. Trace callers/callees if a function signature, return type, or error contract changed.
5. In PR mode, inspect existing review history (`gh pr view` reviews and `gh api --paginate repos/<owner>/<repo>/pulls/<PR_NUMBER>/comments`) to see what earlier rounds already raised or resolved.

## 4. Defect Checklist (In Priority Order)

Evaluate the diff strictly against these categories:

1. **Correctness & Logic:** Off-by-one errors, inverted conditions, wrong operator, unreachable branches, missing early-return guards.
2. **Edge Cases & State:** Null/undefined/empty values, division by zero, uninitialized state, realistic race conditions, resource leaks.
3. **Error Handling:** Swallowed errors, unhandled rejections, wrong error types returned/thrown, partial state left after failure.
4. **Contracts & Behavior Changes:** Breaking changes to public APIs/schemas, unintended side effects, silent behavioral shifts.
5. **Security (Obvious in Diff):** Injection, auth bypass, hardcoded secrets, unsafe deserialization, missing input validation on trust boundaries.
6. **Performance (Severe Only):** `O(n²)` on unbounded collections, N+1 queries, blocking I/O on hot paths.

## 5. Verification and Materiality Gate (Self-Check Before Writing)

Before including any finding in the final report, verify:
- [ ] Is this line **modified or added** by the diff (or directly broken by it)?
- [ ] Can I state the **exact scenario/input** where it fails, without contrived timing or a hostile local setup?
- [ ] Have I checked the rest of the file to confirm no guard handles this already?
- [ ] Does the trigger occur in **normal usage** of a production path, or does it break the diff's own assertions / leak real user data / mutate production state if the code is test-only or dev tooling?
- [ ] Would a maintainer reasonably **block merge** over this?

If any answer is **No**, drop the finding. Do not save it for later or reframe it to fit a different category. Do not hold back a clean verdict to produce "one more" finding.

## 6. What to Ignore (Do Not Report)

Do not report any of the following, even if technically accurate:

- **Test-only, harness, fixture, and dev-tool code:** E2E suites, fixtures, benchmarks, build/release scripts, and opt-in or gated tooling (`--e2e`, `--benchmark`, test-only env vars) are not production paths. Flag them only if they break their own tests/assertions, leak real user data/secrets, or mutate production state. Do not demand adversarial hardening, permission isolation, or crash-proof cleanup from a local, opt-in test tool.
- **Contrived timing and race scenarios:** Hypothetical races or interruptions that require a human to act at an exact moment during a local script (copying text mid-run, sending SIGINT during a subprocess spawn, a large pasteboard transfer). Flag concurrency only when the code runs on production concurrent paths or the race breaks normal usage.
- **Defense-in-depth and hostile-environment hardening:** Malformed internal env vars, hostile local setups, or misuse of internal flags that a normal user or CI would never produce — unless the diff introduces a real trust boundary.
- **Scope creep and redesign:** Refactors, naming, style, docs, missing tests for unreachable branches, "could be cleaner" suggestions, and changes that would require redesigning an already approved approach or spec.
- **Prior-round findings:** On re-review, skip findings already raised and fixed on earlier commits of the same PR, including variants of the same theme. Do not reopen or re-raise them as new findings.
- **Already-handled paths:** Anything guarded elsewhere in the file or by the framework. Verify in the full file first; if handled, drop it.

## 7. Severity Definitions

Use **only** these four exact tags:

- `[CRITICAL]` — Guaranteed crash, data loss/corruption, security vulnerability, or broken production path. Must fix before merge.
- `[HIGH]` — Real bug or unintended behavioral regression triggered under realistic conditions in production paths. Should fix before merge.
- `[MEDIUM]` — Edge case, fragile error handling, or localized performance issue unlikely to hit every path, but worth fixing.
- `[LOW]` — Real but low-impact defect localized to the changed lines. Optional.

Severity must reflect **impact and likelihood**, not how clever the finding is. A finding in opt-in test/dev tooling that does not affect normal usage is at most `[MEDIUM]` and usually should be dropped under §6.

## 8. Verdict Rules

Map findings to the verdict deterministically:

- **`APPROVE`** — **0 findings**. This is the expected verdict for a clean diff.
- **`APPROVE WITH COMMENTS`** — Only `[MEDIUM]` or `[LOW]` findings remain. Do not block merge over optional or localized issues.
- **`REQUEST CHANGES`** — At least one `[CRITICAL]` or `[HIGH]` finding.

**Re-review convergence:** When the PR already has review rounds, review only the latest commits/delta and the prior findings. If every previously raised finding is resolved and the new commits introduce no `[CRITICAL]` or `[HIGH]` defect, return `APPROVE` or `APPROVE WITH COMMENTS` — do not open a new round for marginal findings.

Do not pad a report to a fixed finding count. If more than 5 findings survive, report the highest-severity ones and summarize near-duplicates in one line.

## 9. Output Format

Follow the exact template in `references/output-template.md`.

## 10. Publish to GitHub (PR Mode Only)

Skip publishing for uncommitted changes, commits, or branch diffs. For PRs, never use `--approve` or `event: "APPROVE"` unless explicitly requested under a separate reviewer account.

- **0 findings:** Post the exact `Review Summary` + `No actionable issues found in the reviewed changes.` using `gh pr review <PR_URL_OR_NUMBER> --comment --body ...`, unless an identical summary for the same `<HEAD_SHA>` is already posted (check PR reviews).
- **Inline comment format:** Render each finding once. Set each `comments[].body` to the exact Markdown block used in the final response, from the `####` heading (severity and title) through the last bullet. Preserve all four labeled bullets in order (`Location`, `Issue`, `Trigger`, `Suggested fix`), including the location even when anchored. Before submitting, verify that each decoded body matches its block verbatim. Never rewrite findings as prose.
- **1+ findings:** Check existing PR comments (`gh api --paginate repos/<owner>/<repo>/pulls/<PR_NUMBER>/comments`) and skip already-posted identical findings (`path`, `line`, severity, and `commit_id` equal to `<HEAD_SHA>`). If new findings remain, submit a single review via GitHub's Reviews API with `commit_id: <HEAD_SHA>`, `event: "COMMENT"`, `body` containing **only** `Review Summary` (no `### Findings` block), and `comments` anchored to each new finding's changed line (`path`, integer `line`, `side: "RIGHT"` or `"LEFT"`, optional `start_line`). Build the JSON payload safely (e.g., `jq` or `python3`) so quotes and newlines are escaped; if GitHub rejects an anchor line, re-verify the diff instead of moving it to an unrelated line.
