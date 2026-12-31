#!/bin/sh
# The real Audacity 3: labels are made, spoken at their places, and the mix is exported by Audacity itself.
set -eu
APP="$(CDPATH= cd -- "$1" && pwd)"; OUT="$(mkdir -p "$2" && CDPATH= cd -- "$2" && pwd)"; HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"; AU="$3"
CFG="$HOME/.config/audacity/audacity.cfg"; PIPE=/tmp/audacity_script_pipe.to.$(id -u)
export DISPLAY=:9; Xvfb :9 -screen 0 1280x760x24 > /dev/null 2>&1 & sleep 2; openbox > /dev/null 2>&1 & sleep 1
# First start: Audacity shows its welcome questions and finds the module. Second start: the module is on.
"$AU" > "$OUT/first.log" 2>&1 & A=$!
for i in $(seq 40); do xdotool search --name "App updates" > /dev/null 2>&1 && break; sleep 1; done; sleep 2
xdotool key Return; sleep 3; import -window root "$OUT/first.png"; xdotool key ctrl+q; sleep 4; kill $A 2> /dev/null || true; sleep 1
grep -n "script-pipe" "$CFG"
sed -i 's/^mod-script-pipe=[0-9]$/mod-script-pipe=1/' "$CFG"; grep -q "^mod-script-pipe=1" "$CFG"
"$AU" > "$OUT/audacity.log" 2>&1 & A=$!
for i in $(seq 40); do [ -e $PIPE ] && break; sleep 1; done; sleep 4
import -window root "$OUT/start.png"
cat > "$OUT/labels.py" <<'P'
import sys
sys.path.insert(0, sys.argv[1])
from kanti_audacity import Audacity
a = Audacity()
if sys.argv[2] == "make":
    for start, text in ((1, "Your coffee is ready."), (5, "The train leaves at ten."), (9, "Turn left at the next street.")):
        a.ask(f"Select: Start={start} End={start}")
        a.ask("AddLabel:")
        a.ask(f'SetLabel: Label={round((start - 1) / 4)} Text="{text}" Start={start} End={start}')
else:
    a.ask("SelectAll:")
    a.ask(f'Export2: Filename="{sys.argv[2]}" NumChannels=1')
P
python3 "$OUT/labels.py" "$APP" make
python3 "$APP/kanti_audacity.py" --labels | tee "$OUT/said.txt"; grep -q "3 lines" "$OUT/said.txt"
python3 "$APP/kanti_audacity.py" "One more track."
sleep 2; import -window root "$OUT/audacity.png"
python3 "$OUT/labels.py" "$APP" "$OUT/mix.wav"
ffmpeg -loglevel error -y -i "$OUT/mix.wav" -ac 1 -ar 24000 -f s16le "$OUT/mix.raw"
python3 "$HERE/../../test/heard.py" "$OUT/mix.raw" 3 | tee "$OUT/heard.txt"
python3 - "$OUT/heard.txt" <<'P'
import re, sys
starts = [float(x) for x in re.findall(r"([\d.]+)-[\d.]+", open(sys.argv[1]).read())]
print("speech starts at", starts)
for want in (5, 9):
    assert any(want <= s < want + .3 for s in starts), want
P
kill $A; echo "Audacity: PASS"
