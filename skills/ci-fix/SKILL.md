---
name: ci-fix
description: Fix CI failures efficiently — download full CI logs to a file, split into sections (build, test failures, timing, coverage), surface the failures section first.
---

# ci-fix

Use when asked to fix CI failures, debug a failing CI job, or investigate a red
CI run. This skill prevents the common failure mode of loading enormous CI log
output directly into the LLM context (which can blow up token consumption or
hit output truncation limits).

## The Problem

`gh run view --log-failed` prints the full text of all failed steps. A typical CI
log is 100K+ characters, mostly dependency installation and build output. Loading
it directly wastes tokens and often hits the 50KB tool-output truncation limit,
leaving an incomplete picture.

## The Solution: Download → Decompose → Surface

### Step 1: Identify the failed run and job

```bash
# List recent runs (via BIN_EXEC for credential injection)
gh run list --limit 5 --json databaseId,status,conclusion,headBranch,displayTitle
```

Find the failed run (conclusion: "failure"). Note the `databaseId`.

### Step 2: Download the full log to a file

**Critical**: use `SHELL_EXEC` with a redirect to a file, NOT `BIN_EXEC` directly.
`BIN_EXEC` output is bounded and truncates at ~50KB; `SHELL_EXEC` with a redirect
captures the full log to disk without loading it into the context.

```bash
# Download failed-step logs to a file
gh run view <run-id> --log-failed > /tmp/ci-failed-log.txt 2>&1

# If that produces insufficient output (some runs need --log for full context):
gh run view <run-id> --log > /tmp/ci-full-log.txt 2>&1

# Check the size
wc -l /tmp/ci-failed-log.txt
```

**Note**: `gh` via `SHELL_EXEC` gets NO credential injection. On an auth error, use
`BIN_EXEC` with `binary="gh"` to verify the run ID, then `SHELL_EXEC` for the
redirect (the log download endpoint reads `GITHUB_TOKEN` from the environment,
which may work without vault injection depending on repo visibility). If
`SHELL_EXEC` still fails:

```bash
# Alternative: download logs zip via the API (needs BIN_EXEC for auth)
# Then extract and read with FILE_READ
```

### Step 3: Decompose the log into sections

GitHub Actions logs have a well-defined structure. Parse the file into sections
using these markers:

|Section|Start marker|End marker|Priority|
|---|---|---|---|
|**Job setup**|`Current runner version:`|`##[group]Run actions/checkout`|Skip|
|**Dependency install**|`##[group]Run` (install)|`##[endgroup]` (next)|Low — check for install errors|
|**Build**|`##[group]Run` (build)|`##[endgroup]` (next)|**High**|
|**Test execution**|`##[group]Run` (test)|End of step|**Highest**|
|**Test failures**|`FAIL` / `Failures:` / `Error:`|Next summary marker|**Highest** — this is what you need|
|**Coverage**|`##[group]Run` (coverage)|End of step|Skip|

Adapt the markers to the workflow in `.github/workflows/`. The order is stable:
setup → install → build → test → coverage/upload.

### Step 4: Extract the relevant section(s)

Use `grep`, `sed`, or `awk` to extract only what you need. Always start with
**failures**:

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

A CI matrix (linux / darwin / windows) prefixes each log line with its job:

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
- **Compilation error**: the compiler named a file and line. Fix the code.
- **Missing dependency**: not installed or declared incorrectly. Check the manifest and lockfile.
- **Bundler/packaging failure**: read the packaging step — rarely a code bug.

### Test failures
- **Assertion failure**: read the message, fix the code or test.
- **Test hang/timeout**: look for the last test started before the timeout.
- **Flaky test**: passes locally, fails in CI. Look for timing- or port-dependent tests.

### Install/cache failures
- **Lockfile mismatch**: manifest and lockfile disagree. Run the install command locally to refresh.
- **Registry/auth failure**: check the token or registry config in the workflow.
- **Cache miss**: many "building" lines where you expected "copying path". Warm the cache by running on main.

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
