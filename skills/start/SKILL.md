---
name: start
description: "Use when starting work on any task, or when the user wants to begin tracked development work."
auto_activate: true
triggers:
  - "work on issue"
  - "start issue"
  - "start task"
  - "use the orchestration workflow"
  - "@<project> start"
  - "agent-ready label"
---

# Multi-Agent Orchestration Skill

Coordinates a swarm of specialized AI agents to handle GitHub Issues autonomously, from creation to merged PR.

## Quick Start

### Start Work on a GitHub Issue

```bash
# User triggers via any of:
@<project> start #123
start task 123
/start-task 123
```

### Check Task Status

```bash
gh issue list --assignee @me --state open  # issues ready to work
gh issue list --state open                 # all open issues
git log --oneline -10                      # recent commits
make check                                 # the project's full gate
```

## Agent Roster

|Agent|Role|Spawned When|
|---|---|---|
|**Issue Orchestrator**|Main coordinator per Issue|Issue gets `agent-ready` label|
|**Researcher Agent**|Codebase exploration|Orchestrator creates research task|
|**Architect Agent**|Implementation planning|Research complete|
|**Product Manager Agent**|Use case & user benefit review|Design review gate (parallel)|
|**Designer Agent**|Visual design, UX/API review|Design review gate (parallel)|
|**Security Design Agent**|Security threat modeling|Design review gate (parallel)|
|**CTO Agent**|TDD readiness & plan review|Design review gate (parallel)|
|**Coder Agent**|TDD implementation|Design review gate approved|
|**Code Review Agent**|Internal code review|Implementation complete|
|**Security Auditor**|Security review (code)|Implementation complete|
|**QA Agent**|Acceptance testing vs. requirements|Final review passes (pre-PR); deploy completes (post-deploy)|
|**Release Engineer Agent**|Safe delivery from merge through production|QA approves PR, PR reaches merge readiness|
|**PR Shepherd**|PR lifecycle management|PR created|

Agent definitions: `agents/`.

## Requirements Capture (Complex Tasks Only)

Before any design work on a Complex task, write the **operator's review surface** — the complete user-facing behaviour of the feature, nothing else:

- **[1] CAPTURE** → `docs/requirements/<date>-<slug>-requirements.md`
- **[2] HUMAN APPROVAL** — the ONLY document the human must read (~2 min); waivers for unobservable items are proposed and granted HERE
- **[3] FREEZE** — record approval in the doc header
- then design phase (agents only) → plan phase (agents only) → execution

The filter is one question: *would the operator notice, or care, if this were wrong?* If no, it is design detail or someone else's bug — it does not belong here.

A design doc reviewed by agents grows without bound: as the only statement of intent, every reviewer finding becomes a "requirement" and nothing can be ruled out of scope. A baseline frozen against the *user*, not the design, makes "is this finding in scope?" mechanical.

Load the `requirements-capture` skill. Skip for Simple tasks — bug fixes, single-file changes, copy edits, config tweaks.

## Design Review Gate

Complex features created via brainstorming pass an automatic **Design Review Gate** before implementation:

Design document created → spawn in PARALLEL, ALL FIVE must approve:

- Product Manager Agent (use case, benefit)
- Architect Agent (technical architecture)
- Designer Agent (visual design, UX/API)
- Security Design Agent (threat modeling)
- CTO Agent (TDD readiness)

Any NEEDS_REVISION → iterate design (max 3x). ALL APPROVED → create task document → begin implementation.

### Triggering the Design Review Gate

Triggered automatically when:

- `superpowers:brainstorming` completes and commits a design doc
- User runs `/review-design <path-to-design.md>`

### Review Criteria by Agent

|Agent|Focus Areas|
|---|---|
|Product Manager|Use case clarity, user benefits, scope, success metrics|
|Architect|Service architecture, dependencies, patterns, integration|
|Designer|Visual design, API design, UX flows, developer experience, consistency|
|Security Design|Threat modeling, auth/authz, data protection, OWASP Top 10|
|CTO|TDD readiness, codebase alignment, completeness, risks|

### Iteration Protocol

- **Max 3 iterations** before human escalation
- Each iteration: revise design → re-run all reviewers
- Escalation options: Override / Defer / Cancel

Every reviewer receives the requirements document as **fixed premises**. A finding that contradicts a stated constraint or an out-of-scope item is a **CONSTRAINT CORRECTION** (fix the prompt, not the design); one that would change user-facing behaviour is a **NEW REQUIREMENT** requiring human sign-off, defaulted to decline. The orchestrator assigns the bucket; no reviewer adds scope on its own authority.

See `design-review-gate`.

## Team Mode Coordination

Multiple concurrent Claude Code sessions on one repository (e.g., parallel worktrees) put the orchestrator automatically into **Team Mode**: agents behave as persistent teammates, retaining context across sessions and messaging each other directly.

Message routing, context sharing, conflict resolution: `guides/agent-coordination.md`.

## Plan Review Gate

After the Architect creates an implementation plan and before the Design Review Gate, the plan passes through the **Plan Review Gate**. Three adversarial reviewers validate it independently:

|Reviewer|Focus|
|---|---|
|**Feasibility**|Technical viability, dependency risks, resource constraints|
|**Completeness**|Missing work units, untested edge cases, gaps in Definition of Done|
|**Scope & Alignment**|Plan stays within issue scope, aligns with codebase conventions|

All 3 must APPROVE before the plan proceeds. See `plan-review-gate`.

## Orchestrated Execution

After design review approval, implementation follows the **4-phase execution loop** per work unit.

### Core Principle

**Trust nothing. Verify everything. Review adversarially.**

### Plan Validation (Pre-Flight)

Before submitting to the Design Review Gate, the orchestrator runs a pre-flight checklist over architecture, dependency graph, API contracts, security, UI/UX, and external dependencies — catching structural issues (missing service layer, wrong dependency graph, oversized WUs) before spending agent cycles on review.

### The 4-Phase Loop

For each work unit (discrete, spec-driven change with DoD items):

1. **IMPLEMENT** — Coding subagent executes against the spec using TDD, with the Project Context Document
2. **VALIDATE** — Orchestrator independently runs quality gates (tsc, eslint, vitest, coverage enforcement from `.coverage-thresholds.json`). **Never trust subagent self-reports.** Quality gates are **blocking state transitions**, not advisory.
3. **ADVERSARIAL REVIEW** — Fresh review subagent checks against spec contract. Binary PASS/FAIL with file:line evidence. Uses `adversarial-review-rubric.md`. With external tools configured, cross-model review means the writer is always reviewed by a different AI model (see External AI Tools).
4. **COMMIT** — Only after adversarial PASS. Updates `SERVICE-INVENTORY.md` and Project Context Document.

On FAIL: fix → re-validate → spawn **fresh** reviewer (max 3 retries → escalate to human). There is NO path from FAIL to COMMIT without passing through the retry loop.

### When to Use Orchestrated Execution

- The task has a **written spec** with enumerable Definition of Done items
- The implementation involves **multiple work units** (3+ logical changes)
- You need **independent verification** — subagent self-reports aren't sufficient
- The changes are **high-stakes** (schema changes, security, new architectural patterns)
- You want **proactive human checkpoints** at planned review points

### When NOT to Use It

- Single-file bug fixes or copy changes
- Tasks without a written spec or DoD items
- Quick prototyping or exploratory work
- Tasks where decomposition overhead exceeds the work itself

Simple tasks: the standard linear flow (implement → code review → PR).

### Key Concepts

**Work Unit Decomposition**: each work unit has a spec section and enumerated DoD items, a declared file scope (which files it may modify), dependencies on other work units, and an optional human checkpoint flag.

**Independent Validation**: the orchestrator runs `tsc`, `eslint`, and `vitest` directly — it does NOT ask the coding subagent "did the tests pass?" and accept the answer.

**Adversarial Review**: not collaborative code review — the reviewer is an independent auditor checking spec compliance, not a colleague suggesting improvements.

**Fresh Reviewer Rule**: on re-review after FAIL a NEW reviewer instance is spawned with no memory of the previous review, preventing anchoring bias.

**Human Checkpoints**: planned pauses at critical boundaries (schema changes, security code, first use of new patterns); the orchestrator waits for explicit human approval.

**Final Comprehensive Review**: after all work units pass, a cross-unit review catches integration issues per-unit reviews miss.

See `orchestrated-execution` for work unit structure, parallel execution, recovery protocol, anti-patterns.

## Acceptance Gate

Two reviews verified construction: the Design Review Gate read the design, adversarial review read the diff. Neither asks whether the operator got what they approved — that oracle is the running system.

After the final comprehensive review passes and **before** `self-reflect`, spawn a **fresh `qa-agent`** to walk the frozen requirements document against a reachable system, item by item, quoting observed output.

```
Design Review Gate → Is this the right design?           (the design doc)
Adversarial review → Does the code meet its contract?    (file:line in diff)
Acceptance Gate    → Does the system behave as promised? (observed output)
```

**The reviewer never reads the diff.** An acceptance reviewer that reads the implementation stops being a user and becomes a third code reviewer, passing items because the code "looks right." Give it exactly two inputs: the requirements document and a reachable system.

|Verdict|Meaning|
|---|---|
|**ACCEPTED**|Every item observed to behave as documented|
|**ACCEPTED (with waivers)**|Every non-waived item PASS; every waiver's named substitute verified|
|**REJECTED**|One or more item FAIL — defects return to implementation|
|**INCOMPLETE**|No FAIL, but an item could not be verified; a human must decide|

Items a human waived **at requirements approval** are verified through their named substitute — a waiver redirects the check, it does not delete it. An unreachable environment or missing credential is a blocker (INCOMPLETE), never a waiver. See `acceptance-gate`.

## External AI Tools (Optional)

With external AI CLI tools configured (`docs/external-tools.yaml`), the orchestrator can delegate implementation and review to OpenAI Codex CLI and Google Gemini CLI — cheaper, and cross-model adversarial review eliminates single-model blind spots.

### How It Integrates

- **Phase 1 (IMPLEMENT)**: the orchestrator may delegate to an external tool instead of a Claude subagent; the tool works in an isolated git worktree.
- **Phase 2 (VALIDATE)**: unchanged — the orchestrator independently runs all quality gates regardless of who implemented.
- **Phase 3 (ADVERSARIAL REVIEW)**: cross-model — the writer is always reviewed by a different model (e.g., Codex writes, Gemini + Claude review).
- **Phase 4 (COMMIT)**: unchanged — merge worktree branch after all phases pass.

### Escalation Chain

Adapts to tool availability:

|Available Tools|Escalation Chain|Max Attempts|
|---|---|---|
|Both Codex + Gemini|A(2) → B(2) → Claude(1) → user|5|
|One tool only|Tool(2) → Claude(1) → user|3|
|No tools|Claude → user (existing behavior)|unchanged|

Each escalated model receives the previous model's branch as reference. See `external-tools`.

### Health Check

```bash
/external-tools-health
```

Checks install, auth, and reachability of all configured adapters.

## Visual Review

The `visual-review` skill screenshots **allowlisted app routes** with Playwright so agents can inspect rendered output. It is not a general web-page screenshot tool: capture is bounded to a fixed route allowlist, with no scripting and no interaction.

### Usage

Triggered for visual output (web UIs, Reveal.js presentations, landing pages, email templates). Captures at configurable viewport sizes; agents analyze layout, typography, colors, spacing, content.

### Prerequisites

```bash
npx playwright install chromium
```

For remote/headless environments, open the captured files directly — do **not** start an HTTP server on the review path: it would serve screenshots of the harness UI to every interface.

See `visual-review` for the workflow.

## Workflow Overview

1. **[Complex tasks only]** Requirements Capture → HUMAN APPROVAL (~2 min) → freeze
2. GitHub Issue #123 (agent-ready label) → Issue Orchestrator creates epic, delegates
3. Research — Researcher explores codebase
4. Plan — Architect writes plan
5. Plan Review Gate — 3 adversarial reviewers (Feasibility, Completeness, Scope & Alignment); ALL 3 must approve
6. External Dependency Detection — scan spec for API keys/creds, prompt user to configure
7. Plan Validation (Pre-Flight)
8. DESIGN REVIEW GATE (PARALLEL) — PM, Architect, Designer, Security, CTO; ALL FIVE must approve (max 3 iterations)
9. Work Unit Decomposition — work units w/ DoD, dependency graph
10. ORCHESTRATED EXECUTION LOOP (per work unit) — IMPLEMENT → VALIDATE → ADVERSARIAL REVIEW → COMMIT; FAIL returns to IMPLEMENT
11. Final Comprehensive Review — cross-unit integration, full test suite + type check
12. Acceptance Gate — fresh qa-agent walks the frozen requirements doc against the running system; never reads diff; ACCEPTED / REJECTED / INCOMPLETE
13. PR Creation (Auto-Shepherd) → pr-shepherd skill
14. PR Shepherd — CI, reviews, threads
15. Human Approval & Merge
16. Release Engineer — pre-merge verify → merge → CI → deploy → post-deploy QA → release
17. Close Epic & Extract Learnings

### GTG (Good-To-Go) Merge Gate

GTG is the final merge gate: CI status, comment classification, and thread resolution in one deterministic check — the primary readiness signal:

```bash
# Check if PR is ready to merge
gtg <PR_NUMBER> --format json \
  --exclude-checks "Merge Ready (gtg)" \
  --exclude-checks "CodeRabbit" \
  --exclude-checks "Cursor Bugbot" \
  --exclude-checks "claude"
```

**Statuses**: `READY` (merge), `ACTION_REQUIRED` (fix comments), `UNRESOLVED_THREADS` (resolve threads), `CI_FAILING` (fix CI). The `action_items` array tells agents exactly what to fix.

**GTG reports, agents act**: GTG does not resolve threads or fix code. After addressing feedback, agents resolve threads themselves via the GraphQL mutation in `handle-pr-comments.md` (Section 3: Resolving Review Threads); GTG reports `READY` on the next check.

If the CI check is stale: `gh workflow run gtg.yml -f pr_number=<PR_NUMBER>`

### PR Review Cycles

After the PR is created (with a proper title and body):

1. **Start pr-shepherd** using `/pr-shepherd <pr-number>`
2. **PR Shepherd monitors**: CI status, review comments, thread resolution
3. **Auto-fixes**: Lint, type errors, test failures in your code
4. **Reports when ready**: All CI green, all threads resolved

A project may ship a `bin/create-pr-with-shepherd.sh` wrapper that opens the PR and prints the shepherd instructions in one step. Use it if present; otherwise invoke `/pr-shepherd` yourself.

## Task Document Reference

### Issue Management

Task documents are markdown files in `docs/tasks/` with YAML front matter for status, labels, dependencies.

```bash
# Create a task document for a GitHub Issue
# Write to: docs/tasks/<issue-number>-<slug>.md
# Include: title, issue link, status, DoD, file scope

# Update task status by editing the markdown file
# Change the "status:" field to: open, in_progress, blocked, or completed

# Mark task complete by updating status and adding a completion note
# Add "Completed: <reason>" at the bottom of the task document
```

### Task Discovery

```bash
# List task documents
ls docs/tasks/*.md

# Find tasks by status
grep -l "status: in_progress" docs/tasks/*.md
grep -l "status: blocked" docs/tasks/*.md
grep -l "status: open" docs/tasks/*.md

# Show a task document
cat docs/tasks/<task-file>.md
```

### Labels for Custom States

Labels live in the task document's YAML front matter:

```yaml
# In docs/tasks/<task>.md front matter:
labels:
  - waiting:human        # Waiting for human input
  - waiting:ci           # Waiting for CI
  - agent:failed         # Agent failed, needs intervention
  - review:iteration-1   # Review iteration tracking
```

### Sync Operations

Task documents are plain markdown in `docs/tasks/`, synced via git like any other file — no special sync command.

## Starting Work on an Issue

### Step 1: Verify Issue is Ready

```bash
# Check Issue has agent-ready label
gh issue view 123 --json labels | jq '.labels[].name' | grep agent-ready
```

### Step 2: Create Task Document

```bash
# Get Issue details
ISSUE=$(gh issue view 123 --json title,body,number)

# # Create task document linked to Issue
# Create a task document in docs/tasks/ for: "$(echo $ISSUE | jq -r .title)" --type epic --issue 123 --json
```

### Step 3: Post Acknowledgment

```bash
gh issue comment 123 --body "🤖 Agent claiming this issue. epic created."
```

### Step 4: Spawn Issue Orchestrator

Spawn the Issue Orchestrator with the Task tool:

```typescript
Task({
  subagent_type: "general-purpose",
  description: "Issue Orchestrator for #123",
  prompt: `You are the ISSUE ORCHESTRATOR agent.

Read the agent definition at:
agents/issue-orchestrator/agent.md

Your task:
- Epic ID: <epic-id>
- GitHub Issue: #123
- Begin the orchestration workflow

Follow the workflow phases exactly as specified.`,
});
```

## Human Escalation Protocol

### When to Escalate

1. **Ambiguous Requirements**: Issue lacks clarity
2. **Conflicting Constraints**: Can't satisfy all requirements
3. **Risk Decision**: Security or data concerns
4. **Blocked > 1 Hour**: External dependency needed
5. **3 Failed Iterations**: Agent can't resolve issue

### How to Escalate

```bash
# Mark task as waiting
# Update task status: <task-id> --status blocked
# Add label: <task-id> waiting:human

# Post to GitHub Issue
gh issue comment <number> --body "$(cat <<'EOF'
## 🤖 Agent Request: <type>

**Task**: <task-id>
**Question**: <clear question>

### Options
1. **Option A**: <description>
2. **Option B**: <description>

### Agent Recommendation
<recommendation>

---
Reply: `@<project> approve <task-id>` or `@<project> respond <task-id> <option>`
EOF
)"
```

### Human Response Patterns

```bash
# Approve a blocked task
@<project> approve task-abc123

# Respond with choice
@<project> respond task-abc123 "Use option A"

# Request changes
@<project> request-changes task-abc123 "Need more error handling"

# Defer to later
@<project> defer task-abc123 "Discuss in Monday standup"
```

## Agent Spawning Patterns

### Sequential Spawning

```typescript
// Spawn Researcher first
const researchResult = await Task({
  subagent_type: "general-purpose",
  description: "Research for issue #123",
  prompt: researcherPrompt,
});

// Then spawn Architect with research output
const planResult = await Task({
  subagent_type: "general-purpose",
  description: "Planning for issue #123",
  prompt: architectPrompt + researchResult,
});
```

### Parallel Spawning

```typescript
// Spawn Code Review and Security Audit in parallel
const [reviewResult, securityResult] = await Promise.all([
  Task({
    subagent_type: "general-purpose",
    description: "Code review for #123",
    prompt: codeReviewPrompt,
  }),
  Task({
    subagent_type: "general-purpose",
    description: "Security audit for #123",
    prompt: securityAuditPrompt,
  }),
]);
```

## Knowledge Integration

### CRITICAL: Prime Before Starting Work

**ALL agents MUST prime their context before starting ANY work** — it prevents bad assumptions and aligns with established patterns.

```bash
# General prime (loads critical rules + gotchas)
read docs/knowledge/ files

# Prime for specific files you'll modify
read docs/knowledge/ files --files "src/lib/services/*.ts" "src/api/routes/*.ts"

# Prime for specific topic
read docs/knowledge/ files --keywords "authentication" "jwt"

# Prime for work type
read docs/knowledge/ and docs/plans/ for planning context     # Before planning
read docs/knowledge/ for implementation context  # Before coding
read docs/knowledge/ for review context       # Before reviewing
read docs/knowledge/ for research context     # Before exploring

# Combined (most thorough)
read docs/knowledge/ files --files "<files>" --keywords "<topic>" --work-type <type>
```

Prime output categorizes facts as:

- **MUST FOLLOW**: Critical rules (NEVER/ALWAYS/MUST statements)
- **GOTCHAS**: Common pitfalls to avoid
- **PATTERNS**: Best practices for this codebase
- **DECISIONS**: Architectural choices

### After Completing Work

Extract learnings via self-reflection:

```bash
# Fetch recent PR comments (GitHub PR integration)
GITHUB_TOKEN=$(gh auth token) npx tsx scripts/fetch-pr-comments.ts --days 7

# Use self-reflect skill to evaluate and add learnings
/self-reflect

# Compact closed issues (semantic summarization via the project's knowledge plugin)
summarize completed work
```

Or spawn Knowledge Curator:

```typescript
Task({
  subagent_type: "general-purpose",
  description: "Extract learnings from epic",
  prompt: `Review completed epic <epic-id> and extract learnings.

FIRST: Run \`read docs/knowledge/ for review context\` to load context.

Then analyze:
- What patterns were used?
- What gotchas were discovered?
- What should future agents know?

Use the knowledge capture service to store learnings.`,
});
```

## Recursive Orchestration

Large epics: orchestrators can spawn sub-orchestrators.

```text
Epic (Issue Orchestrator)
├── Sub-Epic A (Sub-Orchestrator)
│   ├── Task A1
│   └── Task A2
├── Sub-Epic B (Sub-Orchestrator)
│   ├── Task B1
│   └── Task B2
└── Integration Task (blocked by A + B)
```

**When to decompose**: more than 5-7 tasks, or spanning multiple domains (e.g., frontend + backend + schema) → sub-epics.

```bash
# Create sub-epics under parent epic
# Create a task document in docs/tasks/ for: "Sub-Epic: API layer" --type epic --parent <parent-epic-id>
# Create a task document in docs/tasks/ for: "Sub-Epic: UI components" --type epic --parent <parent-epic-id>

# Each sub-epic gets its own orchestrator
# The parent orchestrator coordinates completion
```

Each sub-epic's orchestrator runs the same workflow (research → plan → review → implement → PR) independently; the parent monitors progress and coordinates integration.

## Success Criteria Checklist

Before closing an epic, verify ALL:

- [ ] Plan validation (pre-flight) passed before design review
- [ ] External dependencies identified and user prompted for credentials
- [ ] Work units decomposed with DoD items and file scopes
- [ ] Each work unit passed the 4-phase execution loop
- [ ] All quality gates enforced as blocking state transitions (no advisory skips)
- [ ] Coverage thresholds met per `.coverage-thresholds.json`
- [ ] All adversarial reviews resulted in PASS (with fresh reviewer on re-review)
- [ ] `SERVICE-INVENTORY.md` updated with all new services/factories/modules
- [ ] Project Context Document maintained and passed to each coder subagent
- [ ] Final comprehensive review completed (cross-unit integration)
- [ ] All human checkpoints acknowledged
- [ ] All tasks under epic are closed
- [ ] PR is created and linked to GitHub Issue
- [ ] All CI checks are passing
- [ ] All PR comments are addressed
- [ ] All PR threads are resolved
- [ ] Human has approved merge
- [ ] PR is merged to main
- [ ] GitHub Issue is closed
- [ ] Learnings extracted to knowledge base

## Troubleshooting

### Task Stuck in Progress

```bash
# Check task status
# Show task: task-id> --json

# Check for orphaned agent
# If agent failed, reset and retry
# Update task status: <task-id> --status open
# Remove label: <task-id> agent:failed
```

### Circular Dependencies

```bash
# Run doctor to detect
run health check

# If found, restructure dependencies
remove dependency: # <task1> <task2>
```

### Task Sync Issues

```bash
# Check sync status
# Sync: --status

# Force export
export tasks

# Pull from main
# Sync: --from-main
```

## Directory Structure

```
agents/<name>/agent.md  — 21 roles
  issue-orchestrator/agent.md, swarm-coordinator-agent/agent.md,
  researcher-agent/agent.md, architect-agent/agent.md,
  product-manager-agent/agent.md, designer-agent/agent.md,
  security-design-agent/agent.md, cto-agent/agent.md, coder-agent/agent.md,
  code-review-agent/agent.md, security-auditor-agent/agent.md,
  qa-agent/agent.md, release-engineer-agent/agent.md,
  pr-shepherd-agent/agent.md, todo-manager/agent.md (TODO.md maintenance),
  customer-service-agent, knowledge-curator-agent, metrics-agent,
  slack-coordinator-agent, sre-agent, test-automator-agent

skills/<name>/SKILL.md  — 24 skills: start, start-task, status, prime,
  requirements-capture, brainstorming-extension, design-review-gate,
  plan-review-gate, orchestrated-execution, acceptance-gate, external-tools,
  external-tools-health, create-issue, handling-pr-comments, pr-shepherd,
  ci-fix, visual-review, handoff, self-reflect, todo-md-maintenance, setup,
  haskell-coder, haskell-reviewer

skills/acceptance-gate/example/worked-example.md
rubrics/acceptance-review-rubric.md      # what "PASS" means, per gate
skills/external-tools/rubrics/external-tool-review-rubric.md
skills/external-tools/adapters/{_common,codex,gemini}.sh
skills/setup/bin/          # estimate-cost, external-tools-verify, pr-comments-*
skills/setup/knowledge/    # *.jsonl seeds written to docs/knowledge/
skills/setup/templates/    # CLAUDE.md, AGENTS.md, ci.yml, …
rubrics/                   # plan-review, code-review, adversarial-review,
  security-review, release-engineering, visual-design (C0–C10, Designer Agent)
guides/agent-coordination.md   # Team Mode, inter-agent messaging
references/                # codex-tools.md, cursor-tools.md, opencode-tools.md,
  platform-adaptation.md
docs/                      # in the consuming project
  tasks/                   # task documents (markdown)
  requirements/<date>-<slug>-requirements.md   # frozen, per Complex feature
  knowledge/*.jsonl        # curated learnings
```
