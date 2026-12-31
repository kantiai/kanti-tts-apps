#!/bin/sh
# Makes the file for each program in dist/.
set -eu
R="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"; cd "$R"
export KANTI_CROSS_OUT="$R/natives" KANTI_DLLS="$R/natives/nvda"
rm -rf dist; mkdir dist
sh calibre/build.sh >/dev/null; cp calibre/dist/*.zip dist/
sh libreoffice/build.sh >/dev/null; cp libreoffice/dist/*.oxt dist/
sh nvda/build-addon.sh "$R/dist/kantiTiny-1.0.2.nvda-addon" >/dev/null
pack() { # folder in the zip, files...
  n="$1"; shift; d="dist/$n"; mkdir -p "$d"; cp "$@" LICENSE NOTICE CMUDICT-LICENSE "$d/"
  case "$n" in *AutoHotkey) cp natives/windows-x86_64/kanti.dll "$d/" ;; *) mkdir "$d/native"; for p in darwin-arm64 darwin-x86_64 linux-x86_64 linux-aarch64 windows-x86_64; do cp -R "natives/$p" "$d/native/"; done ;; esac
  (cd dist && python3 -m zipfile -c "$n-1.0.2.zip" "$n"); }
pack Kanti-OBS obs/kanti_obs.lua
pack Kanti-Audacity audacity/kanti_audacity.py core/python/kanti_voice.py
pack Kanti-AutoHotkey autohotkey/KantiTTS.ahk
ls -l dist
