# HyperExecute Release Scheduler

Run the same four browser checks from Quick Run, a terminal, a coding agent or GitHub Actions. The sample app is included. Each run saves the assertion values, a screenshot and a Playwright trace for every check, JUnit XML, JSONL events and an HTML report.

**The original fixture deliberately fails.** It saves 09:00 New York as 09:00 UTC on December 9, 2026. The correct receipt is 14:00 UTC. Expect three passes and one failure (exit 1). The `after` control uses the offset and passes all four (exit 0). A runner or dependency error exits 2 and is distinct from the intentional assertion.

## Start on your machine

Unzip the download, open a terminal in its hyperexecute-release-scheduler folder, and run these commands with Python 3.10+ installed:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python quick_run.py
```

Open **http://127.0.0.1:8765** and select **Run sample**. Choose **Open saved result**, then reopen its URL in another tab while the server is running. The run directory remains available after shutdown. **Run passing control** demonstrates the corrected fixture. Generated test browsers use isolated contexts with synthetic data. They never use your signed-in browser profile.

| Surface | Run it | Evidence |
| --- | --- | --- |
| Browser Quick Run | Start the local server above and click **Run sample**. | Reopenable HTML, screenshots and traces |
| Terminal | `python run.py --surface terminal` or `npm run sample` in the activated environment. | Printed report path and process exit code |
| npx-compatible local entry | `npm exec --offline --yes --package=. -- he-release-scheduler control` from the clone. Use `sample` for the deliberate failure. | Same runner, reports in the current directory |
| Coding agent | Paste the prompt below into an agent with this checkout and its Python environment. | Actual result, assertion values and report path |
| GitHub Actions | After a workflow maintainer enables [the supplied workflow](ci/release-scheduler.workflow.yml) at `.github/workflows/sample.yml`, use **Actions → Release Scheduler → Run workflow**. Choose `github` and `before` or `after`. | Workflow status, console log and downloadable artifact, even on the intentional failure |
| HyperExecute cloud | Provide the appropriate approved `LT_USERNAME` and `LT_ACCESS_KEY` to your shell, then run `./run` (or `.\run.ps1`). Select `hyperexecute` in the manual workflow only if the repository’s Actions secrets are configured. | Official Job URL from the CLI, native AutoSplit tasks, uploaded evidence and JUnit |

**Agent prompt**

> Run this checkout’s Release Scheduler sample locally as described in AGENTS.md. Open the saved result. Give me the pass/fail counts, expected and observed values for the failing check, and the report path. Then run the passing control. Do not start a cloud Job.

The npx entry in this repo works from a checkout with the Python dependencies installed. The proposed TestMu-owned `npx testmu/hyperexecute sample` package is a separate product integration. The published onboarding prototype replays its UI; this repo’s local Quick Run executes actual browser checks.

## What runs

| AutoSplit discovery unit | Assertions |
| --- | --- |
| `draft` | Draft title is preserved. New York is displayed as the selected zone. |
| `schedule` | UTC stays unchanged. New York local time converts to the correct UTC receipt. |

`python run.py --discover` prints these two units. Local execution runs them concurrently. Cloud YAML requests Linux, AutoSplit, concurrency 2, no automatic failure retries and a suite timeout of 10 minutes. The runner tests the bundled page through Playwright's in-process route, so no target application, tunnel or third-party test URL is required. The first cloud launch uses the official CLI and may consume workspace allowance. `./run verify` submits the all-pass revision as a separate Job.

## Evidence and events

- [Original sample result](examples/before/summary.json) · [failed screenshot](examples/before/schedule-2.png) · [failed trace](examples/before/schedule-2.zip) · [JUnit](examples/before/reports/schedule.xml)
- [Passing control](examples/after/summary.json) · [control screenshot](examples/after/schedule-2.png)
- [Per-check events](examples/before/schedule.jsonl) · [result-saved event](examples/before/runner.jsonl)
- [Product event contract](contracts/onboarding-events.csv) · [captured failure-and-retry examples from the onboarding prototype](examples/onboarding-retry-traces.json)

Fresh runs write to `evidence/<revision>/<run-id>/`. Each discovered task writes its own JSONL log with event ID, timestamp, run ID, surface, task, check ID and expected/observed values where applicable. During AutoSplit each separate runner invocation has a local run ID; the **HyperExecute Job** groups cloud tasks. GitHub artifacts carry the actual Actions run ID and attempt number. Keep product analytics events separate from fixture assertions: the fixture does not create an RCA service failure, authorize GitHub, or record a paid purchase.

The committed reports are real local executions against synthetic data. The trace archives omit workstation paths from debug stacks. For new runs, use `python -m playwright show-trace <trace.zip>` to inspect timing, interactions and browser snapshots.

```sh
python scripts/verify_evidence.py examples/before examples/after
```

The verifier checks run ID correlation, expected counts, JUnit, every screenshot, trace archive integrity and report links. Logs and locally generated evidence are excluded from Git. No credentials are needed for local execution or the GitHub-runner mode.

[HyperExecute AutoSplit guide](https://www.testmuai.com/support/docs/hyperexecute-auto-split-strategy/) · [HyperExecute CLI guide](https://www.testmuai.com/support/docs/hyperexecute-cli-run-tests-on-hyperexecute-grid/)
