# PR Review Output Template

Follow this exact structure without adding conversational intros, outro summaries, or flattery.

### Review Summary
- **Scope:** `<PR # / URL / branch diff / commit SHA / working tree>`
- **Commit:** `<reviewed commit SHA>`
- **Files reviewed:** `<count>`
- **Findings:** `<N critical, N high, N medium, N low>`
- **Verdict:** `APPROVE` | `APPROVE WITH COMMENTS` | `REQUEST CHANGES`

### Findings
<!-- In PR mode with 1+ findings, omit this section from the GitHub review body and reuse each new finding block verbatim as an inline comment, including the heading and all four bullets. Keep the full Findings section in the final response. -->
<!-- If there are zero findings, omit all finding blocks and output exactly: -->
<!-- No actionable issues found in the reviewed changes. -->

#### `[CRITICAL | HIGH | MEDIUM | LOW]` Short imperative title
- **Location:** `path/to/file.ext:LINE`
- **Issue:** Clear, factual explanation of what is wrong and why it fails.
- **Trigger:** Exact input, state, or environment required to reproduce the issue.
- **Suggested fix:** Concise code snippet or concrete action to resolve it.
