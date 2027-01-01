# Task Management Guide

Task documents — markdown files in `docs/tasks/` — are the single source of truth
for task tracking in your project.

**Do NOT use TodoWrite, TodoRead, or TaskCreate tools.** Use task documents
exclusively.

**CRITICAL**: maintain accurate issue status to ensure task completion and
proper tracking.

## When to Use Task Documents

- Complex multi-step tasks (3+ distinct steps)
- Non-trivial tasks requiring careful planning
- Features, bugs, and epics
- Multiple tasks from the user (numbered or comma-separated)
- Tasks requiring systematic tracking
- Work needing state across a long conversation

### Skip them for

- Single, straightforward tasks
- Trivial tasks where tracking adds nothing
- Tasks completable in under 3 trivial steps
- Purely conversational or informational requests

## Checking Available Work

Check the task list frequently:

- At the start of conversations: `ls docs/tasks/*.md`
- Before starting new tasks: `grep -l "status: open" docs/tasks/*.md`
- After completing tasks: `grep -l "status: open" docs/tasks/*.md`
- When unsure of next steps: `grep -l "status: in_progress" docs/tasks/*.md`
- **Before any context switch or branch change**

## Updating Task Status

Edit the markdown front matter in real time:

- Mark `in_progress` BEFORE starting work
- Only ONE task `in_progress` at a time
- Mark `completed` IMMEDIATELY after finishing — set the status field and add a
  completion note
- **NEVER leave tasks as `in_progress` when switching context**

## Rules

### 1. No Abandoned Tasks

If you can't complete a task, record it:

```markdown
---
status: blocked
notes: "Blocked on X. Remaining: Y and Z."
---
```

### 2. Context Switches

Before changing branches or starting new work:

- Check all `in_progress` tasks: `grep -l "status: in_progress" docs/tasks/*.md`
- Close them or update with notes
- Tell the user about any incomplete work

### 3. Task Handoff

When a task needs user action:

- Put clear next steps in a "Notes" section of the task document
- Notify the user explicitly

### 4. Dependencies

List task dependencies in the front matter:

```yaml
---
depends_on:
  - docs/tasks/001-setup-auth.md
  - docs/tasks/002-auth-middleware.md
---
```

## Task States

- **open**: not yet started
- **in_progress**: currently working on (ONE at a time)
- **blocked**: waiting on a dependency or human decision
- **completed**: finished successfully

## Task Document Format

```markdown
---
title: "Implement feature X"
status: open
type: task
priority: 2
labels:
  - waiting:human
depends_on: []
created: 2026-01-15
completed: null
---

# Implement feature X

## Description

Brief description of the task.

## Definition of Done

- [ ] Tests written and passing
- [ ] Implementation complete
- [ ] Code review passed

## Notes

Add progress notes here as work progresses.
```

## Workflow Example

```bash
# 1. Check available work
ls docs/tasks/*.md
grep -l "status: open" docs/tasks/*.md

# 2. Review task details
cat docs/tasks/001-implement-feature-x.md

# 3. Claim it — edit the status field to in_progress
# (edit the markdown file's front matter)

# 4. Complete the work

# 5. Mark task complete — update status to completed and add completion note
# (edit the markdown file's front matter)

# 6. Find next task
grep -l "status: open" docs/tasks/*.md

# 7. Commit changes (task documents are plain markdown, synced via git)
git add docs/tasks/
git commit -m "docs: update task status"
```

## Creating New Tasks

Create a markdown file in `docs/tasks/` using the format above.

## Integration with Other Workflows

- Before creating PRs: ensure all related tasks are `completed`
- Before context switches: review and update all `in_progress` items
- During long tasks: periodically update progress notes
- After completing features: close all related task documents
- At session end: commit any task document changes
