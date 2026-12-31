# Kanti Tiny for Calibre

This calibre plugin turns ebook chapters and excerpts into 24 kHz mono WAV tracks. It works on a background thread, so you can keep reading.

## Install

Build the plugin:

```sh
git clone https://github.com/kantiai/kanti-sdk
cd kanti-sdk/addons
make -C core/native lib
./calibre/build.sh
```

In calibre, open **Preferences > Plugins > Load plugin from file** and select `calibre/dist/kanti-calibre-1.0.1.zip`. The commands build the voice library for your own computer. To make one package for macOS, Linux and Windows, install Zig 0.14.1 and run `./core/native/build-cross.sh` before the build script.

## Example

```python
from kanti_calibre import KantiCalibreEngine
engine = KantiCalibreEngine()
engine.render_chapters_to_wav([("Chapter 1", "<p>It was a bright cold day.</p>")], "audiobook/")
```

## Build from source

```sh
./core/native/build-cross.sh && ./calibre/build.sh && python3 calibre/test/proof.py
```

## Licence

Apache-2.0. Includes `NOTICE` and `CMUDICT-LICENSE`.
