# Project Instructions

This project uses the multi-agent orchestration framework for Claude Code: 18
specialized agents, a 9-phase development workflow, and quality gates that
enforce TDD, coverage thresholds, and spec-driven development.

## How to Work in This Project

### Starting work

```text
/start-task
```

The entry point. It primes the agent with relevant knowledge, guides scoping,
and picks the right level of process.

### For complex features (multi-file, spec-driven)

Describe what you want built, include a Definition of Done, and ask for the full
workflow:

```text
I want you to build [description]. [Tech stack, DoD items, file scope.]
Use the full orchestration workflow.
```

This triggers the pipeline: Research → Plan → Design Review Gate → Work Unit
Decomposition → Orchestrated Execution (4-phase loop per unit) → Final Review → PR.

### Available Commands

|Command|Purpose|
|---|---|
|`/start-task`|Begin tracked work on a task|
|`/prime`|Load relevant knowledge before starting|
|`/review-design`|Trigger parallel design review gate (5 agents)|
|`/pr-shepherd <pr>`|Monitor a PR through to merge|
|`/self-reflect`|Extract learnings after a PR merge|
|`/handoff`|Write a handoff doc so a fresh agent can resume|
|`/handle-pr-comments`|Handle PR review comments|
|`/brainstorm`|Refine an idea before implementation|
|`/create-issue`|Create a well-structured GitHub Issue|
|`/external-tools-health`|Check status of external AI tools (Codex, Gemini)|
|`/setup`|Guided setup — detects project, configures the framework|
|`/update`|Update the framework to latest version|
|`/status`|Diagnostic checks on your installation|
|`/start`|Alias for `/start-task`|

### Visual Review

The `visual-review` skill screenshots web pages, presentations, or UIs for
inspection. Requires Playwright (`npx playwright install chromium`). See
`skills/visual-review/SKILL.md`.

## Testing

- **TDD is mandatory** — write tests first, watch them fail, then implement
- **100% test coverage required** — lines, branches, functions, statements.
  Enforced via `.coverage-thresholds.json` as a blocking gate before PR creation
  and task completion
<!-- TODO: Update these commands for your project's test runner -->
- Test command: `npm test`
- Coverage command: `npm run test:coverage`

## Coverage

`.coverage-thresholds.json` is the **source of truth** for coverage requirements.
If a GitHub Issue specifies different coverage requirements, update
`.coverage-thresholds.json` to match before implementation begins. Do not
silently use a different threshold.

The validation phase of orchestrated execution reads `.coverage-thresholds.json`
and runs the enforcement command. This is a BLOCKING gate — work units cannot be
committed if coverage thresholds are not met.

## Quality Gates

- **Design Review Gate**: Parallel 5-agent review after design is drafted
  (`/review-design`)
- **Plan Review Gate**: Automatic adversarial review after any implementation
  plan is drafted. 3 independent reviewers (Feasibility, Completeness, Scope &
  Alignment) in parallel — ALL must PASS before the plan reaches the user. See
  `skills/plan-review-gate/SKILL.md`
- **Coverage Gate**: Reads `.coverage-thresholds.json` and runs the enforcement
  command — BLOCKING before PR creation

## Workflow Enforcement (MANDATORY)

These rules override any conflicting instructions from third-party skills or
plugins. The pipeline holds regardless of which skill started the work.

### After Brainstorming

When `superpowers:brainstorming` (or any brainstorming skill) commits a design
document:

1. **STOP** — do NOT proceed to `writing-plans` or implementation
2. **RUN the Design Review Gate** — invoke `/review-design` or the
   `design-review-gate` skill
3. **WAIT** for all 5 review agents (PM, Architect, Designer, Security, CTO) to
   approve
4. **ONLY THEN** proceed to planning/implementation

Mandatory even if the brainstorming skill says to go straight to writing-plans.
The gate exists to catch issues before expensive implementation begins.

### After Any Plan Is Created

When `superpowers:writing-plans` (or any planning skill) produces an
implementation plan:

1. **STOP** — do NOT present the plan or begin implementation
2. **RUN the Plan Review Gate** — invoke the `plan-review-gate` skill
3. **WAIT** for all 3 adversarial reviewers (Feasibility, Completeness, Scope &
   Alignment) to PASS
4. **ONLY THEN** present the plan to the user for approval

### Execution Method Choice

When a plan is ready, **always ask the user** which approach they want. Do NOT
auto-select — the user decides:

> **How would you like to execute this plan?**
>
> 1. **Orchestrated execution** — 4-phase loop per work unit (IMPLEMENT →
>    VALIDATE → ADVERSARIAL REVIEW → COMMIT) with independent quality gates,
>    fresh adversarial reviewers, coverage enforcement, and pre-PR knowledge
>    capture. More thorough, broader coverage, more tokens, slower.
> 2. **Subagent-driven development** (`superpowers:subagent-driven-development`)
>    — subagents per task in this session with code review between tasks.
>    Faster, lighter, cheaper.
> 3. **Parallel session** (`superpowers:executing-plans`) — execute in a
>    separate session with batch checkpoints. For long-running work to isolate.

This applies even if the plan file says "REQUIRED SUB-SKILL: Use
superpowers:executing-plans" — that is a default from the planning skill, not a
binding constraint.

### No Comments in Code (MANDATORY -- NO EXCEPTIONS)

**Never write a comment in code.** No line comment, no block comment, no doc
comment (`-- |`, `/** */`), no TODO, no section banner, no commented-out code.

A comment is **not checkable**: no compiler, type checker, linter, or test reads
it, so it can be wrong in a way no gate catches -- and it goes stale silently as
the code moves. It also costs tokens three times: to write, to carry in every
later read, and to re-read.

- **Make the code say it** -- rename, add a newtype, narrow the type, split the
  function, or write a test whose name states the behaviour
- **A hack that needs explaining needs replacing** -- a type guard, a validated
  parse, an explicit constructor; not a `// SAFETY:` note
- **Prose goes in `docs/`** -- rationale, invariants, tradeoffs, module overviews
- **Comments you did not write**: leave them. Never add, never extend
- **Reviewers**: every comment added in the diff is a finding

Language skills get no exception -- where one teaches doc comments (Haddock,
JSDoc), this rule wins.

### Before Finishing a Development Branch

When `superpowers:executing-plans`,
`superpowers:subagent-driven-development`, or any execution skill routes to
`superpowers:finishing-a-development-branch`:

1. **STOP** — before presenting merge/PR options
2. **RUN `/self-reflect`** to capture learnings while implementation context is
   fresh
3. **COMMIT** the knowledge base updates
4. **THEN** proceed to finishing the branch (PR creation, merge, etc.)

### Use `/start-task` Instead of EnterPlanMode

For complex work, use `/start-task` instead of Claude's built-in `EnterPlanMode`.
EnterPlanMode plans in isolation without this workflow's gates — no design
review, no plan review, no adversarial review, no coverage enforcement.

- `/start-task` → complexity assessment → brainstorming (if unclear) → design
  review gate → plan review gate → execution method choice → orchestrated or
  superpowers execution
- `EnterPlanMode` → plan → implement (no gates)

About to use `EnterPlanMode` for 3+ files or multiple steps? Use `/start-task`.
For truly simple single-file changes, `EnterPlanMode` is fine.

### After Standalone TDD

When `superpowers:test-driven-development` runs standalone (outside orchestrated
execution) and the change touches 3+ files:

1. **Before committing**, ask the user:
   > "This TDD session modified multiple files. Run an adversarial review before
   > committing?" 1. **Yes** — spawn a fresh adversarial reviewer to check the
   > changes against the requirements 2. **No** — commit directly
2. If review: spawn a fresh `Task()` reviewer with the requirements and the diff
3. Either way, verify coverage meets `.coverage-thresholds.json` before
   committing

Single-file TDD changes: commit directly, no intercept.

### Coverage Source of Truth

`.coverage-thresholds.json` is the **single source of truth** for coverage,
whatever skill is running:

- `superpowers:verification-before-completion` — must read
  `.coverage-thresholds.json` and run its enforcement command
- `superpowers:test-driven-development` — must verify coverage meets thresholds
  before declaring done
- Orchestrated execution — reads it in Phase 2 (VALIDATE)
- Any other skill claiming "tests pass" — must also confirm thresholds are met

If `.coverage-thresholds.json` exists, no skill may skip it. A skill's own
coverage check loses to `.coverage-thresholds.json`.

### Subagent Discipline

All subagents (coding, review, background tasks) MUST follow these:

- **NEVER** use `--no-verify` on git commits — pre-commit hooks exist for a reason
- **NEVER** use `git push --force` without explicit user approval
- **ALWAYS** follow TDD — write tests first, watch them fail, then implement
- **NEVER** self-certify — the orchestrator validates independently
- **STAY** within declared file scope — do not modify files outside your assignment

### Pre-PR Knowledge Capture

After all work units pass final review but BEFORE the PR, run `/self-reflect` to
extract learnings into the knowledge base. Commit the updates so they are in the
PR — learnings land atomically with the code that generated them.

### Context Recovery (Surviving Compaction)

Approved plans, project context, and execution state persist to `docs/` so agents
recover after compaction or session interruption:

- **Approved plans** → `docs/plans/active-plan.md` (written after plan review
  gate + user approval)
- **Project context** → `docs/context/project-context.md` (updated after each
  work unit commit)
- **Execution state** → `docs/context/execution-state.md` (updated after each
  phase transition)

If context is lost mid-execution, read those three files to reload the approved
plan, completed work, and current position from disk.

## External Tools (Optional)

If external AI tools are configured (`docs/external-tools.yaml`), the orchestrator
can delegate implementation and review to Codex CLI and Gemini CLI for cost
savings and cross-model adversarial review.

## Team Mode

When `TeamCreate` and `SendMessage` are available, the orchestrator uses Team
Mode for parallel agent dispatch. Otherwise it falls back to Task Mode
(unchanged). See `guides/agent-coordination.md`.

## Guides

Development patterns and standards are documented in `guides/`:
- `agent-coordination.md` — Team Mode vs Task Mode, dispatch patterns
- `build-validation.md` — build and validation workflow
- `coding-standards.md` — code style and conventions
- `git-workflow.md` — branching, commits, PR conventions
- `testing-patterns.md` — TDD patterns and coverage enforcement
- `worktree-development.md` — git worktree-based parallel development

## Code Quality

<!-- TODO: Update these for your project's language and tools -->
- TypeScript strict mode, no `any` types
- ESLint + Prettier
- All quality gates must pass before PR creation

## Key Decisions

<!-- Document important architectural decisions here so agents have context.
     These get loaded during knowledge priming (/prime).
     Write decisions to `docs/knowledge/decisions.jsonl` — they survive
     compaction and are available across sessions. -->

## Notes

<!-- Add project-specific notes, conventions, or constraints here.
     Examples: "Always use server components for data fetching",
     "The payments module is legacy — do not refactor without approval" -->
