---
name: haskell-coder
description: Expert Haskell development — type-driven design, GHC extensions, Cabal/Nix builds, performance, testing, the modern library ecosystem. Activate for any Haskell programming, debugging, or architecture task.
---

# Haskell Development Guide

## No Comments (ABSOLUTE — overrides everything below)

**Write no comments in Haskell source.** Not `-- line` comments, not `{- block -}`
comments, not Haddock (`-- |`, `-- ^`), not TODOs, not section banners, not
commented-out code.

A comment is not checkable: GHC, hlint, and the test suite never read it, so it
can be wrong in a way no gate catches, and it goes stale silently. It also costs
tokens to write, to carry in every read, and to re-read.

Instead:

- **Types document themselves.** A function's contract belongs in its type
  signature — newtype it until the type is the documentation.
- **Names carry intent.** Rename before explaining.
- **Tests state behaviour.** Write the property or HSpec case whose name is the
  sentence you were about to write.
- **Module-level prose goes in `docs/`** (and may be re-exported from a design
  doc), not in a Haddock header.
- `Haddock` sections further down this guide are superseded where they conflict
  with this rule.

## Core Philosophy

1. **Types are the design** — Make illegal states unrepresentable. If the type checker accepts it, we would like it to be correct.
2. **Prefer Purity** — Keep as much code pure as possible; `IO` is a feature, not a burden.
3. **Laziness as a tool** — Elegant abstractions, but demands awareness of space leaks.
4. **Correctness first, then performance** — Get it right, then profile, then optimize.
5. **Keep it Simple** — Purity and strong types (roughly Haskell2010) give most of Haskell's value; avoid advanced features unless necessary.

## Project Setup

### Cabal (preferred with Nix)

```bash
mkdir my-project && cd my-project
cabal init --interactive
```

Minimal `my-project.cabal`:
```cabal
cabal-version: 3.0
name: my-project
version: 0.1.0.0
build-type: Simple

common warnings
    ghc-options: -Wall -Werror -Wcompat -Widentities
                 -Wincomplete-record-updates
                 -Wincomplete-uni-patterns
                 -Wpartial-fields
                 -Wredundant-constraints

library
    import: warnings
    exposed-modules: MyProject
    build-depends:
      base >= 4.17 && < 5,
      text,
      containers,
      aeson,
    hs-source-dirs: src
    default-language: Haskell2010
    default-extensions:
      DeriveGeneric
      DerivingStrategies
      LambdaCase
      ScopedTypeVariables

executable my-project
    import: warnings
    main-is: Main.hs
    build-depends: base, my-project
    hs-source-dirs: exe
    default-language: Haskell2010

test-suite tests
    import: warnings
    type: exitcode-stdio-1.0
    main-is: Main.hs
    build-depends:
      base,
      my-project,
      hspec,
      QuickCheck
    hs-source-dirs: test
    default-language: Haskell2010
```

Hackage-uploaded libraries carry lower and upper bounds in the cabal file, reflecting verified build status, per the Haskell Package Versioning Policy (PVP, https://pvp.haskell.org/). An executable-only package needs none.

## Project Structure

```
my-project/
  exe/Main.hs                # thin entry point, delegates to library
  src/MyProject.hs           # public API (re-exports)
  src/MyProject/Types.hs     # core domain types
  src/MyProject/App.hs       # application monad, config
  src/MyProject/DB.hs        # database layer
  src/MyProject/API.hs       # HTTP/API layer
  src/MyProject/Internal/    # not exported — implementation details
  src/MyProject/Internal/Utils.hs
  test/Main.hs
  test/MyProject/TypesSpec.hs
  test/MyProject/DBSpec.hs
  my-project.cabal
  cabal.project              # multi-package config, source-repository-packages
```

## Imports

### Policy: import whole modules, not individual symbols

Prefer whole-module imports over explicit symbol lists:

```haskell
-- PREFERRED
import Control.Monad.Reader
import App.Types.Env
import Data.IORef

-- AVOID
import Control.Monad.Reader (asks, MonadReader, ReaderT, runReaderT)
import App.Types.Env (Env(..), mkEnv)
import Data.IORef (IORef, newIORef, readIORef, modifyIORef')
```

An explicit list is patched on every symbol change — extra diffs and round-trips — and it rots. When a list is still right:

- **Name clashes.** Two modules exporting the same name, both needed: qualify one (`import qualified Data.Map as M`) or import explicitly to surface the clash.
- **`qualified` imports.** Always `qualified` with an alias for modules used prefixed (`import qualified Data.Text as T`); for a *pervasive type* also import the bare name so signatures read `Text`, not `T.Text`:
  ```haskell
  import qualified Data.Text as T
  import Data.Text (Text)
  ```
  Otherwise prefer whole-module — `import Data.Int`, not `import Data.Int (Int64)`.
- **Prelude replacements.** A `NoImplicitPrelude` module lists what it re-exports from its prelude; Alternative Preludes are strongly discouraged — they shift coding patterns away from what LLMs expect.
- **Large, overlapping namespaces.** For `Control.Lens` or `Data.Aeson`, hide an operator with `hiding` (`import Control.Lens hiding ((.=))`) rather than enumerating it.

## Vertical alignment

Add alignment spacing only when the padding is a **constant** width. Never align to the width of a **variable-length construct** — an identifier, type name, or expression: a column tracking the longest name in a block re-spaces every line whenever one entry is added, renamed, or removed. That covers padding aligning `=`, `::`, `->`, or trailing comments, including a record's `::`; one field per line, one space before `::`, is the encouraged style.

```haskell
-- AVOID: padding `::` to the longest field — one field change re-aligns every line
-- PREFER (the code below): one space before each `::` — a field change is a one-line diff
data Person = Person
  { _person_firstName :: Text
  , _person_age :: Int
  } deriving (Eq, Ord, Show, Read)
```

Padding `import` lines with a fixed 10 extra spaces (the width of `qualified `) is fine: the offset comes from the keyword, not an identifier, so adding or removing one import never re-spaces the others.

```haskell
import qualified Data.Text as T
import           Data.Text (Text)
import           Control.Monad
```

## Essential GHC Extensions

### Policy: prefer per-file `LANGUAGE` pragmas over `default-extensions`

Do **not** add extensions to `default-extensions` in general: only the small conservative set below belongs there. Everything else takes a per-file `{-# LANGUAGE ... #-}` pragma in the module that needs it — localized, auditable, and sparing the rest of the component risky or situation-specific extensions (e.g. `OverloadedStrings`, `TemplateHaskell`, `GeneralizedNewtypeDeriving`).

### Always Enable (via `default-extensions` in .cabal)
```haskell
DeriveGeneric
DerivingStrategies
LambdaCase
ScopedTypeVariables
```

### Enable per-file with a `{-# LANGUAGE ... #-}` pragma when needed
```haskell
BangPatterns
DeriveDataTypeable
DeriveFunctor
DerivingVia
ExistentialQuantification
FlexibleContexts
FlexibleInstances
FunctionalDependencies
GeneralizedNewtypeDeriving
MultiParamTypeClasses
NumericUnderscores
OverloadedStrings
RankNTypes
RecordWildCards
TemplateHaskell
```

### Avoid unless there's a significant clear value
```haskell
GADTs
TypeFamilies
DataKinds
ConstraintKinds
UndecidableInstances
TypeOperators
DuplicateRecordFields
AllowAmbiguousTypes
```

## Type-Driven Development

### Scope accessors with type name to avoid name clashes

```
data User = User
  { _user_firstName :: String
  , _user_email :: String
  } deriving (Eq,Ord,Show,Read,Generic)
```

The `_<type>_<field>` scheme is deliberate:

- **Leading underscore** — `makeLenses` / `makePrisms` only generate optics for `_`-prefixed fields (`_user_email` yields a `user_email` lens), so `makeLenses ''User` drops in later with no renames.
- **Type prefix** — selectors are *module-global*, so two types with a `name` field would clash; the prefix keeps them unique.
- **A second underscore** — a deterministic separator: `_user_email` splits mechanically (`_<type>_<field>`) to recover the owning type, introspectable for code generation.

### Construct records with named-field syntax

Prefer named-field (record) constructor syntax over positional application, especially past a couple of fields: each argument is labelled at the call site, so a swapped or omitted one is obvious.

```haskell
-- PREFER: labelled arguments; order irrelevant, omissions stand out
alice :: Person
alice = Person { _person_firstName = "Alice", _person_lastName = "Jones" }

-- AVOID (many fields): reader must memorise field order, and a swapped
-- argument compiles fine but is silently wrong
alice = Person "Alice" "Jones"
```

Two- or three-field records tolerate positional; switch to named once you'd have to look up the declaration to read the call site. Same for `RecordWildCards` updates — name the fields you set.

### DRY up record construction with `Default`

A new field on a record built in many places means a sweep of call sites. Give it a canonical default via the [`data-default`](https://hackage.haskell.org/package/data-default) package's `Default` type class, then override only the differing fields.

```haskell
import Data.Default (Default(..))

data AppConfig = AppConfig
  { _config_host :: Text
  , _config_port :: Int
  , _config_tls :: Bool
  , _config_retries :: Int
  }

instance Default AppConfig where
  def = AppConfig
    { _config_host = "localhost"
    , _config_port = 8080
    , _config_tls = False
    , _config_retries = 3
    }

-- Build from def, overriding what's specific; a new field touches only this instance.
prodConfig :: AppConfig
prodConfig = def { _config_host = "prod.example.com", _config_tls = True }

testConfig :: AppConfig
testConfig = def { _config_port = 9090 }
```

Worth it when one record is built in several places with mostly shared values; not for a type built in one place. `def` is a **naming** convention, not a **correctness** one — with no sensible default for a field, prefer a smart constructor or required-named-field construction over a `def` that lies.

### Make Illegal States Unrepresentable
```haskell
-- BAD: stringly-typed
data User = User { _user_role :: String, _user_email :: String }

-- GOOD: types encode constraints
data Role = Admin | Editor | Viewer
  deriving stock (Show, Eq, Ord)

newtype Email = Email { _unEmail :: Text }  -- smart constructor validates

-- Plain String error: reported, never matched on.
mkEmail :: Text -> Either String Email
mkEmail t
  | "@" `T.isInfixOf` t = Right (Email t)
  | otherwise = Left "email must contain '@'"

data User = User
  { _user_role :: !Role
  , _user_email :: !Email
  }
```

### Phantom Types for State Machines
```haskell
data Draft
data Published

data Article (s :: Type) = Article
  { articleTitle :: !Text
  , articleContent :: !Text
  }

publish :: Article Draft -> Article Published
publish (Article t c) = Article t c

-- Only published articles can be shared
share :: Article Published -> IO ()
share = ...
```

### Newtypes for Safety
```haskell
newtype UserId = UserId { unUserId :: Int64 }
  deriving newtype (Eq, Ord, Show, FromJSON, ToJSON)
newtype ProductId = ProductId { unProductId :: Int64 }
  deriving newtype (Eq, Ord, Show, FromJSON, ToJSON)

-- Can't pass a ProductId where a UserId is expected
getUser :: UserId -> IO User
```

## Error Handling

**Default to simple `String`/`Text` errors.** An error only reported or logged, never matched on, is `Either String` (or `ExceptT String`). A bespoke error ADT earns its keep only once the program pattern-matches on the error to drive control flow; one merely shown to a user is friction for no payoff.

```haskell
-- Pure errors: Either, with a plain String message
parseConfig :: Text -> Either String Config

-- App-level errors: ExceptT / MonadError
class Monad m => MonadError e m where
  throwError :: e -> m a
  catchError :: m a -> (e -> m a) -> m a

-- The ReaderT pattern
newtype App a = App { unApp :: ReaderT AppEnv IO a }
  deriving newtype (Functor, Applicative, Monad, MonadIO, MonadReader AppEnv)

-- A typed error EARNS its keep only if you match on it (e.g. map to an HTTP
-- status); if you just log it, Either String / ExceptT String is simpler.
data AppError
  = NotFound Text
  | Unauthorized
  | ValidationError [Text]
  deriving stock (Show)

-- Exceptions in IO, caught at boundaries
throwIO :: Exception e => e -> IO a
catch :: Exception e => IO a -> (e -> IO a) -> IO a

-- RULE: Either for expected failures, exceptions for unexpected/IO ones.
-- Default the error type to String; a sum type only when you match on it.
-- Never use error/undefined in library code.
```

## Common Patterns

### The ReaderT Env Pattern

Preferred application monad: `ReaderT Env IO`. Context — database pool, logger, configuration — passed explicitly everywhere is noisy and brittle; gather it into one environment, uniformly available. Two layers:

- **Uniformity layer (the `AppEnv` record):** one concrete top-level type collecting every resource and configuration the app needs, travelling everywhere through `ReaderT` — not five separate arguments or a record per combination.

- **Least-context layer (the `Has` constraints):** functions constrain on only what they use; one needing just a database pool says so in its type — honest dependencies, testable in isolation, `AppEnv` an implementation detail most code stays uncoupled from.

`ReaderT Env` + `Has`: one concrete top-level environment, granular constraints at the bottom.

#### Structure

```haskell
-- Resources and config, not mutable business state.
data AppEnv = AppEnv
  { appDbPool :: !Pool Connection
  , appLogger :: !Logger
  , appConfig :: !Config
  }

-- Newtype over ReaderT Env IO; avoid deeper stacks — IORef/TVar in the env
-- for mutable state, exceptions for errors.
newtype App a = App (ReaderT AppEnv IO a)
  deriving newtype (Functor, Applicative, Monad, MonadIO, MonadReader AppEnv)

-- Unwrap at the top level.
runApp :: AppEnv -> App a -> IO a
runApp env (App m) = runReaderT m env
```

#### Has-pattern for granular access

```haskell
class Has field env where
  obtain :: env -> field

instance Has (Pool Connection) AppEnv where
  obtain = appDbPool

-- Declares exactly what it needs, uncoupled from AppEnv.
grabPool :: (MonadReader env m, Has (Pool Connection) env) => m (Pool Connection)
grabPool = asks obtain
```

#### What to avoid

- **Deep transformer stacks** — `ExceptT AppError (StateT AppState (ReaderT AppEnv IO))` adds complexity and overhead; `ReaderT Env IO` almost always suffices.
- **`StateT` in the stack** — use an `IORef`/`TVar` in the environment.
- **`ExceptT` in the stack** — throw exceptions in `IO`, catch at boundaries.
- **Mutable business state in the env** — resources (pools, loggers, config) only, not app data like `IORef [User]`.

### Optics (lens/optics)
```haskell
-- With OverloadedRecordDot (GHC 9.2+), simple access often needs no lens.
-- Use lens/optics for nested updates, traversals, prisms of sum types.

-- view, set, over
view _1 (1, 2) -- 1
set _1 10 (1, 2) -- (10, 2)
over _1 (+1) (1, 2) -- (2, 2)

-- Compose with (.)
view (config . database . host) appEnv
over (users . each . name) T.toUpper myData
```

## Testing

### HSpec - Testing Framework
```haskell
-- test/MyProject/TypesSpec.hs
module MyProject.TypesSpec (spec) where

import Test.Hspec
import MyProject.Types

spec :: Spec
spec = do
  describe "mkEmail" $ do
    it "accepts valid emails" $
      mkEmail "user@example.com" `shouldBe` Right (Email "user@example.com")

    it "rejects invalid emails" $
      mkEmail "invalid" `shouldSatisfy` isLeft
```

### QuickCheck - Property Testing
```haskell
import Test.QuickCheck

prop_reverseReverse :: [Int] -> Bool
prop_reverseReverse xs = reverse (reverse xs) == xs

-- Arbitrary for a domain type:
instance Arbitrary Email where
  arbitrary = do
    user <- listOf1 (elements ['a'..'z'])
    domain <- listOf1 (elements ['a'..'z'])
    pure $ Email $ T.pack $ user <> "@" <> domain <> ".com"
```

## Performance Essentials

### Strictness
```haskell
-- Strict fields (almost always want this):
data Config = Config
  { configHost :: !Text -- strict (bang pattern in field)
  , configPort :: !Int
  }

-- BangPatterns in let bindings:
{-# LANGUAGE BangPatterns #-}
let !result = expensiveComputation

-- Use Text, not String. Always.
-- ByteString for binary data; Vector for indexed access, [] for sequential.
-- HashMap/HashSet for large unordered collections; Map/Set for ordered, or when Ord holds.
```

### Profiling
```bash
# Build with profiling
cabal build --enable-profiling

# Run with heap profiling
./my-project +RTS -hc -p -RTS

# Time profiling report
./my-project +RTS -p -RTS
# Generates my-project.prof

# Heap profile visualization
hp2ps -c my-project.hp
```

### Common Space Leaks
```haskell
-- BAD: lazy accumulator
foldl (+) 0 [1..1000000]  -- giant thunk chain

-- GOOD: strict left fold
foldl' (+) 0 [1..1000000]  -- evaluates as it goes

-- BAD: lazy state
modify (\s -> s { count = count s + 1 })  -- thunk builds up

-- GOOD: strict state
modify' (\s -> s { count = count s + 1 })
-- Or: strict fields + evaluate
```

## Commands Reference

| Task | Command |
|---|---|
| Build | `cabal build` |
| Run | `cabal run my-project` |
| Test | `cabal test --test-show-details=direct` |
| REPL | `cabal repl` |
| Docs | `cabal haddock` |
| Lint | `hlint src/` |
| File watch | `ghcid --command="cabal repl"` |
| Deps outdated | `cabal outdated` |
| Clean | `cabal clean` |
| Nix build | `nix build` |
| Nix incremental | `nix develop --command cabal build` |
| Nix shell | `nix develop` |

## Common Gotchas

1. **String is [Char]** — Use `Text` (`text` package) everywhere; `OverloadedStrings` (per-file pragma) for Text literals.
2. **Lazy IO** — Prelude's `readFile` is lazy; use `Data.Text.IO.readFile` or `ByteString.readFile`.
3. **Orphan instances** — Never define a typeclass instance outside the module defining the type or the class; wrap in a newtype.
4. **Cabal hell** — Nix or cabal's solver (v2-build); never `cabal-install` v1 commands.
5. **Records** — Field names are global; prefix uniformly: `_employee_familyName`.
6. **Partial functions** — Never use `head`, `tail`, `fromJust`, `read` in production code; pattern match or go safe.
7. **Unsafe operations** - Never `accursedUnutterablePerformIO`. Only `unsafePerformIO` when you can prove it correct.
8. **Undefined** - `undefined` is fantastic for stubbing things out for incremental development and type checking; it should never exist in production.
9. **foldl vs foldl'** — Always `foldl'` (strict); Prelude's lazy `foldl` is almost never what you want.
10. **Show for serialization** — `Show` is for debugging; `aeson` for JSON, `binary`/`cereal` for binary.
11. **MonadFail** — Pattern match failures in `do` blocks require `MonadFail`; avoid partial patterns there.
12. **Template Haskell ordering** — TH splices create declaration groups: all TH splices must come after the declarations they reference and before declarations referencing the generated code.
13. **Using newer dependencies** - On a version mismatch, upgrade first; with cabal or nix flakes, put an allow-newer in the `cabal.project` file.

## Hackage Package Repository

Definitive source of published Haskell packages: docs, dependencies, version bounds.

- **Most recent** - https://hackage.haskell.org/package/<PACKAGE> i.e. (https://hackage.haskell.org/package/lens)
- **Specific version** - https://hackage.haskell.org/package/<PACKAGE>-<VERSION> i.e. (https://hackage.haskell.org/package/lens-5.3.4)

## Key Libraries

- `text` — Unicode text (strict & lazy); `bytestring` — binary data
- `aeson` — JSON encoding/decoding
- `postgresql-simple`, `mysql-simple` — low-level database access
- `lens` / `optics` — composable getters/setters
- `mtl` — monad transformer classes
- `containers` — Map, Set, Seq (ordered); `unordered-containers` — HashMap, HashSet (fast)
- `vector` — efficient arrays
- `conduit` / `streaming` — streaming
- `warp` — fast HTTP server; `http-client` — HTTP requests
- `stm` — software transactional memory
- `QuickCheck` — property-based testing; `hspec` — BDD-style test framework
- `tasty` — test framework (composable); `criterion` — benchmarking
- `optparse-applicative` — CLI argument parsing
- `katip` — structured logging; `fake` — realistic mock data

## References

- `references/type-system.md` — ADTs, GADTs, type families, type classes, DataKinds, phantom types
- `references/common-patterns.md` — MTL, ReaderT, effect systems, optics, free monads, type-level programming
- `references/libraries.md` — Essential library ecosystem, with examples
- `references/performance.md` — Strictness, profiling, space leaks, concurrency, benchmarking
- `references/ghc-extensions.md` — GHC extensions by category
- `references/nix-haskell.md` — Nix-based development (nixpkgs + haskell.nix)
- `references/cabal-guide.md` — Cabal format, multi-package projects, Hackage publishing
- `references/best-practices.md` — Code organization, Haddock, CI, style guide

## Improving this skill

Open source, meant to sharpen with use — locally, and repo-wide when a lesson generalizes; see `../CONTRIBUTING.md`.

- **Capture when it's wrong.** Note it in `../learnings/` — *what the skill said → what's actually better → how you know*. Captures are git-ignored and local; even a `local-only` note sharpens the skill on your own codebase.
- **Corroborate before sharing.** A lesson flows upstream only if backed by a public source (the GHC User's Guide, the Haskell Report, a library's Hackage Haddocks, the PVP) **or a minimal module that compiles/runs and demonstrates it** — the strongest evidence in Haskell, carrying no private detail. Generalize away from house style, else `local-only`.
- **Respect the skill's opinion — or argue to change it.** It is deliberately opinionated (ReaderT-over-stacks, strict-by-default, `Text`-not-`String`, a conservative `default-extensions` set); revising one needs a demonstrable tradeoff.
- **Propose it as an eval-backed change.** Pair the edit with a test in `eval-workspace/evals/evals.json` that the current skill gets wrong and your edit gets right; the eval suite is the ratchet against regressions.
- **A human approves the merge.** Drafting is automatable; merging isn't. Open a PR with explicit sign-off — never auto-push.
