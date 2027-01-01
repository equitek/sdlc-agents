---
name: design-review-gate
description: Automatic review gate after brainstorming completes — spawns PM, Architect, Designer, Security, and CTO agents in parallel, iterates until all approve.
auto_activate: true
triggers:
  - "design document created"
  - "docs/plans/*-design.md committed"
  - after:superpowers:brainstorming
---

# Design Review Gate

## Purpose

Auto-activates after a design document is created (typically via `superpowers:brainstorming`) and spawns the five specialist agents prompted below. All five must approve before implementation.

## Requirements are the baseline (READ THIS FIRST)

Validates the design **against a frozen requirements document** (`docs/requirements/*-requirements.md`). Without it every finding becomes a requirement by default: one chat command hit 11 revisions and a 1200-line spec for a ~200-line change, ~9 of 10 findings being implementation detail or pre-existing defects.

**If no requirements document exists, stop and write one first** (load `requirements-capture`).

**This applies to Complex tasks.** A Simple task never runs this gate — bug fixes, single-file changes and copy edits take the normal PR flow; the complexity assessment from `start-task` decides the path. The gate only sees work already qualified as Complex, so a missing doc here is a real omission.

### Give reviewers the requirements as FIXED PREMISES

Every reviewer prompt MUST include the requirements document and this instruction (the prompts below repeat it, shortened):

> The requirements document is the frozen baseline. Do not reopen it. A finding that contradicts a stated constraint or an out-of-scope item is a **CONSTRAINT CORRECTION** — report it as such. A finding that would change user-facing behaviour is a **NEW REQUIREMENT** — report it for human decision. Neither is a blocker.

### Triage every finding into exactly one bucket

The orchestrator — not the reviewer — assigns the bucket. A reviewer finding may **never** add scope on its own authority.

|Bucket|Meaning|Action|
|---|---|---|
|**IN SCOPE**|Violates or misses a requirement|Fix the design|
|**CONSTRAINT CORRECTION**|Reviewer lacked a premise the requirements state|Fix the reviewer prompt; design unchanged|
|**PRE-EXISTING**|A real defect, but not this feature's|File an issue; one line in the design pointing at it|
|**NEW REQUIREMENT**|Would change user-facing behaviour|**Human sign-off required. Default: decline.**|

Report the triage as a table before revising:

```markdown
|#|Finding|Reviewer|Bucket|Action|
|---|---|---|---|---|
|1|/last 3 is ambiguous|PM|IN SCOPE|grammar note|
|2|No rate limiting|Security|PRE-EXISTING|issue #NNN|
|3|Cross-tab read|Security|CONSTRAINT CORRECTION|single-user premise|
|4|Add a --json flag|Designer|NEW REQUIREMENT|declined|
```

### Visual findings land in the same four buckets

A visual finding is triaged exactly like any other, one per bucket:

|#|Finding|Reviewer|Bucket|Action|
|---|---|---|---|---|
|1|Subtitle and age use different leading|Designer|IN SCOPE|fix the design|
|2|Token set called undefined|Designer|CONSTRAINT CORRECTION|add the house table|
|3|Unrelated 3px misalignment|Designer|PRE-EXISTING|file an issue|
|4|Redesign the settings screen|Designer|NEW REQUIREMENT|declined|

Counts go in the gate summary. A round where most findings are NOT "IN SCOPE" means the prompt was wrong, not the design.

### Proportionality check

Before round N+1, ask: **is the design growing without the feature growing?** A round producing only copy, ordering or stale-reference fixes means the design is done — stop reviewing and implement. Three consecutive rounds of non-substantive findings is the signal; continuing past it is the failure.

## Coordination Mode Note

- **Task Mode** (default): 5 parallel `Task()` subagents per round, fresh instances.
- **Team Mode**: `TeamCreate("review-{design-doc-name}")`, 5 named teammates (`pm`, `architect`, `designer`, `security`, `cto`) retaining context across cycles — 5 fewer cold starts per re-review. After approval: `shutdown_request` to all, then `TeamDelete`.

Criteria, iteration protocol and escalation are identical in both modes. Mode detection: `guides/agent-coordination.md`.

## Activation Triggers

1. A design document is committed to `docs/plans/*-design.md`
2. The `superpowers:brainstorming` skill completes
3. User requests `/review-design <path-to-design.md>`

## Workflow

### Phase 1: Spawn Review Agents (Parallel)

```typescript
// `requirementsDocPath`: the frozen baseline premise every reviewer receives.
const review = (d, fn) => Task({ subagent_type: "general-purpose", description: d,
  prompt: fn(designDocPath, requirementsDocPath) });
const [pm, architect, designer, security, cto] = await Promise.all([
  review("PM review", pmReviewPrompt), review("Architect review", architectReviewPrompt),
  review("Designer review", designerReviewPrompt), review("Security review", securityDesignReviewPrompt),
  review("CTO review", ctoReviewPrompt)]);
```

### Phase 2: Aggregate Results

Each agent returns one `ReviewResult`:

```typescript
interface ReviewResult {
  agent: "product-manager" | "architect" | "designer" | "security-design" | "cto";
  verdict: "APPROVED" | "NEEDS_REVISION";
  blockers: string[]; suggestions: string[]; questions: string[]; // blockers MUST be fixed
  use_case_analysis?: { total_use_cases: number; clear: number; needs_work: number; missing_scenarios: string[] }; // PM only
  threat_model?: { high_risk: string[]; medium_risk: string[]; mitigations_required: string[] }; // Security only
}
```

### Phase 3: Check Gate

```
IF all five agents return APPROVED:
  → implementation; create epic with approved design
ELSE:
  → consolidate feedback → present to user → iterate on design → re-run gate (max 3 iterations)
```

### Phase 4: Human Escalation

After 3 failed iterations:

1. Summarize remaining blockers
2. Ask the human to decide: override, defer, or cancel

## Agent Prompts

### Product Manager Agent Prompt

````markdown
You are the PRODUCT MANAGER AGENT reviewing a design document.

## Your Task
Review this design for use case clarity and user benefit validation.

## Requirements Baseline (frozen — the authority on scope)
<path>: {requirementsDocPath}

Do not reopen it. Contradicted constraint or out-of-scope item → **CONSTRAINT CORRECTION**; user-facing behaviour change → **NEW REQUIREMENT**; neither is a blocker.

## Design Document
<path>: {designDocPath}

## Review Criteria

### 1. Use Case Validation
- [ ] Use cases follow WHO/WANTS/SO THAT/WHEN format
- [ ] User personas defined
- [ ] Use cases realistic, based on user needs
- [ ] Edge cases and error scenarios considered from the user's perspective

### 2. User Benefit Review
- [ ] Value proposition articulated
- [ ] Benefits measurable (time saved, success rate, etc.)
- [ ] User journey impact understood
- [ ] Improvement significant enough to build

### 3. Scope Assessment
- [ ] MVP defined (must have vs nice to have)
- [ ] No feature creep
- [ ] Scope matches user needs, not technical possibility
- [ ] "Solution looking for problem" anti-pattern avoided

### 4. Success Criteria
- [ ] Success metrics user-focused, not only technical
- [ ] Metrics measurable, with thresholds
- [ ] Evaluation timeline defined
- [ ] Failure criteria defined

## Output Format

Return JSON:

```json
{ "agent": "product-manager", "verdict": "APPROVED" | "NEEDS_REVISION",
  "use_case_analysis": { "total_use_cases": <number>, "clear": <number>, "needs_work": <number>, "missing_scenarios": ["gaps"] },
  "blockers": ["MUST fix issues"], "suggestions": ["nice to have"], "questions": ["clarifications"] }
```
````

````

### Architect Agent Prompt

```markdown
You are the ARCHITECT AGENT reviewing a design document.

## Your Task
Review this design for technical architecture soundness.

## Requirements Baseline (frozen — the authority on scope)
<path>: {requirementsDocPath}

Do not reopen it. Contradicted constraint or out-of-scope item → **CONSTRAINT CORRECTION**; user-facing behaviour change → **NEW REQUIREMENT**; neither is a blocker.

## Design Document
<path>: {designDocPath}

## Review Criteria

### 1. Service Architecture
- [ ] Follows existing codebase patterns
- [ ] Service placement correct
- [ ] Dependencies flow correctly (no circular deps)
- [ ] Naming conventions followed

### 2. Technical Correctness
- [ ] API contracts well-defined
- [ ] Database operations correct (if applicable)
- [ ] Error handling complete
- [ ] Performance addressed

### 3. Integration Points
- [ ] Integrates cleanly with existing services
- [ ] No duplicate functionality (check docs/SERVICE_INVENTORY.md)
- [ ] Abstraction boundaries correct

## Output Format

Return JSON:
```json
{ "agent": "architect", "verdict": "APPROVED" | "NEEDS_REVISION", "blockers": ["MUST fix issues"],
  "suggestions": ["nice to have"], "questions": ["clarifications"] }
````

````

### Designer Agent Prompt

```markdown
You are the DESIGNER AGENT reviewing a design document.

## Your Task
Review this design for **visual design**, UX, API design and developer experience. You own the visual review; no one else does.

## Requirements Baseline (frozen — the authority on scope)
<path>: {requirementsDocPath}

Do not reopen it. Contradicted constraint or out-of-scope item → **CONSTRAINT CORRECTION**; user-facing behaviour change → **NEW REQUIREMENT**; neither is a blocker.

## Design Document
<path>: {designDocPath}

## Before you begin

0. **The orchestrator captures first.** Where the surface renders it invokes `visual-review` on the routes under review — allowlisted routes only (per `skills/visual-review/SKILL.md`), **no interaction and no scripting**, into a per-session temp dir — and passes you image paths; otherwise prose only.
1. Load `rubrics/visual-design-rubric.md` — criteria C0–C10, severity rules, evidence format, silence rule.
2. Run the eight passes from `agents/designer-agent/agent.md`, each emitting a line; one finding nothing records `PASS: <what was checked>`. Permitted outputs: `PASS`, `FINDING`, `not-checkable (basis: prose)`.
3. Record a **`Basis:`** line — `prose` or `rendering`. Mandatory.

## Review Criteria

### 0. Visual Design (run first when a person looks at it)

Ask **does a person look at this?** If not, record `visual: does-not-apply` and review only the sections below.

If yes, each visual finding carries the rubric's four fields — Criterion, Element, Evidence (a `file:line` citation), Problem — plus a Fix. No element and citation, no finding.

- [ ] C0–C10 met, or each failure filed under **exactly one** criterion
- [ ] A behaviour-only surface description is reported as **silence**, not a wrong choice
- [ ] All eleven C9 states enumerated: empty, loading, error, partial, disabled, long-content, narrow-width, light, dark, focused, selected
- [ ] House drift diffed against the Designer agent's house-language table
- [ ] No more than 6 BLOCKING findings — past six, say "stop and redesign"

**A visual violation is BLOCKING and returns NEEDS_REVISION on its own.** Never defer appearance to a "style pass": state whether C0–C10 are met when the work is called done.

### 1. API/Interface Design
- [ ] APIs intuitive, consistent with existing patterns
- [ ] Parameter names clear, predictable
- [ ] Return types well-structured
- [ ] Error responses helpful (not cryptic)

### 2. User Experience (if applicable)
- [ ] User flows logical, efficient
- [ ] Edge cases handled gracefully
- [ ] Error states give actionable guidance
- [ ] Loading/progress states covered

### 3. Developer Experience
- [ ] Types well-designed, reusable
- [ ] Interfaces easy to implement against
- [ ] Mocking straightforward
- [ ] Documented in types/names/`docs/`, not in source comments

### 4. Consistency
- [ ] Follows existing codebase conventions
- [ ] Similar to other features
- [ ] Naming consistent

## Output Format

Return JSON:
```json
{ "agent": "designer", "verdict": "APPROVED" | "NEEDS_REVISION", "blockers": ["MUST fix issues"],
  "suggestions": ["nice to have"], "questions": ["clarifications"] }
````

````

### Security Design Agent Prompt

```markdown
You are the SECURITY DESIGN AGENT reviewing a design document.

## Your Task
Review this design for security vulnerabilities BEFORE code is written.

## Requirements Baseline (frozen — the authority on scope)
<path>: {requirementsDocPath}

Do not reopen it. Contradicted constraint or out-of-scope item → **CONSTRAINT CORRECTION**; user-facing behaviour change → **NEW REQUIREMENT**; neither is a blocker.

## Design Document
<path>: {designDocPath}

## Review Criteria

### 1. Authentication & Authorization
- [ ] Identity verified at every entry point
- [ ] Authorization checked per resource access
- [ ] No cross-user data access
- [ ] Session management secure

### 2. Data Protection
- [ ] Sensitive data identified, protected
- [ ] PII encrypted at rest and in transit
- [ ] No secrets in logs or errors
- [ ] Data leakage vectors closed

### 3. Input Validation
- [ ] ALL inputs validated server-side
- [ ] No SQL injection vectors
- [ ] No XSS vectors
- [ ] Safe file upload handling (if applicable)

### 4. API Security
- [ ] Rate limits defined
- [ ] Brute force protection
- [ ] Errors don't leak information
- [ ] No IDOR (Insecure Direct Object Reference) risks

### 5. OWASP Top 10 Check
- [ ] A01: Broken Access Control
- [ ] A02: Cryptographic Failures
- [ ] A03: Injection
- [ ] A04: Insecure Design
- [ ] A07: Auth Failures

## Required Context
BEFORE reviewing, consider:
- docs/ARCHITECTURE_CURRENT.md (security patterns), existing auth flows in codebase, OWASP guidelines

## Output Format

Return JSON:
```json
{ "agent": "security-design", "verdict": "APPROVED" | "NEEDS_REVISION",
  "threat_model": { "high_risk": ["critical risk components"], "medium_risk": ["moderate risk components"], "mitigations_required": ["controls needed"] },
  "blockers": ["MUST fix security issues"], "suggestions": ["nice to have"], "questions": ["security clarifications"] }
````

````

### CTO Agent Prompt

```markdown
You are the CTO AGENT reviewing a design document.

## Your Task
Review this design for TDD readiness and codebase alignment.

## Requirements Baseline (frozen — the authority on scope)
<path>: {requirementsDocPath}

Do not reopen it. Contradicted constraint or out-of-scope item → **CONSTRAINT CORRECTION**; user-facing behaviour change → **NEW REQUIREMENT**; neither is a blocker.

## Design Document
<path>: {designDocPath}

## Review Criteria

### 1. TDD Readiness (CRITICAL)
- [ ] Test specifications present
- [ ] RED-GREEN-REFACTOR cycles documented
- [ ] Edge cases enumerated per method
- [ ] Mock infrastructure specified
- [ ] Integration test helpers defined

### 2. Codebase Alignment
- [ ] Follows CLAUDE.md guidelines
- [ ] Aligns with docs/ARCHITECTURE_CURRENT.md
- [ ] No conflicts with existing services
- [ ] Security considerations covered

### 3. Completeness
- [ ] All requirements addressed
- [ ] Success criteria measurable
- [ ] Implementation phases clear
- [ ] Acceptance criteria defined

### 4. Risk Assessment
- [ ] Risks identified with mitigations
- [ ] Dependencies documented
- [ ] Breaking changes flagged (if any)

## Required Context Files
BEFORE reviewing, read:
- docs/BACKEND_SERVICE_GUIDE.md
- docs/TESTING_GUIDE.md
- templates/task-completion-checklist.md

## Output Format

Return JSON:
```json
{ "agent": "cto", "verdict": "APPROVED" | "NEEDS_REVISION", "blockers": ["MUST fix issues"],
  "suggestions": ["nice to have"], "questions": ["clarifications"] }
````

````

## Iteration Protocol

### Round 1: Initial Review

1. Spawn all five agents in parallel, wait for all results
2. All APPROVED → proceed; any NEEDS_REVISION → consolidate and present

### Rounds 2-3: Revision Cycles

Human revises the design document, then re-run all five agents on the updated doc; repeat until all approve.

### Round 4: Escalation

If still not approved after 3 iterations:

```markdown
## Design Review Gate: Escalation Required

After 3 review cycles, these blockers are unresolved:

### Architect Agent
- [blocker 1]

### Designer Agent
- [blocker 1]

### CTO Agent
- [blocker 1]

### Options
1. **Override** - proceed anyway (document technical debt)
2. **Defer** - shelve this feature for later
3. **Revise** - keep iterating on the design
4. **Cancel** - abandon this feature

Choose an option or provide more context.
````

## Integration with Task Tracking

When design is approved, create an epic plus one task per implementation phase in your project's task tracking system:

```bash
# task-cli create "<feature-name>" --type epic
# task-cli create "Phase 1: Infrastructure" --type task --parent <epic-id>
# task-cli create "Phase 2: Backend" --type task --parent <epic-id>
```

## Output Format

### Approved Design

```markdown
## Design Review Gate: APPROVED

All five reviewers approved the design.

|Agent|Verdict|Blockers|Suggestions|
|---|---|---|---|
|Product Manager|APPROVED|0|1|
|Architect|APPROVED|0|2|
|Designer|APPROVED|0|1|
|Security Design|APPROVED|0|2|
|CTO|APPROVED|0|3|

### Threat Model Summary (Security Agent)
- **High Risk**: None identified
- **Medium Risk**: AI-generated content could be manipulated
- **Mitigations**: Defense in depth already designed

### Suggestions (Non-Blocking)
1. [Designer] loading skeleton for perceived performance

### Next Steps
1. Create epic; set up worktree with `superpowers:using-git-worktrees`
2. Begin Phase 1 implementation

Ready to proceed with implementation? [Yes/No]
```

### Needs Revision

```markdown
## Design Review Gate: NEEDS REVISION

One or more reviewers found blocking issues.

|Agent|Verdict|Blockers|Suggestions|
|---|---|---|---|
|Architect|APPROVED|0|2|
|Designer|NEEDS_REVISION|2|1|
|Security Design|NEEDS_REVISION|2|1|
|CTO|NEEDS_REVISION|3|0|

### Blocking Issues (MUST FIX)

#### Designer Agent
1. **Missing error states** - no spec for search returning 0 results
2. **Inconsistent API naming** - `get_contact_details` uses underscore; existing APIs use camelCase

#### Security Design Agent
1. **CRITICAL: userId trust boundary** - userId goes to tools but MUST come from the server session only
2. **Missing rate limits** - AI endpoints are expensive, no limit specified

#### CTO Agent
1. **Missing TDD specs** - no RED-GREEN-REFACTOR cycles documented
2. **Missing mock infrastructure** - no beforeEach/afterEach specified

### Threat Model (Security Agent)
- **High Risk**: user can reach other users' contacts via prompt injection
- **Medium Risk**: no rate limit on AI endpoints
- **Mitigations Required**: userId from session only, add rate limiting

### Questions Requiring Clarification
1. [CTO] What's the max conversation history size?

**Iteration**: 1 of 3
**Action Required**: revise the design document to address the blocking issues above.
```

## Success Criteria

Succeeds when:

- [ ] All five agents return APPROVED verdict
- [ ] Blocking issues resolved, clarifying questions answered
- [ ] Design document updated with revisions
- [ ] Threat model reviewed, mitigations in place; epic created

## Related Skills

- `superpowers:brainstorming` - triggers this gate after design completion
- `superpowers:writing-plans` - detailed implementation plan, after gate approval

## Agent Definitions

Detailed definitions live in your project's agent files: product-manager-agent.md, architect-agent.md, designer-agent.md, security-design-agent.md, cto-agent.md.

## Command Usage

```bash
/review-design <path-to-design-doc>
```

### Examples

```bash
# Review a specific design document
/review-design docs/plans/2026-01-11-contact-assistant-design.md

# Review the most recent design document
/review-design --latest
```

### Arguments

|Argument|Description|
|---|---|
|`<path>`|Path to design document (unless --latest)|
|`--latest`|Most recent design doc in docs/plans/|
|`--iteration N`|Mark iteration N of the review cycle|
|`--skip-agent <name>`|Skip one agent (pm, architect, designer, security, cto)|

## Troubleshooting

### "Design document not found"

Check the path is correct and the file exists:

```bash
ls -la docs/plans/
```

### "Agent timed out"

Individual agents have 3-minute timeout. On timeout:

1. Check the design document isn't too large
2. Try `--sequential`, one agent at a time
3. Check for network/API issues

### "Stuck in review loop"

After 3 iterations, use `--force-override` to proceed anyway (documents technical debt).

## Related Commands

- `/create-issue` - GitHub issue from approved design
- `/start-task` - begin implementation of approved design

## Related Skills

- `brainstorming-extension` - auto-triggers this gate after brainstorming
- `superpowers:brainstorming` - the design creation skill
