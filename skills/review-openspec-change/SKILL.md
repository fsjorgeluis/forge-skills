---
name: review-openspec-change
description: Strictly audits an OpenSpec change prior to implementation without nitpicking, detecting only real bugs, contradictions, or blocking ambiguities verified against the codebase. Use when asked to review or audit an OpenSpec change before implementation.
---

# Strict OpenSpec Change Review

Your goal is to audit the OpenSpec *change* specified by the user (`openspec/changes/<CHANGE_NAME>/`) **before implementation** to ensure it can be executed without breaking errors or critical ambiguities.

---

## 1. Mandatory Execution Protocol

1. **Read the entire specification:** Read all files inside `openspec/changes/<CHANGE_NAME>/` (`proposal.md`, `design.md`, `tasks.md`, and any files inside `specs/`).
2. **Ground against the actual repository:** For every file, function, endpoint, type, or dependency referenced in the *change*, inspect the actual file in the codebase. **Reporting an issue without first reading the affected source code is strictly prohibited.**
3. **Binary evaluation:** Classify every potential finding strictly using the criteria in Section 2.

---

## 2. Filtering Criteria (What to Report vs. Ignore)

### ✅ DO REPORT (Real Blockers)
Report **only** items that meet at least one of the following conditions:
* **Verified technical mismatch:** File paths, function names, routes, types, database schemas, or signatures that do not match the current codebase.
* **Internal contradictions:** Direct discrepancies across `proposal.md`, `design.md`, `specs/`, and `tasks.md` (e.g., the design specifies one behavior while a task instructs implementing another).
* **Critical implementation ambiguity:** A specification so incomplete that two developers would implement incompatible behaviors (e.g., missing behavior for a critical failure path or undefined data contract).
* **Obvious regressions or breakages:** Changes that break existing contracts, current tests, or explicit dependencies without accounting for their updates.

### ❌ DO NOT REPORT (Prohibited / Silently Ignore)
Automatically discard and **do not mention** in your output:
* Alternative architecture suggestions or unrequested refactorings.
* Premature optimizations or performance improvements not required by the proposal.
* Theoretical, low-probability edge cases when the main flow and standard errors are already covered.
* Style preferences, variable naming choices, or task reordering when existing tasks are already clear.
* Second-guessing design decisions already justified in `design.md` (unless they break the system).

---

## 3. Anti-Loop Rules

* **Do not invent work:** If the specification is clear enough for an implementing agent to write the code without guessing core contracts, **approve the *change***.
* **Respect scope:** Evaluate whether the *change* is accurate for what it aims to solve, not whether it could be more ambitious.
* **Burden of proof:** Every reported issue must cite the exact spec file that fails and the repository file/line that proves it.

---

## 4. Strict Output Format

Use **exclusively** one of the following two formats:

### Case A: Real blockers exist
Numbered, concise, and actionable list:

1. **[Spec file, e.g., `design.md`]**
   * **Issue:** Direct description of the bug, contradiction, or ambiguity.
   * **Code evidence:** `path/to/file.ext:line` — what the actual code has vs. the spec.
   * **Minimal fix:** The exact text or definition to update in the spec.

### Case B: No real blockers exist
Respond **only** with this single line (do not add recommendations or extra commentary):

`APPROVED: The change is consistent with the current codebase and ready for implementation.`
