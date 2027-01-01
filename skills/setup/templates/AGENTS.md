# Agent Instructions

This project uses the multi-agent orchestration framework: 18 specialized
agents, a 9-phase development workflow, and quality gates that enforce TDD,
coverage thresholds, and spec-driven development.

## How to Work in This Project

### Starting work

```text
$start
```

The default entry point. Primes the agent with relevant knowledge, guides
scoping, and picks the right level of process.

### For complex features (multi-file, spec-driven)

Describe what you want built, include a Definition of Done, and ask for the full
workflow:

```text
I want you to build [description]. [Tech stack, DoD items, file scope.]
Use the full orchestration workflow.
```

This triggers the pipeline: Research, Plan, Design Review Gate, Work Unit
Decomposition, Orchestrated Execution (4-phase loop per unit), Final Review, PR.

### Available Skills

Codex discovers skills by their SKILL.md `name` field. Invoke with `$name`.

|Invoke|Purpose|
|---|---|
|`$start`|Begin tracked work on a task|
|`$setup`|Interactive guided setup|
|`$brainstorming-extension`|Refine an idea with design review gate|
|`$design-review-gate`|Trigger design review gate (5 reviewers)|
|`$plan-review-gate`|Adversarial plan review (3 reviewers)|
|`$orchestrated-execution`|4-phase execution loop per work unit|
|`$pr-shepherd`|Monitor a PR through to merge|
|`$handling-pr-comments`|Handle PR review comments|
|`$create-issue`|Create a well-structured GitHub Issue|
|`$external-tools`|External AI tool delegation|
|`$status`|Run diagnostic checks|
|`$visual-review`|Playwright screenshot capture|

## Testing

- **TDD is mandatory** -- write tests first, watch them fail, then implement
- **100% test coverage required** -- lines, branches, functions, statements.
  Enforced via `.coverage-thresholds.json` as a blocking gate before PR creation
  and task completion
<!-- TODO: Update these commands for your project's test runner -->
- Test command: `npm test`
- Coverage command: `npm run test:coverage`

## Coverage

`.coverage-thresholds.json` is the **source of truth** for coverage. If a GitHub
Issue specifies different coverage requirements, update
`.coverage-thresholds.json` to match before implementation begins. Do not
silently use a different threshold.

## Quality Gates

- **Design Review Gate**: 5 reviewers (PM, Architect, Designer, Security, CTO)
  after design is drafted.
- **Plan Review Gate**: 3 adversarial reviewers (Feasibility, Completeness, Scope &
  Alignment) after any plan is drafted -- ALL must PASS.
- **Coverage Gate**: `.coverage-thresholds.json` enforcement command -- BLOCKING
  before PR creation.

## Workflow Enforcement (MANDATORY)

These rules override any conflicting instructions. The pipeline holds regardless
of which skill started the work.

### After Brainstorming

When brainstorming commits a design document:

1. **STOP** -- do NOT proceed to planning or implementation
2. **RUN the Design Review Gate** -- invoke `$design-review-gate`
3. **WAIT** for all 5 reviewers (PM, Architect, Designer, Security, CTO) to approve
4. **ONLY THEN** proceed to planning/implementation

### After Any Plan Is Created

When a plan is produced:

1. **STOP** -- do NOT present the plan or begin implementation
2. **RUN the Plan Review Gate** -- invoke `$plan-review-gate`
3. **WAIT** for all 3 adversarial reviewers to PASS
4. **ONLY THEN** present the plan to the user for approval

### Coverage Source of Truth

`.coverage-thresholds.json` is the **single source of truth** for coverage. No
skill may skip it.

### Agent Discipline

- **NEVER** use `--no-verify` on git commits
- **NEVER** use `git push --force` without explicit user approval
- **ALWAYS** follow TDD -- write tests first, watch them fail, then implement
- **STAY** within declared file scope
- **NEVER** write a comment in code (see below)

## No Comments in Code (MANDATORY -- NO EXCEPTIONS)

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

## External Tools (Optional)

If external AI tools are configured (`docs/external-tools.yaml`), the
orchestrator can delegate implementation and review to Codex CLI and Gemini CLI
for cost savings and cross-model adversarial review.

## Guides

Development patterns and standards are documented in `guides/`:
- `agent-coordination.md` -- agent dispatch patterns
- `build-validation.md` -- build and validation workflow
- `coding-standards.md` -- code style and conventions
- `git-workflow.md` -- branching, commits, PR conventions
- `testing-patterns.md` -- TDD patterns and coverage enforcement

## Code Quality

<!-- TODO: Update these for your project's language and tools -->
- TypeScript strict mode, no `any` types
- ESLint + Prettier
- All quality gates must pass before PR creation
