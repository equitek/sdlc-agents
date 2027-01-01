---
name: prime
description: Load relevant knowledge from docs/ into context before starting work.
---

# Context Prime

**CRITICAL**: do this at the START of any investigation, planning, or implementation work.

## When to Use

- Starting work on a GitHub Issue
- Beginning investigation/research
- Before writing a plan
- Before implementing changes
- Switching to a new area of the codebase

## How It Works

Read the files in `docs/knowledge/` to load established patterns and rules, known gotchas, architectural choices, and lessons already learned.

## Usage

### Quick Prime (Most Common)

Read all facts for general context:

```bash
cat docs/knowledge/*.jsonl | jq -r '.fact'
```

### Prime for a Specific Topic

Search by keyword:

```bash
cat docs/knowledge/*.jsonl | jq -r 'select(.fact | test("authentication"; "i")) | .fact'
```

### Prime for Specific Files

Match the file patterns you're working on:

```bash
cat docs/knowledge/*.jsonl | jq -r 'select(.fact | test("src/lib/services"; "i")) | .fact'
```

## What Gets Loaded

### 1. MUST FOLLOW (Critical Rules)

Non-negotiable NEVER/ALWAYS/MUST rules:

- "NEVER use `as any` type casting"
- "ALWAYS use centralized AI config"
- Security-critical patterns

### 2. GOTCHAS (Common Pitfalls)

- "Truthy check fails for explicit zero values - use !== undefined"
- API behavior quirks

### 3. PATTERNS (Best Practices)

- "Use mock factories from test utilities"
- "Services should follow TDD (Red-Green-Refactor)"

### 4. DECISIONS (Architectural Choices)

Team/architectural decisions:

- "State management uses Zustand + TanStack Query"
- "AI providers implement Strategy Pattern"

### 5. API BEHAVIORS

- "Prisma findMany returns [] not null"

## Integration Points

### In Planning Phase

```bash
cat docs/knowledge/*.jsonl | jq -r 'select(.fact | test("<task-keywords>"; "i")) | .fact'
```

### In Implementation Phase

Before writing code, check patterns and gotchas for the files you'll touch:

```bash
cat docs/knowledge/gotchas.jsonl | jq -r '.fact'
cat docs/knowledge/patterns.jsonl | jq -r '.fact'
```

### In Review Phase

Before reviewing code, check established patterns:

```bash
cat docs/knowledge/patterns.jsonl | jq -r '.fact'
cat docs/knowledge/anti-patterns.jsonl | jq -r '.fact'
```

## Context Recovery

When resuming after context compaction or in a new session, check for active execution state.

### What Gets Loaded

1. **Active Plan** — `docs/plans/active-plan.md` if it exists with `status: in-progress`
2. **Project Context** — `docs/context/project-context.md` (completed work units, established patterns, tooling)
3. **Execution State** — `docs/context/execution-state.md` (current work unit, phase, retry count)
4. **Knowledge Base** — the usual MUST FOLLOW, GOTCHAS, PATTERNS, DECISIONS facts

### Recovery Flow

```bash
# 1. Check for active execution
if [ -f docs/plans/active-plan.md ]; then
  grep -q 'status: in-progress' docs/plans/active-plan.md && echo "ACTIVE PLAN FOUND"
fi

# 2. Load all context files
cat docs/plans/active-plan.md           # The approved plan
cat docs/context/project-context.md     # Completed work, patterns
cat docs/context/execution-state.md     # Where we left off

# 3. Load relevant knowledge base facts
cat docs/knowledge/*.jsonl | jq -r '.fact'
```

### When Recovery Triggers Automatically

- Orchestrated execution starts, finds `docs/plans/active-plan.md` with `status: in-progress`, and has no plan in its current context
- A new session begins and active execution state is detected
- After context compaction, when the agent recognizes it has lost plan/execution context

## Verification

After priming you should be able to answer what rules you MUST follow, which gotchas to watch, which patterns to apply, which architectural decisions constrain your options, and (in recovery mode) where execution stopped and what comes next.
