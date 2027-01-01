---
name: visual-review
description: "Screenshot the project's allowlisted UI routes with Playwright for visual review. Bounded: project-supplied allowlist, load-and-screenshot only, no interaction, no scripting. Use before calling a surface a person looks at done."
auto_activate: false
triggers:
  - "visual review"
  - "screenshot"
  - "take a screenshot"
  - "review visually"
  - "check how it looks"
  - "review the UI"
  - "review the slides"
---

# Visual Review

## Purpose

Agents cannot see rendered pages, presentations, or UI. This skill captures screenshots with Playwright so they can inspect their work.

Scope is bounded — see "Capture scope".

## Prerequisites

Check and install **Playwright** first:

```bash
npx playwright --version 2>/dev/null
npx playwright install chromium
```

Only the `chromium` browser — all browsers waste disk and time. If `npx playwright` fails entirely, the user may need `npm install -g playwright`, then `npx playwright install chromium`.

## Workflow

### Capture scope — read this before capturing

The target is **not** an arbitrary URL — it is one of a fixed set of routes on the project's own origin.

**Allowed routes** — supplied by the project; the one place to edit. Path-free, query-free, each recorded with where it was verified:

```text
/       src/core/routes.ts
/health src/core/routes.ts
```

No allowlist → **there is no allowlist**: review from prose and say so. Do not invent one, and do not treat "the app's own origin" as consent to capture any route.

**Refused, and why — not project-specific:**

|Refused|Why|
|---|---|
|Any URL with a path segment or query parameter|One rule closes every traversal form: a query can name a file, a path segment can walk out of the surface|
|`file://` of any kind|A file read persisted into the agent's context|
|Any path in a protected state directory|Agent-immutable security-critical state|
|Origins other than the project's own|Text in a design document must not steer a review to a third party|
|Any route rendering secret, vault, or credential material — key **names** included|A screenshot of one is a read of it; names disclose which integrations exist. The rule is over the data, not the screen, so other screens showing those names are refused too|
|Any screen with a credential entry field|Same reason|

**Named fixtures are the one exception.** A fixture directory served on its own localhost port, with a fixed rooted directory and a stated invariant, is how a controlled page gets reviewed. Give it its own constant and name what it serves. A general "serve it locally and screenshot it" grant is a second arbitrary-target channel beside the allowlist — a served directory is a directory read of the class the traversal rule refuses.

### No interaction, no scripting

**Load-and-screenshot only**:

- No `page.evaluate`, no script injection, no `--wait-for-selector` with a script, no DevTools protocol evaluation.
- No clicking, typing, hovering, or toggling state (including "Show hidden").

Scripting bypasses the allowlist: `page.evaluate` can call an API that reads a file and render the result **inside the permitted origin with no path ever appearing in a URL**.

Review interaction states from the **static fixture**: author the markup with the project's state classes applied, so `focused`, `hover`, `pressed`, `selected` and `disabled` come from real CSS. The base stylesheet should supply those classes; if not, file the gap — do not script the page.

### Phase 1: Setup

1. **Verify Playwright is available** — `npx playwright --version`
2. **If not installed** — `npx playwright install chromium`, and inform the user
3. **Per-session output directory** — `dir=$(mktemp -d)`, use `$dir` throughout. Never a fixed path: a world-readable directory lets one session read another's screenshots and lets a write target be pre-created.
4. **Target from the allowlist.** Not on it → do not capture; review from prose.

### Phase 2: Capture Screenshots

#### A single allowlisted route:

```bash
dir=$(mktemp -d)
npx playwright screenshot \
  --browser chromium \
  --viewport-size "1456,816" \
  --wait-for-selector "body" \
  "<ALLOWLISTED_ROUTE>" \
  "$dir/page.png"
```

- `--viewport-size` — the set below
- wait for a selector, **not** a fixed timeout: a half-rendered capture is false evidence

#### The viewport set

Capture all five:

|Size|Why|
|---|---|
|`1456×816`|the design's default desktop|
|`1050×800`|the **narrow-only** band (800–1100px): the rail becomes a button but the page does not scroll as one|
|`390×844`|phone width — triggers both `.is-narrow` and `.is-slim`|
|`700×900`|the e2e suite's canonical narrow case|
|`720×450` at 2×|200% zoom on a 1440p screen|

`390×844` alone triggers *both* narrow classes; the narrow-only band would go unseen.

#### Responsive testing

```bash
dir=$(mktemp -d)
for size in "390,844" "700,900" "1050,800"; do
  npx playwright screenshot --browser chromium \
    --viewport-size "$size" "<ALLOWLISTED_ROUTE>" "$dir/$(echo $size | tr , x).png"
done
```

#### Reveal.js presentations

**Presentation decks are out of scope for capture by default.** They are not allowlisted routes; review a deck from its source or by eye. Capturing one later needs the fixture treatment — own named constant, fixed explicit served root, stated invariant — never a general grant.

### Phase 3: Show and Review Screenshots

Read each captured image (`$dir/page.png`, …).

**Showing screenshots to the user.** The agent sees images via Read; the user does not. To show what you see:

```bash
open "$dir/page.png"          # local machine with a display
open "$dir"/*.png
```

On a headless or remote machine, **do not** start a web server on the review path — it exposes screenshots of the app's own UI, which can hold session content, to every interface. Ask the user to open the files directly, or copy them out of the session directory deliberately.

### Design critique mode

To critique a design rather than verify a layout, apply the eight passes in `.agents/agents/designer-agent/agent.md` and the criteria in `.agents/skills/start/rubrics/visual-design-rubric.md`:

|Pass|Name|What you look for in the image|
|---|---|---|
|1|Scope|does a person look at this?|
|2|Silence|anything visible the design never described|
|3|Squint|which block wins; is that the one that should|
|4|Grouping|do the groups hold without their rules and boxes|
|5|Rulers|edges, gaps, heights and type sizes that disagree|
|6|Density|how much of the surface is content|
|7|States|focused / hover / selected / disabled, in both themes|
|8|House diff|anything outside the house language|

A screenshot finding uses the same **four evidence fields**, citing the image:

```
Criterion:  C3 Alignment
Element:    the row's trailing age and its title
Evidence:   page.png @ 1456×816 — the two baselines sit 3px apart, while the base
            stylesheet gives both the same 5px row padding
Problem:    a 3px disagreement between two same-role elements reads as
            intentional distinction that means nothing
Fix:        align both to the row baseline, or state the intended offset
```

### Phase 4: Document Findings

```markdown
## Visual Review — [Project Name]

### Reviewed: [date]   Basis: rendering

| View | Status | Notes |
| --- | --- | --- |
| 1456×816 | Good | hierarchy reads; one primary action |
| 390×844 | Issue | two controls clipped at right |

### Issues to Fix
1. [criterion, element, evidence, problem, fix]

### Looks Good
- [what is working, so it is not re-litigated]
```

### Phase 5: Fix and Re-capture

Re-capture only the affected views, review the new images, repeat until the pass set is clean or the findings are accounted for.

## Common Mistakes

|Mistake|Why it is wrong|Do this instead|
|---|---|---|
|Treating fragment-hidden content as a bug|Fragments reveal on click by design|Note it as expected|
|Reviewing images in huge batches|Floods the context window|Review 4–6 at a time|

## Integration Points

**Upstream:** the design review gate's orchestrator (it captures and hands over image paths) and any skill producing visual output. **Downstream:** fixes feed back into the source, then re-capture.

## Verification Checklist

- [ ] Playwright installed; `chromium` only
- [ ] The target is on the allowlist
- [ ] `mktemp -d` output directory, not a fixed path
- [ ] No scripting, no interaction
- [ ] Captured at the five viewport sizes
- [ ] Findings use the four evidence fields, image as citation
- [ ] Fixes verified with re-captured images
