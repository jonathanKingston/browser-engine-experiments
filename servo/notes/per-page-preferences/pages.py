"""Drive one servoshell over WebDriver with pages of several sites open at once."""
import http.server, json, os, signal, socket, subprocess, sys, threading, time, urllib.error, urllib.request
binary, mode = sys.argv[1], sys.argv[2]
A, B, C = '127.0.0.1', 'localhost', '127.0.0.2'
hits = []
PAGE = '''<!doctype html><title>%(host)s</title><body><script>
onmessage = e => { if (e.data.host) (window.reports ||= []).push(e.data); };
function bars() { const f = document.body.appendChild(document.createElement("iframe"));
  const bar = f.contentWindow.locationbar; f.remove(); return bar.visible; }
function prefetch(id) { const l = document.createElement("link"); l.rel = "prefetch";
  l.href = "/hit?" + id; document.head.append(l); }
const q = new URLSearchParams(location.search);
if (q.get("report")) { prefetch(q.get("report")); top.postMessage({host: location.hostname, id: q.get("report"), bars: bars()}, "*"); }
for (const src of q.getAll("frame")) { const f = document.createElement("iframe"); f.src = src; document.body.append(f); }
if (q.get("workers")) { const id = q.get("workers"); fetch("/hit?doc-" + id);
  new Worker("/ded.js", {name: id}); new SharedWorker("/shared.js?id=" + id);
  new SharedWorker("/shared.js?id=same").port.onmessage = () => {};
  navigator.serviceWorker.register("/sw.js?id=" + id, {scope: "/scope-" + id}).then(() => fetch("/hit?registered-" + id), e => fetch("/hit?failed-" + id + "-" + e.name)); }
</script>'''
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        path, _, query = self.path.partition('?')
        body, code, headers = b'', 200, {'Content-Type': 'text/html', 'Cache-Control': 'no-store'}
        if path == '/hit': hits.append(query)
        elif path.endswith('.js'):
            headers['Content-Type'] = 'text/javascript'
            body = {'/ded.js': b'''fetch("/hit?ded-" + self.name); if (self.name.length < 9) new Worker("/ded.js", {name: self.name + "-nested"});''',
                    '/shared.js': b'onconnect = e => fetch("/hit?shared-" + new URLSearchParams(location.search).get("id")).then(() => e.ports[0].postMessage(1));',
                    '/sw.js': b'oninstall = e => e.waitUntil(fetch("/hit?sw-" + new URLSearchParams(location.search).get("id")));'}[path]
        elif path == '/redirect': code = 302; headers['Location'] = urllib.request.unquote(query)
        else:
            body = (PAGE % {'host': self.headers['Host']}).encode()
            headers['Content-Security-Policy'] = "default-src 'self' 'unsafe-inline' http:"
            if path == '/sandboxed': headers['Content-Security-Policy'] += "; sandbox allow-scripts"
        self.send_response(code)
        for k, v in {**headers, 'Content-Length': str(len(body))}.items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
server = http.server.ThreadingHTTPServer(('0.0.0.0', 0), H); port = server.server_port
threading.Thread(target=server.serve_forever, daemon=True).start()
u = lambda host, path='/page': f'http://{host}:{port}{path}'
s = socket.socket(); s.bind(('127.0.0.1', 0)); wd = s.getsockname()[1]; s.close()
OFF = 'compat_window_bars_enabled=false compat_prefetch_default_src_enabled=false'
args = [binary, '--headless', f'--webdriver={wd}', '--temporary-storage'] + sys.argv[3:]
if mode == 'multi': args.append('--multiprocess')
if os.environ.get('SITES', '1') == '1': args += ['--pref', f'site_compat_overrides={A} {OFF}']
env = {k: v for k, v in os.environ.items() if not k.lower().endswith('_proxy')}
log = open(os.environ.get('LOG', '/dev/null'), 'w')
proc = subprocess.Popen(args + ['about:blank'], stdout=log, stderr=log, env=env, start_new_session=True)
def stop():
    try: os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError: pass
    proc.wait()
def call(method, path, body=None):
    r = urllib.request.Request(f'http://127.0.0.1:{wd}{path}', method=method, data=json.dumps(body or {}).encode() if method == 'POST' else None, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=30) as f: return json.load(f)['value']
    except urllib.error.HTTPError as e: raise RuntimeError(f'{method} {path}: {e.read().decode()}')
for _ in range(100):
    try: S = '/session/' + call('POST', '/session', {'capabilities': {}})['sessionId']; break
    except (OSError, RuntimeError): time.sleep(.2)
go = lambda url: call('POST', S + '/url', {'url': url})
js = lambda code, *a: call('POST', S + '/execute/sync', {'script': code, 'args': list(a)})
switch = lambda w: call('POST', S + '/window', {'handle': w})
def tab(url=None):
    w = call('POST', S + '/window/new', {'type': 'tab'})['handle']; switch(w)
    if url: go(url)
    return w
def poll(f, want=True, t=5):
    end = time.time() + t
    while time.time() < end:
        if (v := f()) == want: return v
        time.sleep(.05)
    return f()
n = 0
def probe():
    """(BarProp.visible after removal, whether a prefetch reached the server)"""
    global n; n += 1; i = f'p{n}'
    b = js('prefetch(arguments[0]); return bars()', i)
    return b, poll(lambda: i in hits, t=1.5)
ok = True
def check(name, got, want):
    global ok; good = got == want; ok &= good
    print(('ok   ' if good else 'FAIL ') + name, '' if good else f'got {got} want {want}', flush=True)
ON, OFF_ = (False, True), (True, False)   # defaults / as specified
def reports(count):
    poll(lambda: js('return (window.reports||[]).length') >= count)
    return sorted((r['host'], r['bars'], poll(lambda: r['id'] in hits, t=1.5)) for r in js('return window.reports||[]'))
try:
    if os.environ.get('WORKERS'):
        quote = lambda x: urllib.request.quote(x, safe='')
        tab(u(A) + '?workers=A'); tab(u(B) + '?workers=B')
        tab(u(A) + '?frame=' + quote(u(B) + '?workers=BinA')); tab(u(B) + '?frame=' + quote(u(A) + '?workers=AinB'))
        time.sleep(8); stop(); log.close()
        seen = {}
        for line in open(os.environ['LOG']):
            if line.startswith('TRACE ') and '/hit?' in line:
                _, url, value = line.split(); seen.setdefault(url.split('/')[2].split(':')[0] + ' ' + url.split('?')[1], []).append(value)
        for k in sorted(seen): print(k, seen[k])
        raise SystemExit(0)
    if mode == 'global':
        tab(u(A)); check('--pref applies to every page', probe(), OFF_)
        go('servo:preferences')
        poll(lambda: js('return document.getElementById("loading").className'), 'hidden')
        box = 'const c = document.getElementById("web-compat"); '
        names = '''const p = navigator.servo; const all = p.preferenceList().filter(n => n.startsWith("compat_"));
            return [all.length, all.filter(n => p.getBoolPreference(n)).length]'''
        check('checkbox starts off', js(box + 'return c.checked'), False)
        check('14 of 16 switches on', js(names), [16, 14])
        js(box + 'c.click()'); check('checkbox turns all on', js(names), [16, 16])
        go(u(A)); check('page after the checkbox', probe(), ON)
        raise SystemExit(0)
    a = tab(u(A)); b = tab(u(B))
    for i in range(2):
        switch(a); check(f'site A, round {i}', probe(), OFF_)
        switch(b); check(f'site B open at the same time, round {i}', probe(), ON)
    q = urllib.request.quote
    nested = lambda tag, mid, leaf: q(u(mid) + f'?report={tag}1&frame=' + q(u(leaf) + f'?report={tag}2', safe=''), safe='')
    t = tab(u(A) + '?frame=' + nested('fa', B, A))
    check('A > B > A: every frame follows A', reports(2), [(A, True, False), (B, True, False)])
    check('A itself with frames', probe(), OFF_)
    tab(u(B) + '?frame=' + nested('fb', A, C))
    check('B > A > C: every frame follows B', reports(2), [(A, False, True), (C, False, True)])
    # Navigation
    go(u(A)); check('B to A', probe(), OFF_)
    go(u(C)); check('A to C', probe(), ON)
    call('POST', S + '/back'); check('back to A', probe(), OFF_)
    go(u(B, '/redirect?' + q(u(A)))); check('redirect from B to A', probe(), OFF_)
    go(u(A, '/redirect?' + q(u(B)))); check('redirect from A to B', probe(), ON)
    # A frame that navigates itself to another site
    go(u(A) + '?frame=' + q(u(A) + '?report=s1', safe='')); reports(1)
    js("frames[0].location = arguments[0]", u(C) + '?report=s2')
    check('frame of A navigates to C', reports(2), [(A, True, False), (C, True, False)])
    for host, want in ((A, False), (B, True)):
        go(u(host, '/sandboxed')); i = 'sb' + host; js('prefetch(arguments[0])', i)
        check(f'prefetch from a sandboxed page of {host}', poll(lambda: i in hits, t=1.5), want)
    # Popups
    switch(a); before = set(call('GET', S + '/window/handles'))
    js('window.p = open("")'); w = (set(call('GET', S + '/window/handles')) - before).pop()
    check('blank popup of A', js('''const d = p.document, f = d.body.appendChild(d.createElement("iframe"));
        const bar = f.contentWindow.locationbar; f.remove(); return bar.visible'''), True)
    js('p.location = arguments[0]', u(B)); switch(w)
    poll(lambda: js('return location.hostname'), B); poll(lambda: js('return typeof bars'), 'function')
    check('popup of A navigated to B', probe(), ON)
    # Changes while pages are open
    if True:
        call('POST', S + '/servo/prefs/set', {'prefs': {'site_compat_overrides': f'{B} {OFF}'}})
        switch(a); check('A keeps its value when the list changes', probe(), OFF_)
        switch(b); check('B keeps its value when the list changes', probe(), ON)
        call('POST', S + '/refresh'); check('B after a reload', probe(), OFF_)
        switch(a); call('POST', S + '/refresh'); check('A after a reload', probe(), ON)
        call('POST', S + '/servo/prefs/set', {'prefs': {'compat_window_bars_enabled': False, 'compat_prefetch_default_src_enabled': False}})
        check('global change reaches the open page A', probe(), OFF_)
        call('POST', S + '/servo/prefs/set', {'prefs': {'compat_window_bars_enabled': True, 'compat_prefetch_default_src_enabled': True}})
        check('and back', probe(), ON)
        switch(b); check('B, overridden, does not follow it', probe(), OFF_)
finally:
    stop(); server.shutdown()
print('ALL OK' if ok else 'FAILURES'); sys.exit(not ok)
