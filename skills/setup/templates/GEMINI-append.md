
## Multi-Agent Orchestration Framework

This project uses the multi-agent orchestration framework: 18 specialized agents,
a 9-phase development workflow, and quality gates enforcing TDD, coverage
thresholds, and spec-driven development.

### Workflow

- **Most tasks**: `/start-task` -- primes context, guides scoping, picks the
  right level of process
- **Complex features** (multi-file, spec-driven): describe what you want built
  with a Definition of Done, then say `Use the full orchestration workflow.`

### Available Commands

|Command|Purpose|
|---|---|
|`/start-task`|Begin tracked work on a task|
|`/prime`|Load relevant knowledge before starting|
|`/review-design`|Trigger design review gate (5 reviewers)|
|`/pr-shepherd`|Monitor a PR through to merge|
|`/self-reflect`|Extract learnings after a PR merge|
|`/handle-pr-comments`|Handle PR review comments|
|`/brainstorm`|Refine an idea before implementation|
|`/create-issue`|Create a well-structured GitHub Issue|
|`/plan-review-gate`|Adversarial plan review (3 reviewers)|

### Quality Gates

- **Design Review Gate** -- 5 reviewers (PM, Architect, Designer, Security, CTO)
  after design is drafted (`/review-design`)
- **Plan Review Gate** -- 3 adversarial reviewers (Feasibility, Completeness,
  Scope & Alignment) -- ALL must PASS
- **Coverage Gate** -- `.coverage-thresholds.json` enforcement command. BLOCKING
  before PR creation

### Testing & Quality

- **TDD is mandatory** -- write tests first, watch them fail, then implement
- **100% test coverage required** -- enforced via `.coverage-thresholds.json`
- **Coverage source of truth** -- `.coverage-thresholds.json`; the orchestrator
  reads it during validation

### Workflow Enforcement (MANDATORY)

- **After brainstorming** -> MUST run Design Review Gate before planning or
  implementation
- **After any plan is created** -> MUST run Plan Review Gate before presenting to
  the user
- **Before finishing a branch** -> MUST run `/self-reflect` and commit knowledge
  base updates before PR creation
- **Coverage** -> `.coverage-thresholds.json` is the single source of truth. All
  skills must check it.
- **Subagents** -> NEVER use `--no-verify`, NEVER `git push --force` without
  approval, NEVER self-certify, ALWAYS follow TDD, STAY within file scope
- **No comments in code** -> never write a line, block, or doc comment, TODO, or
  section banner. A comment is not checkable by any gate and goes stale silently.
  Rename, narrow the type, split the function, or write a test that states the
  behaviour; prose goes in `docs/`. Reviewers flag every comment added in a diff.
