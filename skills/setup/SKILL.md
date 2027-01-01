---
name: setup
description: Interactive project setup — detects the project, configures the orchestration framework, writes project-local files.
---

# Setup

Run once per project; re-run when the stack changes.

<CRITICAL-REQUIREMENTS>
Setup MUST produce the mandatory outputs for the active platform — a shell script does it, and you MUST run it.

After Phase 2 (user questions), FIRST pick the coverage command from detection and run:

```bash
PLUGIN_ROOT="${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT:-${extensionPath:-}}}"
if [ -z "$PLUGIN_ROOT" ]; then
  setup_script="$(find "${CODEX_HOME:-$HOME/.codex}/plugins/cache" -path '*/lib/setup-mandatory-files.sh' -print -quit 2>/dev/null)"
  if [ -n "$setup_script" ]; then
    PLUGIN_ROOT="$(cd "$(dirname "$setup_script")/.." && pwd)"
  fi
fi
if [ -z "$PLUGIN_ROOT" ] && [ -f "$(pwd)/lib/setup-mandatory-files.sh" ]; then
  PLUGIN_ROOT="$(pwd)"
fi
bash "${PLUGIN_ROOT}/lib/setup-mandatory-files.sh" "$(pwd)" <threshold> "<coverage-command>" --platform <platform>
```

Where:
- `<threshold>` — the chosen percentage (e.g., `100`)
- `<coverage-command>` — enforcement command for the test runner: pytest → `"pytest --cov --cov-fail-under=<threshold>"`; vitest/pnpm → `"pnpm vitest run --coverage"`; jest/npm → `"npx jest --coverage"`; go → `"go test -coverprofile=coverage.out ./..."`; cargo → `"cargo tarpaulin --fail-under <threshold>"`
- `<platform>` — `codex`, `claude`, `gemini`, `opencode`, or `all`:
  - `codex` — `PLUGIN_ROOT` or `CODEX_HOME` present, or user invoked `$setup`
  - `claude` — `CLAUDE_PLUGIN_ROOT` present, or setup skill invoked in Claude Code
  - `gemini` — `extensionPath` present, or setup skill invoked in Gemini
  - `opencode` — in OpenCode
  - `all` — only when the user explicitly asks to configure every supported CLI

The script handles:
1. **Instruction file** — `AGENTS.md` for Codex, `CLAUDE.md` for Claude, `GEMINI.md` for Gemini, `.opencode/OPENCODE.md` for OpenCode; appends the orchestration section (or writes it new), skips if present
2. **`.coverage-thresholds.json`** — thresholds and command at project root
3. **Claude command shims** — Claude/all only: `.claude/commands/start-task.md`, `prime.md`, `review-design.md`, `self-reflect.md`, `pr-shepherd.md`, `brainstorm.md`

It outputs JSON of what was created/skipped/errored.

**If the script is not available or fails**, write these files manually with the Write tool. Do NOT skip them.
</CRITICAL-REQUIREMENTS>

## Pre-Flight

### Existing Profile Check

Glob `docs/project-profile.json`.

- **If it exists**: Read it, summarize the current configuration, AskUserQuestion: "You already have an orchestration project profile. Re-run setup (overwrites choices) or skip?" Options: "Re-run setup" / "Skip". Skips → stop: "Setup skipped. Existing configuration unchanged."
- **If not**: continue to Project Detection.

## Phase 1: Project Detection

Scan the project silently with Glob and Read. Do NOT ask the user for any of it.

### 1.1 Language

Root markers: `package.json` → Node.js / JavaScript; `tsconfig.json` → TypeScript (refines Node.js to TypeScript); `pyproject.toml` OR `setup.py` OR `requirements.txt` → Python; `go.mod` → Go; `Cargo.toml` → Rust; `pom.xml` OR `build.gradle` OR `build.gradle.kts` → Java; `Gemfile` → Ruby; `Makefile` alone (no other markers) → Unknown (ask user).

Multiple languages: note all, use the primary one (most infrastructure) for command generation.

**If none detected**: AskUserQuestion the language/stack before proceeding.

### 1.2 Framework

**Node.js/TypeScript** — `dependencies` + `devDependencies` in `package.json`:

|Dep|Framework|
|---|---|
|`next`|Next.js|
|`nuxt` OR `nuxt3`|Nuxt|
|`@angular/core`|Angular|
|`svelte` OR `@sveltejs/kit`|SvelteKit|
|`react` (without next/nuxt)|React|
|`vue` (without nuxt)|Vue|
|`express`|Express|
|`fastify`|Fastify|
|`hono`|Hono|
|`@nestjs/core`|NestJS|

**Python** — `pyproject.toml` or `requirements.txt`: `fastapi`, `django`, `flask`.

**Go** — `go.mod`: `github.com/gin-gonic/gin` (Gin), `github.com/labstack/echo` (Echo), `github.com/gofiber/fiber` (Fiber).

No framework detected → `null`.

### 1.3 Package Manager (Node.js only)

`pnpm-lock.yaml` → pnpm; `yarn.lock` → yarn; `bun.lockb` → bun; `package-lock.json` → npm. No lock file → `npm`. Non-Node.js → `null`.

### 1.4 Test Runner

**Node.js/TypeScript** (first match wins): `vitest.config.*` or `vitest` in devDeps -> `vitest`; `jest.config.*` or `jest` in devDeps -> `jest`; `mocha` in devDeps -> `mocha`.

**Python**: `[tool.pytest]` in `pyproject.toml` or `pytest` in dependencies -> `pytest` (default for Python).

**Go**: `go test` (built-in). **Rust**: `cargo test` (built-in). **Java/Maven**: `mvn test`. **Java/Gradle**: `gradle test`.

### 1.5 Linter

`.eslintrc*` OR `eslint.config.*` OR `eslint` in devDeps → eslint; `biome.json` OR `@biomejs/biome` in devDeps → biome; `[tool.ruff]` in `pyproject.toml` OR `ruff.toml` → ruff; `.golangci.yml` OR `.golangci.yaml` → golangci-lint; `.clippy.toml` or clippy in Cargo.toml → clippy.

### 1.6 Formatter

`.prettierrc*` OR `prettier` in devDeps → prettier; `biome.json` (also formats) → biome; `black` in Python deps → black; `[tool.ruff.format]` in `pyproject.toml` → ruff format; `rustfmt.toml` OR `.rustfmt.toml` → rustfmt.

Biome as linter and formatter → report once as "Biome (lint + format)".

### 1.7 Type Checker

`tsconfig.json` → tsc; `mypy` in Python deps OR `[tool.mypy]` in `pyproject.toml` → mypy; `pyright` in Python deps OR `pyrightconfig.json` → pyright.

Go (`go vet`) and Rust (`cargo check`) type-check natively — note, do not list separately.

### 1.8 CI Detection

Markers: `.github/workflows/*.yml` → GitHub Actions; `.gitlab-ci.yml` → GitLab CI; `Jenkinsfile` → Jenkins; `.circleci/config.yml` → CircleCI.

### 1.9 Git Hooks Detection

`.husky/` → Husky; `.pre-commit-config.yaml` → pre-commit; `.lefthook.yml` → Lefthook.

### 1.10 Present Results

```
I detected the following:
Language: {language} | Framework: {framework} | Package manager: {package_manager}
Test runner: {test_runner} | Linter: {linter} | Formatter: {formatter}
Type checker: {type_checker} | CI: {ci} | Git hooks: {git_hooks}

Print "None detected" for anything undetected ("N/A" for package manager on non-Node.js).
```

## Phase 2: Interactive Questions

AskUserQuestion for ONLY what detection makes relevant. 3-5 questions maximum.

**Always ask:**

1. **Coverage threshold** — "Test coverage threshold to enforce?" Options: "100% (Recommended)" / "80%" / "60%" / "Custom"

**Ask only if relevant** (options for 2-5: "Yes" / "No", except 4 and 5 which are "Yes (Recommended)" / "No"):

2. **External AI tools** — non-trivial projects only: "Set up external AI tools (Codex/Gemini) for cost savings?"

3. **Visual review** — web framework (Next.js, Nuxt, React, Vue, Angular, SvelteKit, Django, Flask) only: "Enable visual screenshot review for UI changes?"

4. **CI pipeline** — NO CI detected only: "Create a GitHub Actions CI pipeline?"

5. **Git hooks** — NO hooks detected only: "Set up git hooks for pre-push quality checks?"

## Phase 3: Write Required Files

### Step 1: Run the mandatory files script

Run the CRITICAL-REQUIREMENTS command, arguments resolved from detection.

On `"status": "ok"` the 3 mandatory files are done — report what was created. Otherwise fall back as above.

### Step 2: Customize instruction-file TODO sections

Newly written (not appended) instruction file — Edit the TODO placeholders:
  - `npm test` / `npm run test:coverage` → the detected test/coverage commands
  - `TypeScript strict mode` / `ESLint + Prettier` → the detected language tools
  - delete the `<!-- TODO: ... -->` comment lines

Appended to an existing file: skip.

### Step 3: Additional files

#### Knowledge Base

From `./knowledge/`: `patterns.jsonl`, `gotchas.jsonl`, `decisions.jsonl`, `api-behaviors.jsonl`, `codebase-facts.jsonl`, `anti-patterns.jsonl`, `facts.jsonl` → write to `docs/knowledge/`, skipping any that already exist.

#### Shell Utilities

From `./bin/`: `estimate-cost.sh`, `external-tools-verify.sh`, `pr-comments-check.sh`, `pr-comments-filter.sh`, `no-comments-check.py` → write to `bin/`, skipping any that already exist, and `chmod +x`.

#### Node.js Dependency Warning

If Node.js was NOT detected, print:
> "Note: Some shell utilities in `bin/` may require Node.js. Core orchestration functionality does not require Node.js."

`bin/no-comments-check.py` needs Python 3 only. When Python 3 is absent, skip it
and say so — no failure.

#### Conditional Files

- CI chosen YES: `./templates/ci.yml` → `.github/workflows/ci.yml`
- git hooks YES AND (Husky or Node.js project): `./templates/pre-push` → `.husky/pre-push` (chmod +x)
- Always: `./templates/.env.example` → `.env.example`; `./templates/SERVICE-INVENTORY.md` → `SERVICE-INVENTORY.md`; `./templates/gitignore` → merge into existing `.gitignore`

For `.gitignore`, append language-specific entries not already present, never duplicating; always include `.env`, `.DS_Store`, `*.log`.

## Phase 4: Profile Creation

Write `docs/project-profile.json`:

```json
{"framework_version":"1.0.0","distribution":"plugin",
 "installed_at":"{current ISO 8601 timestamp}","updated_at":"{current ISO 8601 timestamp}",
 "detection":{"language":"{detected language}","framework":"{detected framework}","test_runner":"{detected test runner}","linter":"{detected linter}","formatter":"{detected formatter}","package_manager":"{detected package manager}","type_checker":"{detected type checker}","ci":"{detected CI system}","git_hooks":"{detected hook system}"},
 "choices":{"coverage_threshold":100,"external_tools":false,"visual_review":false,"ci_pipeline":false,"git_hooks":false},
 "commands":{"test":"{resolved test command}","coverage":"{resolved coverage command}","lint":"{resolved lint command}","typecheck":"{resolved typecheck command}","format_check":"{resolved format check command}"}}
```

Fill from detection and user answers; `null` for anything undetected.

Command resolution:

|Runner|Pkg|Test|Coverage|
|---|---|---|---|
|vitest|pnpm|`pnpm vitest run`|`pnpm vitest run --coverage`|
|vitest|npm|`npx vitest run`|`npx vitest run --coverage`|
|vitest|yarn|`yarn vitest run`|`yarn vitest run --coverage`|
|jest|pnpm|`pnpm jest`|`pnpm jest --coverage`|
|jest|npm|`npx jest`|`npx jest --coverage`|
|jest|yarn|`yarn jest`|`yarn jest --coverage`|
|mocha|any|`npx mocha`|`npx nyc mocha`|
|pytest|--|`pytest`|`pytest --cov --cov-fail-under={threshold}`|
|go test|--|`go test ./...`|`go test -coverprofile=coverage.out ./...`|
|cargo test|--|`cargo test`|`cargo tarpaulin --fail-under {threshold}`|
|mvn test|--|`mvn test`|`mvn test jacoco:report`|
|gradle test|--|`gradle test`|`gradle test jacocoTestReport`|

## Phase 5: Post-Setup Actions

### 5.1 External Tools (if enabled)

1. Bash: check the CLIs (`command -v codex`, `command -v gemini`)
2. Not installed: tell the user how to install
3. Installed: verify with `--version`
4. Update `docs/external-tools.yaml` — `enabled: true` installed, `enabled: false` missing

### 5.2 Visual Review (if enabled)

1. Bash: `npx playwright install chromium`
2. Report success or failure

### 5.3 Git Hooks (if enabled)

**Node.js/TypeScript**: install Husky if absent, run `npx husky init`, write the pre-push hook.
**Python**: suggest `pip install pre-commit`, offer to create `.pre-commit-config.yaml`.
**Other**: suggest hook tools for the ecosystem.

## Phase 6: Summary

```
Setup complete:
Project: {name} | Language: {language} | Framework: {framework}
Test runner: {test_runner} -> `{test command}` | Coverage: {threshold}% -> `{coverage command}`
Linter: {linter} | Formatter: {formatter} | CI: {ci} | Git hooks: {hooks}
External tools: {Enabled/Disabled} | Visual review: {Enabled/Disabled}

Mandatory files: ✔ {instruction file} — {written new / appended / already present}; ✔ .coverage-thresholds.json — {threshold}% coverage, enforcement: `{command}`; ✔ .claude/commands/ — Claude only: the command shims
Other files written: {list every other file written or modified with its path}

Print "None" for undetected fields. Then: run the platform's start command to begin.
```

**Command naming**: use `$name` forms (`$start`, `$setup`, `$status`, `$pr-shepherd`) when recommending skills, unless the active platform has created and selected its own command shims. Do NOT recommend commands that do not exist on that platform.

Offer 1-2 tips:
- External tools enabled: "Use `$external-tools` to check tool status."
- No CI: "Consider adding CI later -- the framework includes a template at `./templates/ci.yml`."
- Visual review enabled: "The visual review skill will screenshot your app during development."

## Missing Setup Auto-Detection

If `$start` is invoked and `docs/project-profile.json` is missing, the start skill should auto-route here; this skill runs setup, then hands back to `$start` for the user's original request.

## Error Handling

- Bash fails: report the error, offer to skip that step or retry.
- A file cannot be read: note it and continue with other detection.
- AskUserQuestion dismissed: defaults are 100% coverage, no external tools, no visual review.
- Never leave the project half-configured; the pre-flight check lets setup be re-run to completion.
- All template paths are hardcoded in this skill. Never construct file paths from user-provided input.

## Final Verification (run this before declaring setup complete)

Before saying "setup complete", run:

```bash
platform="${AGENTS_PLATFORM:-${CLAUDE_PLUGIN_ROOT:+claude}}"
platform="${platform:-${extensionPath:+gemini}}"
platform="${platform:-${CODEX_HOME:+codex}}"
platform="${platform:-${PLUGIN_ROOT:+codex}}"
platform="${platform:-claude}"
case "$platform" in
  claude) instruction_file="CLAUDE.md" ;;
  gemini) instruction_file="GEMINI.md" ;;
  codex) instruction_file="AGENTS.md" ;;
  *) echo "UNKNOWN PLATFORM: $platform"; exit 1 ;;
esac
echo "$instruction_file:"; grep -c "multi-agent orchestration framework" "$instruction_file" 2>/dev/null || echo "MISSING"
echo "coverage:"; ls .coverage-thresholds.json 2>/dev/null || echo "MISSING"
if [ "$platform" = "claude" ]; then
  echo "shims:"; ls .claude/commands/start-task.md .claude/commands/prime.md .claude/commands/brainstorm.md 2>/dev/null || echo "MISSING"
fi
```

If any output says "MISSING", go back and run the setup-mandatory-files.sh script or create the files manually. Do NOT declare success with missing files.

## Troubleshooting

### Setup script not found

- Run from your project root (where the instruction file lives)
- The skills bundle must be installed where your platform discovers it

### Detection missed my framework

- Check the marker files (e.g., `package.json` for Node.js, `pyproject.toml` for Python)
- Edit `docs/project-profile.json`, or re-run `/setup` to reconfigure

### Can't determine test runner

Multiple test runners: setup asks you to choose; edit `.coverage-thresholds.json` afterward to change the command.

## Next Steps

After setup:
1. Read the project instructions file for platform-specific instructions
2. `/prime` — load relevant knowledge before starting work
3. `/start-task <description>` — begin tracked development work
4. `/review-design` — architecture reviews of design documents
