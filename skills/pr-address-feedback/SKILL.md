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
- **Resolve conditionally:** Mark a thread as resolved ONLY after the fix is actually applied and verified (or after a clear technical explanation when declining, if no further decision is needed). Never resolve threads marked as `NEEDS CLARIFICATION`.
- **Minimal diff:** Only modify code strictly necessary to address the valid feedback. Do not refactor unrelated code.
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
   - **`NEEDS CLARIFICATION`** — The comment is ambiguous, contradicts repo conventions, or requires a product/architecture decision.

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
3. Resolve the thread only if the evidence is definitive and does not require reviewer sign-off; otherwise leave it open for the reviewer to confirm.

### For `NEEDS CLARIFICATION`
1. Do **not** edit the file.
2. Reply directly in the thread asking a concise, specific question.
3. Do **not** resolve the thread.

## 6. Final Summary Output

Commit and push only the scoped `APPLY` fixes to the PR head branch as required above; never commit or push unrelated working-tree changes or force-push unless explicitly requested. Always end with this exact summary in **English**:

### Feedback Summary
- **PR:** `<#PR_NUMBER>`
- **Threads processed:** `<total>` (`<N> applied`, `<N> declined`, `<N> needs clarification`)
- **Verification run:** `<command(s) run and pass/fail status, or "None">`

| File:Line | Status | Thread Resolved | Note |
| :--- | :--- | :--- | :--- |
| `path/to/file:LINE` | `APPLIED` \| `DECLINED` \| `NEEDS CLARIFICATION` | `Yes` \| `No` | Brief one-line summary of action or reason |
