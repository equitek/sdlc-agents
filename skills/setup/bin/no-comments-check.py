#!/usr/bin/env python3
import os
import re
import subprocess
import sys

USAGE = """no-comments-check.py — find comments added by a diff

Usage:
    no-comments-check.py [BASE] [--staged]

    BASE       ref to diff against (default: main, falling back to HEAD~1)
    --staged   check the staged diff instead of BASE..HEAD

A candidate finder, not a gate: string literals and heredocs can look like
comments, so confirm each hit. What it does prove is that the line was added
by this diff.

Exit codes: 0 = no candidates, 1 = candidates found, 2 = could not run.
"""

SKIP_EXTENSIONS = {
    ".md", ".markdown", ".txt", ".rst", ".json", ".jsonl", ".yaml", ".yml",
    ".toml", ".ini", ".cfg", ".lock", ".html", ".css", ".scss", ".svg",
}

LINE_PATTERNS = [
    re.compile(r"^\s*--\s*[\|\^]"),
    re.compile(r"^\s*--\s+"),
    re.compile(r"^\s*#(?!!)"),
    re.compile(r"^\s*;;"),
    re.compile(r"^\s*%"),
    re.compile(r"^\s*<!--"),
    re.compile(r"^\s*\*"),
]

STRING_RE = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')

TRAILING = {
    ".hs": re.compile(r"\s--\s"),
    ".lua": re.compile(r"\s--\s"),
    ".sql": re.compile(r"\s--\s"),
    ".py": re.compile(r"\s#\s"),
    ".rb": re.compile(r"\s#\s"),
    ".sh": re.compile(r"\s#\s"),
    ".yaml": re.compile(r"\s#\s"),
    ".yml": re.compile(r"\s#\s"),
    ".ts": re.compile(r"\s//\s"),
    ".tsx": re.compile(r"\s//\s"),
    ".js": re.compile(r"\s//\s"),
    ".jsx": re.compile(r"\s//\s"),
    ".rs": re.compile(r"\s//\s"),
    ".go": re.compile(r"\s//\s"),
    ".c": re.compile(r"\s//\s"),
    ".h": re.compile(r"\s//\s"),
}


def run_git(args):
    proc = subprocess.run(["git"] + args, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        sys.exit(2)
    return proc.stdout


def resolve_base(base):
    proc = subprocess.run(
        ["git", "rev-parse", "--verify", base], capture_output=True
    )
    return base if proc.returncode == 0 else "HEAD~1"


def iter_added_lines(diff_text):
    path = None
    lineno = 0
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            path = line[6:]
        elif line.startswith("@@"):
            match = re.search(r"\+(\d+)", line)
            lineno = int(match.group(1)) if match else 0
        elif line.startswith("+") and not line.startswith("+++"):
            yield path, lineno, line[1:]
            lineno += 1


def strip_strings(text):
    return STRING_RE.sub('""', text)


def has_trailing_comment(path, text):
    ext = os.path.splitext(path)[1]
    pattern = TRAILING.get(ext)
    if pattern is None:
        return False
    return bool(pattern.search(strip_strings(text)))


def looks_like_comment(text):
    if text.strip().startswith("#!"):
        return False
    stripped = strip_strings(text)
    if "/*" in stripped:
        return True
    if "//" in stripped and not re.search(r"https?://", stripped):
        return True
    return any(pattern.search(stripped) for pattern in LINE_PATTERNS)


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(USAGE)
        return 0

    staged = "--staged" in sys.argv
    positional = [a for a in sys.argv[1:] if not a.startswith("--")]
    base = resolve_base(positional[0] if positional else "main")

    diff = run_git(
        ["diff", "--cached" if staged else f"{base}..HEAD",
         "--unified=0", "--no-color"]
    )

    hits = [
        (path, lineno, text.rstrip())
        for path, lineno, text in iter_added_lines(diff)
        if path
        and not any(path.endswith(ext) for ext in SKIP_EXTENSIONS)
        and (looks_like_comment(text) or has_trailing_comment(path, text))
    ]

    if not hits:
        print("No comment candidates in the diff.")
        return 0

    print(f"{len(hits)} comment candidate(s) added by this diff:\n")
    for path, lineno, text in hits:
        print(f"{path}:{lineno}: {text.strip()}")
    print(
        "\nConfirm each. A comment is not checkable by any gate. Name the "
        "replacement\n— rename, newtype, narrower type, test name, or a docs/ "
        "entry — and delete it."
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
