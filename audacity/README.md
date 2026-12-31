# Kanti Tiny for Audacity

This script makes a 24 kHz voice track on your computer and imports it into the open Audacity project through `mod-script-pipe`.

## Install

1. In Audacity, open **Preferences > Modules**, set **mod-script-pipe** to **Enabled**, and restart Audacity.
2. Build `libkanti`:

```sh
git clone https://github.com/kantiai/kanti-sdk
cd kanti-sdk/addons
make -C core/native lib
```

## Example

```sh
python3 audacity/kanti_audacity_pipe.py "Chapter one: introducing Kanti Tiny." -o chapter1.wav
```

## Build from source

```sh
make -C core/native lib && python3 audacity/test/proof.py
```

## Licence

Apache-2.0. Includes `NOTICE` and `CMUDICT-LICENSE`.
