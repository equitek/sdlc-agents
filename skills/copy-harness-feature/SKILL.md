---
name: copy-harness-feature
description: >
  Research how other top-tier LLM agent harnesses implement a feature, then
  adapt it for this project. Spawns the harness-researcher agent to study
  existing implementations, consolidates findings into a design
  doc, and routes through the design review gate. Use this skill whenever the
  task is to add a feature to this project that likely exists in other
  harnesses — cron jobs, background tasks, MCP support, diff review,
  subagent orchestration, git integration, web browsing, file watching,
  persistent memory, skill systems, or anything where studying prior art
  would inform the design. Even if the user doesn't say "copy" or "research
  other harnesses," use this skill when the feature is well-known in the
  harness ecosystem and this project doesn't have it yet.
---

# Copy Harness Feature

Research a feature as implemented across top-tier LLM agent harnesses, then
adapt the best ideas into a design doc and implementation plan.

This is the starting point for any feature that exists in the broader harness
ecosystem but isn't yet here. The skill handles the full arc:
research → synthesis → design doc → review gate → plan. It does NOT handle
implementation — once the plan is approved, hand off to `start-task` or
`orchestrated-execution`.

## Usage

```
/copy-harness-feature <feature description>
```

## When to use

- User says "add cron jobs" / "add scheduled tasks" / "add recurring jobs"
- User says "implement <X> like <other harness> has"
- User describes a feature that's common in the harness world (background
  tasks, MCP, diff review, file watching, persistent memory, etc.)
- User wants to study how others do something before building it here
- Any feature where prior art in other harnesses would meaningfully inform
  the design — which is most features

## When NOT to use

- Bug fixes or modifications to existing features (use `start-task`)
- Pure research with no intent to build (just spawn the researcher directly)
- Features unique to this project's model with no analog elsewhere
- Refactoring or cleanup tasks

## The Workflow

### Phase 1: Frame the Feature

Before spawning research, make sure the feature is well-scoped. A vague
"add background tasks" produces vague research. Clarify with the user:

1. **What exactly does the feature do?** One sentence, user-facing.
2. **What's the analog here?** Which layer of this project does it touch?
   - A new module, command, endpoint, opcode, or job — whatever the unit is
   - A new backend/handle in the `Backends` record?
   - A new channel or provider?
   - A CLI subcommand?
   - Frontend UI?
3. **What are the key design questions?** List 3-5 questions the research
   should answer. Examples:
   - "How do other harnesses persist scheduled job definitions?"
   - "What execution model do they use — in-process threads, external
     processes, or a job queue?"
   - "How do they handle failures, retries, and concurrency limits?"

If the user's description is already specific enough, skip the clarification
and proceed. Don't over-interview for a clear request.

### Phase 2: Research (Spawn the Harness Researcher)

Spawn the `harness-researcher` agent to investigate how other harnesses
implement the feature. This is a sub-agent that explores multiple harness
repos using CodeGraph and web search.

**Spawn it with:**

- A clear goal describing the feature to research
- Context about this project's architecture so the research is relevant
- The key design questions from Phase 1
- A request for a structured markdown report

The researcher will explore harnesses like: Claude Code, Cursor, Aider,
Cline/OpenHands, Devin, SWE-agent, AutoGPT, BabyAGI, AgentGPT, Goose,
Continue, Kotaemon, Sweep, and others it discovers. For each harness that
has the feature, the report should cover:

1. **What the feature does** — user-facing description
2. **How users define/configure it** — API, syntax, config format
3. **How it's stored/persisted** — file format, database, in-memory
4. **How it's triggered/executed** — scheduler, event loop, external cron
5. **Error handling** — retries, backoff, dead-letter, notifications
6. **Security model** — sandboxing, permission gates, audit logging
7. **What works well** — strengths worth copying
8. **What doesn't work** — weaknesses to avoid

The report should also note which harnesses do NOT have the feature.

**While the researcher runs**, study the relevant parts of the
codebase so you're ready to synthesize:

- Read the opcode pattern (see the recipe below)
- Identify which trust level the new feature needs (Trusted / Untrusted /
  Audited)
- Identify which backend/handle it would use or need
- Check for related existing opcodes it would interact with
- Note any security invariants that constrain the design

### Phase 3: Synthesize

When the research report arrives, synthesize it into a **feature analysis**
adapted to this project. This is NOT the design doc yet — it's the bridge
between "what others do" and "what this project should do."

Write the analysis to `docs/specs/<date>-<feature>-research.md`:

```markdown
# Feature Research: <Feature Name>

## Summary
One-paragraph summary of what the feature is and why this project needs it.

## Prior Art Survey

### <Harness 1>
- **Approach**: ...
- **Storage**: ...
- **Execution**: ...
- **Security**: ...
- **Verdict**: Worth copying / Adapt / Avoid

### <Harness 2>
...

## Cross-Cutting Patterns
What approaches appear across multiple harnesses? What's the consensus?

## Key Design Decisions
For each design question from Phase 1, state the answer informed by research:

1. **<Question>**: <Answer + rationale, citing which harnesses informed it>
2. ...

## Architecture Fit
- **Where it lives**: the module / service / subsystem this project would put it in
- **Surface**: the new entry points — commands, endpoints, opcodes, jobs
- **State**: what it persists, and where
- **Security invariants**: what constraints apply, and where they are enforced
- **Interaction with existing surfaces**: what it calls or affects

## Open Questions
Things the research didn't fully resolve — for the design review gate.
```

Present this analysis to the user for review before proceeding to the
design doc. The user may want to redirect based on the findings.

### Phase 4: Design Doc

After the user approves the research synthesis, write a full design doc
to `docs/specs/<date>-<feature>-design.md`. Follow the existing
design doc format in that directory — read 1-2 existing specs first to
match the style.

The design doc should cover:

1. **Problem statement** — what user need this addresses
2. **Proposed approach** — the design for this project, informed by
   the research synthesis
3. **Opcode specification** — the full `*_MANAGE` opcode with its action
   enum, input/output JSON schemas, authorization gate, and trust level
4. **Backend design** — new types, stores, or handles needed
5. **Security analysis** — how the design preserves this project's
   security invariants
6. **Testing strategy** — unit tests, integration tests, QuickCheck
   properties for security-critical pure functions
7. **File impact** — list of files to create/modify
8. **Cabal wiring** — new modules in `exposed-modules:` and
   `other-modules:`

### Phase 5: Design Review Gate (MANDATORY)

After the design doc is written, **STOP**. Do not proceed to planning or
implementation. Run the Design Review Gate:

- Load the `design-review-gate` skill
- Spawn the 5 parallel reviewers (PM, Architect, Designer, Security, CTO)
- Wait for ALL 5 to approve
- Only after approval, proceed to Phase 6

This is non-negotiable — the design review gate catches architectural
issues before expensive planning begins.

### Phase 6: Implementation Plan

After design approval, create an implementation plan:

1. Write the plan to `docs/plans/<date>-<feature>.md`
2. Run the **Plan Review Gate** (`plan-review-gate` skill) — 3 adversarial
   reviewers (Feasibility, Completeness, Scope & Alignment) must all PASS
3. Present the approved plan to the user
4. Ask the user which execution approach they want:
   - Orchestrated execution (4-phase loop per work unit)
   - Subagent-driven (parallel sub-agents)
   - Single-session implementation
5. Hand off to the chosen execution path

---

## Project-specific recipe

When the feature needs a new module, opcode, or whatever this project's unit
of extension is, the **recipe** — file paths, wiring points, naming, the
non-negotiable invariants — does not belong in this skill. It belongs in the
project's own guide, which this skill does not duplicate:

- the project's `AGENTS.md` / `CLAUDE.md` architecture section, or
- a `skills/<language>-coder/` skill for language-level conventions.

Read it before designing, and cite the file and line in the design doc. A
skill that hard-codes one project's module layout silently misleads every
other project that installs it.

## Common Pitfalls

- **Don't copy identifiers or code from other harnesses.** Port the idea,
  write it fresh in this project's own namespace and style. The clean-room
  rule is non-negotiable.
- **Don't skip the design review gate.** It catches architectural issues
  that are expensive to fix after implementation starts.
- **Don't design in a vacuum.** The research phase exists because other
  harnesses have solved these problems — learn from their mistakes.
- **Don't forget the build wiring.** A new module that is not registered in
  the build manifest (or the test entry point) is a merge hotspot — keep edits
  minimal and rebase before opening a PR.
- **Don't over-engineer.** If the research shows most harnesses do
  something simply, don't add complexity this project doesn't need. The
  security model is already the complexity budget.