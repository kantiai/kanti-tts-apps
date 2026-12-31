#!/usr/bin/env python3
"""Kanti Tiny for Audacity 3: type a line, or label your timeline, and the voice is on a track.

  python3 kanti_audacity.py "Your coffee is ready."     a new track with this sentence
  python3 kanti_audacity.py script.txt                  a new track with a whole text file
  python3 kanti_audacity.py --labels                    every label is spoken at its own place

In Audacity 3, once: Edit > Preferences > Modules, set mod-script-pipe to Enabled, restart Audacity.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kanti_voice import RATE, SEED, Voice, pieces, write_wav


class Audacity:
    def __init__(self):
        if sys.platform == "win32":
            names, self.end = (r"\\.\pipe\ToSrvPipe", r"\\.\pipe\FromSrvPipe"), "\r\n\0"
        else:
            names, self.end = tuple(f"/tmp/audacity_script_pipe.{way}.{os.getuid()}" for way in ("to", "from")), "\n"
            if not all(map(os.path.exists, names)):
                raise SystemExit("Audacity does not answer. Open Audacity 3, choose Edit > Preferences > Modules, "
                                 "set mod-script-pipe to Enabled and restart Audacity.")
        self.to, self.back = open(names[0], "w", encoding="utf-8"), open(names[1], encoding="utf-8")

    def ask(self, command):
        self.to.write(command + self.end)
        self.to.flush()
        lines = []
        while True:
            line = self.back.readline()
            if line == "\n" and lines:
                break
            if line == "":
                raise SystemExit("Audacity closed the connection.")
            lines.append(line)
        answer = "".join(lines)
        if "BatchCommand finished: OK" not in answer:
            raise SystemExit("Audacity said no to %s: %s" % (command, answer.strip()))
        return answer[: answer.rindex("BatchCommand finished:")]


def labels(audacity):
    """[(second, text)] of all label tracks, from first to last."""
    found = json.loads(audacity.ask("GetInfo: Type=Labels Format=JSON"))
    return sorted((start, text) for _, track in found for start, _, text in track if re.search(r"\w", text))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("text", nargs="?", help="a sentence, or the name of a text file")
    p.add_argument("--labels", action="store_true", help="speak every label at its place")
    p.add_argument("--seed", type=lambda s: int(s, 0), default=SEED, help="another number is another way of saying it")
    p.add_argument("-o", "--out", help="only write this WAV file, without Audacity")
    a = p.parse_args()
    if a.labels == bool(a.text):
        p.error("give a text, a text file, or --labels")
    voice = Voice(HERE)
    audacity = None if a.out else Audacity()
    if a.labels:
        lines = labels(audacity or Audacity())
    else:
        text = open(a.text, encoding="utf-8").read() if os.path.isfile(a.text) else a.text
        lines = [(None, part) for part in pieces(text)]
    if not lines:
        raise SystemExit("There is nothing to speak.")
    sound, late = bytearray(), []
    for start, text in lines:
        at = len(sound) // 2 + (RATE // 5 if sound else 0) if start is None else int(start * RATE)
        if at * 2 < len(sound):
            late.append(text)  # The line before is longer than its place: speak on, but tell the person.
            at = len(sound) // 2
        sound += bytes(at * 2 - len(sound)) + voice.say(text, a.seed)
    path = a.out or os.path.join(tempfile.gettempdir(), "Kanti Tiny.wav")
    write_wav(path, bytes(sound))
    if audacity:
        audacity.ask("SelectNone:")
        audacity.ask('Import2: Filename="%s"' % path.replace("\\", "/"))
    print("%d lines, %.1f seconds%s" % (len(lines), len(sound) / 2 / RATE, "" if a.out else ", on a new track"))
    for text in late:
        print('This label starts too early, before the line in front of it ends: "%s"' % text)


if __name__ == "__main__":
    main()
