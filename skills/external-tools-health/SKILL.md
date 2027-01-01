---
name: external-tools-health
description: Check whether external AI CLI tools (Codex, Gemini) are installed and configured; report what is available.
---
# External Tools Health Check

## Usage

```text
/external-tools-health
```

## Steps

1. **Check CLI availability**:
   ```bash
   command -v codex >/dev/null 2>&1 && echo "codex: available" || echo "codex: not found"
   command -v gemini >/dev/null 2>&1 && echo "gemini: available" || echo "gemini: not found"
   ```

2. **Check configuration**: if `docs/external-tools.yaml` exists, read it and report which adapters are enabled/disabled.

3. **Run verification scripts** (if available):
   ```bash
   bash bin/external-tools-verify.sh
   ```

4. **Report status**: summary table of each tool's install status, configuration, reachability.

## Related

- `skills/external-tools/SKILL.md` — the external tools delegation skill
- `bin/external-tools-verify.sh` — verification script
