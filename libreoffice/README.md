# Kanti Tiny for LibreOffice

This Python UNO extension (`.oxt`) adds a **Kanti Tiny > Read Selection Aloud** menu to LibreOffice Writer, Calc and Impress. It works offline and needs no API key.

## Install

Build the extension:

```sh
git clone https://github.com/kantiai/kanti-sdk
cd kanti-sdk/addons
make -C core/native lib
./libreoffice/build.sh
```

In LibreOffice, open **Tools > Extension Manager > Add...** and select `libreoffice/dist/kanti-tts-1.0.1.oxt`. The commands build the voice library for your own computer. To make one package for macOS, Linux and Windows, install Zig 0.14.1 and run `./core/native/build-cross.sh` before the build script.

## Example

```python
from kanti_lo import KantiLibreOfficeEngine
engine = KantiLibreOfficeEngine()
pcm = engine.say("Quarterly totals verified.")
```

## Build from source

```sh
./core/native/build-cross.sh && ./libreoffice/build.sh && python3 libreoffice/test/proof.py
```

## Licence

Apache-2.0. Includes `NOTICE` and `CMUDICT-LICENSE`.
