---
name: create-issue
description: Create GitHub issues with TDD plans, acceptance criteria, and agent instructions for autonomous PR lifecycle management.
---

# Create GitHub Issue Skill

## Overview

Work packets carrying a scoped spec, technical spec (types, schemas, API), TDD Implementation Plan, Acceptance Criteria, and Agent Instructions for the whole PR lifecycle (implementation → review → merge).

## Usage

```
/create-issue
```

## Interactive Flow

### Step 1: Issue Type

```
What type of issue is this?
1. Feature - New functionality
2. Bug - Something broken
3. Refactor - Improving existing code
```

### Step 2: Brief Description

```
Brief description of the problem or feature? (1-2 sentences)
```

### Step 3: Complexity Assessment

```
What's the estimated complexity?
1. Simple (< 1 day)
2. Medium (2-5 days)
3. Complex (> 1 week)
```

### Step 4: Context Gathering

```
Any related files, services, or issues I should reference?
(Or say "explore codebase" and I'll investigate)
```

### Step 5: Generate Issue

## Issue Templates

### Feature Template

````markdown
## Summary

[1-2 sentence description]

**Complexity**: [simple|medium|complex]
**Estimated Effort**: [X days]

## Problem

[What problem this solves and why]

### Evidence

[Logs, metrics, user reports, reasoning]

### Scope

- IN SCOPE: [what's included]
- OUT OF SCOPE: [what's NOT]

## Architecture Decision

**Decision**: [the approach]
**Rationale**: [why this, why NOT alternatives]

## Technical Specification

### Types/Interfaces

```typescript
// Key type definitions
```
````

### Zod Schemas (if applicable)

```typescript
// Validation schemas
```

### API Endpoints (if applicable)

|Method|Path|Description|
|---|---|---|

### Database Changes (if applicable)

[Schema changes, migrations needed]

## TDD Implementation Plan

### Cycle 1: [Happy Path]

```typescript
it("should [expected behavior]", async () => {
  // Test code
});
```

### Cycle 2: [Error Handling]

```typescript
it("should handle [error case]", async () => {
  // Test code
});
```

### Cycle 3: [Edge Cases]

### Cycle 4: [Integration]

## Error Handling

|Scenario|Behavior|Logging|
|---|---|---|

## Implementation Phases

### Phase 1: [Core] (High Priority)

- [ ] Task 1
- [ ] Task 2

### Phase 2: [Enhancement] (Medium Priority)

- [ ] Task 3

## Files to Create/Modify

- **NEW**: `path/to/new/file.ts`
- `path/to/existing/file.ts` - [what changes]

## Acceptance Criteria

- [ ] All TDD cycles implemented, tests passing
- [ ] Zero TypeScript errors (`pnpm typecheck`)
- [ ] Zero lint warnings (`pnpm lint`)
- [ ] All tests pass (`pnpm test --run`)
- [ ] **No comments in the code** — no line, block, doc, or JSDoc comments; name things and test behaviour instead
- [ ] **`docs/SERVICE_INVENTORY.md`** updated (if new/modified service)
- [ ] **Mock factories** added/updated (if new service)
- [ ] PR created, all CI checks pass, PR approved and merged
- [ ] **ALL code review comments addressed** (see Agent Instructions), all review threads resolved

## Agent Instructions

**CRITICAL**: Follow this protocol. A PR is NOT complete until ALL steps are done.

### Phase 0: Research (BEFORE writing any code)

1. **Service Inventory** - existing services doing this:

   ```bash
   # Read the service inventory
   cat docs/SERVICE_INVENTORY.md
   # Or search for functionality
   grep -i "embedding\|search\|cache" docs/SERVICE_INVENTORY.md
   ```

2. **Mock Factories** - reuse existing:

   ```bash
   ls src/test-utils/factories/
   ```

3. **Similar Services**:
   ```bash
   # Find orchestrator patterns
   ls src/lib/services/*-orchestrator*.ts
   # Find persistence patterns
   ls src/lib/services/*-persistence*.ts
   ```

### Phase A: Implementation

1. Branch from main: `git checkout -b feat/[short-name]`
2. Follow the TDD cycles exactly as specified
3. **Write NO comments** — not line, block, or doc comments. If a sentence feels needed, rename, narrow the type, or cover it with a test
4. Validate locally: `pnpm lint && pnpm typecheck && pnpm test --run`
5. **Update service inventory** (if new service)
6. Create the PR with `/create-pr`

### Phase B: Code Review Iteration

**Wait for code reviews. Do NOT mark complete after pushing code.**

For EACH iteration:

1. **Fetch ALL comments**, trivial and out-of-scope included:

   ```bash
   PR_NUMBER=XXX
   OWNER=$(gh repo view --json owner -q .owner.login)
   REPO=$(gh repo view --json name -q .name)
   gh api "repos/$OWNER/$REPO/pulls/$PR_NUMBER/comments" --paginate
   ```

2. **Address ALL comments by category**:

|Type|Action|
|---|---|
|Critical/Major|Fix immediately|
|Medium/Minor|Fix before merge|
|**Trivial/Nitpick**|**Fix these too!** Do NOT skip|
|**Out-of-scope**|**Investigate thoroughly** - often the BEST insights|

3. **For each comment**:
   - **< 1 day of work** → Fix it in this PR
   - **> 1 day OR architectural** → Create a new GitHub issue, link in response
   - **Disagree** → Reply with reasoning

4. **After changes**:

   ```bash
   pnpm lint && pnpm typecheck && pnpm test --run
   git add . && git commit -m "fix: address review feedback" && git push
   ```

5. **Respond to EVERY comment thread individually**:

   ```bash
   COMMENT_ID=XXX
   CURRENT_USER=$(gh api user -q '.login')
   gh api "/repos/$OWNER/$REPO/pulls/$PR_NUMBER/comments/$COMMENT_ID/replies" \
     -X POST \
     -f body="Fixed in commit $(git rev-parse --short HEAD). [explanation]

   *(Response by Claude on behalf of @$CURRENT_USER)*"
   ```

6. **Wait for the next review cycle** - Do NOT resolve threads yourself

7. **Repeat steps 1-6** until the reviewer is satisfied

### Phase C: Thread Resolution

Only AFTER reviewer approval:

1. Re-fetch all threads for current IDs
2. Resolve each thread:

   ```bash
   THREAD_ID="PRRT_xxx"
   gh api graphql -f threadId="$THREAD_ID" -f query='
     mutation($threadId: ID!) {
       resolveReviewThread(input: {threadId: $threadId}) {
         thread { id isResolved }
       }
     }'
   ```

3. Verify all threads resolved

### Phase D: Merge Readiness

Merge-ready ONLY when ALL are true:

- [ ] All CI checks pass (green)
- [ ] **EVERY** code review comment addressed, trivial/out-of-scope included
- [ ] **EVERY** thread has an individual response
- [ ] All threads resolved (after reviewer approval)
- [ ] GitHub issues created for deferred work (> 1 day)
- [ ] No reviewer comments awaiting response

### Phase E: Squash Merge and Cleanup

**IMPORTANT**: Always squash merge, never regular merge.

1. **Squash and merge** — one clean commit:

   ```bash
   # Via GitHub CLI
   gh pr merge $PR_NUMBER --squash --delete-branch

   # Or in the web UI: "Squash and merge" (NOT "Merge" or "Rebase and merge")
   ```

2. **Delete the branch** (automatic with --delete-branch):

   ```bash
   # If not auto-deleted:
   git push origin --delete feat/[branch-name]
   git branch -d feat/[branch-name]
   ```

3. **Update local main**:

   ```bash
   git checkout main
   git pull origin main
   ```

### Reference

See `/handle-pr-comments`.

## Related Issues

- [Link to related issues]

## References

- [Link to relevant docs, specs, PRs]

````

### Bug Template

The Feature template, modified:

**Title format**: `fix: [brief description]`

**Replace "Problem" with**:

```markdown
## Bug Report

**Priority**: [P0-Critical|P1-High|P2-Medium|P3-Low]
**Affected Users**: [scope of impact]
**First Reported**: [date/source]

### Expected Behavior

[What should happen]

### Actual Behavior

[What actually happens]

### Steps to Reproduce

1. Step 1
2. Step 2
3. Step 3

### Root Cause Analysis

[Why it is happening, if known]

### Evidence

[Logs, stack traces, screenshots]
````

**Replace "TDD Implementation Plan" with**:

````markdown
## Test Cases

### Test 1: Verify fix for reported issue

```typescript
it("should [correct behavior] when [condition]", async () => {
  // Reproduce the bug scenario
  // Verify it's now fixed
});
```
````

### Test 2: Regression test

```typescript
it("should not regress [related functionality]", async () => {
  // Ensure fix doesn't break other things
});
```

````

### Refactor Template

Use the Feature template with these modifications:

**Title format**: `refactor: [brief description]`

**Add after "Summary"**:

```markdown
## Background

[Why this refactor, what triggered it]

### Review Feedback Being Addressed

> [Quote the review comment prompting this work]

- Original PR: #XXX
- Comment by: @reviewer
````

**Add to "Acceptance Criteria"**:

```markdown
- [ ] No breaking changes to public APIs
- [ ] All existing tests still pass without modification
- [ ] Performance not degraded (if applicable)
```

## After Generation

1. **Show preview**
2. **Ask for modifications**
3. **Create the issue** with labels:

   ```bash
   # Feature
   gh issue create --title "feat: [title]" --body "[content]" \
     --label "enhancement" --label "complexity:[level]"

   # Bug
   gh issue create --title "fix: [title]" --body "[content]" \
     --label "bug" --label "priority:[level]"

   # Refactor
   gh issue create --title "refactor: [title]" --body "[content]" \
     --label "refactor" --label "complexity:[level]"
   ```

4. **Report the issue number**

## Key Principles

1. **Self-contained**: an agent needs nothing else
2. **TDD-first**: test specs before code
3. **Complete lifecycle**: Agent Instructions run through merge
4. **No shortcuts**: ALL comments addressed, nitpicks included
5. **Out-of-scope = gold**: often holds the best insights
6. **Iterate until done**: until ALL threads are resolved
