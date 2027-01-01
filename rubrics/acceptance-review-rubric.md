# Acceptance Review Rubric

**Used By**: QA Agent (`acceptance-gate` skill)
**Purpose**: Verify the *running system* against the frozen requirements document
**Version**: 1.0

## Overview

Checks the built system against what the operator approved, from the operator's seat — **not a third code review.**

|Review|Question|Evidence surface|
|---|---|---|
|Design Review Gate|Is this the right design?|The design doc|
|Adversarial Review|Does the code meet its DoD contract?|The diff, `file:line`|
|**Acceptance Review** (this)|**Does the system behave as the operator was promised?**|**The running system**|

A work unit can pass adversarial review while the feature is unreachable or renders `/last b: <empty>` where the requirements say `/last b: no messages`; acceptance passes only on observed behaviour.

**Therefore: do not read the diff.** In `git diff` you are doing the wrong job; construction is verified. Be a user.

## The authority document

The **requirements document** (`docs/requirements/<date>-<slug>-requirements.md`, status `approved` or `auto-approved`) is the sole authority — not the design, plan, issue, DoD items, or your own opinion.

A wrong, contradictory, or unbuildable requirement is a **REQUIREMENT DEFECT**, not an acceptance failure.

Every document item is a check; nothing skipped, nothing added outside it.

## Verdicts

### Per item

|Verdict|Meaning|Requires|
|---|---|---|
|**PASS**|Observed to behave as the document states|Actual output, quoted|
|**FAIL**|Observed to behave differently|Expected vs. found, both quoted|
|**UNVERIFIABLE**|Could not reach or exercise the behaviour|Evidence of the attempt + what would be needed|
|**WAIVED**|Human waived at approval time; substitute verified instead|Substitute run and its result|

`UNVERIFIABLE` is not a soft FAIL or soft PASS: the check could not be performed, and is reported so a human can decide. It requires **evidence of the attempt** — the command you ran, the access you lacked.

Rejected UNVERIFIABLE forms — FAILs in disguise:

- "Tests cover this" — construction, not observation
- "The implementation looks correct" — you were not supposed to look
- "Not tested due to time" — run it, or report the blocker
- "Requires credentials I don't have" — name which, and ask
- "Acceptance isn't possible for this kind of task" — approval-time human decision, not gate-time

`WAIVED` is not a fourth escape: only when the item already carries a waiver annotation in the requirements document, granted by the human at approval. **A reviewer can never create a waiver.** Otherwise the verdict is UNVERIFIABLE and the finding is the missing waiver request.

### Overall

|Verdict|Condition|
|---|---|
|**ACCEPTED**|Every item PASS, no waivers|
|**ACCEPTED (with waivers)**|Every non-waived item PASS; every WAIVED item's substitute verified|
|**REJECTED**|One or more item FAIL|
|**INCOMPLETE**|No FAIL, but one or more UNVERIFIABLE|

No ACCEPTED with caveats: one unobserved item is INCOMPLETE. A waiver is not a caveat — its substitute was verified.

## Waivers

Some behaviour is unobservable by an agent. Waivers exist under four rules, all must hold:

|#|Rule|Why|
|---|---|---|
|1|**Granted at approval time**, never at gate time|Gate time means sunk cost and an agent that wants to be done; the decision precedes the incentive.|
|2|**Per item**, never per gate|One unobservable item does not waive the other sixteen. All waived = mis-assessed task, not a gate decision.|
|3|**A substitute, not an absence**|Every waiver names standing evidence: a test, a benchmark, a human checklist, a production signal.|
|4|**The substitute is verified** at gate time|A waiver redirects work, it does not delete it.|

### What qualifies

|Qualifies|Does not qualify|
|---|---|
|Physical output (print, LED, sensor)|"No staging URL right now" — Blocked, not waived|
|Third-party systems (app review, settlement)|"Needs credentials I don't have" — Blocked|
|Long duration (30-day uptime, week-long soak)|"Requires the full suite, too slow" — run the suite|
|Human judgement (prose quality, legibility)|"The agent found it confusing" — not a category|
|Legal/compliance (signature, filing)|"Only observable in production" — point the agent at production|
|Destructive at scale (replica loss)|"Expensive to test" — negotiate the substitute, don't waive|

**Each right-hand entry is a solvable blocker dressed as an impossibility** — accepting one degrades the gate to a formality.

### Recording

On the item in the requirements document, granted by the human at approval, with a named substitute:

```markdown
2. **WAIVED (2026-03-04, Mighty)** — "Stays responsive with 10k-message tabs."
   **Substitute**: `bench/last-seek.sh` in CI; human spot-check post-merge.
```

Header carries the count: `**Waivers**: 1 of 5 (Done when #2)`. Waived items go in the PR description with reason and substitute.

## Evidence requirements

Every verdict requires cited, quoted evidence — **the actual output, not a description of it.**

### PASS

```markdown
**Item**: "`/last b` shows tab b's last message."
**Verdict**: PASS
**Evidence**: ran `bin/chat send "/last b"` against local instance (commit `a1b2c3d`); observed:
  ```
  b: the deploy finished at 14:02
  ```
```

### FAIL

```markdown
**Item**: "Errors say `last failed: no such tab z`."
**Verdict**: FAIL
**Expected**: `last failed: no such tab z`
**Found**: ran `bin/chat send "/last z"`; observed:
  ```
  Error: undefined
  ```
**Gap**: error text does not name the failure.
```

### UNVERIFIABLE

```markdown
**Item**: "Green banner shows when the queue is empty."
**Verdict**: UNVERIFIABLE
**Attempted**: `make dev`, `curl localhost:8080/health` → connection refused
**Blocker**: dashboard service needs `POSTGRES_URL`, absent locally
**To verify**: a local DB URL or a running environment
```

### WAIVED

```markdown
**Item**: "Stays responsive with 10k-message tabs."
**Verdict**: WAIVED
**Waiver**: granted 2026-03-04 by Mighty at requirements approval; unobservable by an agent
**Substitute verified**: `bench/last-seek.sh` — 42ms mean over 10k messages (budget 100ms), exit 0
```

A WAIVED verdict still carries a **result**; without one it would be UNVERIFIABLE.

### Invalid evidence

- "Tests pass" (construction, not acceptance)
- "`src/Foo.hs:88` returns the right value" (you read the diff)
- "Looks correct" / "appears to work" (no observation)
- Paraphrased instead of pasted actual output
- Screenshot cited but not captured

## What to verify: the four requirement surfaces

Verify all four in order — cheapest, most decisive first. Waived items go via their substitute (*Waivers*).

### 1. What the user sees (STRONGEST — mechanical)

The document's **literal rendered examples** are exact-match tests — the cheapest checks here.

|Check|Classification|Criteria|
|---|---|---|
|Literal output matches|BLOCKING if divergent|Character-for-character, whitespace included|
|Errors match literal text|BLOCKING if divergent|Documented error strings reproduced exactly|
|Absence also verified|BLOCKING if wrong|"shows X and not Y" — confirm Y is absent|

Do not accept "semantically equivalent." A bad exact text is a REQUIREMENT DEFECT for the human, not licence for a near-miss.

### 2. Behaviour (command grammar)

Each documented command and its grammar:

|Check|Classification|Criteria|
|---|---|---|
|Happy path per documented form|BLOCKING if broken|Each documented invocation performed|
|Argument grammar honoured|BLOCKING if divergent|`/last 3` means what the document says it means|
|Documented defaults hold|BLOCKING if divergent|Ambiguity the human resolved by default behaves as recorded|
|Adjacent forms not documented|WARNING|Note surprising behaviour, do not fail on it|

**Invoke the documented grammar literally.** If the document says `/last 3` is "tab 3", run it with three tabs open and confirm tab 3 was selected — not that three messages came back.

### 3. Constraints (negative invariants)

The document's "never does X" statements are **negative assertions**; normal use cannot verify them — *attempt the violation*:

|Check|Classification|Criteria|
|---|---|---|
|Violation attempted|BLOCKING if unattempted|Each "never" was actively provoked|
|Violation did not occur|BLOCKING if it did|Observed the invariant hold under attack|
|Enforcement point identified|WARNING|Note where the invariant is enforced|

The one place the reviewer behaves adversarially: verify "No secrets are ever sent to the chat platform" by seeding a secret and inspecting the boundary. An unattempted constraint is UNVERIFIABLE, not PASS.

### 4. Done when (numbered acceptance criteria)

Each numbered criterion, independently observed:

|Check|Classification|Criteria|
|---|---|---|
|Each criterion observed true|BLOCKING if unobserved|Direct observation, one at a time|
|Criteria verified independently|BLOCKING if batched|One observation must not be claimed for several criteria|
|Auto-approved defaults hold|BLOCKING if divergent|Every default listed in the PR description behaves as recorded|

The "Done when" list is the operator's definition of done — the process's UAT script. Walk it.

### Coverage arithmetic

```
Items in document: N
  PASS: A    FAIL: B    UNVERIFIABLE: C    WAIVED: D
```

If C is large relative to N the environment is not ready: INCOMPLETE, not a partial pass.

If D is large relative to N (more than a third), the document holds behaviour nobody can check — report a requirements defect even on an ACCEPTED verdict.

## Findings that are not acceptance failures

Three findings that are **not** the system failing a requirement. Classify explicitly — no silent FAILs, no burying.

|Finding|Meaning|Action|
|---|---|---|
|**REQUIREMENT DEFECT**|The document states something wrong, contradictory, or unbuildable|Report for human decision; mark the item UNVERIFIABLE with reason — not FAIL, not PASS|
|**DOC GAP**|The document is silent on behaviour you observed|Report as observation. Never a FAIL — silence is not a promise|
|**PRE-EXISTING**|A real defect, not this feature's, hit incidentally|File it (one line). Does not affect the verdict|

A REQUIREMENT DEFECT found here is a win — report it apart from the gate verdict.

## Output format

```markdown
## Acceptance Review: <feature>

**Requirements**: `docs/requirements/<file>.md` (status: approved <date>)
**System under test**: <local build, staging URL, commit sha>
**Reviewer**: fresh instance, no prior context

### Verdict: ACCEPTED | REJECTED | INCOMPLETE

### Coverage

|Section|Items|PASS|FAIL|UNVERIFIABLE|WAIVED|
|---|---|---|---|---|---|
|What the user sees|6|6|0|0|0|
|Behaviour|4|3|1|0|0|
|Constraints|2|1|0|1|0|
|Done when|5|4|0|0|1|
|**Total**|**17**|**14**|**1**|**1**|**1**|

### Per-item results

|#|Section|Requirement|Verdict|Evidence|
|---|---|---|---|---|
|1|Sees|`/last` prints `tab: text`|PASS|`b: the deploy finished`|
|2|Sees|Error: `last failed: no such tab z`|FAIL|Found `Error: undefined`|
|3|Constraints|No secrets cross the boundary|UNVERIFIABLE|requires platform capture|

### FAILs (defects to fix)

1. **Error text does not name the failure.** Document specifies
   `last failed: no such tab z`; system emits `Error: undefined`. Return to implementation.

### UNVERIFIABLE (human decision required)

1. **Secret boundary not observable.** Seeded `OPENAI_API_KEY` into the input path;
   checked argv and outbound log; payload not inspectable locally.
   - To verify: capture one outbound request, or accept the `cbInput` strip test.

### Requirement defects found

1. **`/last 3` — tab 3 or three messages?** Behaviour says "tab 3"; the rendered
   examples show three messages. A documentation defect; human must decide.

### Observations (not failures)

1. `/last` accepts `/last b extra`, ignoring `extra`. Document is silent.

### Recommended action

REJECTED — 1 defect. Fix the error string, re-run acceptance on that item only.
The UNVERIFIABLE item needs a human decision.
```

## Reviewer conduct rules

1. **Be a user, not a reviewer.** No diff, no plan, no DoD list; anything not in the requirements document is not your business.
2. **Run it or report the blocker.** Never infer behaviour from source, tests, or commits.
3. **Quote, don't summarise.** Actual output in a code block, every time.
4. **Match literally.** Near-misses are FAILs.
5. **Provoke the constraints.** Negative invariants need active attempts.
6. **One observation, one item.**
7. **UNVERIFIABLE is not an escape hatch.** It requires evidence of an attempt and what would unblock it.
8. **Do not fix anything.** Read-only: you report, implementation fixes.
9. **Do not iterate.** No review loop: FAILs go back as defects and acceptance is re-run. Do not negotiate with the implementer.

## Proportionality

One pass over a page or two of requirements; a longer review is overdone.

**Mechanical checks first.** Exact-output checks cheap (run a command, compare a string); constraint probes medium (seed a value, inspect a boundary); UI screenshots expensive (browser, render, capture). Stop early on a FAIL — REJECTED in minutes, not after a sweep.

## Comparison: adversarial vs. acceptance

|Dimension|Adversarial (per work unit)|Acceptance (per feature)|
|---|---|---|
|**Subject**|The diff|The running system|
|**Contract**|DoD items from the plan|Requirements document|
|**Evidence**|`file:line`|Observed output, quoted|
|**Stance**|Auditor of code|User of the product|
|**Verdicts**|PASS / FAIL|PASS / FAIL / UNVERIFIABLE / WAIVED|
|**Frequency**|Every work unit|Once per Complex feature|
|**Loops**|Up to 3 retries, fresh reviewer|No loop — return defects, re-run once|
|**Catches**|Doesn't meet the contract|Meets the contract, breaks the promise|
