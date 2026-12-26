import sys,json,time,threading,http.server,pathlib,tempfile
sys.path.insert(0,str(pathlib.Path("scripts").resolve()))
from servo_browser import Browser
original_temporary_directory=tempfile.TemporaryDirectory
def compatible_temporary_directory(*args,**kwargs):
 kwargs.pop("ignore_cleanup_errors",None)
 return original_temporary_directory(*args,**kwargs)
tempfile.TemporaryDirectory=compatible_temporary_directory
PAGE="""<!doctype html><body><script nonce="a">
window.auditResults = {direct: false, parsed: false, template: false};
let direct = document.createElement('div');
direct.setAttribute('onclick', 'window.auditResults.direct=true');
document.body.append(direct); direct.click();
let doc = new DOMParser().parseFromString('<div onclick="window.auditResults.parsed=true">parsed</div>', 'text/html');
let parsed = doc.body.firstChild;
document.body.append(parsed); parsed.click();
let template = document.createElement('template');
template.innerHTML = '<div onclick="window.auditResults.template=true">template</div>';
let child = template.content.firstChild;
document.body.append(child); child.click();
</script>""".encode()
class Handler(http.server.BaseHTTPRequestHandler):
 def do_GET(self):
  self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Content-Security-Policy',"script-src 'nonce-a'");self.send_header('Content-Length',str(len(PAGE)));self.end_headers();self.wfile.write(PAGE)
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
results=[]
for binary in sys.argv[1:]:
 row={'binary':binary}
 try:
  with Browser(binary,log=f'.runs/security-review-2026-12-26/csp-inert-{len(results)}.log') as b:
   b.call('POST','/url',{'url':f'http://127.0.0.1:{server.server_port}/'})
   row['result']=b.run('return window.auditResults')
 except Exception as e:row['error']=str(e)
 results.append(row);print(json.dumps(row),flush=True)
pathlib.Path('.runs/security-review-2026-12-26/csp-inert-runtime.json').write_text(json.dumps(results,indent=2))
server.shutdown()
