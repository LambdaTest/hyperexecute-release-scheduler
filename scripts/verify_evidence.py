"""Check JSON, events, report, JUnit, PNG and trace files from one or more sample runs."""
import json
from pathlib import Path
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

def verify(folder):
    summary=json.loads((folder/'summary.json').read_text())
    expected={'before':(3,1),'after':(4,0)}[summary['revision']]
    assert (summary['passed'],summary['failed']) == expected, summary
    assert set(summary['tasks']) == {'draft','schedule'}
    events=[json.loads(line) for f in folder.glob('*.jsonl') for line in f.read_text().splitlines()]
    assert all(e['run_id']==summary['run_id'] for e in events)
    assert len({e['event_id'] for e in events}) == len(events)
    results=[e for e in events if e['event'] in {'check_passed','check_failed'}]
    assert len(results)==4 and sum(e['event']=='check_failed' for e in results)==expected[1]
    junit=[ElementTree.parse(f).getroot() for f in (folder/'reports').glob('*.xml')]
    assert sum(int(j.attrib['tests']) for j in junit)==4
    assert sum(int(j.attrib['failures']) for j in junit)==expected[1]
    html=(folder/'index.html').read_text()
    for e in results:
        assert (folder/e['screenshot']).read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
        assert e['screenshot'] in html and e['trace'] in html
        with ZipFile(folder/e['trace']) as z:assert 'trace.trace' in z.namelist() and z.testzip() is None
    print(f"Verified {summary['surface']} {summary['revision']}: {expected} · {folder}")
if __name__=='__main__':
    if len(sys.argv)<2:raise SystemExit('Pass a run directory or examples/{before,after}.')
    for item in sys.argv[1:]:verify(Path(item))
