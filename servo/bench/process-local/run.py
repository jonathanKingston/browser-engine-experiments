"""Exercise bounded process-local payload delivery in an exact Servo binary.

Run with Python 3.11+ from the experiments repository root. Resources must be
next to the binary, as in a Servo build. The probe has no network dependency.
"""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import queue
import sys
import threading
from urllib.parse import urlsplit


SCRIPT = Path(__file__).with_name("payloads.js").read_bytes()
PAGE = b'<!doctype html><meta charset="utf-8"><script defer src="/payloads.js"></script>'


def run(browser, binary, output, process_flags, headers):
    reports = queue.Queue()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/":
                body, content_type = PAGE, "text/html"
            elif path == "/payloads.js":
                body, content_type = SCRIPT, "text/javascript"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            if headers:
                self.send_header("Cross-Origin-Opener-Policy", "same-origin")
                self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
                if self.path == "/?child":
                    self.send_header("Cross-Origin-Resource-Policy", "cross-origin")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            if self.path != "/done" or not 0 < length <= 65536:
                self.send_error(400)
                return
            result = json.loads(self.rfile.read(length))
            self.send_response(204)
            self.end_headers()
            reports.put(result)

        def log_message(self, *args):
            pass

    isolated = headers and "--multiprocess" in process_flags
    label = process_flags[-1][2:] + ("-coop-coep" if headers else "-plain")
    report = {"mode": process_flags, "coop_coep": headers, "expected_isolation": isolated}
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/?isolated={int(isolated)}"
            with browser(binary, args=process_flags, log=output / (label + ".log")) as b:
                b.call("POST", "/url", {"url": url}, timeout=20)
                report.update(reports.get(timeout=45))
                # Keep bounded payload deliveries queued while the real engine shuts down.
                # Browser.close() is only fallback cleanup and otherwise kills the process.
                report["shutdown_queued"] = b.run("""
                    const module = new WebAssembly.Module(new Uint8Array([
                        0, 97, 115, 109, 1, 0, 0, 0]));
                    window.pendingPayloadPorts = [];
                    for (let i = 0; i < 32; ++i) {
                        const channel = new MessageChannel();
                        channel.port1.postMessage(module);
                        if (typeof SharedArrayBuffer === 'function')
                            channel.port1.postMessage(new SharedArrayBuffer(1024));
                        window.pendingPayloadPorts.push(channel);
                    }
                    return {ports: 32, sab: typeof SharedArrayBuffer === 'function'};
                """)
                b.call("DELETE", "/servo/shutdown", timeout=10)
                report["shutdown_exit_code"] = b.process.wait(timeout=10)
        except queue.Empty:
            report["error"] = "no completion within 45 seconds"
        except Exception as exc:
            report["error"] = str(exc)
        finally:
            server.shutdown()
    print(label, {row["name"]: row["error"] for row in report.get("tests", []) if "error" in row},
          report.get("error", ""), flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--binary", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo / "scripts"))
    from servo_browser import Browser

    args.out.mkdir(parents=True, exist_ok=True)
    with args.binary.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    report = {
        "binary_sha256": digest, "script_sha256": hashlib.sha256(SCRIPT).hexdigest(),
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "scope": "Observable delivery, isolation and teardown controls. No native retention inference.",
        "profiles": [],
    }
    for flags in (["--single-process"], ["--single-process", "--force-ipc"], ["--multiprocess"]):
        for headers in (False, True):
            profile = run(Browser, args.binary, args.out, flags, headers)
            report["profiles"].append(profile)
            (args.out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    failed = any("error" in p or p.get("shutdown_exit_code") != 0
                 or len(p.get("tests", [])) != (21 if p["expected_isolation"] else 10)
                 or any("error" in t for t in p["tests"])
                 for p in report["profiles"])
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
