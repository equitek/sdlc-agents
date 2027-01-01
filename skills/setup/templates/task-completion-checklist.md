# Task Completion Checklist

**CRITICAL**: This checklist MUST be followed before marking ANY development task complete.

## Quick Tasks (Simple bug fixes, small changes)

The minimum for straightforward changes that add no services, API endpoints, or
schema changes:

1. Run tests, lint, and typecheck
2. Verify no tests were removed or commented out
3. Review your diff with `git diff`

Escalate to the full checklist for new services, API endpoints, schema changes,
complex UI components, or multi-file refactoring.

## No Comments in Code

- [ ] The diff adds **no** comments — no line comment, block comment, doc
      comment, TODO, section banner, or commented-out code
- [ ] No pre-existing comment was extended or rewritten
- [ ] Where a comment felt needed: renamed, narrowed the type, split the
      function, or added a test whose name states the behaviour instead
- [ ] Rationale that must be written down went into `docs/`, not the source

## Pre-Work Checklist (Before Writing Code)

Before creating any new service, hook, component, factory, or API route:

- [ ] Check whether a service already exists for this functionality
- [ ] Check whether mock factories exist for related models
- [ ] Check whether shared mocks already exist
- [ ] Extend the existing service rather than creating a duplicate

This prevents duplicate services, duplicate factories, and inconsistent mocks.

## Full Checklist

### 1. Test Verification

- [ ] Run all tests on modified test files
- [ ] ALL tests pass (no skipped, no failures)
- [ ] NO tests were removed or commented out
- [ ] If tests were modified, the test logic was preserved

### 2. Type Safety

- [ ] Run typecheck
- [ ] Fix ALL type errors properly (no `@ts-ignore`, no `any` unless unavoidable)
- [ ] If fixing test type errors, preserve all existing tests

### 3. Build

- [ ] Production build succeeds
- [ ] Build warnings or errors addressed
- [ ] No runtime errors introduced

### 4. Code Quality (MANDATORY)

Run ALL validation tools before marking ANY task complete:

1. TypeScript Check - catches type errors
2. ESLint Check - ONLY on modified files
3. Prettier Check - catches formatting issues

- Run ESLint ONLY on files you modified to avoid scope creep
- If one tool reports errors and another doesn't, keep checking

### 5. Functionality Preservation

- [ ] Existing functionality intact
- [ ] No regression in related features
- [ ] API contracts maintained (if applicable)

### 5a. Service Inventory Update

If you added services, hooks, middleware, components, or routes:

- [ ] Update the service inventory with new entries

## Special Considerations

### Fixing Type Errors in Tests

1. **NEVER** remove tests to fix type errors
2. Add proper type imports first
3. Use `as unknown as Type` for complex mocks
4. If a test seems wrong, use extended thinking before modifying
5. Preserve the original test intent

### Modifying Existing Code

1. Understand why the code exists before changing it
2. Check for related tests that might break
3. Verify no side effects elsewhere in the system
4. Use `git diff` to review all changes before committing

### Red Flags - Stop and Think

- About to delete a test? **STOP** - fix the type error instead
- Adding `@ts-ignore`? **STOP** - find the proper type solution
- Commenting out code? **STOP** - fix it or remove it properly
- Build failing? **STOP** - don't proceed until it's fixed

### 6. PR Review Comments (PR tasks)

**BLOCKING: run the PR comments check and show the output as proof:**

```bash
bin/pr-comments-check.sh <PR_NUMBER>
```

- [ ] Script returns exit code 0 (all inline comments addressed)
- [ ] Script output shown in your response as proof
- [ ] No comment silently ignored -- each needs a fix, a deferral explanation, or
      a reasoned disagreement

Related, use when needed:

```bash
# Filter actionable vs non-actionable comments by priority
bin/pr-comments-filter.sh <PR_NUMBER>
```

- [ ] After pushing fixes, wait 2 min and re-check for new automated comments

### 7. Pre-Push Validation (MANDATORY BEFORE `git push`)

**CRITICAL**: run lint, typecheck, and format checks BEFORE every `git push` to
avoid CI/CD failures.

**Kill stale test runners** (prevents orphaned processes accumulating):

```bash
pkill -f vitest 2>/dev/null || true
pkill -f jest 2>/dev/null || true
```

**Coverage enforcement** (all implementation tasks): if
`.coverage-thresholds.json` exists at the project root, read
`enforcement.command` and run it. Do NOT hardcode a coverage command:

```bash
# Read the enforcement command dynamically
CMD=$(node -e "console.log(JSON.parse(require('fs').readFileSync('.coverage-thresholds.json','utf-8')).enforcement.command)")
eval "$CMD"
```

Thresholds are a blocking gate. Do NOT push or create a PR if coverage is below
any threshold. Fix coverage first.

### 8. Full-Lifecycle PR Ownership (MANDATORY for worktree agents)

A task agent in a worktree owns the **complete lifecycle**, not just
implementation. Do NOT return to the orchestrator after committing:

- [ ] **Coverage gate (BLOCKS PR creation)**: if `.coverage-thresholds.json`
      exists, read `enforcement.command` from it and run it. Verify ALL
      thresholds are met. **Do NOT push or create a PR if coverage is below any
      threshold.**
- [ ] Push branch: `git push -u origin HEAD`
- [ ] Create PR: `gh pr create --title "..." --body "..."`
- [ ] Shepherd PR through CI (monitor checks, fix failures)
- [ ] Address **every** review comment (fix code or reply with explanation)
- [ ] Resolve **all** review threads via GraphQL
- [ ] Squash merge when ready: `gh pr merge <number> --squash --auto`
- [ ] Report final merge status to the orchestrator

**The orchestrator will NOT start the next phase until your PR is merged to main.**

### 9. Task Document Tracking (MANDATORY for tracked tasks)

On a tracked task, update its document before declaring complete:

```bash
# View current task status
cat docs/tasks/<task-file>.md

# Mark as completed — edit the front matter:
#   status: completed
#   Add "Completed in commit <SHA>. All tests pass." to the Notes section
```

- [ ] Task document set to completed
- [ ] Completion reason includes the commit reference
- [ ] Follow-up work captured as new task documents in docs/tasks/
- [ ] Task document changes committed

## Final Verification

Before telling the user a task is complete:

1. Have you run ALL verification steps above?
2. Can you confidently say the code is production-ready?
3. Would you be comfortable deploying this change?
4. **Have you run pre-push validation?** (lint, typecheck, prettier)

Any "no" → keep working.

## Remember

> "It's better to take extra time to do it right than to rush and introduce bugs."

The user relies on you to deliver high-quality, working code. Never compromise
on these standards.
