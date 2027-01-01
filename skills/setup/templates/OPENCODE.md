# Project Instructions

This project uses the multi-agent orchestration framework for OpenCode:
specialized agents, commands, and quality gates that enforce TDD, coverage
thresholds, and spec-driven development.

## How to Work in This Project

### Starting work

Prime context with relevant knowledge, then begin tracked work:

```text
/prime
/start-task <task-description>
```

This primes the agent with relevant knowledge, guides scoping, and picks the
right level of process.

### Design review (limited in this POC)

After writing a design document, request a review:

```text
/review-design
```

> **POC limitation:** the full parallel review gate uses 5 specialist reviewers
> (PM, Architect, Designer, Security, CTO). In this POC only `@architect-agent`
> is registered, so `/review-design` runs a single architecture-focused review,
> not the full 5-agent gate. The rest arrive in follow-up PRs.

### Available Commands

|Command|Purpose|
|---|---|
|`/prime`|Load relevant knowledge from the knowledge base|
|`/start-task`|Begin tracked work with complexity assessment|
|`/review-design`|Architecture-focused design review (single `@architect-agent` in this POC, not the full 5-agent gate)|

### Available Agents

|Agent|Purpose|
|---|---|
|`@issue-orchestrator`|Main coordinator per issue — spawns sub-agents, runs the 4-phase execution loop|
|`@architect-agent`|Reviews technical architecture and creates implementation plans|

## No Comments in Code (MANDATORY -- NO EXCEPTIONS)

**Never write a comment in code** -- no line comment, block comment, doc comment,
TODO, section banner, or commented-out code. A comment is not checkable by any
compiler, linter, or test, and goes stale silently. Make the code say it (rename,
newtype, narrower type, smaller function) or write a test that states the
behaviour; prose goes in `docs/`.

## POC Scope

An initial POC integration: 3 of 13 commands and 2 of 19 agents registered.
Remaining commands and agents arrive incrementally in follow-up PRs.

## Current Limitations

- task tracking via `.opencode/plugins` is not yet implemented
- session hooks (compacting, session events) are not configured
- skills discovery is not wired
- the full agent roster (17 remaining) is not registered
