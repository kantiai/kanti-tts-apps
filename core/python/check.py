"""check.py FOLDER: 50 sentences through the voice of an add-on, compared sample for sample. Any Python: the one inside the program."""
import os
import sys

folder = os.path.abspath(sys.argv[1])
sys.path.insert(0, folder)
from kanti_voice import Voice, pieces

here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "test")
voice = Voice(folder)
want = open(os.path.join(here, "expected.txt")).read().splitlines()
for i, line in enumerate(open(os.path.join(here, "sentences.txt"), encoding="utf-8").read().splitlines()):
    pcm, h = voice.say(line), 0x811C9DC5
    for b in pcm:
        h = (h ^ b) * 0x01000193 & 0xFFFFFFFF
    assert want[i] == "%d %d %d" % (i + 1, len(pcm) // 2, h), line
p = pieces("Dr. Smith is here. " * 30 + "\nOne\n\n Two " + "x" * 700)
assert all(0 < len(s) <= 300 for s in p) and "".join(p).count("x") == 700, p
print("Python %d.%d: 50 of 50 sentences match, sample for sample" % sys.version_info[:2])
