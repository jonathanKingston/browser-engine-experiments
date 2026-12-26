import sys,json,time,threading,http.server,pathlib
sys.path.insert(0,str(pathlib.Path("scripts").resolve()))
from servo_browser import Browser
import tempfile
original_temporary_directory=tempfile.TemporaryDirectory
def compatible_temporary_directory(*args,**kwargs):
 kwargs.pop("ignore_cleanup_errors",None)
 return original_temporary_directory(*args,**kwargs)
tempfile.TemporaryDirectory=compatible_temporary_directory
class Handler(http.server.BaseHTTPRequestHandler):
 def do_GET(self):
  port=self.server.server_port
  if self.path.startswith("/victim"):
   body=f'<iframe sandbox="allow-scripts allow-same-origin" src="http://localhost:{port}/child"></iframe>'
  elif self.path.startswith("/child"):
   body="<script>parent.postMessage('ready','*');onmessage=()=>{top.close();};</script>"
  else: body="<title>runner</title>"
  body=body.encode();self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
results=[]
for binary in sys.argv[1:]:
 row={'binary':binary}
 try:
  with Browser(binary,log=f'.runs/security-review-2026-12-26/remoteclose-{len(results)}.log') as b:
   b.call('POST','/url',{'url':f'http://127.0.0.1:{server.server_port}/'})
   root=b.call('GET','/window')
   b.run("window.testWindow = window.open(arguments[0]);",f'http://127.0.0.1:{server.server_port}/victim')
   deadline=time.monotonic()+5
   while time.monotonic()<deadline:
    handles=b.call('GET','/window/handles')
    if len(handles)>1:break
    time.sleep(.1)
   row['handles_before']=handles
   if len(handles)<2:raise Exception('Popup did not open')
   popup=next(x for x in handles if x!=root)
   b.call('POST','/window',{'handle':popup})
   time.sleep(1)
   row['child_count']=b.run('return frames.length')
   b.run("frames[0].postMessage('close','*');")
   time.sleep(.5)
   row['handles_after']=b.call('GET','/window/handles')
   row['sandbox_escaped_close']=popup not in row['handles_after']
 except Exception as e:row['error']=str(e)
 results.append(row);print(json.dumps(row),flush=True)
pathlib.Path('.runs/security-review-2026-12-26/remoteclose-runtime.json').write_text(json.dumps(results,indent=2))
server.shutdown()
