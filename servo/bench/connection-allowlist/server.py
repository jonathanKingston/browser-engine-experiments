"""Probe server: any path serves a frame that obeys commands; headers come from the query."""
import http.server, ssl, sys, urllib.parse, threading, os
CERTS=sys.argv[1]; LOG=sys.argv[2]; HERE=os.path.dirname(os.path.abspath(__file__))
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*a): pass
    def handle_any(self):
        u=urllib.parse.urlsplit(self.path); q=urllib.parse.parse_qs(u.query,keep_blank_values=True)
        n=int(self.headers.get('Content-Length') or 0); body=self.rfile.read(n) if n else b''
        with open(LOG,'a') as f: f.write(f"{self.command} {self.headers.get('Host')}{self.path} {body.decode('utf8','replace')}\n")
        status=int(q.get('status',['200'])[0]); data=b''
        p=os.path.join(HERE,os.path.basename(u.path))
        if u.path!='/' and os.path.isfile(p): data=open(p,'rb').read()
        self.send_response(status)
        for h in q.get('h',[]):
            k,v=h.split(':',1); self.send_header(k,v)
        if 'loc' in q: self.send_header('Location',q['loc'][0])
        self.send_header('Content-Type',{'js':'text/javascript','html':'text/html'}.get(p.rsplit('.',1)[-1],'text/plain'))
        self.send_header('Access-Control-Allow-Origin','*'); self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
    do_GET=do_POST=do_HEAD=do_OPTIONS=handle_any
def serve(port,tls):
    s=http.server.ThreadingHTTPServer(('127.0.0.1',port),H)
    if tls:
        c=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(CERTS+'/web-platform.test.pem',CERTS+'/web-platform.test.key')
        s.socket=c.wrap_socket(s.socket,server_side=True)
    threading.Thread(target=s.serve_forever).start()
serve(9100,False); serve(9143,True); serve(9144,True); print('up',flush=True)
