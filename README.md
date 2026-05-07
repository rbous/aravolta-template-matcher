# Aravolta Proof-of-Work: Auto-Discovery Template Matcher (Prototype)

This is a tiny, dependency-free prototype of the “messy middle” in auto-discovery:
turn raw SNMP/Redfish identity strings into a normalized asset record, pick the best device
template, and *know when you’re not confident* (so you can route to a human review queue).

It’s intentionally narrow: no real SNMP/Redfish network scanning and no UI. The goal is to
show the matching + confidence logic as a small, testable core.

## Run

From repo root:

```powershell
& "C:\Users\rbous\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" targets\aravolta\demo\run_demo.py
```

## What It Shows

- Loads a small template library (`data/templates.json`).
- Ingests a sample discovery scan (`data/discovered_devices.json`).
- Produces a normalized row (`vendor`, `model`, `protocol hints`, etc.).
- Chooses the best matching template with a confidence score.
- Emits a `REVIEW` queue when confidence is below a threshold.

## Next Step If This Were Real

- Wire discovery ingestion to real collectors (SNMPv3/Redfish/IPMI) and log operator overrides.
- Expand the template library + add regression fixtures from (sanitized) real deployments.
