# Security Policy

TFPS consists of a Pine Script indicator and local Python verification tools. It has no exchange connection or order-execution component.

## Reporting a concern

Please contact **ayana.ai@proton.me** privately if you find a vulnerability or mistakenly exposed sensitive material. Include a short description, the affected version, potential impact and steps to reproduce where possible. Avoid sending credentials or private market data.

For ordinary indicator behavior, please use the issue templates. Platform or exchange vulnerabilities belong with the relevant provider.

## Protecting data

The verification tools use synthetic fixtures. Raw vendor exports and credentials belong outside the public repository. The [publication audit](scripts/audit_public_files.py) checks the expected file inventory and scans for recognizable sensitive content; it is an additional safeguard, not a substitute for human review of data rights, images or new artifacts.
