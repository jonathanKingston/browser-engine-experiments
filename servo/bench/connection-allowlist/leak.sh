#!/bin/bash
# leak.sh BINARY WPT_CHECKOUT: every Connection-Allowlist leak check, in one process and with --multiprocess.
# Uses 127.0.0.1 ports 9100, 9143, 9144 and 7055. Each request is written to ./log, which is what the checks read.
cd "$(dirname "$0")"; B=$(realpath "$1"); PREF="--pref network_connection_allowlist_enabled=true"
python3 server.py "$2/tools/certs" "$PWD/log" > server.out 2>&1 & S=$!; trap 'kill -9 $S' EXIT; sleep 2; grep -q up server.out || { cat server.out; exit 1; }
for a in "" --multiprocess; do
 echo "######## ${a:-one process}"
 M="subs kids misc navs navs&ok=1" T=${T:-20} bash pages.sh "$B" $a 2>&1 | grep -v '^exit'
 for f in f i; do echo "== $f"; T=16 bash run.sh "$B" "https://web-platform.test:9143/$f.html" $PREF $a > /dev/null; python3 check_log.py; done
 echo "== service worker navigate()"; bash service-worker-navigate.sh "$B" $a
 echo "== cross-site frame navigates its parent"; bash remote-parent.sh "$B" $a
 echo "== opener policy reports"; T=9 python3 opener-reports.py "$B" $a
done
echo "######## middle click, one process"; python3 middle-click.py "$B" true
echo "######## error page icon"; python3 error-icon.py "$B"
