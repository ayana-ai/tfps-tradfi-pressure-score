#!/usr/bin/env python3
"""
verify_release.py — TFPS release verification (offline, deterministic).

Checks (each can be run independently via flags):
  --source-only    : canonical Pine source SHA256 + size + Pine v6 + license header
  --structure-only : expected repository structure present
  --manifest-only  : release manifest schema + consistency with source
  (no flag)        : all of the above

This script does NOT compile or render Pine in TradingView. It verifies the
documented source identity and repository consistency only. Real TradingView
compile/render acceptance requires separate evidence (see docs/LIMITATIONS.md).

Exit code 0 = all checks pass; non-zero = at least one failure.
"""
import argparse
import hashlib
import json
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SOURCE_PATH = os.path.join(REPO_ROOT, "src", "TFPS_TradFi_Pressure_Score.pine")
MANIFEST_PATH = os.path.join(REPO_ROOT, "releases", "RELEASE_MANIFEST.json")

CANONICAL_SOURCE_SHA256 = "f7e89e092a37b48af2da38a774cbd93b90a01b2df7b72023c933f4986b91d1e0"
CANONICAL_SOURCE_SIZE = 155429

EXPECTED_STRUCTURE = [
    ".gitattributes",
    ".github/CODEOWNERS",
    ".github/ISSUE_TEMPLATE/bug_report.yml",
    ".github/ISSUE_TEMPLATE/data_feed_issue.yml",
    ".github/ISSUE_TEMPLATE/research_question.yml",
    ".github/pull_request_template.md",
    ".github/workflows/validation.yml",
    ".gitignore",
    "CHANGELOG.md",
    "CITATION.cff",
    "CONTRIBUTING.md",
    "LICENSE",
    "NOTICE",
    "README.md",
    "SECURITY.md",
    "docs/DASHBOARD_REFERENCE.md",
    "docs/DATA_SOURCES.md",
    "docs/FAQ.md",
    "docs/LIMITATIONS.md",
    "docs/METHODOLOGY.md",
    "docs/TFPS_Handbook_v1.3_Illustrated_Second_Edition.html",
    "docs/TIMEFRAMES_AND_CONFIRMATION.md",
    "docs/USER_GUIDE.md",
    "docs/assets/charts/01-research-dark.webp",
    "docs/assets/charts/02-quick-start-5m.webp",
    "docs/assets/charts/03-compact-dark.webp",
    "docs/assets/charts/04-standard-light.webp",
    "docs/assets/charts/05-research-light.webp",
    "docs/assets/charts/06-holiday-gap-5m.webp",
    "docs/assets/charts/07-warmup-5m-fixed4h.webp",
    "docs/assets/charts/08-hourly-chart-fixed4h.webp",
    "docs/assets/charts/09-4h-chart-fixed4h.webp",
    "docs/assets/charts/10-fixed1h-5m-comparison.webp",
    "docs/assets/diagrams/01_model_pipeline.svg",
    "docs/assets/diagrams/02_interval_matching.svg",
    "docs/assets/diagrams/03_state_impulse_matrix.svg",
    "docs/assets/diagrams/04_why_accounting.svg",
    "docs/assets/diagrams/05_coupling_validation.svg",
    "docs/assets/diagrams/06_evidence_levels.svg",
    "docs/assets/diagrams/07_freshness_decision.svg",
    "docs/assets/diagrams/08_impulse_envelope.svg",
    "docs/handbook.css",
    "pyproject.toml",
    "releases/RELEASE_MANIFEST.json",
    "releases/RELEASE_NOTES.md",
    "scripts/audit_public_files.py",
    "scripts/reproduce_validation.py",
    "scripts/verify_release.py",
    "src/TFPS_TradFi_Pressure_Score.pine",
    "tests/fixtures/synthetic_market.meta.json",
    "tests/regression/test_source_identity.py",
    "tests/unit/test_coupling.py",
    "tests/unit/test_env_envelope_mirrors.py",
    "tests/unit/test_model_core_mirrors.py",
    "tests/unit/test_temporal_contracts.py",
    "tests/unit/test_why_identity.py",
    "tests/unit/test_replay_clock_mirrors.py",
    "tests/unit/test_incremental_moments_parity.py",
    "validation/README.md",
    "validation/VALIDATION_REPORT_1.3.md",
    "validation/VALIDATION_REPORT_1.3.1.md",
    "validation/coupling_parity/README.md",
    "validation/coupling_parity/sa1_reference/coupling_ref.py",
    "validation/coupling_parity/sa1_reference/fixtures/F1_baseline_konzentriert.json",
    "validation/coupling_parity/sa1_reference/fixtures/F2_invers.json",
    "validation/coupling_parity/sa1_reference/fixtures/F3_weekend_gap.json",
    "validation/coupling_parity/sa1_reference/fixtures/F4_forward_fill_falle.json",
    "validation/coupling_parity/sa1_reference/fixtures/F5_low_sample.json",
    "validation/coupling_parity/sa1_reference/fixtures/F6_us10y_bp_vs_log.json",
    "validation/coupling_parity/sa1_reference/fixtures/F7_stability_flip.json",
    "validation/coupling_parity/sa1_reference/fixtures/F8_decoupling_egal.json",
    "validation/coupling_parity/sa1_reference/fixtures/README.md",
    "validation/coupling_parity/sa1_reference/make_fixtures.py",
    "validation/coupling_parity/sa1_reference/test_coupling.py",
    "validation/golden_oracle/README.md",
    "validation/golden_oracle/SUPERSEDED_ORIGINS.md",
    "validation/golden_oracle/make_synthetic_oracle_inputs.py",
    "validation/golden_oracle/oracle_time_contract.py",
    "validation/golden_oracle/test_golden_oracle_time_contract.py",
    "validation/realtime_reload/DISCLOSURE.md",
    "validation/realtime_reload/final-tradingview-render.webp",
    "validation/session_calendar/README.md",
    "validation/session_calendar/test_session_calendar.py",
    "validation/timeframe_parity/README.md",
    "validation/why_identity/README.md",
    "validation/why_identity/test_why_identity.py",
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_source():
    failures = []
    if not os.path.isfile(SOURCE_PATH):
        return [f"canonical source missing: {SOURCE_PATH}"]
    actual_sha = sha256_file(SOURCE_PATH)
    if actual_sha != CANONICAL_SOURCE_SHA256:
        failures.append(f"SOURCE DRIFT: expected {CANONICAL_SOURCE_SHA256}, got {actual_sha}")
    actual_size = os.path.getsize(SOURCE_PATH)
    if actual_size != CANONICAL_SOURCE_SIZE:
        failures.append(f"size mismatch: expected {CANONICAL_SOURCE_SIZE}, got {actual_size}")
    with open(SOURCE_PATH, encoding="utf-8") as f:
        first = f.readline()
    if not first.startswith("//@version=6"):
        failures.append("source is not Pine Script v6")
    with open(SOURCE_PATH, encoding="utf-8") as f:
        content = f.read()
    if "SPDX-License-Identifier: Apache-2.0" not in content:
        failures.append("missing Apache-2.0 SPDX license header")
    return failures


def check_structure():
    failures = []
    missing = [p for p in EXPECTED_STRUCTURE if not os.path.exists(os.path.join(REPO_ROOT, p))]
    if missing:
        failures.append(f"missing expected files: {missing}")
    return failures


def check_manifest():
    failures = []
    if not os.path.isfile(MANIFEST_PATH):
        return [f"release manifest missing: {MANIFEST_PATH}"]
    try:
        with open(MANIFEST_PATH, encoding="utf-8") as f:
            manifest = json.load(f)
    except json.JSONDecodeError as e:
        return [f"manifest is not valid JSON: {e}"]

    # Required top-level keys
    required_keys = [
        "canonical_source", "license", "code_version", "verification_scripts",
        "golden_oracle", "test_commands", "evidence_provenance",
        "remaining_blocked_tests", "publication_eligibility", "human_approval_requirements",
    ]
    for k in required_keys:
        if k not in manifest:
            failures.append(f"manifest missing required key: {k}")

    # Source consistency
    src = manifest.get("canonical_source", {})
    if src.get("sha256") != CANONICAL_SOURCE_SHA256:
        failures.append("manifest canonical_source.sha256 mismatch")
    if src.get("size_bytes") != CANONICAL_SOURCE_SIZE:
        failures.append("manifest canonical_source.size_bytes mismatch")

    # v1.3.1: the operator runtime-verified the RC4 candidate (profiler + Bar Replay);
    # the release source is that candidate minus two version labels (LABEL_ONLY_DIFF).
    # Verify the recorded relationship and that the release source hash matches the
    # canonical source. The historical v1.3.0 render evidence is retained as reference.
    runtime = manifest.get("tradingview_verification", {})
    release_src = runtime.get("release_source", {})
    operator_cand = runtime.get("operator_verified_candidate", {})
    prior = runtime.get("prior_release_reference", {})
    if release_src.get("sha256") != CANONICAL_SOURCE_SHA256:
        failures.append("TradingView release_source sha256 does not match canonical source")
    if release_src.get("relationship_to_verified_candidate") != "LABEL_ONLY_DIFF":
        failures.append("TradingView release_source must document LABEL_ONLY_DIFF relationship")
    if not operator_cand.get("sha256"):
        failures.append("TradingView operator_verified_candidate sha256 missing")
    if prior.get("v1.3.0_source_sha256") != "4b627c0e6b1e5e640b200bf9fbdf6e69e044c445a9b4ff8ae97956db8d9c86bb":
        failures.append("TradingView prior v1.3.0 source identity mismatch")
    prior_evidence = prior.get("v1.3.0_evidence")
    if prior_evidence != "validation/realtime_reload/final-tradingview-render.webp":
        failures.append("manifest TradingView prior evidence path mismatch")
    elif not os.path.isfile(os.path.join(REPO_ROOT, prior_evidence)):
        failures.append("TradingView prior evidence file missing")
    elif sha256_file(os.path.join(REPO_ROOT, prior_evidence)) != prior.get("v1.3.0_evidence_sha256"):
        failures.append("TradingView prior evidence hash mismatch")

    # License consistency
    lic = manifest.get("license", {})
    if lic.get("spdx") != "Apache-2.0":
        failures.append("manifest license.spdx is not Apache-2.0")

    return failures


def main():
    parser = argparse.ArgumentParser(description="TFPS release verification (offline)")
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--structure-only", action="store_true")
    parser.add_argument("--manifest-only", action="store_true")
    args = parser.parse_args()

    run_all = not (args.source_only or args.structure_only or args.manifest_only)

    all_failures = []
    if run_all or args.source_only:
        f = check_source()
        status = "PASS" if not f else "FAIL"
        print(f"[source]    {status}" + ("" if not f else f" -> {f}"))
        all_failures += f
    if run_all or args.structure_only:
        f = check_structure()
        status = "PASS" if not f else "FAIL"
        print(f"[structure] {status}" + ("" if not f else f" -> {f}"))
        all_failures += f
    if run_all or args.manifest_only:
        f = check_manifest()
        status = "PASS" if not f else "FAIL"
        print(f"[manifest]  {status}" + ("" if not f else f" -> {f}"))
        all_failures += f

    if all_failures:
        print(f"\nVERIFY_RELEASE: FAIL ({len(all_failures)} issue(s))")
        sys.exit(1)
    print("\nVERIFY_RELEASE: PASS")
    sys.exit(0)


if __name__ == "__main__":
    main()
