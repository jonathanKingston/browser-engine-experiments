#!/bin/bash
# Run WPT pages on one build, beside a run on another. Linux only, as root:
#
#   for NAME in before after; do
#       unshare --net --mount ./wpt-beside.sh OUT WPT STAGE BINARY-$NAME $NAME.json URLS 3 &
#   done; wait
#
# Each run gets a network of its own, because all runs use the same ports, and sees its own
# binary where servo_wpt.py looks for the stage. OUT needs a build of STAGE already.
set -e
OUT=$1 WPT=$2 STAGE=$3 BINARY=$4 REPORT=$5 URLS=$6 PROCESSES=$7
SCRIPTS=$(cd "$(dirname "$0")/../../../scripts" && pwd)
mount --make-rprivate /
# Start the loopback interface, also without the ip command.
python3 -c "import fcntl, socket, struct
fcntl.ioctl(socket.socket(), 0x8914, struct.pack('16sh14x', b'lo', 0x41))"
NAME=$(cd "$SCRIPTS" && python3 -c "import replay_servo, sys; print(replay_servo.binary_name(sys.argv[1], 'rtc'))" "$STAGE")
mount --bind "$BINARY" "$OUT/servo/target/release/$NAME"
exec python3 "$SCRIPTS/servo_wpt.py" --out "$OUT" --wpt "$WPT" --stage "$STAGE" --webrtc rtc \
    --report "$REPORT" --urls "$URLS" --processes "$PROCESSES"
