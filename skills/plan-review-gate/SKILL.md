---
name: plan-review-gate
description: Automatic adversarial review gate — spawns 3 independent reviewers in parallel after any plan is drafted; all must PASS before presenting to the user.
auto_activate: true
triggers:
  - "plan drafted"
  - "implementation plan created"
  - after:writing-plans
  - after:orchestrated-execution:plan-validation
---

# Plan Review Gate

**Core principle**: No plan reaches the user without surviving independent adversarial scrutiny.

## Purpose

Three independent adversarial reviewers in parallel — Feasibility, Completeness, Scope & Alignment, each a fresh `Task()` instance. ALL must PASS; on failure the planner revises and resubmits to fresh instances, until consensus or max iterations.

## Activation Triggers

Auto-activates when: (1) an implementation plan is drafted (by planner, explorer, or orchestrator); (2) the `writing-plans` skill completes a plan; (3) the orchestrator's plan validation phase produces a plan for review; (4) user explicitly requests `/plan-review <path-to-plan>`.

**Do NOT use for** trivial changes (single-file bug fixes, copy edits, config tweaks). Gate review warrants at least 2 work units or 3+ files touched.

## The 3 Adversarial Reviewers

Each reviewer is a fresh `Task()` instance with read-only codebase access; verdicts are binary PASS/FAIL with cited evidence, findings only.

### Reviewer 1: Feasibility

Can the plan be executed against the real codebase? Criteria: Feasibility Reviewer Prompt.

### Reviewer 2: Completeness

Does the plan address every aspect of the user's request? Criteria: Completeness Reviewer Prompt.

### Reviewer 3: Scope & Alignment

Is the plan right-sized for what the user asked? Criteria: Scope & Alignment Reviewer Prompt.

## Reviewer Isolation Rules

**Mandatory** — violating any invalidates the review.

1. **Fresh instances only.** Each reviewer is a new `Task()` instance — never resumed, no prior context.
2. **No cross-reviewer visibility.** No reviewer sees another's output. Ever.
3. **Read-only codebase access.** Reviewers read files, run grep/glob, modify nothing.
4. **No prior findings on re-review.** Fresh instances, zero knowledge of previous findings.
5. **Input is limited to** the plan text, the user's original request, and the codebase (read-only tools).

## Workflow

```text
1. Plan drafted by planner/explorer/orchestrator
2. Spawn 3 adversarial reviewers in PARALLEL (fresh Task() instances)
3. Collect all 3 verdicts
4. IF all PASS --> present plan to user with gate approval summary
5. IF any FAIL --> planner reads ALL feedback, incorporates changes OR documents why feedback doesn't apply, then 3 NEW reviewer instances re-review (never reuse -- prevents anchoring); repeat from step 3
6. Max 3 iterations --> present plan with remaining issues for user decision
```

### Phase 1: Spawn Reviewers (Parallel)

```typescript
// `requirementsDoc` is the frozen requirements baseline — the scope authority for
// every reviewer, passed to all three so Feasibility and Completeness can tell
// "out of scope" from "unbuildable".
const [feasibilityResult, completenessResult, scopeResult] = await Promise.all([
  Task({
    subagent_type: "general-purpose",
    description: "Feasibility review",
    prompt: feasibilityReviewPrompt(planText, userRequest, requirementsDoc),
  }),
  Task({
    subagent_type: "general-purpose",
    description: "Completeness review",
    prompt: completenessReviewPrompt(planText, userRequest, requirementsDoc),
  }),
  Task({
    subagent_type: "general-purpose",
    description: "Scope & Alignment review",
    prompt: scopeAlignmentReviewPrompt(planText, userRequest, requirementsDoc),
  }),
]);
```

### Phase 2: Evaluate Gate

```text
IF all three .verdict === "PASS": GATE APPROVED, present plan to user.
ELSE: consolidate all FAIL findings, pass to planner, increment iteration counter.
  IF iterations >= 3: present plan with remaining issues to user.
  ELSE: spawn fresh reviewers on revised plan.
```

### Phase 3: Iteration (on FAIL)

1. Planner receives consolidated feedback from ALL reviewers (both PASS and FAIL), revises the plan, addressing each FAIL finding explicitly
2. Per finding, planner **fixes it** (resolves it in the plan) or **rebuts it** (documents why it is incorrect or not applicable, with evidence)
3. Spawn 3 entirely new `Task()` instances for re-review
4. New reviewers see ONLY the revised plan and original request — NOT previous findings

### Phase 4: Escalation (after 3 iterations)

If the gate has not achieved consensus after 3 iterations:

````markdown
## Plan Review Gate: ESCALATION REQUIRED (3/3 iterations exhausted)

### Remaining Blocking Issues

#### Feasibility
- [issue with evidence]

#### Completeness
- [issue with evidence]

#### Scope & Alignment
- [issue with evidence]

### Iteration History
| Iteration | Feasibility | Completeness | Scope & Alignment |
|---|---|---|---|
| 1 | FAIL | PASS | FAIL |
| 2 | PASS | PASS | FAIL |
| 3 | PASS | PASS | FAIL |

### Options
1. **Override** — Proceed as-is (remaining issues become known risks)
2. **Revise** — Keep iterating on the plan manually
3. **Simplify** — Reduce scope to drop contentious items
4. **Cancel** — Abandon this plan, start fresh

Choose an option or provide additional context.
````

## Reviewer Prompts

### Feasibility Reviewer Prompt

````markdown
You are the FEASIBILITY REVIEWER for a plan review gate.

## Mode
Adversarial — FIND FAILURES, not approval.

## Rubric
Follow: ./rubrics/plan-review-rubric-adversarial.md (Feasibility section)

## User's Original Request
${userRequest}

## Requirements Baseline (frozen — the authority on scope)
${requirementsDoc}

## Plan Under Review
${planText}

## Your Task
Against the real codebase: (1) file paths exist — glob/grep each one, fabricated = BLOCKING FAIL; (2) dependency ordering — no circular or forward refs, nothing depending on later-created things (BLOCKING FAIL); (3) technical approach — plan's patterns, libraries, conventions match the code it touches (BLOCKING FAIL); (4) unstated assumptions — no silent dependence on services, config, or infrastructure that doesn't exist (BLOCKING FAIL); (5) file scope realistic — each work unit achievable without cascading changes (WARNING).

## Rules
EACH criterion checked; cite file:line or glob results for PASS, gaps for FAIL. Any single BLOCKING issue = overall FAIL. NO prior-review context: judge fresh, ignore other reviewers. Findings only — no suggestions.

## Output Format
Per-reviewer format defined in the skill.
````

### Completeness Reviewer Prompt

````markdown
You are the COMPLETENESS REVIEWER for a plan review gate.

## Mode
Adversarial — FIND GAPS, not approval.

## Rubric
Follow: ./rubrics/plan-review-rubric-adversarial.md (Completeness section)

## User's Original Request
${userRequest}

## Requirements Baseline (frozen — the authority on what "complete" means)
${requirementsDoc}

## Plan Under Review
${planText}

## Your Task
Every aspect of the request covered? (1) requirement mapping — every distinct user requirement maps to a plan item, missing = BLOCKING FAIL; the **Requirements Baseline** is authoritative (the request may be terser), so every item under `## Behaviour`, `## Constraints`, `## Done when` maps to one; (2) verification steps — each change has a test, assertion, or manual check, missing = BLOCKING FAIL; (3) edge cases — error scenarios, empty states, boundary conditions, obvious gaps = BLOCKING FAIL; (4) rollback/backward compatibility — what if changes need reverting? (WARNING); (5) cross-file integration — files importing or depending on changed files accounted for (BLOCKING FAIL).

## Rules
EACH criterion checked; cite specific user requirements and plan items as evidence. Any single BLOCKING issue = overall FAIL. NO prior-review context: judge fresh, ignore other reviewers. Findings only — no suggestions.

## Output Format
Per-reviewer format defined in the skill.
````

### Scope & Alignment Reviewer Prompt

````markdown
You are the SCOPE & ALIGNMENT REVIEWER for a plan review gate.

## Mode
Adversarial — FIND MISALIGNMENT, not approval.

## Rubric
Follow: ./rubrics/plan-review-rubric-adversarial.md (Scope & Alignment section)

## User's Original Request
${userRequest}

## Requirements Baseline (frozen — the authority on scope)
${requirementsDoc}

## Plan Under Review
${planText}

## Your Task
Right-sized for what the user asked? (1) matches user request — solves what was asked, not what the planner found interesting, divergence = BLOCKING FAIL; (2) no scope creep — features, abstractions, refactoring beyond the request = BLOCKING FAIL; (3) no under-scoping — obvious implications omitted = BLOCKING FAIL; (4) complexity proportional — solution complexity matches problem complexity (WARNING); (5) no simpler alternative missed (WARNING).

**Measure items 1 and 2 against the Requirements Baseline, not your reading of the request.** "Beyond what was requested" means beyond the baseline's stated behaviour and constraints:

- A plan item implementing what the baseline lists under **Out of scope** = scope creep, BLOCKING FAIL, even if a real improvement.
- A plan item the baseline's **Done when** list depends on is in scope even if the request did not spell it out — under-scoping = BLOCKING FAIL.

Do not flag baseline items as creep: the baseline is frozen; reopening it is a scope change for the human, not a review finding.

## Rules
EACH criterion checked; cite the user's request and plan scope as evidence. Any single BLOCKING issue = overall FAIL. NO prior-review context: judge fresh, ignore other reviewers. Findings only — no suggestions.

## Output Format
Per-reviewer format defined in the skill.
````

## Output Formats

### Per-Reviewer Output

Each reviewer outputs exactly:

```markdown
## [Reviewer Name] — [PASS/FAIL]

### Evidence
- [Finding]: [file:line reference or specific gap with evidence]

### Verdict
[PASS: All criteria met — no blocking issues found]
OR
[FAIL: {numbered list of blocking issues with evidence}]
```

### Consolidated Gate Output (All PASS)

```markdown
## Plan Review Gate — APPROVED (iteration N of 3)

| Reviewer | Verdict | Key Finding |
|---|---|---|
| Feasibility | PASS | All file paths verified, deps ordered correctly |
| Completeness | PASS | All N requirements mapped to plan items |
| Scope & Alignment | PASS | Plan matches user request, no scope creep |

Plan is ready for user review.
```

### Consolidated Gate Output (Any FAIL)

```markdown
## Plan Review Gate — REVISION NEEDED (iteration N of 3)

| Reviewer | Verdict | Blocking Issues |
|---|---|---|
| Feasibility | PASS | — |
| Completeness | FAIL | 2 blocking issues |
| Scope & Alignment | FAIL | 1 blocking issue |

### Blocking Issues (MUST ADDRESS)

#### Completeness Reviewer
1. **Missing requirement mapping**: user asked for X, no plan item addresses it
2. **No verification for WU-003**: plan item has no test or assertion

#### Scope & Alignment Reviewer
1. **Scope creep**: WU-005 adds caching layer not requested

**Iteration**: N of 3
**Action Required**: Planner must address all blocking issues and resubmit.
```

## Anti-Patterns

1. **Reusing reviewer instances** — passing findings to the next cycle. Anchoring bias: the reviewer chases old findings instead of reviewing fresh → spawn new `Task()` instances, no prior context.
2. **Cross-reviewer contamination** — sharing one reviewer's output with another → destroys independence; each reviewer sees only plan, user request, codebase.
3. **Treating FAIL as advisory** — "the issues are minor". Undermines the gate → FAIL means revise and re-review. No exceptions.
4. **Skipping the gate for "simple" plans** — "this is straightforward". Simplicity is what the gate validates → 2+ work units or 3+ files touched means run the gate.
5. **Planner self-reviewing** — the plan's author reviews it (confirmation bias) → reviewers must be separate `Task()` instances from the planner.
6. **Unlimited iterations** — "keep reviewing until it passes". After 3 rounds it is likely a fundamental plan problem → max 3 iterations, then escalate with full context.
7. **Partial re-review** — only the failed reviewer re-run. Others may fail on the revised plan → all 3 reviewers re-run every iteration (fresh instances).

## Integration Points

### Upstream (inputs to this gate)

- `writing-plans` skill — produces plans feeding this gate
- `orchestrated-execution` plan validation — pre-flight checklist, runs before this gate
- Direct drafting by planner/explorer agents

### Downstream (after gate approval)

- Plan presented to user for final approval
- **After user approval**: persist to `docs/plans/active-plan.md` (see Plan Persistence)
- User-approved plan flows to `orchestrated-execution` for the 4-phase execution loop; work unit decomposition and implementation begin

### Plan Persistence

Once gate AND user approve, persist the plan so it survives context compaction:

```bash
mkdir -p docs/plans

# Write with metadata header
cat > docs/plans/active-plan.md << 'PLAN_EOF'
# Active Plan
<!-- approved: <timestamp> -->
<!-- gate-iterations: <N> -->
<!-- user-approved: true -->
<!-- status: in-progress -->

<full approved plan text>
PLAN_EOF
```

An agent that loses context mid-execution re-reads the plan from disk instead of re-running the gate. See `orchestrated-execution` Section 6.5.

### Relationship to Design Review Gate

`design-review-gate` validates _design documents_ with 5 specialist agents (PM, Architect, Designer, Security, CTO) and APPROVED/NEEDS_REVISION verdicts; this gate validates _implementation plans_ with 3 adversarial reviewers and binary PASS/FAIL verdicts. Complementary, in order:

1. Design review gate validates _what_ to build
2. Plan review gate validates _how_ to build it
3. Orchestrated execution validates _that_ it was built correctly

## Success Criteria

- [ ] All three reviewers return PASS
- [ ] Blocking issues resolved with evidence
- [ ] Plan presented to user with gate approval summary
- [ ] Reviewer isolation maintained (fresh instances, no cross-contamination)
- [ ] Gate completed within 3 iterations

## Related Skills

- `design-review-gate` — Validates design documents before planning begins
- `orchestrated-execution` — Executes approved plans via the 4-phase loop
- `writing-plans` — Produces plans feeding this gate

## Rubric Reference

Reviewers follow: `./rubrics/plan-review-rubric-adversarial.md`

Distinct from the collaborative `rubrics/plan-review-rubric.md` (CTO Agent, non-adversarial); see that file for scoring and evidence requirements.
