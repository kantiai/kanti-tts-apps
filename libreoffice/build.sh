#!/bin/sh
set -eu
DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$DIR/.." && pwd)"
CROSS="${KANTI_CROSS_OUT:-$REPO_ROOT/core/native/build/cross}"

rm -rf "$DIR/ext/native"
mkdir -p "$DIR/ext/native" "$DIR/ext/icons" "$DIR/dist"
cp "$REPO_ROOT/assets/icons/icon-32.png" "$DIR/ext/icons/icon-32.png"
cp "$REPO_ROOT/core/python/kanti_voice.py" "$DIR/ext/"
cp "$REPO_ROOT/LICENSE" "$REPO_ROOT/NOTICE" "$REPO_ROOT/CMUDICT-LICENSE" "$DIR/ext/"

if [ -d "$CROSS" ]; then
  for plat in darwin-arm64 darwin-x86_64 linux-x86_64 linux-aarch64 windows-x86_64; do
    if [ -d "$CROSS/$plat" ]; then
      mkdir -p "$DIR/ext/native/$plat"
      for f in libkanti.dylib libkanti.so kanti.dll; do
        [ -f "$CROSS/$plat/$f" ] && cp "$CROSS/$plat/$f" "$DIR/ext/native/$plat/"
      done
    fi
  done
else
  if [ "$(uname -s)" = "Darwin" ]; then
    cp "$REPO_ROOT/core/native/build/libkanti.dylib" "$DIR/ext/native/"
  else
    cp "$REPO_ROOT/core/native/build/libkanti.so" "$DIR/ext/native/"
  fi
fi

rm -f "$DIR/dist/kanti-tts-1.0.2.oxt"
(cd "$DIR/ext" && zip -rq "$DIR/dist/kanti-tts-1.0.2.oxt" . -x "*/__pycache__/*" "*.pyc")
ls -lh "$DIR/dist/kanti-tts-1.0.2.oxt"
