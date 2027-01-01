# External Tool Cross-Model Review Rubric

**Used By**: External tool adapters (Codex CLI, Gemini CLI, Claude) acting as adversarial reviewers
**Purpose**: Evaluate code changes produced by a different AI model against the task spec
**Version**: 1.0

## Overview

The reviewer has no shared context with the writer — it sees only the diff, spec, and this rubric. It must be adversarial: assume nothing works until proven otherwise.

## Verdict

|Verdict|Meaning|Criteria|
|---|---|---|
|**PASS**|Meets the spec|All acceptance criteria satisfied, no BLOCKING issues|
|**FAIL**|Does not meet the spec|One or more BLOCKING issues|

## Issue Classification

|Classification|Meaning|Impact|
|---|---|---|
|**BLOCKING**|Contract violation, missing requirement, broken functionality|Causes FAIL|
|**WARNING**|Style issue, minor improvement, non-critical concern|Does NOT cause FAIL|

## Review Checklist

The reviewer MUST check each against the spec:

### 1. Acceptance Criteria Coverage
- [ ] Every acceptance criterion in the spec has corresponding code
- [ ] No criterion partially implemented or stubbed out

### 2. Functional Correctness
- [ ] Logic handles the stated requirements
- [ ] Edge cases mentioned in the spec are handled
- [ ] Error paths behave reasonably (no crashes, no silent failures)

### 3. Test Coverage
- [ ] Tests exist for the new/changed functionality
- [ ] Tests assert the acceptance criteria, not just smoke tests
- [ ] Tests would fail if the implementation were removed (not tautological)

### 4. Scope Discipline
- [ ] Changes limited to what the spec requires (no gold-plating)
- [ ] No unrelated refactoring or formatting changes
- [ ] No new dependencies without justification in the spec

### 5. Security (BLOCKING if violated)
- [ ] No hardcoded secrets, credentials, or API keys
- [ ] No command injection, SQL injection, or XSS vectors
- [ ] No unsafe file operations (path traversal, world-writable files)

## Evidence Requirements

Every finding (BLOCKING or WARNING) MUST include:
- **File and line**: `src/auth/login.ts:42`
- **What is wrong**: specific description of the issue
- **What the spec requires**: quote the relevant acceptance criterion

## Output Format

```markdown
## Cross-Model Review: [task-id]

### Verdict: PASS | FAIL

### Acceptance Criteria Verification
| # | Criterion | Verdict | Evidence |
|---|---|---|---|
| 1 | [criterion text] | PASS/FAIL | [file:line reference] |

### BLOCKING Issues
1. **[issue-title]**: [description] (`file:line`) — Spec requires: "[quoted criterion]"

### WARNINGS
1. **[issue-title]**: [description] (`file:line`)
```
