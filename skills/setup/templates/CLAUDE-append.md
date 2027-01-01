
## Multi-Agent Orchestration Framework

This project uses the multi-agent orchestration framework with Claude Code: 18
specialized agents, a 9-phase development workflow, and quality gates enforcing
TDD, coverage thresholds, and spec-driven development.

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
|`/review-design`|Trigger parallel design review gate (5 agents)|
|`/pr-shepherd <pr>`|Monitor a PR through to merge|
|`/self-reflect`|Extract learnings after a PR merge|
|`/handoff`|Write a handoff doc so a fresh agent can resume|
|`/handle-pr-comments`|Handle PR review comments|
|`/brainstorm`|Refine an idea before implementation|
|`/create-issue`|Create a well-structured GitHub Issue|

### Quality Gates

- **Design Review Gate** -- 5 agents (PM, Architect, Designer, Security, CTO)
  after design is drafted (`/review-design`)
- **Plan Review Gate** -- 3 adversarial reviewers (Feasibility, Completeness,
  Scope & Alignment) -- ALL must PASS before presenting the plan. See
  `skills/plan-review-gate/SKILL.md`
- **Coverage Gate** -- `.coverage-thresholds.json` enforcement command. BLOCKING
  before PR creation

### Team Mode

When `TeamCreate` and `SendMessage` are available, the orchestrator uses Team
Mode for parallel dispatch. Otherwise it falls back to Task Mode (unchanged).
See `guides/agent-coordination.md`.

### Guides

Development patterns and standards are documented in `guides/` -- agent
coordination, build validation, coding standards, git workflow, testing
patterns, worktree development.

### Testing & Quality

- **TDD is mandatory** -- write tests first, watch them fail, then implement
- **100% test coverage required** -- enforced via `.coverage-thresholds.json` as a
  blocking gate before PR creation and task completion
- **Coverage source of truth** -- `.coverage-thresholds.json`; update it if your
  spec requires different values. The orchestrator reads it during validation --
  BLOCKING.

### Workflow Enforcement (MANDATORY)

These rules override any conflicting instructions from third-party skills:

- **After brainstorming** -> MUST run Design Review Gate (5 agents) before
  writing-plans or implementation
- **After any plan is created** -> MUST run Plan Review Gate (3 adversarial
  reviewers) before presenting to the user
- **Execution method choice** -> ALWAYS ask the user whether to use orchestrated
  execution (more thorough, more tokens) or superpowers execution skills (faster,
  lighter). Never auto-select.
- **Before finishing a branch** -> MUST run `/self-reflect` and commit knowledge
  base updates before PR creation
- **Complex tasks** -> use `/start-task` instead of `EnterPlanMode` for tasks
  touching 3+ files; EnterPlanMode bypasses all quality gates
- **Standalone TDD on 3+ files** -> ask the user if they want adversarial review
  before committing
- **Coverage** -> `.coverage-thresholds.json` is the single source of truth. All
  skills must check it, including `verification-before-completion`.
- **Subagents** -> NEVER use `--no-verify`, ALWAYS follow TDD, NEVER
  self-certify, STAY within file scope
- **No comments in code** -> never write a line, block, or doc comment, TODO, or
  section banner. A comment is not checkable by any gate and goes stale silently.
  Rename, narrow the type, split the function, or write a test that states the
  behaviour; prose goes in `docs/`. Reviewers flag every comment added in a diff.
- **Context recovery** -> approved plans and execution state persist to `docs/`.
  After compaction run `read docs/plans/active-plan.md and docs/context/execution-state.md to reload state`.
