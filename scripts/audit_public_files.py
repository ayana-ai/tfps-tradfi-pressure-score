#!/usr/bin/env python3
"""Check the released file inventory and recognizable sensitive content.

The audit is intentionally conservative: only the exact paths listed in
verify_release.py are allowed. Local development caches are ignored unless
tracked in Git. The scan is not a comprehensive secret scanner, image
inspection tool or proof of licensing; human review remains essential.
"""
import os
from pathlib import Path
import re
import subprocess
import sys

from verify_release import EXPECTED_STRUCTURE

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCAL_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache",
              ".mypy_cache", ".ruff_cache", "node_modules"}
SECRET_PATTERNS = [
    r"""(?i)\b(api[_-]?key|apikey|secret[_-]?key|access[_-]?token|auth[_-]?token|private[_-]?key)\b\s*[:=]\s*['"][A-Za-z0-9_\-]{16,}""",
    r"""(?i)\b(password|passwd|pwd)\b\s*[:=]\s*['"][^'"]{6,}""",
    r"-----BEGIN (RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----",
    r"(?i)ghp_[A-Za-z0-9]{36}",
    r"(?i)sk-[A-Za-z0-9]{20,}",
    r"(?i)xox[baprs]-[A-Za-z0-9-]{10,}",
    r"(?i)AKIA[0-9A-Z]{16}",
]


def audit(root=REPO_ROOT, expected_paths=EXPECTED_STRUCTURE):
    root = Path(root)
    allowed = set(expected_paths)
    findings = []

    # For a checkout, catch tracked artifacts even in ignored directories.
    if (root / ".git").exists():
        try:
            result = subprocess.run(
                ["git", "-C", str(root), "ls-files", "-z"],
                check=True, capture_output=True,
            )
            tracked = {os.fsdecode(p) for p in result.stdout.split(b"\0") if p}
            for path in sorted(tracked - allowed):
                findings.append(("UNEXPECTED_TRACKED_FILE", path))
        except (OSError, subprocess.CalledProcessError) as exc:
            findings.append(("GIT_INVENTORY_ERROR", type(exc).__name__))

    for directory, dirs, files in os.walk(root, followlinks=False):
        directory = Path(directory)
        for name in list(dirs):
            path = directory / name
            if path.is_symlink():
                findings.append(("SYMLINK", path.relative_to(root).as_posix()))
                dirs.remove(name)
            elif name in LOCAL_DIRS:
                dirs.remove(name)

        for name in files:
            path = directory / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                findings.append(("SYMLINK", rel))
                continue
            if rel not in allowed:
                findings.append(("UNEXPECTED_FILE", rel))
                continue
            try:
                if path.stat().st_size > 5_000_000:
                    findings.append(("FILE_TOO_LARGE", rel))
                    continue
                data = path.read_bytes()
                if path.suffix.lower() == ".webp":
                    if not (data.startswith(b"RIFF") and data[8:12] == b"WEBP"):
                        findings.append(("UNEXPECTED_IMAGE_FORMAT", rel))
                    continue
                # All other release paths are text. Scan the full file.
                content = data.decode("utf-8")
                if any(re.search(pattern, content) for pattern in SECRET_PATTERNS):
                    findings.append(("SECRET_PATTERN", rel))
            except (OSError, UnicodeError) as exc:
                findings.append(("READ_ERROR", rel, type(exc).__name__))
    return findings


def main():
    findings = audit()
    if findings:
        for finding in findings:
            print("  " + ": ".join(finding))
        print(f"PUBLICATION_SAFETY_AUDIT: FAIL ({len(findings)} finding(s))")
        return 1
    print("PUBLICATION_SAFETY_AUDIT: PASS (expected inventory and content scan)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
