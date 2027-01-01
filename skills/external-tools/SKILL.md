---
name: external-tools
description: Delegate implementation and review to external AI CLI tools (Codex, Gemini) with cross-model adversarial review.
auto_activate: false
triggers:
  - "use external tools"
  - "delegate to codex"
  - "delegate to gemini"
  - "cross-model review"
---

# External Tools Skill

## Purpose

Delegates implementation and review to external AI CLI tools for cheaper models and cross-model adversarial review. Three principles: **one job per invocation** (implements OR reviews, never self-validates), **minimal permissions** (sandboxed to the task's working directory, only the tool's own API key), **the orchestrator verifies independently** (tools report facts; the orchestrator judges pass/fail).

## Prerequisites

### Required Tools

|Tool|Install|Auth|
|---|---|---|
|OpenAI Codex CLI|`npm i -g @openai/codex`|API key or ChatGPT subscription|
|Google Gemini CLI|`npm i -g @google/gemini-cli`|Google login (free 1K req/day) or API key|

Optional; the skill adapts to availability.

### Configuration

Per-project `docs/external-tools.yaml` (if absent, external tools are not used):

```yaml
adapters:
  codex:
    enabled: true
    model: "gpt-5.3-codex"
    timeout_seconds: 300
    sandbox: docker          # docker | platform | none
  gemini:
    enabled: true
    model: "pro"
    timeout_seconds: 300
    sandbox: docker
routing:
  default_implementer: "cheapest-available"
  escalation_order: ["codex", "gemini", "claude"]
budget:
  per_task_usd: 2.00
  per_session_usd: 20.00
```

## Quick Reference

### Health Check

```bash
adapters/codex.sh health   # Codex
adapters/gemini.sh health  # Gemini
```

Returns JSON with `status: "ready|degraded|unavailable"`.

### Implement

```bash
adapters/codex.sh implement \
  --worktree "/tmp/ext-codex-task-42" \
  --prompt-file "/private/tmp/xt-abc123/prompt.md" \
  --attempt 1 \
  --timeout 300
```

### Review

```bash
adapters/gemini.sh review \
  --worktree "/tmp/ext-codex-task-42" \
  --rubric-file "./rubrics/external-tool-review-rubric.md" \
  --spec-file "/private/tmp/xt-abc123/spec.md" \
  --timeout 300
```

All commands return a uniform JSON envelope, facts only (exit code, files changed, cost, duration); the orchestrator interprets -- adapters never self-judge.

## Workflow: Routing & Dispatch

### Phase 0: Tool Discovery (Health Checks)

Checked **per task dispatch**, not just at session start: a tool `ready` five minutes ago may now be `unavailable` -- auth tokens expire, networks change, rate limits reset.

```bash
for adapter in adapters/*.sh; do
  result=$("$adapter" health)
  # status: ready | degraded | unavailable
done
```

```python
available_tools = [t for t in adapters if t.health() == "ready"]
```

### Phase 1: IMPLEMENT (External Tool or Claude)

If an external tool implements:

1. **Create worktree** -- `git worktree add "$WORKTREE_PATH" -b "external/$TOOL/$TASK_ID"`
2. **Package context** -- relevant files, spec, acceptance criteria into a prompt file in a temp dir (mode 700, trap cleanup), token-budgeted to the window
3. **Invoke** -- `safe_invoke()` with timeout wrapper; capture JSON
4. **Scope check** -- revert any change outside the declared file scope
5. **Capture output** -- facts only: exit code, files changed, diff stats, cost, duration

If Claude implements, use the existing `Task()` mechanism unchanged.

### Phase 2: VALIDATE (Always Orchestrator -- Unchanged)

The orchestrator independently runs all quality gates:

- `npm test` / `npx vitest run`
- `npx tsc --noEmit`
- `npx eslint <changed-files>`
- Coverage enforcement via `.coverage-thresholds.json`
- File scope verification via `git diff --name-only`

**Never trust the implementer's self-report.**

### Phase 3: ADVERSARIAL REVIEW (Cross-Model)

The writer is always reviewed by a **different model**.

|Implementer|Reviewer 1|Reviewer 2|
|---|---|---|
|Codex|Gemini (via adapter)|Claude (via Task)|
|Gemini|Codex (via adapter)|Claude (via Task)|
|Claude|Codex (via adapter)|Gemini (via adapter)|

The adapter's `review` command returns the raw log; the orchestrator reads it and judges -- the adapter never returns a pass/fail verdict.

### Phase 4: COMMIT (Unchanged)

After passing adversarial review:

1. Merge the worktree branch into the working branch
2. Clean up the worktree (`git worktree remove`)
3. Log the session for self-reflection
4. Commit with DoD verification in the commit message

## Escalation Model (Availability-Aware)

Per line: implement, then orchestrator validates + cross-model review; FAIL routes onward.

### Scenario 1: Two External Tools Available (5 attempts max)

- A (attempt 1) -> B + Claude review -> FAIL -> feedback to A
- A (attempt 2, with feedback) -> B + Claude review -> FAIL -> escalate to B
- B (attempt 1, with A's branch) -> A + Claude review -> FAIL -> feedback to B
- B (attempt 2, with feedback) -> A + Claude review -> FAIL -> escalate to Claude
- Claude (both branches) -> A + B review -> FAIL -> alert user with all branches, findings, CI results

**Worst case: A(2) + B(2) + Claude(1) = 5 attempts before user alert.**

### Scenario 2: One External Tool Available (3 attempts max)

- A (attempt 1) -> Claude review -> FAIL -> feedback to A
- A (attempt 2, with feedback) -> Claude review -> FAIL -> escalate to Claude
- Claude (A's branch) -> A review -> FAIL -> alert user

**Worst case: A(2) + Claude(1) = 3 attempts before user alert.**

### Scenario 3: No External Tools Available

Existing SDLC Agents behavior unchanged: Claude implements via `Task()`, standard adversarial review (fresh `Task()` instance).

## Routing Logic

Cheapest available implementer, per task:

```python
available_tools = [t for t in adapters if t.health() == "ready"]

if len(available_tools) == 2:
    implementer = cheapest(available_tools)
    reviewers = [other_tool, claude]
    escalation = [implementer, other_tool, claude, user]
elif len(available_tools) == 1:
    implementer = available_tools[0]
    reviewers = [implementer, claude]  # mutual review
    escalation = [implementer, claude, user]
else:
    # pure SDLC Agents, no change
    implementer = claude
    reviewers = [claude_fresh_task]
    escalation = [claude, user]
```

**Selection criteria for `cheapest()`**:

1. Lower estimated cost per invocation (model pricing, average token usage from session logs)
2. On tie, higher historical success rate for this task type
3. No historical data -> prefer Gemini (free tier) over Codex

## Prompt File Format

The prompt file is the tool's only interface; it must be **self-contained** -- no access to task documents, knowledge base, or conversation history.

```markdown
# Task: [task title]

## Acceptance Criteria
- [ ] criterion 1
- [ ] criterion 2

## Context
[relevant file contents, token-budgeted]

## Coding Standards
[from the project's CLAUDE.md / coding standards guide]

## Test Expectations
[what tests should pass afterward; test runner command, e.g. npx vitest run]

## Previous Attempt (if retry)
[actionable review feedback -- what to fix]

## Prior Model's Attempt (if escalation)
[diff summary -- what was tried, why it failed]
```

**Token budgeting** (`package_context()` in `_common.sh`):

- Estimate tokens per file: chars/4 heuristic
- Prioritize context: changed files > test files > imports > surrounding context
- Truncate to the model's context budget (configurable per adapter)
- On retry: review feedback summary, not full prior output
- On escalation: prior branch diff summary, not full branch

## Error Handling

`exit_code != 0` sets `error_type`, which picks the orchestrator's response:

|Error Type|Orchestrator Action|
|---|---|
|`tool_not_installed`|Skip adapter, try next in escalation chain|
|`auth_expired`|Escalate to user with setup instructions|
|`auth_missing`|Escalate to user with setup instructions|
|`network_error`|Retry with exponential backoff, then skip adapter|
|`rate_limited`|Wait and retry (respect Retry-After if provided)|
|`timeout`|Retry once with increased timeout, then skip adapter|
|`context_too_large`|Reduce context via `package_context()`, retry|
|`cost_limit_exceeded`|Skip adapter, alert user about budget status|
|`tool_crash`|Retry once, then skip adapter|
|`output_parse_error`|Log raw output for debugging, treat as failure|

**General rules:**

- "Skip adapter" means move to the next tool in the escalation chain, not abort the task
- All errors log to `~/.claude/sessions/` for self-reflection
- Auth errors always escalate to the user -- the orchestrator cannot fix credentials
- Network and rate-limit errors are transient failures (backoff + retry)

## Budget Enforcement

Two circuit breakers cap cost.

### Per-Task Budget (`per_task_usd`)

Checked before each invocation:

```
if task_cost_so_far + estimated_cost > per_task_usd:
    error_type = "cost_limit_exceeded"
    skip adapter, try next in escalation chain (or Claude)
```

Default: `$2.00` per task.

### Per-Session Budget (`per_session_usd`)

Checked before each invocation, across all tasks in the session:

```
if session_cost_so_far + estimated_cost > per_session_usd:
    error_type = "cost_limit_exceeded"
    alert user: "Session budget exhausted. External tools disabled for remaining tasks."
    fall back to Claude for all remaining work
```

Default: `$20.00` per session.

### Cost Tracking

Cost comes post-execution from the adapter's JSON (`cost.input_tokens`, `cost.output_tokens`), converted to USD at model pricing (~15-30% tokenizer variance). v1 measures cost after execution, never caps it beforehand.

## Anti-Patterns

|#|Anti-Pattern|Why It's Wrong|What to Do Instead|
|---|---|---|---|
|1|**Trusting tool self-reports** ("all tests pass", believed unchecked)|Tools hallucinate, skip steps, misread results|Orchestrator runs Phase 2 (VALIDATE) independently; adapter output holds facts only, never verdicts|
|2|**Skipping cross-model review** ("looks fine, commit it")|Bypasses the single-model blind spot this skill exists to catch|Always run Phase 3 with a different model as reviewer; cross-model review is mandatory|
|3|**Running without timeout** (no `safe_invoke()` wrapper)|A hung CLI blocks the pipeline|Always use `safe_invoke()` with the configured `timeout_seconds`; handle timeout as a retryable error|
|4|**Passing the full environment** (tool inherits orchestrator env vars)|Leaks API keys, session tokens, internal state|Use `env -i` to pass only `HOME`, `PATH`, and the tool's own API key; see Minimal Environment in the design doc|
|5|**Working in the main repo** (no worktree)|Concurrent invocations corrupt state; failed attempts leave dirty files|Always create an isolated git worktree per invocation; merge only after all phases pass|

## Logging

All adapter invocations write a structured log entry to `~/.claude/sessions/`:

```
Session log entry: timestamp, tool, command, model, attempt; prompt content hash;
output JSON (facts: exit code, files changed, cost); CI gate results (Phase 2);
review output (Phase 3); outcome: success | retry | escalated | user_alert;
cost (tokens used, estimated USD)
```

These logs feed `/self-reflect`; the knowledge base accumulates routing intelligence:

- **Patterns**: "Codex excels at single-file TypeScript implementations"
- **Gotchas**: "Gemini tends to skip error handling in async functions"
- **Routing decisions**: "Route database migration tasks directly to Claude (external tools fail 80%)"
