"""Execute the local browser fixture and collect evidence per discovered spec."""
import argparse
import concurrent.futures
import json
import os
import time
import uuid
import html
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote


ROOT = Path(__file__).resolve().parent
SPECS = {
    "draft": ["Draft keeps its title", "Time zone is displayed"],
    "schedule": ["UTC schedule is unchanged", "New York schedule converts to UTC"],
}
GRID_URL = os.getenv("LT_GRID_URL", "wss://cdp.lambdatest.com/playwright")

def grid_endpoint(test_name):
    user, key = os.getenv("LT_USERNAME"), os.getenv("LT_ACCESS_KEY")
    if not user or not key:
        raise RuntimeError("Set LT_USERNAME and LT_ACCESS_KEY to run on the LambdaTest grid.")
    capabilities = {
        "browserName": "Chrome",
        "browserVersion": "latest",
        "LT:Options": {"platform": "Linux", "build": "Release Scheduler", "name": test_name,
                       "user": user, "accessKey": key, "network": True, "video": True, "console": True},
    }
    return f"{GRID_URL}?capabilities={quote(json.dumps(capabilities))}"

def open_browser(playwright, grid, test_name):
    if grid:
        return playwright.chromium.connect(grid_endpoint(test_name))
    options = {"executable_path": os.environ["CHROME_PATH"]} if os.getenv("CHROME_PATH") else {}
    return playwright.chromium.launch(**options)

def set_grid_status(page, passed, expected, actual):
    status = {"action": "setTestStatus", "arguments": {
        "status": "passed" if passed else "failed", "remark": f"Expected {expected}, observed {actual}"}}
    page.evaluate("_ => {}", "lambdatest_action: " + json.dumps(status))

def redact(text):
    key = os.getenv("LT_ACCESS_KEY")
    return text.replace(key, "<access key>").replace(quote(key), "<access key>") if key else text

def report_suite(lane):
    checks = lane["checks"]
    suite = ET.Element("testsuite", name=lane["spec"], tests=str(len(checks)),
                       failures=str(sum(not c["passed"] for c in checks)), errors="0", skipped="0")
    for check in checks:
        case = ET.SubElement(suite, "testcase", name=check["name"], classname=lane["spec"])
        if not check["passed"]:
            ET.SubElement(case, "failure", message="Assertion mismatch").text = (
                f"Expected {check['expected']}\nObserved {check['actual']}")
    return suite

def emit(output, spec, name, **attributes):
    event = {"schema_version": 1, "event_id": str(uuid.uuid4()), "at_unix": time.time(),
             "run_id": output.name, "task": spec, "event": name, **attributes}
    with (output / (spec + ".jsonl")).open("a", encoding="utf-8") as log:
        log.write(json.dumps(event) + "\n")

def execute(spec, revision, output, surface, grid):
    from playwright.sync_api import sync_playwright

    lane = {"spec": spec, "started": time.time(), "checks": []}
    emit(output, spec, "task_started", surface=surface, revision=revision, grid=grid)
    with sync_playwright() as playwright:
        for index, name in enumerate(SPECS[spec]):
            key = f"{spec}-{index + 1}"
            browser = open_browser(playwright, grid, f"{key} {name}")
            context = browser.new_context(viewport={"width": 750, "height": 570})
            context.tracing.start(screenshots=True, snapshots=True, sources=False)
            page = context.new_page()
            page.route("https://release-scheduler.test/**", lambda route: route.fulfill(
                content_type="text/html", body=(ROOT / "announcement.html").read_text()))
            page.goto(f"https://release-scheduler.test/?revision={revision}")
            if spec == "draft" and index == 0:
                actual = page.locator("#title").input_value()
                expected = "Ship dashboard filters"
            elif spec == "draft":
                actual = page.locator("#zone option:checked").inner_text()
                expected = "New York (EST)"
            else:
                page.locator("#zone").select_option("UTC" if index == 0 else "America/New_York")
                page.get_by_role("button", name="Schedule").click()
                actual = page.locator("[data-utc]").get_attribute("data-utc")
                expected = "2026-12-09T09:00:00.000Z" if index == 0 else "2026-12-09T14:00:00.000Z"
            page.locator("main").screenshot(path=output / f"{key}.png")
            context.tracing.stop(path=output / f"{key}.zip")
            if grid:
                set_grid_status(page, expected == actual, expected, actual)
            lane["checks"].append({"key": key, "name": name, "expected": expected,
                                   "actual": actual, "passed": expected == actual})
            emit(output, spec, "check_passed" if expected == actual else "check_failed",
                 surface=surface, check_id=key, expected=expected, observed=actual,
                 screenshot=f"{key}.png", trace=f"{key}.zip")
            context.close()
            browser.close()
    lane["finished"] = time.time()
    (output / f"{spec}.json").write_text(json.dumps(lane, indent=2) + "\n")
    reports = output / "reports"
    reports.mkdir(exist_ok=True)
    ET.ElementTree(report_suite(lane)).write(reports / f"{spec}.xml", encoding="utf-8", xml_declaration=True)
    emit(output,spec,"task_completed",surface=surface,passed=sum(c["passed"] for c in lane["checks"]),failed=sum(not c["passed"] for c in lane["checks"]))
    if surface == "hyperexecute":
        cloud_reports = ROOT / "evidence" / "junit"
        cloud_reports.mkdir(parents=True, exist_ok=True)
        (cloud_reports / f"{spec}.xml").write_bytes((reports / f"{spec}.xml").read_bytes())
    return lane

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--discover", action="store_true")
    parser.add_argument("--spec", choices=SPECS)
    parser.add_argument("--revision", choices=("before", "after"), default="before")
    parser.add_argument("--surface", choices=("terminal","quick-run","github","agent","hyperexecute"), default="terminal")
    parser.add_argument("--output-root", type=Path, default=ROOT/"evidence")
    parser.add_argument("--run-id", type=uuid.UUID)
    parser.add_argument("--grid", action="store_true", default=None,
                        help="Run each check as a LambdaTest grid session. On by default for --surface hyperexecute.")
    parser.add_argument("--no-grid", dest="grid", action="store_false")
    args = parser.parse_args()
    grid = args.surface == "hyperexecute" if args.grid is None else args.grid
    if args.discover:
        print("\n".join(SPECS))
        return 0
    output = args.output_root / args.revision / str(args.run_id or uuid.uuid4())
    output.mkdir(parents=True, exist_ok=False)
    print(f"Run {output.name} · {args.surface} · {args.revision}",flush=True)
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            lanes = list(pool.map(lambda spec: execute(spec, args.revision, output, args.surface, grid),
                                  [args.spec] if args.spec else SPECS))
    except Exception as error:
        emit(output,"runner","run_error",surface=args.surface,error_type=type(error).__name__)
        print(f"Runner error: {type(error).__name__}: {redact(str(error))}")
        return 2
    checks = [check for lane in lanes for check in lane["checks"]]
    for check in checks:
        status = "PASS" if check["passed"] else "FAIL"
        print(f"{status} {check['name']}: expected {check['expected']}, observed {check['actual']}")
    passed = sum(c["passed"] for c in checks)
    summary = {"run_id":output.name,"surface":args.surface,"revision":args.revision,"passed":passed,
               "failed":len(checks)-passed,"checks":checks,"tasks":[lane["spec"] for lane in lanes]}
    (output/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    rows = "".join(f'<li><b>{"PASS" if c["passed"] else "FAIL"}</b> {html.escape(c["name"])}'
                   f'<br>Expected {html.escape(c["expected"])} · Observed {html.escape(c["actual"])}'
                   f' · <a href="{c["key"]}.png">Screenshot</a> · <a href="{c["key"]}.zip">Trace</a></li>' for c in checks)
    (output/"index.html").write_text(f'<!doctype html><meta charset="utf-8"><title>Release Scheduler result</title>'
        f'<main style="max-width:54em;margin:3em auto;font:16px/1.7 system-ui"><h1>{passed} passed · {len(checks)-passed} failed</h1>'
        f'<p>{args.surface} · {args.revision} · {output.name}</p><ol>{rows}</ol><a href="summary.json">Result JSON</a></main>')
    emit(output,"runner","result_saved",surface=args.surface,passed=passed,failed=len(checks)-passed,report="index.html")
    print(f"Report {output / 'index.html'}")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
