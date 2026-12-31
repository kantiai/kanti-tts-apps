"""Runs in the real calibre: calibre-debug test/in_calibre.py OUT_FOLDER. Opens the real window and uses the button's code."""
import os
import sys
import traceback
import wave
import zipfile

HERE = os.path.dirname(os.path.abspath(sys.argv[1] if sys.argv[1].endswith(".py") else __file__))
out = os.path.abspath(sys.argv[-1])
os.makedirs(out, exist_ok=True)


def book(path):
    """Four files whose names sort in the wrong order, the last one a second half of a chapter."""
    files = {"z-first.xhtml": "<h1>Morning</h1><p>The kettle has finished.</p>", "m-second.xhtml": "<h1>Größe &amp; <i>Tee</i></h1><p>Your tea is ready.<script>no()</script></p>",
             "a-third.xhtml": "<h1>Evening</h1><p>Turn left at the next street.</p>", "b-rest.xhtml": "<p>Your parcel is next to the plant.</p>"}
    ids = [n[0] for n in files]
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="c.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("c.opf", '<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="u"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>A Day: Tea &amp; Trains</dc:title><dc:language>en</dc:language><dc:creator>Kanti AI</dc:creator><dc:identifier id="u">k</dc:identifier></metadata><manifest><item id="ncx" href="t.ncx" media-type="application/x-dtbncx+xml"/>'
                   + "".join(f'<item id="{n[0]}" href="{n}" media-type="application/xhtml+xml"/>' for n in files) + '</manifest><spine toc="ncx">' + "".join(f'<itemref idref="{i}"/>' for i in ids) + "</spine></package>")
        z.writestr("t.ncx", '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><navMap>' + "".join(
            f'<navPoint id="p{i}" playOrder="{i}"><navLabel><text>{t}</text></navLabel><content src="{f}"/></navPoint>' for i, (f, t) in enumerate((("z-first.xhtml", "Morning"), ("m-second.xhtml", "Größe &amp; Tee"), ("a-third.xhtml", "Evening")), 1)) + "</navMap></ncx>")
        for n, body in files.items():
            z.writestr(n, f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>x</title></head><body>{body}</body></html>')


def fnv(data):
    h = 0x811C9DC5
    for b in data:
        h = (h ^ b) * 0x01000193 & 0xFFFFFFFF
    return h


def check(gui):
    from calibre.constants import cache_dir, numeric_version
    from calibre_plugins.kanti_tts.voice import Voice, library

    print("calibre", numeric_version, sys.platform, flush=True)
    action = gui.iactions["Kanti Tiny Audiobook"]
    assert not action.qaction.icon().isNull(), "no icon"
    voice = Voice(library(lambda n: action.load_resources([n]).get(n), os.path.join(cache_dir(), "kanti-tts")))
    say = open(os.path.join(HERE, "..", "..", "test", "sentences.txt"), encoding="utf-8").read().splitlines()
    want = open(os.path.join(HERE, "..", "..", "test", "expected.txt")).read().split("\n")
    for i, line in enumerate(say):
        pcm = voice.say(line)
        assert want[i] == f"{i + 1} {len(pcm) // 2} {fnv(pcm)}", line
    print(len(say), "of 50 sentences match, sample for sample")
    from calibre.ebooks.metadata.meta import get_metadata

    db = gui.current_db.new_api
    ids = []
    epub = os.path.join(out, "day.epub")
    book(epub)
    docx = os.path.join(out, "day.docx")
    from calibre.ebooks.conversion.cli import main as convert

    convert(["ebook-convert", epub, docx])
    for path in (epub, docx):
        with open(path, "rb") as f:
            mi = get_metadata(f, path.rpartition(".")[2])
        mi.title = "A Day: Tea & Trains" + (" (Word)" if path == docx else "")
        (book_id, _), = db.add_books([(mi, {path.rpartition(".")[2].upper(): path})])[0]
        ids.append(book_id)
    gui.library_view.model().books_added(len(ids))
    gui.library_view.select_rows(ids)
    folder = os.path.join(out, "Hörbücher von Jürgen 日本")
    action.start(ids, folder)
    return folder


def finish(folder):
    first = os.path.join(folder, "A Day Tea & Trains")
    names = sorted(os.listdir(first))
    print(names)
    assert names == ["01 Morning.wav", "02 Größe & Tee.wav", "03 Evening.wav"], names
    seconds = []
    for n in names:
        with wave.open(open(os.path.join(first, n), "rb")) as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (24000, 1, 2)
            seconds.append(w.getnframes() / 24000)
    print("seconds", seconds)
    assert seconds[2] > seconds[1] + 1, "the second half of the last chapter is missing"
    word = sorted(os.listdir(os.path.join(folder, "A Day Tea & Trains (Word)")))
    print(word)
    assert word, "nothing from the Word file"


def main():
    from calibre.gui2.main import GuiRunner, main as window
    from qt.core import QTimer

    state = {"n": 0}

    def tick():
        from calibre.gui2.ui import get_gui

        gui = get_gui()
        state["n"] += 1
        try:
            if state["n"] > 180:
                raise RuntimeError("too slow")
            if gui is None or not gui.isVisible():
                return
            if "folder" not in state:
                state["folder"] = check(gui)
                return
            if gui.job_manager.has_jobs() if hasattr(gui.job_manager, "has_jobs") else gui.job_manager.unfinished_jobs():
                return
            state["late"] = state.get("late", 0) + 1
            if state["late"] == 2:
                gui.grab().save(os.path.join(out, "calibre.png"))
                from qt.core import QApplication
                for i, w in enumerate(x for x in QApplication.topLevelWidgets() if x.isVisible() and x is not gui):
                    w.grab().save(os.path.join(out, f"dialog{i}.png"))
                finish(state["folder"])
                print("PASS")
                sys.stdout.flush()
                os._exit(0)
        except BaseException:
            traceback.print_exc()
            sys.stderr.flush()
            os._exit(1)

    begin = GuiRunner.start_gui

    def start_gui(self, *args):  # A timer only runs once calibre has its own application object.
        begin(self, *args)
        self.test_timer = QTimer(self)
        self.test_timer.timeout.connect(tick)
        self.test_timer.start(1000)

    GuiRunner.start_gui = start_gui
    window(["calibre", "--with-library", os.path.join(out, "library")])


main()
