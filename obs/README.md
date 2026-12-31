# Kanti Tiny for OBS Studio

This OBS Studio script reads chat messages or stream alerts into an OBS Media Source. The voice runs on your computer, so there are no cloud fees, and your desktop audio stays out of the stream.

## Install

1. Build the command line voice:

```sh
git clone https://github.com/kantiai/kanti-sdk
cd kanti-sdk/addons
make -C core/native cli
```

2. In OBS Studio, add a **Media Source** named `Kanti TTS Alert`.
3. Open **Tools > Scripts**, press **+** and load `obs/kanti_obs.lua`.
4. Point **Alerts/chat text file to watch** to the log file of your chat bot or Streamer.bot.

## Example

```sh
echo "New follower: Alex just subscribed!" >> obs/example/alerts.txt
```

## Build from source

```sh
make -C core/native cli && lua obs/test/proof.lua
```

## Licence

Apache-2.0. Includes `NOTICE` and `CMUDICT-LICENSE`.
