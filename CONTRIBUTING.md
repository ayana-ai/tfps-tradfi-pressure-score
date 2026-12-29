# Contributing to TFPS

Thank you for taking the time to understand the indicator. A reproducible observation, a thoughtful question or a clearer explanation is just as welcome as a code contribution.

## Where to start

- Read the [handbook](docs/USER_GUIDE.md) for the intended behavior.
- For a model question, start with the [methodology](docs/METHODOLOGY.md) and [verification report](validation/VALIDATION_REPORT_1.3.md).
- For a bug, describe the chart instrument, effective feeds, timeframes, relevant inputs and UTC interval. A small reproducible example is especially helpful.

## Development setup

From the repository root, with Python 3.9 or later:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install pytest==8.3.4
python -m pytest tests/ validation/ -q
python scripts/verify_release.py
python scripts/audit_public_files.py
python scripts/reproduce_validation.py
```

These checks use synthetic data and work offline after installing the test dependency. TradingView-specific changes also need a compile and chart check in TradingView.

## A few conventions

- Keep changes focused. Each released Pine source has a recorded SHA256; when modifying it, explain the change, update its version and synchronize the release manifest and source-identity checks.
- Include a test for a behavioral fix and, where possible, a negative control that fails before the fix. For new research, distinguish historical associations from held-out predictions.
- Use synthetic fixtures or data you have permission to redistribute. Keep credentials, account identifiers, private links and raw vendor exports out of issues and pull requests.
- Changes to terminology, defaults or visual behavior should also be reflected in the relevant documentation.

Use the issue templates for bugs, feed observations and research questions. For security concerns, follow the [security policy](SECURITY.md).

By submitting a contribution, you agree to license it under [Apache-2.0](LICENSE).
