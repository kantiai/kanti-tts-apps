; Kanti Tiny for AutoHotkey 2: select text anywhere in Windows, press Ctrl+Alt+S, and it is read aloud.
;   Ctrl+Alt+S   read the selected text (again: start over with the new selection)
;   Ctrl+Alt+X   stop
; In your own scripts:  #Include KantiTTS.ahk   KantiSpeak("Your coffee is ready.")
; Keep kanti.dll in the same folder. It is for 64-bit AutoHotkey.

#Requires AutoHotkey v2.0 64-bit
#SingleInstance Force

global KANTI_DLL := RegExReplace(A_LineFile, "\\[^\\]+$") "\kanti.dll"
if !DllCall("LoadLibrary", "Str", KANTI_DLL, "Ptr") {
    MsgBox("Kanti Tiny needs the file kanti.dll next to KantiTTS.ahk:`n" KANTI_DLL, "Kanti Tiny", "Icon!")
    ExitApp(1)
}
DllCall(KANTI_DLL "\kanti_init", "Cdecl")
OnExit((*) => KantiStop())

; Writes TEXT, spoken, to a WAV file (24 kHz mono) and returns its length in seconds.
KantiSayWavFile(text, path, seed := 0x5EED1234) {
    if !RegExMatch(text, "\w")
        throw ValueError("There is no text to speak.")
    toUtf8(s) {
        b := Buffer(StrPut(s, "UTF-8"))
        StrPut(s, b, "UTF-8")
        return b
    }
    samples := DllCall(KANTI_DLL "\kanti_say_wav_file", "Ptr", toUtf8(Trim(text, " `t`r`n")), "UInt", seed, "Ptr", toUtf8(path), "Cdecl Int")
    if samples <= 0
        throw Error("Kanti could not speak (" samples ").")
    return samples / 24000
}

; Speaks TEXT in pieces of whole sentences, so a long text starts at once. Your script goes on meanwhile.
KantiSpeak(text, seed := 0x5EED1234) {
    KantiStop()
    text := Trim(RegExReplace(text, "\s+", " "))
    if !RegExMatch(text, "\w")
        throw ValueError("There is no text to speak.")
    KantiQueue.seed := seed
    while text != "" {
        cut := StrLen(text)
        if cut > 200
            cut := RegExMatch(text, "s)^.{60,300}?[.!?:;](?= )", &m) ? m.Len : (InStr(SubStr(text, 1, 200), " ", , -1) || 200)
        KantiQueue.items.Push(Trim(SubStr(text, 1, cut)))
        text := Trim(SubStr(text, cut + 1))
    }
    KantiNext()
}

class KantiQueue {
    static items := [], seed := 0x5EED1234, file := A_Temp "\kanti-ahk-" ProcessExist()  ".wav"
}

KantiNext() {
    if !KantiQueue.items.Length
        return
    text := KantiQueue.items.RemoveAt(1)
    if RegExMatch(text, "\w") {
        DllCall("winmm\PlaySoundW", "Ptr", 0, "Ptr", 0, "UInt", 0)
        seconds := KantiSayWavFile(text, KantiQueue.file, KantiQueue.seed)
        DllCall("winmm\PlaySoundW", "Str", KantiQueue.file, "Ptr", 0, "UInt", 0x00020003) ; file, async, no default beep
        SetTimer(KantiNext, -Round(seconds * 1000 + 60))
    } else
        KantiNext()
}

KantiStop() {
    SetTimer(KantiNext, 0)
    KantiQueue.items := []
    DllCall("winmm\PlaySoundW", "Ptr", 0, "Ptr", 0, "UInt", 0)
    try FileDelete(KantiQueue.file)
}

KantiSelection() {
    before := ClipboardAll()
    A_Clipboard := ""
    Send("^c")
    text := ClipWait(0.7) ? A_Clipboard : ""
    A_Clipboard := before
    return text
}

^!s:: {
    KeyWait("Alt"), KeyWait("Ctrl")
    try
        KantiSpeak(KantiSelection())
    catch as problem {
        ToolTip(problem.Message)
        SetTimer(ToolTip, -2500)
    }
}
^!x::KantiStop()
