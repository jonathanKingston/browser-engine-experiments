#!/bin/sh
# Resolve the next stop of the Servo rebase with a local model, and open a draft pull request
# for it. A scheduler runs this in a clone that nothing else uses. See servo/README.md.
#
# SERVO_REBASE_REPO  the clone. The default is the one that holds this script.
# MUSE_INFERENCE     the muse-inference program.
# MUSE_PORT          the port its server listens on.
# MUSE_MODEL         the model to ask.

# The whole script is read before it runs, so a pull that changes it does no harm.
main() {
    # A scheduler starts with a bare path. Add where rustup, uv, gh and Homebrew live.
    PATH="$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/opt/rustup/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    export PATH
    repo=${SERVO_REBASE_REPO:-$(cd "$(dirname "$0")/.." && pwd)}
    muse=${MUSE_INFERENCE:-$HOME/muse-glimmer/venv/bin/muse-inference}
    port=${MUSE_PORT:-8765}
    url=http://127.0.0.1:$port

    date -u '+%Y-%m-%dT%H:%M:%SZ'
    cd "$repo" || exit
    out=$repo/.runs/servo-resolve
    mkdir -p "$out"
    git switch -q main && git pull -q --ff-only || exit
    # servo/rebase exists only while a rebase is in progress.
    if [ ! -f servo/rebase/target.json ]; then
        echo "No rebase is in progress."
        exit 0
    fi

    # Start the model server unless one answers already. Stop only the one started here.
    if ! curl -fs -m 5 "$url/v1/models" >/dev/null; then
        "$muse" serve --host 127.0.0.1 --port "$port" --concurrency 1 >"$out/model.log" 2>&1 &
        server=$!
        trap 'kill "$server" 2>/dev/null' EXIT
        tries=0
        until curl -fs -m 5 "$url/v1/models" >/dev/null; do
            tries=$((tries + 1))
            if [ "$tries" -gt 60 ] || ! kill -0 "$server" 2>/dev/null; then
                echo "The model server did not start. See $out/model.log."
                exit 1
            fi
            sleep 2
        done
    fi

    # The scripts need Python 3.11, which a Mac's own python3 can predate.
    python=python3
    for name in python3.13 python3.12 python3.11; do
        if command -v "$name" >/dev/null; then
            python=$name
            break
        fi
    done
    # Keep the machine awake for the run, where it has the means.
    awake=
    if command -v caffeinate >/dev/null; then
        awake="caffeinate -i"
    fi
    # Low priority, so a test run on the same machine keeps its cores.
    $awake nice -n 10 "$python" scripts/servo_resolve.py --out "$out" --chat "$url" \
        --model "${MUSE_MODEL:-glimmer_1_5}" --pull-request "$@"
}

main "$@"
