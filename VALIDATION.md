# Execution record

Validated on macOS on December 9, 2026. The browser sample and local terminal/agent launches used the same repository fixture and generated actual output.

| Path | Result | Evidence |
| --- | --- | --- |
| Browser Quick Run | 3 passed, 1 deliberate failure. Opened the HTML result in a separate Chrome tab. | [Summary](examples/before/summary.json) · [Check log](examples/before/schedule.jsonl) |
| Terminal, original fixture | 3 passed, 1 deliberate failure; process exit 1. | Run 669aec9d-778a-4975-b4f0-b1357c66a898 |
| Agent-invoked local control | 4 passed; process exit 0. | [Summary](examples/after/summary.json) · [JUnit](examples/after/reports/schedule.xml) |
| Node package entry from checkout | Ran the real all-pass suite via npm exec; exit 0. | Run 2a24533b-df72-4d36-876d-dc093348e21a |
| Private GitHub clone | Cloned main into a clean directory, verified the two committed evidence sets and reran the all-pass control. | Run f353a929-09ca-4964-8404-0e8f6dd8a7f3 |
| Hosted GitHub Actions | Pending workflow activation by a maintainer with workflow write access and confirmation of included runner minutes. | [Workflow template](ci/release-scheduler.workflow.yml) |
| Live HyperExecute | The signed-in Chrome session reached Jobs. The Mac terminal had neither supported credential configured. No cloud Job was submitted. | [Cloud config](hyperexecute.yaml) |

The browser contexts that ran the synthetic assertions were isolated from the authenticated product dashboard. The eight service failure examples in examples/onboarding-retry-traces.json are prototype replays and are labelled accordingly.
