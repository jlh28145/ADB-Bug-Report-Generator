# ADB Bug Report Generator

**Repeatable Android diagnostics for QA and field issue investigation.**

A Python CLI that profiles a connected Android device, collects supported troubleshooting artifacts, records skipped or degraded collectors, and packages the results with a run summary and machine-readable metadata. Its purpose is to make field investigations reproducible, not merely collect a folder of unrelated logs.

## What this demonstrates

- Device-aware ADB collection, Android/SDK detection, and compatibility-aware commands
- Explicit skipped, failed and degraded outcomes instead of silently ignoring limitations
- Timestamped evidence ZIPs with `metadata.json`, `run_summary.txt`, and collected artifacts
- Unit tests, simulated-ADB integration tests, GitHub Actions, and opt-in emulator verification
- Practical non-root behavior, privacy-sensitive evidence handling and defensive failures

## Quick start

**Prerequisites:** Python 3.10+, Git, Android Platform Tools (`adb` on your PATH), and an authorized device with USB debugging enabled or a running emulator.

```bash
git clone https://github.com/jlh28145/ADB-Bug-Report-Generator.git
cd ADB-Bug-Report-Generator
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .

adb devices
python -m adb_bug_report_generator --help
```

When `adb devices` shows a target, replace `DEVICE_SERIAL` with its actual identifier:

```bash
python -m adb_bug_report_generator \
  --device DEVICE_SERIAL \
  --incident-summary "QA reproduction review" \
  --non-interactive \
  --output-dir output/qa-review
```

Emulator collection requires `--allow-emulator`. Optional `--include-bugreport` and `--package com.example.app` request more diagnostics when supported; substitute a package you are authorized to inspect. `--package` scopes optional package, process and memory diagnostics to that package.

### Privacy-first collection defaults

Default collection gathers general device diagnostics (including logcat, which may still contain sensitive information). It **does not** probe application-specific storage, enumerate photos/videos, or pull screen recordings. Package-specific diagnostics, media and application log files require explicit opt-in.

```bash
# Explicitly allow recent screen recordings in simplified mode.
adb-bug-report-generator --simplified --include-media --incident-summary "Synthetic capture"

# Also allow broad /sdcard/Pictures and /sdcard/Movies collection.
adb-bug-report-generator --include-media --incident-summary "Authorized media capture"

# Explicitly request ONE validated application log directory, tied to the package.
adb-bug-report-generator \
  --package com.example.app \
  --app-log-dir /sdcard/Android/data/com.example.app/files/Logs \
  --incident-summary "Authorized application diagnostics"
```

`--app-log-dir` must be below `/sdcard/Android/data/<package>/files/`, with safe path components and a matching `--package`. It collects recent files from that one directory only, not all application storage. Missing/unrequested optional collections are reported as skipped in `metadata.json`. Invalid paths are rejected before connecting to the device.

**Migration from earlier versions:** A normal run no longer pulls media or files from previously hardcoded application folders. To reproduce those collection categories, explicitly select `--include-media` or `--package` with `--app-log-dir`. This is intentionally a breaking privacy-default change; the old implicit application directory scanning is removed.

**Privacy:** Android logs, device bugreports, media, and package diagnostics may contain sensitive information. Review authorized devices and outputs before sharing. Do not commit actual serials, private data or workplace artifacts to this public repository. Sanitizing the current files does not remove references retained in historical Git commits.

## How it works

| Stage | Behavior |
|---|---|
| Discover | Select an authorized device, then inspect Android version, root/emulator state and command capabilities |
| Collect | Gather compatible logcat, device, CPU, network, battery and optional package/bugreport data |
| Record | Explain failures, unsupported commands, skipped collectors and partial outcomes |
| Package | Produce a ZIP containing captured artifacts, `metadata.json` and `run_summary.txt` |

[Example output](examples/sample_terminal_output.txt) · [Archive tree](examples/sample_archive_tree.txt) · [Metadata](examples/sample_metadata.json) · [Run summary](examples/sample_run_summary.txt)

These are **sanitized illustrative artifacts**, not unmodified exports from physical devices.

## Testing and verification

The repository provides unit tests for ADB and collector behavior, integration tests with simulated device responses, and an opt-in emulator smoke test. Historical manual notes cover non-root Android 11 and 13 devices; identifying serials and application-specific details should not be part of a public example.

```bash
python -m pip install -e ".[dev]"
make lint
make test
make typecheck
make build
```

Optional emulator smoke validation:

```bash
ADB_RUN_EMULATOR_SMOKE=1 ADB_EMULATOR_SERIAL=emulator-5554 \
  pytest tests/e2e/test_emulator_smoke.py -q
```

[Live CI results](https://github.com/jlh28145/ADB-Bug-Report-Generator/actions) · [Manual validation](tests/e2e/manual_validation_checklist.md) · [Contributor guide](CONTRIBUTING.md)

## Architecture and limits

- `cli.py`: interface, explicit target selection and error handling
- `adb.py`: ADB commands, timeouts and transport failures
- `compatibility.py`: device profile and capability decisions
- `collector.py`: collection orchestration and outcome recording
- `filesystem.py`: report structure and archive generation

**Known limits:** Rooted-device validation is not established, Android/vendor builds expose different diagnostics, and emulator checks do not replace real hardware. The utility is not a managed device lab or an artifact-retention service.

For test-plan publication, immutable execution records and release-readiness evaluations, see [QE Platform](https://github.com/jlh28145/qe-platform).
