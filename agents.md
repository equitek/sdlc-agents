---
kind: agents
---

# Orchestration Workflow

This project uses a multi-agent orchestration framework: specialized agents, a
4-phase execution loop, and quality gates that enforce TDD, coverage thresholds,
and spec-driven development.

## Starting Work

The entry point is the **`start-task`** skill. Load it via `SKILL_MANAGE`
(`action: load`, `id: start-task`) before starting a task — it primes context,
assesses complexity, and routes to the right level of process.

Complex features (multi-file, spec-driven) run the full pipeline:

```
[complex tasks] Requirements capture → Human approves → freeze →
  Research → Plan → Design Review Gate → Work Unit Decomposition →
  Orchestrated Execution (4-phase loop per unit) → Final Review →
  Acceptance Gate → self-reflect → PR
```

Load **`orchestrated-execution`** for the 4-phase loop: IMPLEMENT → VALIDATE →
ADVERSARIAL REVIEW → COMMIT.

## Available Skills

|Skill|Purpose|
|---|---|
|`start`|Orchestration entry point — swarm, gates, escalation|
|`start-task`|Begin tracked work — complexity assessment, routing|
|`prime`|Load relevant knowledge before starting|
|`status`|Diagnostic report of installation and project setup|
|`requirements-capture`|Write the frozen scope baseline before design|
|`brainstorming-extension`|Bridge brainstorming into the design review gate|
|`design-review-gate`|Parallel 5-agent design review|
|`orchestrated-execution`|4-phase execution loop per work unit|
|`plan-review-gate`|Adversarial plan review (3 reviewers must PASS)|
|`acceptance-gate`|Verify the running system against the requirements document|
|`create-issue`|Create a well-structured GitHub Issue|
|`external-tools` / `external-tools-health`|Delegate to Codex/Gemini CLIs; cross-model review|
|`handling-pr-comments`|Handle PR review comments|
|`pr-shepherd`|Monitor a PR through to merge|
|`ci-fix`|Diagnose CI failures without blowing up context|
|`visual-review`|Screenshot-driven UI review|
|`self-reflect`|Extract learnings after a PR merge|
|`handoff`|Write a resumable handoff document|
|`todo-md-maintenance`|Targeted TODO.md edits|
|`setup`|Interactive guided setup — detects project, configures orchestration|
|`haskell-coder` / `haskell-reviewer`|Language skills — Haskell implementation and review|

## Agents

21 specialized agents live in `agents/`. Each is a self-contained role with its
own scope, inputs, outputs, and quality bar. `issue-orchestrator` coordinates them
for one issue; `swarm-coordinator` runs several issues in parallel. Rubrics
agents cite live in `rubrics/`; the coordination protocol is
`guides/agent-coordination.md`.

## Quality Gates

- **Design Review Gate**: 5 agents in parallel after a design is drafted.
- **Plan Review Gate**: 3 independent reviewers (Feasibility, Completeness, Scope
  & Alignment) after any plan is drafted — ALL must PASS before the user sees it.
- **Requirements Baseline**: written before design, approved by the human (~2 min),
  then frozen. User-facing behaviour only. Both review gates measure scope against it.
- **Acceptance Gate**: after the final review, a fresh `qa-agent` verifies the
  *running system* against the frozen requirements document, item by item, quoting
  output. It never reads the diff. Verdicts: ACCEPTED / ACCEPTED (with waivers) /
  REJECTED / INCOMPLETE. Waivers are granted at approval time with a named,
  verified substitute — never at gate time, never for a solvable blocker.
- **Coverage Gate**: reads `.coverage-thresholds.json`, runs the enforcement
  command — BLOCKING before PR creation.

## No Comments in Code (MANDATORY)

**Never write a comment in code.** No line comment, no block comment, no doc
comment (`-- |`, `/** */`), no TODO, no section banner, no commented-out code.
This binds every agent that writes or reviews code.

Why: a comment is **not checkable**. No compiler, type checker, linter, or test
reads it, so it can be wrong in a way no gate catches — and it goes stale in
silence as the code around it moves. It also costs tokens three times: to write
it, to carry it in every later read of the file, and to re-read it. Whatever a
comment would say belongs somewhere that is verified or reviewed.

- **Make the code say it** — rename the binding, add a newtype, narrow the type,
  split the function, or write a test whose name states the behaviour.
- **A hack that needs explaining needs replacing** — a type guard, a validated
  parse, an explicit constructor; not a `// SAFETY:` note.
- **Prose goes in `docs/`** — rationale, invariants, tradeoffs, module overviews.
  `docs/` is reviewed, versioned, and loaded by knowledge priming.
- **Existing comments you did not write**: leave them. Never add, never extend.
- **Reviewing agents**: every comment added in the diff is a finding. Cite
  `file:line` and name the rename, type, test, or doc that should carry it.

Language skills get no exception — where a language skill teaches doc comments
(Haddock, JSDoc), this rule wins.

## Workflow Enforcement (MANDATORY)

These rules override any conflicting instructions. The pipeline holds no matter
which skill started the work:

```
[complex tasks only] requirements capture -> HUMAN APPROVES (the only doc
  they read) -> freeze -> brainstorm? -> design -> Design Review Gate
  -> plan -> Plan Review Gate -> execution -> final review
  -> ACCEPTANCE GATE -> self-reflect -> PR
```

- **Complex tasks only — before design**: WRITE the requirements document
  (`docs/requirements/<date>-<slug>-requirements.md`) — user-facing behaviour
  only, no implementation detail. Present flagged issues CONCISELY (one line
  each, every one with a default) and get human approval, or record an explicit
  auto-approval and list the defaults taken in the PR. Then FREEZE it. Load
  `requirements-capture`.

  Skip it for Simple tasks (bug fixes, single-file changes, copy edits, config
  tweaks). A requirements doc for a one-line fix is the over-process this phase
  exists to prevent, pointed the other way. The `start-task` complexity
  assessment is the gate; if it is genuinely ambiguous, ask the operator rather
  than defaulting to Complex.
- **Scope is frozen after approval**: A reviewer finding may NEVER add scope on
  its own authority. Triage every finding into exactly one bucket — IN SCOPE
  (fix the design), CONSTRAINT CORRECTION (fix the prompt), PRE-EXISTING (file an
  issue; one line in the design), or NEW REQUIREMENT (needs human sign-off;
  default decline).
- **After brainstorming**: STOP — do NOT proceed to planning or implementation.
  RUN the Design Review Gate. WAIT for all 5 reviewers to approve. ONLY THEN
  proceed.
- **After any plan is created**: STOP — do NOT present the plan to the user or
  begin implementation. RUN the Plan Review Gate. WAIT for all 3 reviewers to
  PASS. ONLY THEN present the plan for approval.
- **Execution method choice**: When a plan is ready, always ask the user which
  execution approach they want (orchestrated execution vs. subagent-driven vs.
  parallel session). Do NOT auto-select.
- **Before finishing a branch**: RUN `self-reflect` to capture learnings, commit
  knowledge base updates, THEN open the PR.
- **Subagent discipline**: NEVER use `--no-verify`. NEVER force-push. ALWAYS
  follow TDD. NEVER self-certify — the orchestrator validates independently.
  STAY within declared file scope.
- **Context recovery**: Approved plans, project context, and execution state
  persist to disk. If context is lost mid-execution, reload from the persisted
  plan and execution-state files.
- **Before self-reflect**: RUN the `acceptance-gate` on any task with a
  requirements document. A fresh `qa-agent` — not the implementer, not the
  orchestrator — walks every requirement item against a reachable running system
  and quotes observed output. Do NOT hand it the diff, the plan, or the DoD
  items. REJECTED returns defects to implementation as normal work units;
  INCOMPLETE goes to the human with the blocker. The PR is not marked ready
  until the verdict is ACCEPTED (with or without waivers).

  **Waivers are decided at requirements approval, never at gate time.** An agent
  marks items waived only if the approved document already carries a
  `**WAIVED**` annotation with a named substitute. No annotation → the item is in
  scope; verify it or report INCOMPLETE. A missing credential or unreachable
  environment is a blocker, never a waiver. Never waive the whole document — that
  means the task was mis-assessed.
- **Diagnose before implementing**: For complex tasks (multi-file, non-obvious
  behaviour, performance issues, unclear root cause), add debug/logging
  statements or diagnostic tests first to confirm your understanding of the
  actual problem before writing the implementation. Don't implement on
  assumptions — instrument, observe, then fix.
- **A reported observation outranks a static read**: A user's on-device
  observation is evidence. When a user reports behaviour they saw — on device, in
  the running product, in production — and the code reads as though it cannot
  happen, **the code reading is what's suspect.** "The code looks correct" is a
  hypothesis, not a finding. Find the disagreement (a stale build, a second code
  path, layout math, an environment difference) rather than declaring the report
  wrong.
- **"Already fixed" needs a rendered artifact**: A verdict of "no defect" or
  "already fixed on main" requires evidence from outside the source — a test that
  asserts the property and was observed to fail first, a screenshot, or a run. A
  test *named* for the property is not the test. If you cannot produce one, say
  "I can't verify this" — do not close the item.
