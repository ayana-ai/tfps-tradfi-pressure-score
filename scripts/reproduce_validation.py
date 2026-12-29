#!/usr/bin/env python3
"""Run the full TFPS offline verification suite from any working directory.

Install pytest first. The suite uses synthetic inputs and needs no market
data or TradingView access.
"""
import os
import subprocess
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def main():
    steps = [
        ([sys.executable, "scripts/verify_release.py"], "Release identity and structure"),
        ([sys.executable, "scripts/audit_public_files.py"], "Publication inventory and content scan"),
        ([sys.executable, "-m", "pytest", "tests/", "validation/", "-p", "no:cacheprovider"], "All model, reference and regression tests"),
        ([sys.executable, "validation/golden_oracle/test_golden_oracle_time_contract.py"], "Golden oracle direct runner"),
    ]
    failed = []
    for command, label in steps:
        print(f"\n=== {label} ===", flush=True)
        if label == "Golden oracle direct runner":
            result = subprocess.run(command, cwd=REPO_ROOT, capture_output=True, text=True)
            out = result.stdout + result.stderr
            if result.returncode:
                print(out, end="")
            else:
                print("\n".join(out.strip().splitlines()[-4:]))
        else:
            result = subprocess.run(command, cwd=REPO_ROOT)
        if result.returncode:
            failed.append(label)
    if failed:
        print(f"REPRODUCE_VALIDATION: FAIL ({', '.join(failed)})")
        return 1
    print("REPRODUCE_VALIDATION: PASS (all offline validation steps succeeded)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
