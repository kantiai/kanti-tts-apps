"""Kanti Tiny for LibreOffice: reads the selection, or the text from the cursor on."""
import os
import sys

import uno
import unohelper
from com.sun.star.awt.MessageBoxType import ERRORBOX, INFOBOX
from com.sun.star.task import XJobExecutor

NAME = "com.kantiai.KantiTinyJob"
_speaker = None


def text_of(doc):
    """What the person means: the selection in Writer, Calc, Impress and Draw, or in Writer the text after the cursor."""
    sel = doc.getCurrentSelection()
    if sel is None:
        return ""
    if hasattr(sel, "getDataArray"):
        return "\n".join(", ".join(cell_text(c) for c in row if c != "") for row in sel.getDataArray())
    parts = []
    if hasattr(sel, "getCount"):
        for i in range(sel.getCount()):
            item = sel.getByIndex(i)
            if hasattr(item, "getDataArray"):
                parts += [", ".join(cell_text(c) for c in row if c != "") for row in item.getDataArray()]
            elif hasattr(item, "getString"):
                parts.append(item.getString())
    elif hasattr(sel, "getString"):
        parts.append(sel.getString())
    text = "\n".join(parts)
    if not text.strip() and doc.supportsService("com.sun.star.text.TextDocument"):
        here = doc.getCurrentController().getViewCursor()
        rest = here.getText().createTextCursorByRange(here)
        rest.gotoEnd(True)
        text = rest.getString()
    return text


def cell_text(value):
    return str(int(value)) if isinstance(value, float) and value == int(value) else str(value)


class KantiTinyJob(unohelper.Base, XJobExecutor):
    def __init__(self, ctx):
        self.ctx = ctx

    def make(self, service):
        return self.ctx.ServiceManager.createInstanceWithContext(service, self.ctx)

    def tell(self, message, kind=ERRORBOX):
        frame = self.make("com.sun.star.frame.Desktop").getCurrentFrame()
        if frame is None:
            print(message, file=sys.stderr)
            return
        window = frame.getContainerWindow()
        window.getToolkit().createMessageBox(window, kind, 1, "Kanti Tiny", message).execute()

    def trigger(self, what):
        try:
            self.run(what)
        except Exception as problem:
            self.tell(str(problem))

    def run(self, what):
        global _speaker
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        import kanti_voice

        if _speaker is None:
            _speaker = kanti_voice.Speaker(here, self.tell)
        if what == "stop":
            return _speaker.stop()
        doc = self.make("com.sun.star.frame.Desktop").getCurrentComponent()
        text = text_of(doc) if doc is not None and hasattr(doc, "getCurrentSelection") else ""
        if not text.strip():
            return self.tell("Select some text first.", INFOBOX)
        if what != "save":
            _speaker.stop()
            return _speaker.speak(text)
        picker = self.make("com.sun.star.ui.dialogs.FilePicker")
        picker.initialize((uno.getConstantByName("com.sun.star.ui.dialogs.TemplateDescription.FILESAVE_AUTOEXTENSION"),))
        picker.appendFilter("WAV sound", "*.wav")
        picker.setDefaultName("speech.wav")
        if picker.execute():
            path = uno.fileUrlToSystemPath(picker.getSelectedFiles()[0])
            seconds = kanti_voice.Voice(here).write(text, path)
            self.tell("Saved %d seconds of speech to %s" % (round(seconds), path), INFOBOX)


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(KantiTinyJob, NAME, (NAME, "com.sun.star.task.JobExecutor"))
