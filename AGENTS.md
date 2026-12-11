# Run the onboarding sample
Use this repository’s four browser checks. The app under test is bundled and needs no external target.
For a local agent run, use the Python environment in README, then run `python run.py --surface agent`.
Read the printed report path and open its summary.json. Return actual counts, the failed assertion’s expected and observed values, and the report path. The default fixture should produce three passes and one failure. To compare the positive control run `python run.py --surface agent --revision after`.
If the user requested a live cloud run, use `./run` with previously configured HyperExecute credentials and the two-task configuration. Return the provider’s actual Job URL and observed status. Do not infer a Job URL from a local run ID. Keep access keys and unrelated workspace data out of artifacts.
