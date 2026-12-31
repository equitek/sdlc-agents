---
name: ci-fix
description: Fix CI failures efficiently — downloads full CI logs to a file, decomposes them into sections (build, test failures, timing, coverage), and surfaces the failures section first to avoid LLM context blowup
---

# ci-fix

Use when asked to fix CI failures, debug a failing CI job, or investigate a red
CI run. This skill prevents the common failure mode of loading enormous CI log
output directly into the LLM context (which can blow up token consumption or
hit output truncation limits).

## The Problem

`gh run view --log-failed` produces the full text of all failed steps. A
typical CI log can be 100K+ characters — mostly dependency installation and
build output. Loading this directly into the context window wastes tokens and
often hits the 50KB tool output truncation limit, leaving the agent with an
incomplete picture.

## The Solution: Download → Decompose → Surface

### Step 1: Identify the failed run and job

```bash
# List recent runs (via BIN_EXEC for credential injection)
gh run list --limit 5 --json databaseId,status,conclusion,headBranch,displayTitle
```

Find the failed run (conclusion: "failure"). Note the `databaseId`.

### Step 2: Download the full log to a file

**Critical**: Use `SHELL_EXEC` with a redirect to a file, NOT `BIN_EXEC` directly.
`BIN_EXEC` output is bounded and will truncate at ~50KB. `SHELL_EXEC` with a
redirect captures the full log to disk without loading it into the context.

```bash
# Download failed-step logs to a file
gh run view <run-id> --log-failed > /tmp/ci-failed-log.txt 2>&1

# If that produces insufficient output (some runs need --log for full context):
gh run view <run-id> --log > /tmp/ci-full-log.txt 2>&1

# Check the size
wc -l /tmp/ci-failed-log.txt
```

**Note**: `gh` via `SHELL_EXEC` does NOT get credential injection. If you get
an auth error, use `BIN_EXEC` with `binary="gh"` to first verify the run ID is
valid, then use `SHELL_EXEC` for the redirect (the log download endpoint uses
the `GITHUB_TOKEN` from the environment, which may work even without vault
injection depending on the repo's visibility). If `SHELL_EXEC` fails with auth
errors, fall back to the API approach:

```bash
# Alternative: download logs zip via the API (needs BIN_EXEC for auth)
# Then extract and read with FILE_READ
```

### Step 3: Decompose the log into sections

GitHub Actions logs have a well-defined structure. Parse the downloaded file
into sections using these markers:

| Section | Start marker | End marker | Priority |
|---------|-------------|-----------|----------|
| **Job setup** | `Current runner version:` | `##[group]Run actions/checkout` | Skip |
| **Dependency install** | `##[group]Run` (install step) | `##[endgroup]` (next) | Low — check for install errors |
| **Build** | `##[group]Run` (build step) | `##[endgroup]` (next) | **High** — build failures here |
| **Test execution** | `##[group]Run` (test step) | End of step | **Highest** — failures are here |
| **Test failures** | `FAIL` / `Failures:` / `Error:` | Next summary marker | **Highest** — this is what you need |
| **Coverage** | `##[group]Run` (coverage step) | End of step | Skip |

Adapt the markers to the actual workflow in `.github/workflows/`. The section
order is stable: setup → install → build → test → coverage/upload.

### Step 4: Extract the relevant section(s)

Use `grep`, `sed`, or `awk` to extract only the section you need. Always start
with the **failures** section:

```bash
# Extract test failures and error context (highest priority)
grep -n -E 'FAIL|Error:|AssertionError|✗|✖' /tmp/ci-failed-log.txt | head -50

# Extract the test step output
sed -n '/##\[group\]Run .*test/,/##\[endgroup\]/p' /tmp/ci-failed-log.txt > /tmp/ci-test.txt
wc -l /tmp/ci-test.txt

# If no failure lines, the failure is likely in the Build step
sed -n '/##\[group\]Run .*build/,/##\[endgroup\]/p' /tmp/ci-failed-log.txt > /tmp/ci-build.txt
wc -l /tmp/ci-build.txt
```

### Step 5: Read the extracted section with FILE_READ

Only now, with the relevant section extracted to a small file, use `FILE_READ`
to load it into the context:

```
FILE_READ { "path": "/tmp/ci-failures.txt" }
```

If the failures section is empty or the file doesn't exist, the failure is
likely in the Build step. Read `ci-build.txt` next.

### Step 6: Fix the failure

Once you have the relevant failure output in context:
1. Identify the root cause from the error message
2. Make the fix in the codebase
3. Push and let CI re-run
4. If CI fails again, repeat from Step 2

## Which job failed?

If the CI matrix has multiple entries (e.g. linux / darwin / windows), the log
prefix tells you which job each line belongs to:

```
Build & Test (macos-latest)\tUNKNOWN STEP\t<timestamp> <log line>
Build & Test (ubuntu-latest)\tUNKNOWN STEP\t<timestamp> <log line>
```

Filter for the failed job:

```bash
grep "^Build & Test (macos-latest)" /tmp/ci-failed-log.txt > /tmp/ci-darwin.txt
grep "^Build & Test (ubuntu-latest)" /tmp/ci-failed-log.txt > /tmp/ci-linux.txt
```

## Common Failure Patterns

### Build failures
- **Compilation error**: the compiler named a file and a line. Fix the code.
- **Missing dependency**: a package isn't installed or is declared incorrectly. Check the project's manifest and lockfile.
- **Bundler/packaging failure**: read the packaging step's output — a packaging failure is rarely a code bug.

### Test failures
- **Assertion failure**: A test assertion failed. Read the failure message, fix the code or test.
- **Test hang/timeout**: Look for the last test started before the timeout.
- **Flaky test**: Test passes locally but fails in CI. Look for timing-dependent or port-dependent tests.

### Install/cache failures
- **Lockfile mismatch**: the manifest and lockfile disagree. Run the install command locally to refresh the lockfile.
- **Registry/auth failure**: check the token or registry configuration in the workflow.
- **Cache miss (build cache)**: many "building" lines where you expected "copying path". The cache needs warming — run on main to push paths.

## Decision Tree

```
Did CI fail?
├── Which job? (linux / darwin / windows / both)
├── Which step?
│   ├── Install dependencies → lockfile or registry error?
│   ├── Build → compilation error? read the build section
│   └── Test
│       ├── Tests didn't compile → read compilation errors
│       ├── Tests ran but had failures → read failure section
│       └── Tests hung → check last output before timeout
└── Extract only the relevant section, then fix
```
