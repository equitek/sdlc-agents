---
name: orchestrated-execution
description: 4-phase execution loop per work unit — IMPLEMENT, VALIDATE, ADVERSARIAL REVIEW, COMMIT.
auto_activate: false
triggers:
  - "orchestrated execution"
  - "4-phase loop"
  - "adversarial review"
---

# Orchestrated Execution Skill

**Core principle**: Trust nothing. Verify everything. Review adversarially.

A generalized 4-phase loop any orchestrator invokes per work unit: independent validation plus adversarial review against a written spec contract.

## Coordination Mode Note

The 4-phase loop works identically in Task Mode and Team Mode. Differences:

- **Phase 1 (IMPLEMENT)**: Team Mode may use a persistent teammate (retains context across WUs); Task Mode uses a fresh `Task()` per work unit.
- **Phase 3 (ADVERSARIAL REVIEW)**: ALWAYS a fresh `Task()` instance in BOTH modes. Never a teammate, never resumed.
- **All quality gates**: Unchanged regardless of mode.

See `guides/agent-coordination.md` for mode detection and coordination details.

## Plan Review Gate

After drafting an implementation plan (Step 1: Plan Validation), submit it to the **Plan Review Gate** before the user sees it: 3 adversarial reviewers (Feasibility, Completeness, Scope & Alignment), all must PASS. See `skills/plan-review-gate/SKILL.md`.

## When to Use This Skill

- **Complex tasks** decomposed into multiple work units
- **Tasks with a written spec** containing Definition of Done (DoD) items
- **Multi-agent orchestration** where subagents need verification
- **High-stakes changes** where self-reported "it works" is insufficient

**Do NOT use for**: Single-file bug fixes, copy changes, or tasks without a spec.

## 1. Plan Validation (Pre-Flight Checklist)

The orchestrator MUST verify every item and fix failures BEFORE the Design Review Gate — broken plans otherwise burn expensive review cycles.

> **Note**: The `Plan` subagent type is read-only. An Architect spawned as Plan returns the plan as text; the orchestrator writes it to `PLAN.md`.

### Architecture Checklist
- [ ] Data access via service layer (no direct DB calls from routes/handlers)
- [ ] One responsibility per work unit (max ~5 files created/modified)
- [ ] Error handling strategy: typed error hierarchy, how errors cross layers
- [ ] No hard-coded config — env vars for all external service config

### Dependency Graph Checklist
- [ ] Each WU depends only on what it imports/uses
- [ ] No unnecessary serialization — WUs that CAN be parallel ARE marked parallel
- [ ] No circular dependencies
- [ ] Integration WUs wire components into the app shell, not isolated

### API Contract Checklist
If the plan includes HTTP endpoints or WebSocket protocols:
- [ ] Each HTTP endpoint: method, path, request schema, all response status codes, error shapes
- [ ] WebSocket message types fully specified (client-to-server AND server-to-client tables)
- [ ] Protocol concerns: heartbeat, reconnection, acknowledgment
- [ ] Response codes explicit ("returns 201 with the created todo", not "returns the todo")

### Security Checklist
- [ ] Trust boundaries identified (which inputs are untrusted?)
- [ ] Input validation per endpoint/handler (schema, max size)
- [ ] Rate limiting for expensive operations (AI API calls, file uploads)
- [ ] Authentication/authorization requirements documented
- [ ] Secrets management (.env pattern, .gitignore verification)

### UI/UX Checklist
If the plan includes a user interface:
- [ ] User flows: trigger, steps, visible outcome (UI-FLOWS.md template)
- [ ] Text wireframes per screen: layout, interactive elements
- [ ] Empty, loading, error states per view
- [ ] Integration work units wire components into the app shell
- [ ] Component hierarchy documented (what renders what, where)

### External Dependencies Checklist
- [ ] All external services identified (APIs, SDKs, third-party services)
- [ ] Required credentials/config documented (env var names, how to obtain)
- [ ] Human checkpoint planned BEFORE work units depending on external services
- [ ] Graceful degradation when credentials are missing
- [ ] `.env.example` includes all required env vars

### Completeness Checklist
- [ ] All human checkpoints from the spec included
- [ ] All spec features have at least one work unit
- [ ] Tooling consistent (one package manager, matching config files across WUs)
- [ ] No WU exceeds ~5 files or ~3 distinct concerns; oversized WUs split with explicit dependencies

### Required Plan Sections

Every plan submitted for Design Review MUST include:

1. **Work Unit Decomposition** — WU list with DoD items, file scopes, dependencies
2. **API Contract** (if applicable) — endpoint/protocol specs:
   ```markdown
   ### POST /api/todos
   - **Request Body**: `{ title: string }` (required, 1-500 chars, trimmed)
   - **Success**: `201 Created` -> `{ id, title, completed, createdAt, updatedAt }`
   - **Errors**: `400` (validation) / `500` (internal)
   ```
3. **Security Considerations** — trust boundaries, validation and rate-limit tables, secrets management
4. **User Flows** (if UI exists) — text wireframes, interaction flows (UI-FLOWS.md template)
5. **External Dependencies** — services, credentials, setup
6. **Human Checkpoints** — named pause points with review criteria

## 2. Work Unit Decomposition

A **work unit** is the atomic unit of orchestrated execution. Decompose the plan into WUs before the 4-phase loop.

### Work Unit Structure

|Field|Description|Example|
|---|---|---|
|**ID**|Unique task ID|`bd-wu-001`|
|**Title**|Human-readable name|"Implement auth middleware"|
|**Spec**|Written spec with acceptance criteria|Link to design doc section|
|**DoD Items**|Enumerated, verifiable done criteria|`[ ] Middleware rejects expired tokens`|
|**Dependencies**|WUs that must complete first|`[bd-wu-000]`|
|**File Scope**|Files this work unit may touch|`src/middleware/auth.ts, src/middleware/auth.test.ts`|
|**Human Checkpoint**|Pause for human review after completion|`true` for risky changes|

### Constructing Dependency Graphs

Work units form a directed acyclic graph (DAG):

```text
wu-001 + wu-002 → wu-003 (API endpoints) → wu-005 (integration tests) → wu-006 (e2e tests)
wu-004 (UI components) ───────────────────────────────────────────────→ wu-006
```

**Rules for decomposition:**

1. **Single responsibility** — one logical change per work unit
2. File scopes **do not overlap** between parallel WUs
3. Dependencies **explicit** — no implicit ordering assumptions
4. WUs at the same depth with no interdependencies **run in parallel**
5. Each DoD item **independently verifiable** (not "code looks good")

### Decomposition Template

```bash
# Create work unit documents under the epic
# Each WU gets a markdown file in docs/plans/ with:
#   title, spec section, DoD items, file scope, checkpoint flag, and dependencies
#
# WU-001: <title> — depends on: (none)
# WU-002: <title> — depends on: (none)
# WU-003: <title> — depends on: WU-001, WU-002
```

## 3. The 4-Phase Execution Loop

Run the four phases in sequence per work unit. **Do not skip phases.** Do not combine them. Do not advance until the current phase yields a clear outcome.

```text
4-PHASE EXECUTION LOOP
IMPLEMENT → VALIDATE → ADVERSARIAL REVIEW → COMMIT
FAIL: fix → re-validate → FRESH review → max 3 → escalate to human
```

### Phase 1: IMPLEMENT

The coding subagent executes against the work unit spec.

**Orchestrator actions:**

1. Spawn a coding subagent with the work unit spec, DoD items, file scope, and the **Project Context Document**
2. It implements following TDD (test first, then implementation)
3. It reports completion — **the orchestrator does NOT trust the report**

**Subagent spawn template:**

```text
You are the CODER AGENT for work unit ${wuId}.

## Spec
${spec}

## Definition of Done
${dodItems.map((item, i) => `${i+1}. ${item}`).join('\n')}

## File Scope
You may ONLY modify these files: ${fileScope.join(', ')}

## Project Context
${projectContext}

## Rules
- Follow TDD: write failing test first, then implement to make it pass
- Do NOT modify files outside your file scope
- Do NOT self-certify — the orchestrator will validate independently
- When complete, report what you changed and what tests you added
- NEVER use --no-verify on git commits — pre-commit hooks are mandatory
- NEVER use git push --force
- NEVER suppress linter/type errors with eslint-disable, @ts-ignore, or as any
- NEVER skip tests or claim "tests pass" without actually running them
- NEVER write a comment in code — no line comment, block comment, doc comment
  (`-- |`, `/** */`), TODO, section banner, or commented-out code. Make the code
  say it (rename, newtype, narrower type, smaller function) or write a test
  whose name states the behaviour. Prose goes in `docs/`.
```

**Phase 1 output:** List of changed files and new tests.

### Phase 2: VALIDATE

The **orchestrator independently** runs quality gates. Never trust subagent self-reports; never ask the coding subagent "did the tests pass?" and accept it.

**Orchestrator actions (run these yourself, NOT via the coding subagent):**

```bash
# 1. Type checking
npx tsc --noEmit

# 2. Linting
npx eslint <changed-files>

# 3. Run tests (full suite, not just new tests)
npx vitest run

# 4. Coverage enforcement (BLOCKING — read .coverage-thresholds.json)
# If .coverage-thresholds.json exists, read the enforcement command and run it
# This is NOT optional. Coverage below threshold = VALIDATION FAIL.
if [ -f .coverage-thresholds.json ]; then
  CMD=$(node -e "console.log(JSON.parse(require('fs').readFileSync('.coverage-thresholds.json','utf-8')).enforcement.command)")
  eval "$CMD"
fi

# 5. Verify file scope was respected
git diff --name-only | while read file; do
  echo "$file" # Check each file is within the work unit's declared scope
done

# 6. No comments in code (BLOCKING — see agents.md)
# Candidate finder: confirm each hit, then require the comment be deleted and
# the information carried by a name, a type, a test name, or a docs/ entry.
python3 bin/no-comments-check.py main
```

**Phase 2 outcomes:**

- **All gates pass** → Phase 3
- **Any gate fails** → Phase 1 (coding subagent fixes it)
- **File scope violated** → Phase 1 (subagent reverts out-of-scope changes)
- **A comment was added** → Phase 1 (it is deleted and the information moved to a
  name, a type, a test name, or `docs/`)

### Phase 3: ADVERSARIAL REVIEW

A **separate review subagent** checks the implementation against the spec contract — adversarial verification, not collaborative review.

|Collaborative Review|Adversarial Review|
|---|---|
|APPROVED / CHANGES REQUIRED|PASS / FAIL|
|Subjective quality assessment|Binary spec compliance check|
|Reviewer suggests improvements|Reviewer finds contract violations|
|Same reviewer can re-review|Fresh reviewer required on re-review|
|Uses `code-review-rubric.md`|Uses `adversarial-review-rubric.md`|

**Orchestrator actions:**

1. Spawn a **new** review subagent in adversarial mode
2. Pass: the spec, the DoD items, and the diff (NOT the coding subagent's self-assessment)
3. It checks each DoD item with evidence (file:line references)

**Reviewer spawn template:**

```text
You are the ADVERSARIAL REVIEWER for work unit ${wuId}.

## Mode
Adversarial — your job is to FIND FAILURES, not to approve.

## Rubric
Read and follow: rubrics/adversarial-review-rubric.md

## Spec
${spec}

## Definition of Done
${dodItems.map((item, i) => `${i+1}. ${item}`).join('\n')}

## What to Review
Run: git diff main..HEAD -- ${fileScope.join(' ')}

## Rules
- Check EACH DoD item. Cite file:line evidence for PASS or expected-vs-found for FAIL.
- Any single BLOCKING issue means overall FAIL.
- You have NO context from previous reviews. Judge fresh.
- Do NOT suggest improvements. Only report PASS or FAIL with evidence.
- NEVER write a comment in code — no line comment, block comment, doc comment
  (`-- |`, `/** */`), TODO, section banner, or commented-out code. Make the code
  say it (rename, newtype, narrower type, smaller function) or write a test
  whose name states the behaviour. Prose goes in `docs/`.
  Any comment in the diff is BLOCKING — cite `file:line` and name the rename,
  type, test, or `docs/` entry that should carry the information.
```

**Phase 3 outcomes:**

- **PASS** (zero BLOCKING issues) → Phase 4
- **FAIL** (any BLOCKING issue) → Phase 1 with the failure report

**Fresh reviewer rule:** on re-review after FAIL the orchestrator MUST spawn a **new** review subagent — never pass previous findings, never reuse an instance (anchoring bias).

### Phase 4: COMMIT

Only after PASS from adversarial review.

**Orchestrator actions:**

```bash
# Stage only files within the work unit's file scope
git add <file-scope-files>

# Commit with reference to work unit
git commit -m "feat(wu-${wuId}): <description>

DoD items verified:
$(dodItems.map((item, i) => `- [x] ${item}`).join('\n'))

Reviewed-by: adversarial-review (PASS)"
```

**After commit:**
- Update task status: mark complete (docs/tasks/): <wu-task-id> --reason "4-phase loop complete. PASS."`
- If this work unit has a **human checkpoint** flag, pause and report before continuing
- Update the **Project Context Document** with completed work unit details

**After commit, update SERVICE-INVENTORY.md:**
If this work unit created or modified services, factories, database tables, or shared modules, update `SERVICE-INVENTORY.md` so later coder agents don't duplicate them.

## 4. Quality Gate Enforcement

Quality gates are BLOCKING STATE TRANSITIONS, not advisory recommendations. The orchestrator CANNOT advance a phase without gate passage.

### State Machine

```text
IMPLEMENT → VALIDATE → REVIEW → COMMIT
VALIDATE FAIL: fix + re-run (max 3) → ESCALATE to human
REVIEW FAIL: fix + re-validate + FRESH re-review (max 3) → ESCALATE to human
```

### Transition Rules (MUST, not SHOULD)

1. **IMPLEMENT → VALIDATE**: Always. No exceptions.
2. **VALIDATE → REVIEW**: ONLY if ALL validation checks pass:
   - Tests pass (exit code 0)
   - Coverage meets `.coverage-thresholds.json` thresholds
   - Type checking passes
   - Lint passes
   - File scope respected
3. **REVIEW → COMMIT**: ONLY if adversarial review returns PASS
4. **FAIL → retry**: Fix the issue, re-run the FAILED gate (not skip it)
5. **Re-review after fix**: MUST spawn a FRESH reviewer (new instance, no memory)
6. **Max retries**: 3 attempts per gate, then ESCALATE to human with the failure history

### On FAIL: Mandatory Re-Review Protocol

1. Fix the issue the reviewer identified
2. Re-run Phase 2 (VALIDATE) — ALL quality gates, not just the one that failed
3. **MANDATORY**: Spawn a NEW adversarial reviewer (fresh instance, no memory of previous review)
4. Only COMMIT after the fresh reviewer returns PASS
5. Max 3 retry cycles before ESCALATE to human

Track each attempt visibly: "Re-review attempt 1/3", "Re-review attempt 2/3", etc.

### What the Orchestrator MUST NOT Do

- "Coverage is close enough at 92%, proceeding to commit"
- "Adversarial review found issues but they're minor, committing anyway"
- "Fix applied, skipping re-review since the fix is straightforward"
- "5 FAILs encountered, moving to next work unit without resolution"
- "Tests pass but coverage command failed — proceeding anyway"

### What the Orchestrator MUST Do

- "VALIDATION FAIL: coverage at 87%, threshold is 100%. Returning to IMPLEMENT."
- "ADVERSARIAL REVIEW FAIL. Spawning fresh reviewer. Attempt 2 of 3."
- "Max retries (3) exceeded for WU-004. Escalating to human with failure history."
- "Fix applied. Re-running validation. Re-running adversarial review with FRESH reviewer."

## 5. Parallel Work Unit Execution

Independent work units execute in parallel, with structured convergence points.

```text
Fan-out IMPLEMENT (WU-001, WU-002, WU-003) → converge, VALIDATE each
Fan-out REVIEW (WU-001, WU-002, WU-003) → Sequential COMMIT
```

**Rules for parallel execution:**

1. **Fan-out implementations**: spawn coding subagents for independent WUs at once
2. **Converge for validation**: wait for ALL parallel implementations, then validate each
3. **Fan-out reviews**: spawn a review subagent per WU at once
4. **Sequential commits**: one at a time for clean git history
5. **If any FAIL**: re-run only the failed WU's loop — don't re-run passed units

**Stale notifications:** a parallel subagent result arriving after the orchestrator moved past its WU (e.g., at a checkpoint) gets a one-line acknowledgement — NOT a "still waiting at checkpoint" block.

## 6. Project Context Document

The orchestrator MUST maintain a project context document, growing with each WU and passed to every coder subagent to prevent context loss.

### Context Document Structure

```markdown
# Project Context (Maintained by Orchestrator)

## Tooling
- Package manager: <npm/pnpm/yarn>
- Test runner: <vitest/jest> (<config-file>)
- Linter: <eslint> (<config-file>)
- Build: <vite/webpack/tsc> (<config-file>)

## Completed Work Units
| WU | Title | Key Files | Services Created |
|----|-------|-----------|-----------------|

## Established Patterns
- <pattern-1>: <description>

## Active Services
See SERVICE-INVENTORY.md
```

### Persisting to Disk (MANDATORY)

The Project Context Document MUST be written to `docs/context/project-context.md`, in sync with the in-memory version so it survives compaction and session boundaries. Add completed WUs after each Phase 4 (COMMIT); update Established Patterns after each Phase 1 (IMPLEMENT) when new ones emerge.

```bash
# Create directory if needed
mkdir -p docs/context

# Write/update after each Phase 4 (COMMIT) and at orchestration start
# The file should always reflect the current state of execution
```

**The file is NOT committed to git** — a working document, cleaned up after the PR is created (or left for the next session if interrupted).

## 6.5. Plan Persistence (Context Recovery)

Approved plans and execution state persist to `docs/` for recovery after compaction or session interruption.

### What Gets Persisted

|File|Contents|Written When|
|------|----------|-------------|
|`docs/plans/active-plan.md`|The adversarially-reviewed, user-approved implementation plan|After plan review gate PASS + user approval|
|`docs/context/project-context.md`|Project Context Document (tooling, completed WUs, patterns)|After each Phase 4 COMMIT|
|`docs/context/execution-state.md`|Current work unit, phase, retry count|After each phase transition|

### Writing the Approved Plan

Once the Plan Review Gate AND the user approve a plan, persist immediately:

```bash
mkdir -p docs/plans

# Write the approved plan with metadata header
cat > docs/plans/active-plan.md << 'PLAN_EOF'
# Active Plan
<!-- approved: <timestamp> -->
<!-- gate-iterations: <N> -->
<!-- user-approved: true -->
<!-- status: in-progress -->

<full plan text including work unit decomposition, DoD items, file scopes, dependencies>
PLAN_EOF
```

### Writing Execution State

After each phase transition, update the execution state:

```bash
cat > docs/context/execution-state.md << 'STATE_EOF'
# Execution State
<!-- updated: <timestamp> -->

## Current Position
- Active work unit: <wu-id>
- Current phase: <IMPLEMENT|VALIDATE|REVIEW|COMMIT>
- Retry count: <0-3>

## Work Unit Status
| WU | Status | Phase | Retries |
|----|--------|-------|---------|
| WU-001 | COMPLETE | COMMITTED | 0 |
| WU-002 | IN-PROGRESS | VALIDATE | 1 |
| WU-003 | PENDING | — | 0 |

## Blocked / Escalated
<any blocked or escalated work units with context>
STATE_EOF
```

### Context Recovery Protocol

On detecting lost context (after compaction or in a new session), read persisted state:

```text
1. Does `docs/plans/active-plan.md` exist with `status: in-progress`?
   - YES → context lost mid-execution; recover
   - NO → no active execution; start fresh
2. Recovery steps:
   a. Read `docs/plans/active-plan.md` — the approved plan
   b. Read `docs/context/project-context.md` — completed work and patterns
   c. Read `docs/context/execution-state.md` — where execution stopped
   d. Run `read docs/plans/active-plan.md and docs/context/execution-state.md to reload state` — reload knowledge base facts
   e. Resume from the current work unit and phase
3. Announce: "Recovered execution context from task documents. Resuming from WU-<id>, Phase <phase>."
```

**When to trigger recovery:** at orchestrated execution start, if `docs/plans/active-plan.md` exists with `status: in-progress` and no plan is in context.

### Cleanup

After the PR is created (or the plan abandoned):

```bash
# Mark plan as completed (cross-platform sed)
if [[ "$OSTYPE" == "darwin"* ]]; then
  sed -i '' 's/status: in-progress/status: completed/' docs/plans/active-plan.md
else
  sed -i 's/status: in-progress/status: completed/' docs/plans/active-plan.md
fi

# Archive execution state (don't delete — useful for post-mortem)
mv docs/context/execution-state.md docs/context/execution-state-<timestamp>.md

# Project context can be kept for reference
```

## 7. Human Checkpoints (Proactive)

Human checkpoints are **planned pauses**, not reactive escalations, defined in the spec before execution.

### When to Set Checkpoints

- After WUs that change database schemas or modify security-sensitive code
- After the first WU in a new architectural pattern
- Before any destructive or irreversible operation
- At natural boundaries the human named in the issue
- Before WUs that depend on external services (APIs, SDKs requiring credentials)
  - Present: service name, required env vars, how to obtain credentials
  - Ask: "Do you have these configured? [Y/n]"

### Checkpoint Report Format

At a checkpoint, present this report and **wait for explicit human approval**:

```markdown
## Checkpoint: <checkpoint-name>

### Completed Work Units
| WU | Title | Status | Review |
| --- | --- | --- | --- |
| WU-001 | Schema migration | PASS | Adversarial PASS |

### Key Decisions Made
- <decision-1>: <rationale>
- <decision-2>: <rationale>

Record significant decisions persistently with `record decision: # "<decision>: <rationale>"` so they survive compaction and are available across sessions.

### What Comes Next
- WU-003: <description>
- WU-004: <description>

### Questions for Human (if any)
- <question>

---
**Action required**: Reply to continue, or provide feedback to adjust course.
```

**Do NOT continue past a checkpoint without human response.** A gate, not a notification.

## 8. Final Comprehensive Review

After ALL work units are committed, run a final comprehensive review across the whole change set — it catches the cross-unit issues per-unit reviews miss.

### Final Review Checklist

```bash
# 1. Combined diff — see the full picture
git diff main..HEAD

# 2. Full test suite — not just changed files
npx vitest run

# 3. Type check — catch cross-unit type conflicts
npx tsc --noEmit

# 4. Lint — catch cross-unit style issues
npx eslint .

# 5. Coverage — verify overall coverage thresholds
if [ -f .coverage-thresholds.json ]; then
  CMD=$(node -e "console.log(JSON.parse(require('fs').readFileSync('.coverage-thresholds.json','utf-8')).enforcement.command)")
  eval "$CMD"
fi

# 6. Commit history — verify clean, logical commits
git log main..HEAD --oneline
```

### Cross-Unit Integration Checks

- [ ] No duplicate or conflicting imports across WUs
- [ ] No conflicting type definitions
- [ ] No overlapping test fixtures
- [ ] API contracts between WUs consistent
- [ ] No leftover TODO/FIXME markers
- [ ] File scope respected (no unexpected changes)
- [ ] SERVICE-INVENTORY.md up to date with created services

### Final Report Format

```markdown
## Final Comprehensive Review

### Overall Verdict: PASS / FAIL

### Work Units Summary
| WU | Title | Impl | Validate | Review | Commit |
| --- | --- | --- | --- | --- | --- |
| WU-001 | <title> | Done | Pass | Pass | <sha> |

### Quality Gates
- [ ] All tests pass
- [ ] Type check clean
- [ ] Lint clean
- [ ] Coverage thresholds met
- [ ] No cross-unit integration issues

### Remaining Issues
<any issues found during final review>

### Ready for PR: YES / NO
```

## 8.4. Acceptance Gate (before knowledge capture)

After the final review passes but BEFORE `self-reflect`, run the **Acceptance
Gate** if a requirements document exists for this work.

Final review verifies construction (tests, types, lint, coverage, cross-unit
integration) — not whether the running system delivers what the operator
approved. Different question, different oracle, asked nowhere else.

```text
## Acceptance Gate

Final review PASSED. Running acceptance against the requirements baseline...

/acceptance docs/requirements/<date>-<slug>-requirements.md

Verdict: ACCEPTED | ACCEPTED (with waivers) | REJECTED | INCOMPLETE
```

**Rules:**

- **Gated by the artifact.** A requirements document exists → run the gate. No
  document → the task was Simple, nothing to verify. Do not invent a baseline to
  justify skipping, nor a UAT pass for a bug fix.
- **Waivers exist, but only if the approved document already carries them.** Some
  behaviour is unobservable by an agent (physical output, a third party's system,
  thirty-day uptime, prose quality). The human waives such items **at
  requirements approval**, each with a named substitute the reviewer verifies.
  An agent cannot waive at gate time; a missing credential or unreachable
  environment is a blocker (INCOMPLETE), never a waiver.
- **Fresh reviewer.** Spawn the `qa-agent` as a new instance. Do NOT hand it the
  plan, the DoD items, the diff, or the project context document — only the
  requirements document and a reachable system.
- **REJECTED** → defects become new work units through the normal 4-phase loop.
  Acceptance found the defect by using the product, so the fix still meets its
  contract and still runs adversarial review. Re-run acceptance on the failed
  items only, at the new commit.
- **INCOMPLETE** → escalate to the human with the blocker and options. Never a
  soft pass.
- **ACCEPTED** → proceed to 8.5 knowledge capture, then PR.

The PR is not marked ready until the verdict is ACCEPTED. See
`skills/acceptance-gate/SKILL.md` and `rubrics/acceptance-review-rubric.md`.

## 8.5. Pre-PR Knowledge Capture (MANDATORY)

After the final review passes but BEFORE creating the PR, run `/self-reflect` to extract implementation insights, debugging discoveries, and architectural decisions into the knowledge base while context is freshest — by merge time the agent's context may be gone, and the insights exist NOW.

```text
## Pre-PR Knowledge Capture

Final review PASSED. Before creating the PR, extracting learnings...

/self-reflect

Learnings captured: [N] items added to knowledge base.
Committing knowledge base updates...
Proceeding to PR creation.
```

**Knowledge base changes are part of the PR.** Commit self-reflect's updates alongside the implementation so learnings land atomically with the code. Do NOT defer them to a separate PR or post-merge step.

## 9. Recovery Protocol

When things go wrong in the 4-phase loop, follow this recovery.

### Step 1: DIAGNOSE

Identify what failed and gather evidence:

```bash
# Capture the failure
# - Which phase failed? (IMPLEMENT, VALIDATE, REVIEW)
# - What was the error message or FAIL reason?
# - Which DoD items are affected?
```

### Step 2: CLASSIFY

Categorize the failure:

|Classification|Description|Action|
|---|---|---|
|**Fixable**|Clear error, known fix|Retry with specific fix instructions|
|**Ambiguous**|Unclear root cause|Investigate first|
|**External**|Dependency, access, environment|Escalate immediately|

### Step 3: RETRY (max 3 attempts)

For fixable and ambiguous failures:

1. **Attempt 1**: Fix the specific issue, re-run from Phase 1
2. **Attempt 2**: Same failure → try an alternative approach
3. **Attempt 3**: Still failing → gather all evidence for escalation

Track retry count:

```bash
# Add label: <task-id> retry:1  # or retry:2, retry:3
```

### Step 4: ESCALATE

After 3 failed attempts, escalate with full context:

```markdown
## Escalation: Work Unit <wu-id> Failed After 3 Attempts

### Failure History
| Attempt | Phase | Error | Fix Tried |
| --- | --- | --- | --- |
| 1 | VALIDATE | Tests fail: auth.test.ts:34 | Fixed mock setup |
| 2 | REVIEW | DoD #3 not met: missing edge case | Added edge case test |
| 3 | VALIDATE | Type error in cross-module import | Restructured imports |

### Root Cause Assessment
<why this keeps failing>

### Options
1. <option-1>
2. <option-2>
3. Abandon this work unit and restructure

### Recommendation
<which option and why>
```

## 10. Anti-Patterns

Explicit DON'Ts; violating any undermines the orchestration pattern.

|#|Anti-Pattern|Why It's Wrong|What to Do Instead|
|---|---|---|---|
|1|**Self-certifying** — believing the coder's "tests pass"|Subagents hallucinate or skip tests|Orchestrator validates independently|
|2|**Skipping adversarial review** — "the code looks fine"|Inspection misses spec violations|Review against DoD items|
|3|**Reusing a reviewer** after FAIL|Anchoring bias|New reviewer instance, no prior context|
|4|**Passing previous findings to a new reviewer**|Same anchoring bias|Pass only: spec, DoD items, diff|
|5|**Trusting file scope claims**|Subagents may edit out-of-scope files|`git diff --name-only`, verify each file|
|6|**Combining phases** — "implement and validate in one step"|Kills validation's independence|Each phase a distinct step, own output|
|7|**Continuing past a checkpoint without human response**|Defeats the checkpoint|Wait; if urgent, escalate — don't skip|
|8|**Skipping final comprehensive review** — "all units passed individually"|Per-unit reviews miss cross-unit issues|Run the final review after all units commit|
|9|**Skipping coverage enforcement** — "coverage doesn't matter"|Low coverage = untested paths|Read .coverage-thresholds.json, run the enforcement command, block on failure|
|10|**Building UI components in isolation** — never wired into the app|Unrendered components are unreachable|Plan includes integration WUs wiring into the app shell|
|11|**Proceeding without external credentials**|Runtime failure, 10+ commits in|Checkpoint before external-service WUs|
|12|**Advisory quality gates** — FAIL treated as a suggestion|Equivalent to skipping the gate|Gates are state transitions: FAIL means retry or escalate, never skip|
|13|**Using `--no-verify`** — bypassing pre-commit hooks|Hooks catch lint and type errors first|Never use `--no-verify`. Fix the underlying issue.|
|14|**Skipping design review gate after brainstorming** — straight to writing-plans|Builds on unreviewed designs|Run the 5-agent design review gate between brainstorming and planning|
|15|**Skipping plan review gate** — presenting an unreviewed plan|Gaps and scope creep reach implementation|Run the 3-reviewer plan review gate before presenting any plan|

## Quick Reference: Orchestrator Checklist

Before execution (Plan Validation):

- [ ] Run pre-flight checklist (architecture, dependencies, API contracts, security, UI/UX, external deps)
- [ ] Verify all required plan sections are present

For each work unit:

- [ ] Spawn coding subagent with spec, DoD, file scope, **Project Context Document**
- [ ] **Independently** run: tsc, eslint, vitest, coverage enforcement (do NOT ask subagent)
- [ ] Verify file scope with `git diff --name-only`
- [ ] Spawn **fresh** adversarial reviewer with spec and DoD
- [ ] PASS: commit with DoD verification in message
- [ ] FAIL: fix → re-validate → spawn **new** reviewer (max 3 retries, then ESCALATE)
- [ ] Human checkpoint: present report and wait
- [ ] Update task status, and **SERVICE-INVENTORY.md** if services/factories/modules were created
- [ ] Update **Project Context Document** with completed work unit

Quality Gate Rules:

- [ ] VALIDATE → REVIEW: ONLY if ALL checks pass (tests, coverage, types, lint, file scope)
- [ ] REVIEW → COMMIT: ONLY if adversarial review returns PASS
- [ ] FAIL at any gate: retry (max 3), then ESCALATE — never skip
- [ ] Re-review after fix: MUST use FRESH reviewer (new instance, no memory)

After all work units:

- [ ] Final comprehensive review (with coverage enforcement), then final report
- [ ] Verify SERVICE-INVENTORY.md is complete
- [ ] Run the acceptance gate against the requirements document (or record N/A for Simple tasks)
- [ ] Acceptance verdict ACCEPTED — REJECTED defects resolved and re-accepted, INCOMPLETE escalated and decided
- [ ] Run `/self-reflect` to capture learnings (BEFORE PR creation)
- [ ] Commit knowledge base updates (included in the PR)
- [ ] Proceed to PR creation
