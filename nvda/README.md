# Kanti Tiny NVDA Add-on

This add-on gives the NVDA screen reader an English voice (`kanti_tiny`) at 24 kHz mono. Speech is made on a background thread, `cancel()` stops it at once, and `IndexCommand` tracking works for say-all.

## Install in NVDA

1. Build the add-on. The first script compiles `kanti.dll` for Windows with [Zig 0.14.1](https://ziglang.org/download/), so it also runs on macOS and Linux.

```sh
git clone https://github.com/kantiai/kanti-sdk
cd kanti-sdk
./languages/c/cross-build.sh
./languages/nvda/build-addon.sh
```

2. On Windows, open `kantiTiny-1.0.2.nvda-addon`, or use **Tools > Add-on Store > Install from external source** in NVDA.
3. Restart NVDA and select `Kanti Tiny (24 kHz English)` under **Settings > Speech > Synthesizer**.

## Test

```sh
make -C languages/c
python3 languages/nvda/test/test_nvda.py languages/c/build/libkanti.dylib languages/test/sentences.txt languages/test/expected.txt
```

## Licence

Apache-2.0. `LICENSE`, `NOTICE`, and `CMUDICT-LICENSE` are packaged inside the `.nvda-addon` archive.
