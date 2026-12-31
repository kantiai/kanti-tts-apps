# A voice for the programs you already use

OBS reads your chat on stream. calibre turns a book into an audiobook. LibreOffice reads your letter back to you. All with one small English voice, 254 KB, on your own computer: no account, no API key, no network request when it speaks.

![OBS, calibre and LibreOffice with the voice](preview.png)

**[Hear it first](https://kantiai.com/?utm_source=github&utm_medium=listing)**: type a sentence and listen in your browser.

## Pick your program

Every file is in the [latest release](https://github.com/kantiai/kanti-tts-apps/releases/latest).

| Program | What it does | File | Install |
|---|---|---|---|
| **OBS Studio** | Reads new lines of your chat or alerts file, or a line you type, into its own audio source | `Kanti-OBS-1.0.2.zip` | Unpack it. In OBS: Tools > Scripts > + and choose `kanti_obs.lua` |
| **calibre** | Turns the selected books into audio files, one for each chapter, in reading order | `kanti-calibre-1.0.2.zip` | Preferences > Plugins > Load plugin from file. Then add **Make audiobook** to the toolbar |
| **LibreOffice** | Reads the selection in Writer, Calc and Impress, or saves it as a WAV file | `kanti-tts-1.0.2.oxt` | Open the file, or Tools > Extensions > Add. Then use the **Read Aloud** menu |
| **NVDA** | A voice for the screen reader: stops at once, up to four times as fast | `kantiTiny-1.0.2.nvda-addon` | Open the file while NVDA runs, then NVDA+Ctrl+S and choose Kanti Tiny |
| **AutoHotkey 2** | Select text anywhere in Windows, press Ctrl+Alt+S, and it is read aloud | `Kanti-AutoHotkey-1.0.2.zip` | Unpack it and open `KantiTTS.ahk` |
| **Audacity 3** | Speaks every label of your timeline at its own place | `Kanti-Audacity-1.0.2.zip` | See below |

English only.

## OBS: chat on stream

Point **Read new lines of this file** at the text file that your chat or alert program writes. A line like `Ana: your coffee is ready` becomes "Ana says, your coffee is ready". Links are read as "link". The sound comes from the source **Kanti voice**, with its own fader and filters.

To try it without a file, type a line in the script window and press **Say it**. There are hotkeys for say and stop in Settings > Hotkeys.

## Audacity: a scratch track from your labels

1. Once: Edit > Preferences > Modules, set **mod-script-pipe** to Enabled and restart Audacity 3.
2. Add a label (Ctrl+B) wherever somebody should speak, with the line as its text.
3. Run `python3 kanti_audacity.py --labels`

A new track has every line at its place. `python3 kanti_audacity.py "Your coffee is ready."` adds a single sentence.

## AutoHotkey: in your own scripts

```ahk
#Include KantiTTS.ahk
KantiSpeak("Your coffee is ready.")
KantiSayWavFile("The train leaves at ten.", A_Desktop "\train.wav")
```

## More programs

[Blender](https://github.com/kantiai/kanti-tts-blender) · [REAPER](https://github.com/kantiai/kanti-tts-reaper) · [JetBrains IDEs](https://github.com/kantiai/kanti-tts-jetbrains) · [VS Code](https://github.com/kantiai/kanti-tts-vscode) · [Emacs](https://github.com/kantiai/kanti-tts.el) · [Neovim](https://github.com/kantiai/kanti-tts.nvim) · [Sublime Text](https://github.com/kantiai/sublime-kanti-tts) · [Xcode](https://github.com/kantiai/kanti-tts-xcode) · [tmux](https://github.com/kantiai/tmux-kanti) · [zsh, bash, PowerShell](https://github.com/kantiai/kanti-notify) · [Windows voice](https://github.com/kantiai/kanti-tts-windows) · [Linux and Orca](https://github.com/kantiai/kanti-tts-speechd) · [Anki](https://github.com/kantiai/kanti-tts-anki)

## Tested

[Every change runs in the real programs](.github/workflows/test.yml): OBS records a stream, calibre opens a book, LibreOffice opens documents, Audacity makes labels, NVDA and AutoHotkey run on Windows.

## Licence

Apache-2.0. The voice comes from the [Kanti SDK](https://github.com/kantiai/kanti-sdk), with `NOTICE` and `CMUDICT-LICENSE`.
