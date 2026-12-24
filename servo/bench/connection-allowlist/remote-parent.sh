# A cross-site frame navigates its parent through the constellation. $1 binary
cd $(dirname $0)
for h in "" "&h=Connection-Allowlist:()"; do for mp in "$2"; do
 F="https://not-web-platform.test:9143/remframe.html?to=https%3A%2F%2Fweb-platform.test%3A9144%2Fremote-target$h"
 cat > rem.html <<P
<!doctype html><iframe src="$F"></iframe>
P
 T=6 bash run.sh $1 "https://web-platform.test:9143/rem.html" --pref network_connection_allowlist_enabled=true $mp >/dev/null
 echo "list='$h' $mp: $(grep -c 'remote-target' log) hits on target line(s): $(grep '^GET web-platform.test:9144' log | tr '\n' ' ')"
done; done
