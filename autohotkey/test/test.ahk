; Run by the real AutoHotkey 2 on Windows: 50 sentences, then the hotkeys in a real window.
#Include ..\KantiTTS.ahk
#Warn All, StdOut
Say(s) => FileAppend(s "`n", "*")
Fail(s) => (Say("FAIL " s), ExitApp(1))
OnError((e, *) => Fail(e.Message " " e.What " line " e.Line))
want := StrSplit(FileRead("..\..\test\expected.txt"), "`n", "`r")
for i, line in StrSplit(RTrim(FileRead("..\..\test\sentences.txt", "UTF-8"), "`r`n"), "`n", "`r") {
    path := A_Temp "\kanti tëst.wav"
    KantiSayWavFile(line, path)
    data := FileRead(path, "RAW"), h := 0x811C9DC5
    loop data.Size - 44
        h := ((h ^ NumGet(data, 43 + A_Index, "UChar")) * 0x01000193) & 0xFFFFFFFF
    if want[i] != i " " (data.Size - 44) // 2 " " h
        Fail("sentence " i ": " line)
}
Say("50 of 50 sentences match, sample for sample")
g := Gui(, "Kanti test"), e := g.AddEdit("w500 r6", "Your coffee is ready. The train leaves at ten."), g.Show()
WinWaitActive("Kanti test", , 5)
A_Clipboard := "keep me"
spoken := []
e.Focus(), Send("^a"), Sleep(200)
SendLevel(1), SendEvent("^!s")
Sleep(1500)
if !FileExist(KantiQueue.file)
    Fail("the hotkey did not speak")
if A_Clipboard != "keep me"
    Fail("the clipboard changed: " A_Clipboard)
Say("Ctrl+Alt+S speaks, and the clipboard is as before")
Sleep(3000)
KantiSpeak("This long text goes on and on, and nobody wants to hear the end of it. " "And it does not stop. It is still going. There is more. There is always more of it, and more, and more, and more after that, until somebody presses the key.")
Sleep(1000), SendEvent("^!x"), Sleep(300)
if KantiQueue.items.Length || FileExist(KantiQueue.file)
    Fail("Ctrl+Alt+X did not stop it")
Say("Ctrl+Alt+X stops")
try KantiSpeak(" ... ")
catch ValueError
    Say("no text: a clear message")
Say("PASS AutoHotkey " A_AhkVersion)
ExitApp(0)
