"""The real LibreOffice, no window: documents are opened, text is selected, and the menu's own commands are sent."""
import os
import subprocess
import sys
import time

import uno
from com.sun.star.beans import PropertyValue

office = subprocess.Popen(["soffice", "--headless", "--norestore", "--accept=socket,host=localhost,port=2002;urp;"])
local = uno.getComponentContext()
resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
for _ in range(60):
    try:
        ctx = resolver.resolve("uno:socket,host=localhost,port=2002;urp;StarOffice.ComponentContext")
        break
    except Exception:
        time.sleep(1)
make = lambda name: ctx.ServiceManager.createInstanceWithContext(name, ctx)
desktop, dispatch = make("com.sun.star.frame.Desktop"), make("com.sun.star.frame.DispatchHelper")
print("LibreOffice", make("com.sun.star.configuration.ConfigurationProvider").createInstanceWithArguments("com.sun.star.configuration.ConfigurationAccess", (PropertyValue("nodepath", 0, "/org.openoffice.Setup/Product", 0),)).getByName("ooSetupVersion"))


def send(doc, what):
    dispatch.executeDispatch(doc.getCurrentController().getFrame(), "service:com.kantiai.KantiTinyJob?" + what, "_self", 0, ())


def say(kind, select, seconds):
    doc = desktop.loadComponentFromURL("private:factory/" + kind, "_blank", 0, ())
    select(doc)
    send(doc, "read")
    time.sleep(seconds)
    print(kind, "read")
    return doc


def writer(doc):
    doc.Text.setString("Not this. Your coffee is ready.")
    cursor = doc.Text.createTextCursor()
    cursor.gotoStart(False)
    cursor.goRight(10, False)
    cursor.gotoEnd(True)
    doc.getCurrentController().select(cursor)


def calc(doc):
    sheet = doc.Sheets.getByIndex(0)
    sheet.getCellByPosition(0, 0).String, sheet.getCellByPosition(1, 0).Value = "Cups", 3
    doc.getCurrentController().select(sheet.getCellRangeByName("A1:B1"))


def impress(doc):
    page = doc.DrawPages.getByIndex(0)
    shape = doc.createInstance("com.sun.star.drawing.TextShape")
    page.add(shape)
    shape.setString("The train leaves at ten.")
    doc.getCurrentController().select(shape)


mark = open(sys.argv[1], "a")
def note(what):
    mark.write(f"{what} {time.time()}\n"); mark.flush()
note("start")
say("swriter", writer, 5).close(True); note("writer")
say("scalc", calc, 5).close(True); note("calc")
say("simpress", impress, 5).close(True); note("impress")
long = desktop.loadComponentFromURL("private:factory/swriter", "_blank", 0, ())
long.Text.setString("This long text goes on and on, and nobody wants to hear the end of it. " * 20)
long.getCurrentController().getViewCursor().gotoStart(False)  # Nothing selected: from the cursor on.
send(long, "read"); time.sleep(4); send(long, "stop"); note("stop"); time.sleep(4); note("end")
long.close(True)
desktop.terminate()
office.wait(20)
print("PASS")
