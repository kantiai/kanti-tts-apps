#!/bin/sh
# The real OBS Studio records while the script reads a chat file. The sound is then taken out of the recording.
set -eu
APP="$(CDPATH= cd -- "$1" && pwd)"; OUT="$(mkdir -p "$2" && CDPATH= cd -- "$2" && pwd)"; HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
C="$HOME/.config/obs-studio"; mkdir -p "$C/basic/scenes" "$C/basic/profiles/Untitled" "$OUT/rec"
printf '[General]\nFirstRun=true\nInfoIncrement=99\nEnableAutoUpdates=false\n[Basic]\nProfile=Untitled\nProfileDir=Untitled\nSceneCollection=Untitled\nSceneCollectionFile=Untitled\nConfigOnNewProfile=false\n' | tee "$C/global.ini" > "$C/user.ini"
printf '[General]\nName=Untitled\n[Output]\nMode=Simple\n[SimpleOutput]\nFilePath=%s/rec\nRecFormat2=mkv\nRecQuality=Small\nRecEncoder=x264\n[Video]\nBaseCX=640\nBaseCY=360\nOutputCX=640\nOutputCY=360\nFPSCommon=10\n' "$OUT" > "$C/basic/profiles/Untitled/basic.ini"
printf 'old: this was here before\n' > "$OUT/chat.txt"
printf '{"name":"Untitled","current_scene":"Scene","current_program_scene":"Scene","scene_order":[{"name":"Scene"}],"sources":[{"id":"scene","name":"Scene","versioned_id":"scene","settings":{"items":[]}}],"modules":{"scripts-tool":[{"path":"%s/kanti_obs.lua","settings":{"file":"%s/chat.txt"}}]}}' "$APP" "$OUT" > "$C/basic/scenes/Untitled.json"
export DISPLAY=:9 LIBGL_ALWAYS_SOFTWARE=1 QT_QPA_PLATFORM=xcb
Xvfb :9 -screen 0 1280x760x24 +extension GLX > /dev/null 2>&1 & sleep 2; openbox > /dev/null 2>&1 & sleep 1
obs --multi --startrecording --disable-shutdown-check --disable-updater > "$OUT/obs.log" 2>&1 & O=$!
sleep 12
printf 'Ana: your coffee is ready\nBen: look at https://example.com/x loooooool 1000\n' >> "$OUT/chat.txt"; sleep 9
printf 'half a li' >> "$OUT/chat.txt"; sleep 2; printf 'ne is not read twice\n' >> "$OUT/chat.txt"; sleep 5
import -window root "$OUT/obs.png"
kill -INT $O; sleep 4; kill $O 2>/dev/null || true; sleep 1
grep -i "kanti" "$OUT/obs.log" || { tail -60 "$OUT/obs.log"; exit 1; }
[ "$(grep -c "says: " "$OUT/obs.log")" = 3 ]
grep -q "says: Ana says, your coffee is ready" "$OUT/obs.log"; grep -q "says: Ben says, look at link lool 1000" "$OUT/obs.log"; grep -q "says: half a line is not read twice" "$OUT/obs.log"
ffmpeg -loglevel error -y -i "$(ls "$OUT"/rec/*.mkv | head -1)" -ac 1 -ar 24000 -f s16le "$OUT/rec.raw"
python3 "$HERE/../../test/heard.py" "$OUT/rec.raw" 4
echo "OBS: PASS"
