#!/bin/sh
# Run in a dedicated clone. See servo/README.md for the schedule and prerequisites.
# The whole script is read before it runs, so a pull that changes it does no harm.
main() {
    PATH="$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/opt/rustup/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
    export PATH
    repo=${SERVO_REBASE_REPO:-$(cd "$(dirname "$0")/.." && pwd)}
    date -u '+%Y-%m-%dT%H:%M:%SZ'
    cd "$repo" || exit
    if [ "$(git branch --show-current)" != main ] || [ -n "$(git status --porcelain)" ]; then
        echo "The nightly clone must be clean and on main." >&2
        exit 1
    fi
    git pull -q --ff-only || exit
    # A Mac's own python3 can predate tomllib.
    python=python3
    for name in python3.13 python3.12 python3.11; do
        if command -v "$name" >/dev/null; then
            python=$name
            break
        fi
    done
    awake=
    if command -v caffeinate >/dev/null; then
        awake="caffeinate -i"
    fi
    $awake nice -n 10 "$python" scripts/servo_rebase.py --publish "$@"
}

main "$@"
