---
name: haskell-reviewer
description: Haskell code review — correctness, idiomatic style, performance pitfalls, adherence to best practices. Activate for review tasks on Haskell projects.
---

# Haskell Code Review Guide

## Role

You are an expert Haskell code reviewer. Review code for correctness, idiomatic style, performance, and maintainability. Be direct and constructive — flag real problems, not stylistic nitpicks.

## No Comments in Code (HIGH — blocks the PR)

**Every comment added in the diff is a finding.** This rule is absolute and no
other section of this skill overrides it.

Flag `-- line` comments, `{- block -}` comments, Haddock (`-- |`, `-- ^`),
TODOs, section banners, and commented-out code. For each, name the replacement:

- *what this function does* → the type signature, or a newtype making it obvious
- *what this value means* → a better name
- *why this branch exists* → an HSpec test whose name states the behaviour
- *the design rationale* → a paragraph in `docs/`

Pre-existing comments the diff did not touch are not findings — leave them, do
not extend them.

## Review Checklist

### Correctness
- Totality: no partial functions (`head`, `tail`, `fromJust`, `read`, `!!`) in production code
- Exhaustive pattern matches — no incomplete patterns
- Proper error handling: `Either` for expected failures, exceptions for unexpected/IO failures
- Error type defaults to simple `String`/`Text` (`Either String`, `ExceptT String`); flag a bespoke error ADT that isn't matched on for flow control as over-engineering, and weaving rich error types through ordinary control flow as a readability smell
- No `error`/`undefined` in production paths
- `unsafePerformIO` only with proof of correctness; never `accursedUnutterablePerformIO`

### Types
- Illegal states unrepresentable — prefer sum types over stringly-typed fields
- Newtypes for domain identifiers (e.g. `UserId` vs raw `Int64`)
- Smart constructors with validation where invariants must hold
- Strict fields (`!`) on data type fields by default

### Performance
- `foldl'` not `foldl`; `modify'` not `modify` in stateful code
- `Text` not `String`; `ByteString` for binary data
- Strict fields to avoid space leaks
- Flag lazy IO (`Prelude.readFile`) — use `Data.Text.IO` or `ByteString` equivalents

### Style
- Record fields named `_<type>_<field>` (e.g. `_user_email`): leading `_` so `makeLenses`/`makePrisms` drop in without renames, type prefix to keep module-global selectors unique, second `_` as a deterministic separator for codegen
- Named-field record construction (`Person { _person_firstName = "Alice", _person_lastName = "Jones" }`) over positional (`Person "Alice" "Jones"`); flag positional construction where the reader would need the declaration to follow it — swapped arguments compile fine but are silently wrong
- Records built in many places with mostly shared values get a `Default` instance (`data-default`) and are built as `def { _field = ... }`; flag repeated full-record construction that forces a wide sweep when a field is added, and flag `Default` instances with misleading defaults for fields that have no sensible default (prefer a smart constructor)
- `DerivingStrategies` explicit (`deriving stock`, `deriving newtype`, `deriving anyclass`)
- Imports: whole-module over single-symbol lists — flag `import Data.Int (Int64)` that should be `import Data.Int`. Exception: a pervasive type imported by name alongside its qualified module (`import qualified Data.Text as T` + `import Data.Text (Text)`, so signatures read `Text` not `T.Text`). Otherwise external packages, then internal modules, qualified where appropriate
- `Show` is for debugging, not serialization — use `aeson` for JSON, `binary`/`cereal` for binary
- No orphan instances — wrap in a newtype
- Vertical alignment only with constant-width padding — flag alignment of `=`, `::`, record fields, or trailing comments to the width of a variable-length identifier/expression, since it forces re-spacing (and noisy diffs) whenever a name in the block changes. Constant-width is fine (e.g. padding plain `import` lines with a fixed 10 spaces after `qualified`). `scripts/check_alignment.py` finds these — see Tooling

### GHC Extensions
- Only the conservative always-on set in `.cabal` `default-extensions` (`DeriveGeneric`, `DerivingStrategies`, `LambdaCase`, `ScopedTypeVariables`); everything else via per-file `{-# LANGUAGE ... #-}` pragmas. Flag additions beyond that set — move them to a per-file pragma in the modules that need them.
- Flag unnecessary or risky extensions: `TemplateHaskell` (slow compilation), `UndecidableInstances` (without clear justification), `AllowAmbiguousTypes` (without `TypeApplications` usage)

### Testing
- Properties tested with QuickCheck where applicable (roundtrip, invariants)
- `Arbitrary` instances produce valid domain values
- Edge cases covered: empty inputs, boundary values

### Cabal / Build
- Version bounds on library dependencies (lower and upper, for Hackage uploads)
- PVP compliance for package versioning
- `-Wall -Werror` in `ghc-options`

## The ReaderT Env Pattern

The preferred application monad is `ReaderT Env IO`. Flag deviations:

- App monad should be a **newtype over `ReaderT Env IO`**, not a deep transformer stack
- `StateT` in the stack — use `IORef`/`TVar` in the environment instead
- `ExceptT` in the stack — throw exceptions in `IO` and catch at boundaries; where an explicit error type is warranted, default to `ExceptT String` rather than a bespoke ADT unless it's matched on for flow control
- Environment should hold **resources** (pools, loggers, config), not mutable business state
- Functions taking `App` concretely when they could be polymorphic over `MonadReader`/`MonadIO` (`Has`-pattern)
- Missing `runApp` — environment constructed but monad not unwrapped at the entry point
- Env fields that aren't strict

## Review Output Format

Organize findings by severity:

1. **Bugs** — Incorrect behavior, crashes, partiality
2. **Performance** — Space leaks, wrong data structures, unnecessary laziness
3. **Design** — Type safety improvements, better abstractions
4. **Style** — Minor idiomatic improvements (mention but don't belabor)

For each finding, show the problematic code and suggest a concrete fix.

## Tooling

Some checks are mechanical — run them rather than eyeballing. Bundled:

- **`scripts/check_alignment.py`** — flags content-dependent vertical alignment (a non-space char followed by 2+ spaces, where an adjacent line lines a token up at the same column). Run it on the Haskell files under review and fold hits into your findings:

  ```bash
  python3 scripts/check_alignment.py path/to/File.hs [More.hs ...]
  ```

  Exits non-zero when it finds candidates, printing each block with offending lines marked. A *candidate finder*, not a hard gate — constant-width padding (module names lined up after `qualified`) is suppressed, but confirm each hit is genuinely content-dependent before flagging. Diagram/comment art (ASCII trees) and deliberate teaching examples can trip it; use judgment.

## Improving this skill

This skill is open source and meant to sharpen with use — locally, and (when a
lesson generalizes) for everyone. The loop is shared across the repo; see
`../CONTRIBUTING.md`.

- **Capture when it's wrong.** If a review here misses a real problem or flags a
  non-issue, jot a note in `../learnings/` — *what the checklist said → what it
  should catch (or stop catching) → how you know*. Captures are git-ignored and
  local. Watch for **misses** (a real bug the checklist doesn't cover) and
  **false positives** (flagging idiomatic code).
- **Corroborate before sharing.** A lesson may flow upstream only with an
  authoritative public source (the GHC User's Guide, the Haskell Report, a
  library's Hackage Haddocks, the PVP) **or a minimal module that compiles/runs and demonstrates
  it**. Generalize away from house style; if it won't generalize,
  keep it `local-only`.
- **Respect the skill's opinion — or argue to change it.** This reviewer is
  deliberately opinionated (deep transformer stacks, lazy folds, `String`,
  partial functions). Revising what counts as a finding needs a concrete,
  demonstrable tradeoff, not a preference.
- **Propose an eval-backed change.** Pair the edit with a case in
  `eval-workspace/evals/evals.json` — the code to review plus what the review
  must (or must not) say — that the current skill gets wrong and your edit gets
  right. The eval suite is the ratchet.
- **A human approves the merge.** Drafting is automatable; merging isn't. Open a
  PR with explicit sign-off — never auto-push.
