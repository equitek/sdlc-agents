---
name: handoff
description: Write a self-contained handoff document so a fresh agent can resume the work — outputs a single "Read XXX.md and do YYY." sentence.
---

# Handoff Skill

Capture everything a **fresh agent with zero prior context** needs to resume the
current work, write it to one self-contained markdown document, and hand it off
with one unambiguous sentence:

> **Read `docs/handoffs/<file>.md` and do `<the next concrete action>`.**

Use when a session is ending, context is about to be compacted, you are switching
machines or sessions, or the user asks for a handoff. Goal: **zero context loss**
— the receiving agent should act correctly after reading exactly one file.

---

## Output Contract

Exactly two things:

1. **A handoff document** at `docs/handoffs/handoff-<YYYY-MM-DD-HHmm>.md` (create
   the directory if absent). Comprehensive, self-contained, linking to — or
   quoting — every artifact the next agent must read.
2. **A single closing sentence**, nothing after it, of the exact form:

   ```text
   Read docs/handoffs/handoff-2026-06-17-1432.md and do <YYY>.
   ```

   `<YYY>` is one concrete, actionable next step — an imperative, not a vague
   theme. Good: "implement the `parseConfig` validation in `src/config.ts:84` and
   make `tests/config.test.ts` pass". Bad: "continue the work".

The sentence is what the user hands the next agent; the document is what makes it
safe to follow.

---

## Method

### Step 1 — Reconstruct what we are working on

Review the session and answer concretely:

- **Objective**: what the user is trying to accomplish, in one or two sentences.
- **Definition of Done**: what "finished" looks like — verifiable acceptance criteria.
- **Why**: the motivation, so the next agent does not re-litigate settled decisions.

Pull from: the user's original request, any GitHub Issue (`gh issue view <n>`), the
design/plan docs, and the arc of the conversation.

### Step 2 — Load any persisted SDLC Agents state

If this project persists context to disk, read and fold in what exists — do **not**
duplicate blindly, summarize and link:

```bash
ls docs/plans/active-plan.md            # the approved plan (if mid-execution)
ls docs/context/project-context.md      # completed work units, patterns, tooling
ls docs/context/execution-state.md      # current work unit, phase, retry count
cat docs/knowledge/*.jsonl 2>/dev/null | jq -r '.fact'  # load knowledge facts, if docs/ present
```

If an active plan exists, the handoff must point to it explicitly and state which
work unit/phase is in progress.

### Step 3 — Establish current status

Be honest and specific. Distinguish clearly between **Done & verified** (with
evidence — tests passing, build green, commit SHAs), **Done but unverified**
(written, not run), **In progress** (the exact thing, and where it stopped), and
**Not started**.

Capture the working tree so the next agent is not surprised:

```bash
git branch --show-current
git status --short
git log --oneline -10
git diff --stat
```

Note uncommitted changes, stashes, and whether the branch is pushed.

### Step 4 — Identify required reading

List every artifact the next agent must read **before acting**; for each, say *why*
and *what to look for*. Sweep: specs/issues (the requirements source of truth),
design docs (`docs/plans/*-design.md`), plans (`docs/plans/active-plan.md`,
`docs/plans/*-plan.md`), code (the exact files and `file:line` anchors, plus pattern
files to imitate), tests (failing tests are the spec under TDD), and config/gates
(`.coverage-thresholds.json`, CLAUDE.md rules, CI config).

Prefer precise pointers (`src/foo.ts:120-145`) over whole-file references. If
something is short and load-bearing, quote it so the next agent need not hunt.

### Step 5 — Decide the single next action (`YYY`)

Pick the one most important, concrete next step. It must be **actionable** (an
imperative the agent can start immediately), **specific** (names files, functions,
or DoD items), and **bounded** (the immediate next move, not the whole remaining
roadmap — that goes in "Remaining work").

### Step 6 — Write the document

Create `docs/handoffs/handoff-<YYYY-MM-DD-HHmm>.md` from the template below. Fill
every section; write "None" where a section genuinely does not apply rather than
deleting it.

### Step 7 — Emit the handoff sentence

After writing the file, verify it (Step 8), then output the single sentence —
exactly one line, the literal file path, and the concrete action. No commentary
after it.

### Step 8 — Self-check before handing off

Confirm, as if you were the receiving agent who knows nothing:

- [ ] Could I start work from this document alone, without the prior conversation?
- [ ] Are all referenced files/paths/issues real and correct (spot-check with `ls`/`git`)?
- [ ] Is the next action unambiguous and immediately startable?
- [ ] Are decisions and their rationale captured so I won't undo them?
- [ ] Are the quality gates (tests, coverage, lint, build commands) stated?
- [ ] Does the closing sentence name the exact file and a concrete action?

---

## Handoff Document Template

````markdown
# Handoff: <short title of the work>

**Date**: <YYYY-MM-DD HH:mm> · **Branch**: `<branch>` · **Author session**: <model/agent>

## 1. Objective
<1–2 sentences: what we are trying to accomplish and why.>

## 2. Definition of Done
- [ ] <verifiable acceptance criterion>
- [ ] <…>

## 3. Current Status
**Done & verified:**
- <item> (evidence: <tests/commit>)

**Done, not yet verified:**
- <item>

**In progress (stopped here):**
- <the exact thing being worked on, and where/why it paused>

**Not started:**
- <remaining item>

### Working tree
- Branch `<branch>`, <pushed/not pushed>
- Uncommitted changes: <git status --short summary, or "clean">
- Recent commits:
  - `<sha>` <subject>

## 4. Required Reading (read these before acting)
| # | Path / reference | Why it matters | What to look for |
|---|---|---|---|
| 1 | `<path-or-issue>` | <reason> | <specific thing> |
| 2 | `<path:line>` | <reason> | <specific thing> |

## 5. Key Decisions & Rationale
- **<decision>** — <why; what alternatives were rejected and why>. Do not undo without reason.

## 6. Code Map
- `<file:line>` — <what lives here / its role in this task>
- Pattern to imitate: `<file>` — <why>

## 7. How to Verify
```bash
<test command>           # e.g., npm test
<coverage command>       # reads .coverage-thresholds.json
<lint/build command>
```
Expected: <what green looks like>.

## 8. Open Questions / Blockers
- <question needing the user, or external dependency>  — or "None"

## 9. Next Action
<The single concrete next step — the YYY — expanded with any detail the one-liner can't hold.>

## 10. Remaining Work (after the next action)
1. <subsequent step>
2. <…>
````

---

## Anti-Patterns

1. **Vague next action** — "continue where we left off" is useless. Name the file and the change.
2. **Assuming shared memory** — the next agent has none. If it matters and isn't in the doc, it's lost.
3. **Dumping the transcript** — synthesize. A 40-line oriented summary beats a 4,000-line paste.
4. **Stale pointers** — verify paths and line numbers exist before citing them; code may have moved.
5. **Hiding uncommitted state** — always disclose dirty working tree, stashes, unpushed commits.
6. **Multiple "final" sentences** — emit exactly one `Read <file> and do <action>.` line.
7. **Silent decision loss** — a settled choice goes in the doc with its rationale so it isn't reopened.

---

## Relationship to Other Pieces

- Complements `/prime` (loads knowledge **into** a session) by serializing context
  **out of** one for the next.
- For mid-execution work, reference `docs/plans/active-plan.md` and
  `docs/context/execution-state.md` rather than restating them, so the next agent
  can `read docs/plans/active-plan.md and docs/context/execution-state.md to reload state`
  and then read the handoff for the human-readable narrative.
- Run `/self-reflect` separately to capture durable *learnings*; `/handoff`
  captures *this task's* transient state to resume it.
