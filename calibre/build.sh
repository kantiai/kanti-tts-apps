#!/bin/sh
set -eu
DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
REPO_ROOT="$(CDPATH= cd -- "$DIR/.." && pwd)"
CROSS="${KANTI_CROSS_OUT:-$REPO_ROOT/core/native/build/cross}"

rm -rf "$DIR/plugin/native"
mkdir -p "$DIR/plugin/native" "$DIR/dist"
cp "$REPO_ROOT/LICENSE" "$REPO_ROOT/NOTICE" "$REPO_ROOT/CMUDICT-LICENSE" "$DIR/plugin/"
cp "$REPO_ROOT/assets/icons/icon-128.png" "$DIR/plugin/icon.png"

if [ -d "$CROSS" ]; then
  for plat in darwin-arm64 darwin-x86_64 linux-x86_64 linux-aarch64 windows-x86_64; do
    if [ -d "$CROSS/$plat" ]; then
      mkdir -p "$DIR/plugin/native/$plat"
      for f in libkanti.dylib libkanti.so kanti.dll; do
        [ -f "$CROSS/$plat/$f" ] && cp "$CROSS/$plat/$f" "$DIR/plugin/native/$plat/"
      done
    fi
  done
else
  if [ "$(uname -s)" = "Darwin" ]; then
    cp "$REPO_ROOT/core/native/build/libkanti.dylib" "$DIR/plugin/native/"
  else
    cp "$REPO_ROOT/core/native/build/libkanti.so" "$DIR/plugin/native/"
  fi
fi

rm -rf "$DIR/plugin/__pycache__"
rm -f "$DIR/dist/kanti-calibre-1.0.2.zip"
(cd "$DIR/plugin" && zip -rq "$DIR/dist/kanti-calibre-1.0.2.zip" . -x "*/__pycache__/*" "*.pyc")
ls -lh "$DIR/dist/kanti-calibre-1.0.2.zip"
