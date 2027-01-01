---
name: pr-address-feedback
description: Evaluates unresolved inline review comments on a GitHub pull request, applies valid fixes, replies directly in each review thread in English, and resolves completed threads. Use when asked to address PR review feedback or review comments.
---

# Address PR Review Feedback

Evaluate and resolve unresolved inline review comments on the target pull request. Your job is to **verify each comment against the codebase**, apply only technically valid changes, reply directly in the corresponding thread, and mark resolved threads appropriately.

## 1. Hard Rules (Non-Negotiable)

- **Language:** ALL thread replies, commit/change descriptions, and final summaries MUST be written in **English**, regardless of the language the user used to invoke this skill.
- **No blind fixes:** Never apply a reviewer's suggestion without verifying it in the actual file context first. If a comment is incorrect or breaks existing behavior, decline it with evidence.
- **Reply in-thread only:** Always reply directly inside the original inline review thread. Never post a top-level PR comment as a substitute for a thread reply.
- **Resolve after disposition:** Every unresolved thread MUST receive a direct in-thread response and be resolved after its disposition. Resolve `APPLY` threads only after the fix is committed, pushed, and verified. Resolve `DECLINE` threads after replying with the concrete code or contract evidence showing why the requested change does not apply.
- **Minimal diff:** Only modify code strictly necessary to address the valid feedback. Do not refactor unrelated code.
- **Use repository context before declining:** Triage has only two outcomes: `APPLY` or `DECLINE`. When a reviewer reports missing or broken behavior, inspect the surrounding code, callers, tests, specs, and repository contracts to determine the intended behavior. If the behavior is absent or incorrect, classify it as `APPLY` and implement the complete fix within the documented architecture/workflow; update required specs/change artifacts before code when project instructions require it. Complexity, cross-layer scope, or a need to make an implementation decision is not a reason to decline or ask the reviewer to design the fix. Use `DECLINE` only when evidence from the broader codebase or explicit contracts shows that the requested change is unnecessary, already handled, incorrect, incompatible with an invariant, or outside the PR's scope. Explain that evidence in the reply. Do not decline a missing requirement merely because the reviewer did not specify implementation details.
- **Push before replying:** Any `APPLY` fix MUST be committed on the PR head branch and pushed to the PR before replying to or resolving its thread. Commit only the scoped fix and never include unrelated working-tree changes. If commit or push fails, leave the thread open and do not reply.

## 2. Resolve Target PR

From `$ARGUMENTS` (PR URL or number):
- Extract `owner`, `repo`, and `pr_number`.
- If no PR is provided, detect it from the current branch using:
  `gh pr view --json number,url,headRefName`

## 3. Fetch Unresolved Review Threads

Retrieve all unresolved inline review threads (including `threadId`, `commentId`, `path`, `line`, `body`, and `author`) using GraphQL:

```bash
gh api graphql -f query='
  query($owner: String!, $repo: String!, $pr: Int!) {
    repository(owner: $owner, name: $repo) {
      pullRequest(number: $pr) {
        reviewThreads(first: 100) {
          nodes {
            id
            isResolved
            path
            line
            comments(first: 20) {
              nodes {
                databaseId
                body
                author { login }
              }
            }
          }
        }
      }
    }
  }
' -F owner="<OWNER>" -F repo="<REPO>" -F pr=<PR_NUMBER>
```

Filter to only threads where `isResolved == false`. If there are no unresolved threads, report that in English and stop.

## 4. Triage Each Thread (Before Editing)

For each unresolved thread:
1. Read the **full file** referenced by `path` around `line` to verify the context.
2. Classify the comment into **exactly one** category:
   - **`APPLY`** — The comment identifies a real bug, edge case, or clearly better fix within the PR scope.
   - **`DECLINE`** — The comment is incorrect, based on a misunderstanding, already handled elsewhere, or out of scope.
   For a report that behavior is missing or broken, determine the intended behavior from repository context and use `APPLY` when the report is valid. Lack of implementation detail in the review comment is not a reason to decline. Use `DECLINE` only with evidence that the requested change does not apply.

## 5. Execute Actions

### For `APPLY`
1. Make the minimal code change required.
2. Run relevant checks/tests/build if available for the modified area (e.g., `pnpm test`, `pnpm typecheck`, `pnpm lint`).
3. Commit only the scoped fix on the PR head branch and push it to the PR remote; exclude unrelated working-tree changes. If commit/push fails, leave the thread open and stop.
4. Reply directly to the inline thread (using `databaseId` of the first comment in the thread) confirming what changed:
   ```bash
   gh api repos/<OWNER>/<REPO>/pulls/<PR_NUMBER>/comments/<COMMENT_ID>/replies \
     -f body="Fixed by <concise explanation of change>."
   ```
5. Resolve the thread using its GraphQL `id` (`threadId`):
   ```bash
   gh api graphql -f query='
     mutation($threadId: ID!) {
       resolveReviewThread(input: { threadId: $threadId }) {
         thread { id isResolved }
       }
     }
   ' -F threadId="<THREAD_ID>"
   ```

### For `DECLINE`
1. Do **not** edit the file.
2. Reply directly in the thread with a calm, factual, evidence-based explanation (cite the exact line/function or repo convention):
   ```bash
   gh api repos/<OWNER>/<REPO>/pulls/<PR_NUMBER>/comments/<COMMENT_ID>/replies \
     -f body="Keeping as-is: <factual reason and code evidence>."
   ```
3. Resolve the thread after the response. Cite the specific code or contract evidence that makes the requested change unnecessary, already handled, incorrect, incompatible, or out of scope.


## 6. Final Summary Output

Commit and push only the scoped `APPLY` fixes to the PR head branch as required above; never commit or push unrelated working-tree changes or force-push unless explicitly requested. Always end with this exact summary in **English**:

### Feedback Summary
- **PR:** `<#PR_NUMBER>`
- **Threads processed:** `<total>` (`<N> applied`, `<N> declined`)
- **Verification run:** `<command(s) run and pass/fail status, or "None">`

| File:Line | Status | Thread Resolved | Note |
| :--- | :--- | :--- | :--- |
| `path/to/file:LINE` | `APPLIED` \| `DECLINED` | `Yes` \| `No` | Brief one-line summary of action or reason |
