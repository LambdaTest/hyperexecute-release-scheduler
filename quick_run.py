"""One-click local launcher for the same suite used by the CLI, CI and agent."""
import argparse
import json
import mimetypes
import re
import subprocess
import sys
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCK = threading.Lock()
PAGE = """<!doctype html><meta charset=utf-8><title>HyperExecute • Release Scheduler</title>
<main style="max-width:44em;margin:5em auto;font:17px/1.6 system-ui"><small>HyperExecute onboarding fixture</small>
<h1>Run your first tests</h1><p>Test a release scheduler on this Mac. Four browser checks compare the saved announcement to the requested time. The sample deliberately saves New York time five hours early.</p>
<button id=run>Run sample</button> <button id=control>Run passing control</button>
<p role=status></p><a id=result hidden>Open saved result</a> · <a href="/app">Preview the scheduler</a></main>
<script>
const statusNode=document.querySelector('[role=status]'),buttons=document.querySelectorAll('button');
async function start(revision){
 buttons.forEach(b=>b.disabled=true);result.hidden=true;statusNode.textContent='Running browser checks…';
 try{
  const res=await fetch('/run/'+revision,{method:'POST'});
  if(!res.ok)throw Error(res.status===409?'A run is already active.':'Could not start the run.');
  const data=await res.json();
  for(let i=0;i<130;i++){const state=await(await fetch(data.status)).json();
   if(state.done){if(state.error)throw Error('Runner setup failed. Inspect the terminal or the run log.');
    statusNode.textContent=state.passed+' passed · '+state.failed+' failed';result.href=data.report;result.hidden=false;return;}
   await new Promise(resolve=>setTimeout(resolve,1000));}
  throw Error('Timed out waiting for the local run.');
 }catch(error){statusNode.textContent=error.message;}finally{buttons.forEach(b=>b.disabled=false);}}
run.onclick=()=>start('before');control.onclick=()=>start('after')</script>"""

class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, mime):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        match=re.fullmatch(r"/run/(before|after)",self.path)
        host=f"127.0.0.1:{self.server.server_port}"
        if not match or self.headers.get("Host")!=host or self.headers.get("Origin")!="http://"+host:
            return self.send_error(403)
        if not LOCK.acquire(blocking=False):
            return self.send_error(409)
        revision=match[1]
        run_id=str(uuid.uuid4())
        base=f"/runs/{revision}/{run_id}/"
        def execute():
            try:
                subprocess.run([sys.executable,str(ROOT/"run.py"),"--revision",revision,"--run-id",run_id,"--surface","quick-run"],cwd=ROOT,timeout=120,check=False)
            finally:
                self.server.finished.add((revision,run_id))
                LOCK.release()
        threading.Thread(target=execute,daemon=True).start()
        self.send(202,json.dumps({"status":base+"status","report":base+"index.html"}).encode(),"application/json")

    def do_GET(self):
        if self.path=="/":return self.send(200,PAGE.encode(),"text/html;charset=utf-8")
        if self.path=="/app":return self.send(200,(ROOT/"announcement.html").read_bytes(),"text/html")
        match=re.fullmatch(r"/runs/(before|after)/([a-f0-9-]{36})/(status|index\.html|summary\.json|(?:draft|schedule)-[12]\.(?:png|zip))",self.path)
        if not match:return self.send_error(404)
        revision,run_id,name=match.groups()
        folder=ROOT/"evidence"/revision/run_id
        if name=="status":
            summary=folder/"summary.json"
            done=(revision,run_id) in self.server.finished or (folder/"index.html").exists()
            data=json.loads(summary.read_text()) if done and summary.exists() else {}
            return self.send(200,json.dumps({"done":done,"error":done and not data,"passed":data.get("passed"),"failed":data.get("failed")}).encode(),"application/json")
        file=folder/name
        if not file.is_file():return self.send_error(404)
        self.send(200,file.read_bytes(),mimetypes.guess_type(name)[0] or "application/octet-stream")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--port",type=int,default=8765)
    server=ThreadingHTTPServer(("127.0.0.1",parser.parse_args().port),Handler)
    server.finished=set()
    print(f"Quick Run: http://127.0.0.1:{server.server_port}",flush=True)
    server.serve_forever()
