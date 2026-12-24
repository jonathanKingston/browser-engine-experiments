#!/bin/bash
# run.sh BINARY PAGE-URL [args]
B=$1; U=$2; shift 2; P=$(cd $(dirname $0) && pwd)
: > $P/log
HOST_FILE=$P/hosts timeout ${T:-25} $B --headless --ignore-certificate-errors --pref network_http_proxy_uri= --pref network_https_proxy_uri= --pref dom_allow_scripts_to_close_windows=true --pref dom_allow_preloading_module_descendants=false --config-dir $(mktemp -d) "$@" "$U" > $P/out.txt 2>&1
echo "exit $?"; sed -n '/POST .*\/result/,$p' $P/log | sed 's/^POST [^ ]* //'
