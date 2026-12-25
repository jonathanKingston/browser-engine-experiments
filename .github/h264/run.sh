#!/bin/bash
# run.sh ARCHIVE SHIM CXX OUT [off]: compile with the settings of build.rs, and run
set -e; A=$1; SH=$2; CXX=$3; O=$4; here=$(cd "$(dirname "$0")"; pwd); mkdir -p "$O"
DEF=$(sed -n 's/^defines = //p' "$A/webrtc.ninja" | head -1 | sed 's/\\\\"/"/g; s/\\"/"/g')
[ "$5" = off ] && DEF=${DEF/-DWEBRTC_USE_H264/}
F=(-std=c++20 -O1 -w -fPIC "-I$A/include/third_party/abseil-cpp" "-I$A/include" "-I$SH")
if [ "$(uname)" = Darwin ]; then
  F+=("-I$A/include/sdk/objc" "-I$A/include/sdk/objc/base"); SRC=("$here/roundtrip.cc"); [ "$5" = off ] || SRC+=("$SH/videotoolbox.mm")
  L=(-lc++ "$A/lib/libwebrtc.a"); for f in AVFoundation AudioToolbox CoreAudio CoreFoundation CoreGraphics Foundation Security AppKit CoreImage CoreMedia CoreVideo IOSurface ScreenCaptureKit Metal MetalKit QuartzCore VideoToolbox; do L+=(-framework $f); done
else
  F+=(-nostdinc++ "-isystem$A/include/third_party/libc++/src/include" "-isystem$A/include/third_party/libc++abi/src/include" "-I$A/include/buildtools/third_party/libc++"); SRC=("$here/roundtrip.cc" "$here/x11.cc")
  L=(-nostdlib++ "$A/lib/libwebrtc.a" -lrt -ldl -lpthread -lm)
fi
OBJ=(); for s in "${SRC[@]}"; do o="$O/$(basename "$s").o"; "$CXX" $DEF "${F[@]}" -c "$s" -o "$o"; OBJ+=("$o"); done
"$CXX" "${OBJ[@]}" "${L[@]}" -o "$O/roundtrip"
for size in "640 360" "1280 720" "320 180" "322 182"; do echo "== $size"; "$O/roundtrip" $size || echo "exit $?"; done
