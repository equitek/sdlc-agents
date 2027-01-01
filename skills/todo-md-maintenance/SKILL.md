---
name: todo-md-maintenance
description: Targeted TODO.md edits from any conversation — add items, update status, check state. For full sync use the todo-manager agent.
---

# TODO.md Maintenance (Injectable)

## Overview

A **lightweight skill** any agent can load mid-conversation for targeted edits to a project's TODO.md: add an item from current context, update an item's status, read current state. No GitHub sync, no issue reconciliation.

For full maintenance (sync all issues, reconcile phases, restructure sections), start the **todo-manager agent** instead.

## When to Use

- Something comes up mid-conversation that needs tracking → `todo-add`
- You finished a task and want to mark it done → `todo-update`
- You need to check the list before starting work → `todo-check`

## When NOT to Use

Start the todo-manager agent instead:

- Syncing TODO.md with all GitHub issues
- Restructuring sections or reconciling phase status
- Standup reports

## TODO.md Format Reference

```markdown
# [Project Name] — TODO

## Status: [current phase or milestone]

## Roadmap
- [x] **Phase N** — [name]
- [~] **Phase N** — [name] ([link to plan])
- [ ] **Phase N** — [name]

## Active Work
- [~] [Item being implemented] — [link to plan/issue]
- [ ] [Item ready to implement]

## Known Issues
### Critical
- #[NN] [Title] ([labels])
### High
- #[NN] [Title] ([labels])
### Help Wanted
- #[NN] [Title] ([labels])

## Backlog
- [ ] #[NN] [Title]

## Done
- [x] [Phase/feature name] — [brief note, PR ref]

<!-- Last updated: YYYY-MM-DD by [agent name] -->
```

**Checkbox semantics:** `- [ ]` not started · `- [~]` in progress · `- [x]` done

## Operations

### todo-check: Read current state

Read the project's TODO.md to see what's on the list. No changes.

```bash
cat TODO.md
```

If no TODO.md exists, report that to the user and offer to create one (or suggest starting the todo-manager agent).

### todo-add: Add a single item

Add one item from current conversation context — a decision made, a problem found, a feature discussed.

**Steps:**
1. Read the current TODO.md
2. Pick the section:
   - **Active Work** — being implemented now or ready to start (has or is about to get a plan)
   - **Known Issues** — a GitHub issue exists (`#NN` reference); use priority subsections
   - **Backlog** — no issue, no plan, just "we should do this someday"
3. Write the item in the existing format style
4. Update the timestamp comment
5. Commit if in a git repo: `git add TODO.md && git commit -m "docs: add [short description] to TODO.md"`

**Item format:**
- With GitHub issue: `- [ ] #NN [Title] ([labels])`
- With plan link: `- [ ] [Title] — [link to plan]`
- No issue or plan: `- [ ] [Title]`

**Rules:**
- Add to the END of the target section (preserve existing order)
- Match the existing formatting exactly
- One item per invocation — don't batch-add
- If the item already exists (same issue number or very similar title), don't duplicate. Tell the user.

### todo-update: Update an item's status

**Steps:**
1. Read the current TODO.md
2. Find the item (by issue number, or matching text)
3. Update the checkbox:
   - Not started → In progress: `[ ]` → `[~]`
   - In progress → Done: `[~]` → `[x]` (and move to Done section)
   - Not started → Done: `[ ]` → `[x]` (and move to Done section)
4. If moving to Done: add brief note with PR ref or date if available
5. Update the timestamp comment
6. Commit: `git add TODO.md && git commit -m "docs: update [item] status in TODO.md"`

**Moving to Done:** move the item from its current section (Active Work, Known Issues, Backlog) to the top of Done (most recent first). Include a brief note if a PR or issue closure is associated.

## Pitfalls

### Don't restructure
Targeted edits only. Don't reorganize sections, change the format, or rewrite the file — start the todo-manager agent if structure needs changing.

### Don't duplicate
Before adding, scan for the same issue number or a very similar title. If found, tell the user it's already there.

### Timestamp discipline
Always update the `<!-- Last updated -->` comment — it is how the todo-manager agent knows when the last targeted edit happened vs when a full sync is needed.

### Don't touch items you don't understand
If you can't find the item by issue number or clear text match, ask the user rather than guessing.

## Related

- **todo-manager agent** (`.agents/agents/todo-manager/agent.md`) — full TODO.md maintenance: sync with GitHub, reconcile all issues, restructure sections, standup reports. Start as a fresh session.
- **ceo-agent-github-loop** — autonomous development loop using GitHub Issues as the work queue. TODO.md can coexist as the navigation layer.
