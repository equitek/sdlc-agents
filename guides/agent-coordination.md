# Agent Coordination Guide

Two coordination modes for the task tracking multi-agent swarm. Both produce identical work products; only the dispatch mechanism changes.

## 1. Mode Detection

At workflow start, check your available tools:

- **If `TeamCreate` and `SendMessage` are available** --> Use Team Mode
- **Otherwise** --> Task Mode (follow existing workflow exactly as documented)

One check at start; no runtime switching. Task Mode incurs zero overhead -- it is the existing workflow unchanged.

```text
Workflow starts -> TeamCreate and SendMessage available?
  YES -> Team Mode (persistent teammates, direct messaging)
  NO  -> Task Mode (existing workflow, zero changes)
In EITHER mode:
  - Adversarial reviewers = ALWAYS fresh Task()
  - task documents = source of truth
  - Quality gates = blocking
  - Human checkpoints = mandatory
```

**Key principle**: What agents do is identical in both modes; only HOW they are spawned and communicate changes.

## 2. Team Naming Convention

Teams are scoped to the orchestration level that creates them:

|Level|Team Name Pattern|Example|
|---|---|---|
|Initiative (Swarm Coordinator)|`swarm-{initiative-id}`|`swarm-auth-overhaul`|
|Issue (Issue Orchestrator)|`issue-{issue-number}`|`issue-123`|
|Design Review|`review-{design-doc-name}`|`review-user-auth-design`|

Teams are ephemeral: created at workflow start, deleted after completion. Task documents remain the durable record.

## 3. Task Mode (Default)

The baseline: fire-and-forget `Task()` subagents. Always available, no special tooling.

### How It Works

1. **Orchestrator spawns subagent** via `Task()` with full context in the prompt
2. **Subagent executes** independently -- no cross-agent communication
3. **Subagent returns result** to the orchestrator on completion
4. **Orchestrator proceeds** to the next workflow step

### Characteristics

- Each subagent gets the complete context it needs in its spawn prompt
- No persistent state between invocations (cold start every time)
- Sequential handoffs go through the orchestrator (researcher result fed into architect prompt)
- Parallel work uses parallel `Task()` calls (e.g., design review panel)

### When Task Mode Is Sufficient

Cold-start overhead only matters when:
- The same agent works on multiple sequential units (e.g., a coder across work units)
- Design reviews need multiple iteration cycles (5 reviewers x 3 iterations = 15 cold starts)
- A PR shepherd must persist through a long CI/review lifecycle

## 4. Team Mode (Enhanced)

Persistent teammates with context retention and direct inter-agent messaging. Preferred when `TeamCreate` and `SendMessage` are available.

### How It Works

1. **Orchestrator creates a team** via `TeamCreate("{team-name}")`
2. **Specialists join as named teammates** (e.g., `researcher`, `architect`, `coder`, `shepherd`)
3. **Teammates communicate directly** via `SendMessage` -- no orchestrator bottleneck for handoffs
4. **Teammates retain context** across multiple work items within the same team session
5. **Orchestrator coordinates** phase gates, conflict resolution, and shutdown
6. **Graceful teardown** via `shutdown_request` to all teammates, then `TeamDelete`

### Key Benefits Over Task Mode

|Benefit|Description|
|---|---|
|**No cold starts**|Coder retains context from WU-001 when starting WU-002|
|**Direct handoffs**|Researcher sends findings directly to architect via `SendMessage`|
|**Persistent PR shepherd**|Stays alive through entire PR lifecycle without `run_in_background`|
|**Efficient review cycles**|Design reviewers retain context across iterations (saves N cold starts)|
|**Async coordination**|Teammates send status updates without blocking the orchestrator|

### Swarm Coordinator as Team Lead

Spawns Issue Orchestrators as persistent teammates:

1. `TeamCreate("swarm-{initiative-id}")`
2. Spawn orchestrators as named teammates (`orch-123`, `orch-456`)
3. Broadcast file/schema conflicts via `SendMessage(type: "broadcast")`
4. Receive async updates ("PR merged", "blocked") from orchestrators
5. Enforce phase gates ("Phase 1 complete, Phase 2 may begin")

### Issue Orchestrator as Sub-Team Lead

Spawns specialists as persistent teammates:

1. `TeamCreate("issue-{number}")`
2. Spawn specialists: `researcher`, `architect`, `coder`, `shepherd`
3. Direct handoff: researcher completes, sends findings to `architect` directly
4. Persistent coder: retains context across work units (WU-001, WU-002)
5. Persistent shepherd: stays alive through the PR lifecycle, sends async updates
6. Acceptance: spawn a **fresh** `qa-agent` (never a teammate) to verify the running system against the requirements document
7. Graceful shutdown: `shutdown_request` to all teammates, then `TeamDelete`

### Design Review as Review Team

The Design Review Gate makes reviewers persistent teammates:

1. `TeamCreate("review-{design-doc-name}")`
2. Spawn reviewers as named teammates (e.g., `pm`, `architect`, `designer`, `security`, `cto`)
3. Collect verdicts via `SendMessage` to the orchestrator
4. On revision: message "revised design, please re-review" -- reviewers retain prior context

Biggest efficiency gain: design reviews often need 2-3 iterations; persistent reviewers avoid re-reading the whole design document each cycle.

## 5. Task documents + Team TaskList Bridging

Task documents and Team TaskLists differ, and must be kept in sync during Team Mode.

### Separation of Concerns

|Concern|task documents|Team TaskList|
|---|---|---|
|**Purpose**|Canonical record of WHAT (durable)|Dispatch of WHO/WHEN (ephemeral)|
|**Persistence**|Survives across sessions, syncs to git|Deleted with `TeamDelete` after workflow|
|**Visibility**|Visible to all agents, all sessions|Visible only to team members|
|**Updates**|`create task`, `mark task complete`, `update task`|`TaskCreate`, `TaskUpdate`|

### Bridge Protocol (Team Mode Only)

1. **Create task** --> create task document: "WU-001: <title>" --type task`
2. **Create matching Team task** --> `TaskCreate({ subject: "WU-001: <title>", metadata: { task_id: "<task-id>" } })`
3. **Teammate completes Team task** --> `TaskUpdate({ taskId: "<team-task-id>", status: "completed" })` + `SendMessage` to orchestrator
4. **Orchestrator closes task** --> mark complete (docs/tasks/): <task-id> --reason "4-phase loop complete. PASS."`

### Rule: Orchestrator Owns Task Updates

The orchestrator is the ONLY agent that updates task documents. Teammates report completion via `SendMessage` or `TaskUpdate` on the Team TaskList; the orchestrator then runs `mark task complete` on the corresponding task.

**Why**: Prevents race conditions and keeps a single source of truth.

### Task Mode

Bridging is not needed in Task Mode: subagents update task documents directly as today; the `Task()` return value carries the completion signal.

## 6. Adversarial Reviewer Isolation Rule

**Adversarial reviewers MUST be fresh `Task()` instances on EVERY review pass -- even in Team Mode.**

The most important invariant here; violating it destroys the adversarial review's value.

### The Rule

- ALWAYS a fresh `Task()` instance
- NEVER a teammate
- NEVER resumed from a previous agent
- NEVER given previous review findings or prior context
- A new reviewer sees ONLY: spec, DoD items, and git diff

### Why

This prevents **anchoring bias**: a reviewer checking for previously-found issues instead of reviewing independently. After a FAIL --> fix --> re-validate cycle, the next reviewer MUST be a completely new `Task()` instance with zero memory of prior reviews.

### Applies In Both Modes

```text
Task Mode: fresh Task() on every review pass (natural behavior)
Team Mode: fresh Task() on every review pass (explicit override of team pattern)
```

**There are no exceptions to this rule.**

## 7. Preserved Invariants

These rules MUST NOT change in either mode; they are mode-agnostic and non-negotiable.

### Critical: Adversarial Reviewer Isolation

See Section 6. Applies in both modes, no exceptions.

### Mode-Agnostic Rules

|Invariant|Description|
|---|---|
|**Orchestrator-run validation**|Orchestrator runs validation in both modes, never delegates|
|**task lifecycle**|Create --> in_progress --> close lifecycle identical in both modes|
|**4-phase execution loop**|IMPLEMENT --> VALIDATE --> ADVERSARIAL REVIEW --> COMMIT is mode-agnostic|
|**Knowledge priming**|read docs/knowledge/ files before all agent work, both modes|
|**Human checkpoints**|Planned pauses require explicit human approval, both modes|
|**Quality gates**|Coverage, lint, typecheck, tests -- all blocking state transitions|
|**Pipeline pattern**|Push + PR + shepherd immediately after each agent completes, don't batch|
|**Phase gate rule**|Next phase starts only after ALL previous phase PRs are squash-merged|
|**Max retry + escalation**|3 retries per gate, then escalate to human with full failure history|
|**File scope verification**|`git diff --name-only` check after every implementation|

### Invariant Rationale

Each invariant encodes a failure mode: subagents self-certifying their own work, work without an auditable trail, "implement and hope", decisions made in ignorance of established patterns, humans out of the loop, "I'll fix it later" tech debt, and infinite loops when an agent cannot solve a problem.

## Quick Reference: Mode Comparison

```text
                              TASK MODE                   TEAM MODE
Availability                  Always                     When TeamCreate +
                                                         SendMessage available
Agent lifecycle               Fire-and-forget            Persistent teammates
Context retention             None (cold start each)     Retained across work items
Communication                 Via orchestrator only      Direct SendMessage
Adversarial reviewer          Fresh Task() (natural)     Fresh Task() (enforced)
update tasks                  Subagent direct            Orchestrator only
Team TaskList bridging        Not needed                 Required (see Section 5)
Overhead                      Zero (existing behavior)   Team setup/teardown
Best for                      Simple issues, single WU   Multi-WU, iterative review
```
