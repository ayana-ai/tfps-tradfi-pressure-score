"""
TFPS source-identity + repository-structure regression tests (offline, deterministic).

Validates:
  - The canonical Pine source matches its recorded SHA256 (byte-lock).
  - The expected repository structure is present.
  - The release manifest is schema-consistent with the source.

These tests guard against accidental source drift and structure breakage.
"""
import hashlib
import json
import os

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SOURCE_PATH = os.path.join(REPO_ROOT, "src", "TFPS_TradFi_Pressure_Score.pine")

# Released Pine source. Its hash is independent of documentation revisions.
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


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def test_source_exists():
    assert os.path.isfile(SOURCE_PATH), f"canonical source missing: {SOURCE_PATH}"


def test_source_sha256_matches_canonical():
    actual = _sha256(SOURCE_PATH)
    assert actual == CANONICAL_SOURCE_SHA256, (
        f"SOURCE DRIFT DETECTED: expected {CANONICAL_SOURCE_SHA256}, got {actual}. "
        "The canonical Pine source is byte-locked; do not edit without a version bump."
    )


def test_source_size_matches_canonical():
    actual = os.path.getsize(SOURCE_PATH)
    assert actual == CANONICAL_SOURCE_SIZE, f"expected {CANONICAL_SOURCE_SIZE}, got {actual}"


def test_source_is_pine_v6():
    with open(SOURCE_PATH, encoding="utf-8") as f:
        first = f.readline()
    assert first.startswith("//@version=6"), "source must be Pine Script v6"


def test_source_has_license_header():
    with open(SOURCE_PATH, encoding="utf-8") as f:
        content = f.read()
    assert "SPDX-License-Identifier: Apache-2.0" in content


def test_repository_structure_present():
    missing = [p for p in EXPECTED_STRUCTURE if not os.path.exists(os.path.join(REPO_ROOT, p))]
    assert not missing, f"missing expected repo files: {missing}"


def test_release_manifest_consistent():
    manifest_path = os.path.join(REPO_ROOT, "releases", "RELEASE_MANIFEST.json")
    assert os.path.isfile(manifest_path), "release manifest missing"
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
    src = manifest.get("canonical_source", {})
    assert src.get("sha256") == CANONICAL_SOURCE_SHA256, "manifest source sha256 mismatch"
    assert src.get("size_bytes") == CANONICAL_SOURCE_SIZE, "manifest source size mismatch"


def _audit_module():
    import importlib.util
    import sys

    scripts = os.path.join(REPO_ROOT, "scripts")
    sys.path.insert(0, scripts)
    try:
        spec = importlib.util.spec_from_file_location("tfps_public_audit", os.path.join(scripts, "audit_public_files.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(scripts)


def test_publication_audit_rejects_unexpected_file(tmp_path):
    audit = _audit_module().audit
    (tmp_path / "README.md").write_text("TFPS")
    assert not audit(tmp_path, ["README.md"])
    (tmp_path / "unreviewed.csv").write_text("x,y")
    assert ("UNEXPECTED_FILE", "unreviewed.csv") in audit(tmp_path, ["README.md"])


def test_publication_audit_detects_secret_in_allowed_text(tmp_path):
    audit = _audit_module().audit
    (tmp_path / "README.md").write_text("api_key" + ' = "' + "a" * 24 + '"')
    assert ("SECRET_PATTERN", "README.md") in audit(tmp_path, ["README.md"])


def test_publication_audit_rejects_symlink(tmp_path):
    audit = _audit_module().audit
    (tmp_path / "README.md").symlink_to(tmp_path / "missing")
    assert ("SYMLINK", "README.md") in audit(tmp_path, ["README.md"])


def test_publication_audit_detects_tracked_ignored_file(tmp_path):
    import subprocess
    audit = _audit_module().audit
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text(".pytest_cache/\n")
    cache = tmp_path / ".pytest_cache"
    cache.mkdir()
    (cache / "example").write_text("test data")
    assert not audit(tmp_path, [".gitignore"])
    subprocess.run(["git", "-C", str(tmp_path), "add", "-f", ".pytest_cache/example"], check=True)
    assert ("UNEXPECTED_TRACKED_FILE", ".pytest_cache/example") in audit(tmp_path, [".gitignore"])


if __name__ == "__main__":
    test_source_exists()
    test_source_sha256_matches_canonical()
    test_source_size_matches_canonical()
    test_source_is_pine_v6()
    test_source_has_license_header()
    test_repository_structure_present()
    test_release_manifest_consistent()
    print("ALL SOURCE-IDENTITY + STRUCTURE REGRESSION TESTS PASSED")
