"""The button in calibre."""
import os
import re
import shutil

from calibre.constants import cache_dir
from calibre.gui2 import Dispatcher, choose_dir, error_dialog, info_dialog, open_local_file
from calibre.gui2.actions import InterfaceAction
from calibre.gui2.threaded_jobs import ThreadedJob
from calibre.ptempfile import PersistentTemporaryDirectory
from calibre.utils.filenames import ascii_filename
from calibre_plugins.kanti_tts.book import FORMATS, chapters
from calibre_plugins.kanti_tts.voice import Voice, library


def safe(name, limit=60):
    name = re.sub(r'[\x00-\x1f<>:"/\\|?*]+', " ", name)
    return re.sub(r"\s+", " ", name).strip(" .")[:limit].strip(" .") or ascii_filename("book")


def make_audiobook(lib, path, folder, log=None, abort=None, notifications=None):
    """Runs in a calibre job: it has a progress bar, can be stopped, and shows its errors."""
    work = PersistentTemporaryDirectory("_kanti")
    try:
        found = chapters(path, work)
        if not found:
            raise ValueError("There is no text in this book. A PDF of scanned pages, for example, has only pictures.")
        voice = Voice(lib)
        os.makedirs(folder, exist_ok=True)
        size = sum(len(text) for _, text in found)
        done, seconds, files = 0, 0, []
        for i, (title, text) in enumerate(found, 1):
            def step(share, done=done, text=text, title=title):
                if notifications is not None:
                    notifications.put(((done + share * len(text)) / size, title))

            name = os.path.join(folder, f"{i:0{max(2, len(str(len(found))))}d} {safe(title)}.wav")
            length = voice.write(text, name, step, lambda: abort is not None and abort.is_set())
            if abort is not None and abort.is_set():
                break
            seconds += length
            files.append(name)
            done += len(text)
            if log is not None:
                log(f"{os.path.basename(name)}: {length:.0f} s")
        return folder, files, seconds
    finally:
        shutil.rmtree(work, ignore_errors=True)


class KantiAction(InterfaceAction):
    name = "Kanti Tiny Audiobook"
    action_spec = ("Make audiobook", None, "Read the selected books into audio files, one for each chapter", None)
    action_type = "current"

    def genesis(self):
        self.qaction.setIcon(get_icons("icon.png", "Kanti Tiny Audiobook"))  # noqa: F821 (calibre gives it to plugins)
        self.qaction.triggered.connect(lambda: self.ask())

    def ask(self):
        ids = self.gui.library_view.get_selected_ids()
        if not ids:
            return error_dialog(self.gui, "No book selected", "Select one or more books first.", show=True)
        folder = choose_dir(self.gui, "kanti-audiobook-folder", "Where should the audiobook go?")
        if folder:
            self.start(ids, folder)

    def start(self, ids, folder):
        lib = library(lambda name: self.load_resources([name]).get(name), os.path.join(cache_dir(), "kanti-tts"))
        db = self.gui.current_db.new_api
        without = []
        for book in ids:
            mi = db.get_metadata(book)
            has = [f for f in FORMATS if f in {x.upper() for x in db.formats(book)}]
            if not has:
                without.append(mi.title)
                continue
            job = ThreadedJob("kanti-audiobook", "Audiobook of " + mi.title, make_audiobook,
                              (lib, db.format_abspath(book, has[0]), os.path.join(folder, safe(mi.title))), {}, Dispatcher(self.done))  # Back in the window's own thread.
            self.gui.job_manager.run_threaded_job(job)
        if without:
            error_dialog(self.gui, "No text", "These books have no format with text: " + ", ".join(without), show=True)
        if len(without) < len(ids):
            self.gui.status_bar.show_message("Reading aloud into files. The wheel at the bottom right shows how far it is.", 5000)

    def done(self, job):
        if job.failed:
            return self.gui.job_exception(job, dialog_title="The audiobook was not made")
        folder, files, seconds = job.result
        if files:
            box = info_dialog(self.gui, "Audiobook ready", f"{len(files)} files, {seconds / 60:.0f} minutes, in {folder}", show=False)
            box.bb.addButton("Open folder", box.bb.ButtonRole.ActionRole).clicked.connect(lambda: open_local_file(folder))
            box.show()
