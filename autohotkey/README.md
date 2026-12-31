# Kanti Tiny for AutoHotkey v2 (Windows)

This AutoHotkey v2 script adds a Windows hotkey (`Ctrl+Alt+S`) that reads the selected text in any application. It calls `kanti.dll` through `DllCall` and plays the result with `winmm\PlaySoundW`.

## Install

1. Build `kanti.dll`. [Zig 0.14.1](https://ziglang.org/download/) can do this from macOS, Linux or WSL:

```sh
git clone https://github.com/kantiai/kanti-sdk
cd kanti-sdk/addons
zig cc -target x86_64-windows-gnu -shared -O3 -std=c99 -ffp-contract=off -fno-fast-math -DKANTI_BUILD_DLL '-DKT_WEIGHTS="kt_weights.h"' -Iengine -Icore/native core/native/kanti_lib.c engine/kt.c engine/g2p.c -o autohotkey/kanti.dll
```

2. Keep `kanti.dll` next to `autohotkey/KantiTTS.ahk` and open `KantiTTS.ahk` with AutoHotkey v2.

## Example

```ahk
#Include KantiTTS.ahk
KantiSpeak("Hello from AutoHotkey.")
KantiSayWavFile("Saved offline.", A_Desktop . "\kanti.wav")
```

## Build from source

```sh
make -C core/native lib && python3 autohotkey/test/proof.py
```

## Licence

Apache-2.0. Includes `NOTICE` and `CMUDICT-LICENSE`.
