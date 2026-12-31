"""NVDA speech synthesizer driver for Kanti Tiny (24 kHz mono English TTS)."""
from __future__ import annotations

import ctypes
import os
import queue
import sys
import threading
from array import array
from collections import OrderedDict
from pathlib import Path

import config
import nvwave
from logHandler import log
from speech.commands import BreakCommand, CharacterModeCommand, IndexCommand
from synthDriverHandler import (
    SynthDriver as BaseSynthDriver,
    VoiceInfo,
    synthDoneSpeaking,
    synthIndexReached,
)

SAMPLE_RATE = 24000
DEFAULT_SEED = 0x5EED1234
VOICE_ID = "kanti_tiny"

_STREAM_CB = ctypes.CFUNCTYPE(
    ctypes.c_int,
    ctypes.POINTER(ctypes.c_int16),
    ctypes.c_size_t,
    ctypes.c_void_p,
)


def _find_library() -> str:
    env_lib = os.environ.get("KANTI_LIB")
    if env_lib and os.path.exists(env_lib):
        return env_lib
    here = Path(__file__).resolve().parent
    arch = "x64" if sys.maxsize > 2**32 else "x86"
    candidates = [
        here / "lib" / arch / "kanti.dll",
        here / "lib" / "kanti.dll",
        here / "kanti.dll",
    ]
    for p in candidates:
        if p.exists():
            return str(p)
    return "kanti.dll"


def _speed_for_rate(rate: int) -> float:
    """NVDA rate 0 to 100. 50 is the voice as made, 0 is half speed, 100 is four times."""
    if rate <= 50:
        return 0.5 + rate / 100.0
    return 4.0 ** ((rate - 50) / 50.0)


class SynthDriver(BaseSynthDriver):
    name = "kanti_tiny"
    description = "Kanti Tiny (24 kHz English)"

    supportedSettings = (
        BaseSynthDriver.VoiceSetting(),
        BaseSynthDriver.RateSetting(),
        BaseSynthDriver.VolumeSetting(),
    )
    supportedCommands = {
        IndexCommand,
        CharacterModeCommand,
        BreakCommand,
    }
    supportedNotifications = {
        synthIndexReached,
        synthDoneSpeaking,
    }

    @classmethod
    def check(cls) -> bool:
        try:
            path = _find_library()
            ctypes.CDLL(path)
            return True
        except OSError:
            return False

    def __init__(self):
        super().__init__()
        self._lib = ctypes.CDLL(_find_library())
        self._lib.kanti_init.restype = ctypes.c_int
        self._lib.kanti_stream.argtypes = [
            ctypes.c_char_p,
            ctypes.c_uint32,
            _STREAM_CB,
            ctypes.c_void_p,
        ]
        self._lib.kanti_stream.restype = ctypes.c_int
        self._lib.kanti_init()

        self._player = nvwave.WavePlayer(
            channels=1,
            samplesPerSec=SAMPLE_RATE,
            bitsPerSample=16,
            outputDevice=config.conf["audio"]["outputDevice"],
        )
        self._rate = 50
        self._volume = 100
        self._pending = b""
        # Each cancel starts a new generation. Work from an older one is dropped,
        # so a cancel can never be lost between two utterances.
        self._generation = 0
        self._queue: queue.Queue = queue.Queue()
        self._worker = threading.Thread(target=self._worker_loop, name="kanti-nvda-worker", daemon=True)
        self._worker.start()

    def _getAvailableVoices(self):
        return OrderedDict([(VOICE_ID, VoiceInfo(VOICE_ID, "Kanti Tiny", "en_US"))])

    def _get_voice(self):
        return VOICE_ID

    def _set_voice(self, value):
        if value != VOICE_ID:
            raise ValueError(f"unknown voice {value!r}")

    def _get_rate(self):
        return self._rate

    def _set_rate(self, value):
        self._rate = max(0, min(100, int(value)))

    def _get_volume(self):
        return self._volume

    def _set_volume(self, value):
        self._volume = max(0, min(100, int(value)))

    def speak(self, speechSequence):
        self._queue.put((self._generation, list(speechSequence)))

    def cancel(self):
        self._generation += 1
        self._player.stop()

    def pause(self, switch: bool):
        self._player.pause(switch)

    def terminate(self):
        self.cancel()
        self._queue.put(None)
        self._worker.join(timeout=2.0)
        self._player.close()

    def _worker_loop(self):
        while True:
            item = self._queue.get()
            if item is None:
                return
            gen, seq = item
            if gen != self._generation:
                continue
            try:
                self._process_sequence(gen, seq)
            except Exception:
                log.error("Kanti Tiny could not speak", exc_info=True)

    def _process_sequence(self, gen, seq):
        self._pending = b""
        text_parts: list[str] = []
        char_mode = False

        def flush_text():
            joined = " ".join(text_parts).strip()
            text_parts.clear()
            if joined and gen == self._generation:
                self._speak_text(gen, joined)

        for item in seq:
            if gen != self._generation:
                return
            if isinstance(item, str):
                # The voice reads a small "a" as the article. A capital is always the name of the letter.
                s = " ".join(item).upper() if char_mode or len(item.strip()) == 1 else item
                if s.strip():
                    text_parts.append(s)
            elif isinstance(item, IndexCommand):
                flush_text()
                self._mark_index(gen, item.index)
            elif isinstance(item, CharacterModeCommand):
                flush_text()
                char_mode = bool(item.state)
            elif isinstance(item, BreakCommand):
                flush_text()
                silence_samples = int(SAMPLE_RATE * (getattr(item, "time", 0) / 1000.0))
                if silence_samples > 0:
                    self._play(gen, bytes(2 * silence_samples))

        flush_text()
        self._feed_pending(gen)
        if gen == self._generation:
            self._player.idle()
        if gen == self._generation:
            synthDoneSpeaking.notify(synth=self)

    def _mark_index(self, gen, index):
        """Tell NVDA about an index when the sound before it has been heard."""

        def reached():
            if gen == self._generation:
                synthIndexReached.notify(synth=self, index=index)

        if self._pending:
            self._feed_pending(gen, reached)
        else:
            # Nothing is waiting, so hang the index on one silent sample.
            self._feed(gen, b"\x00\x00", reached)

    def _play(self, gen, pcm: bytes):
        """Hold back the newest block, so an index can be attached to it."""
        self._feed_pending(gen)
        self._pending = pcm

    def _feed_pending(self, gen, on_done=None):
        pcm, self._pending = self._pending, b""
        if pcm:
            self._feed(gen, pcm, on_done)

    def _feed(self, gen, pcm: bytes, on_done=None):
        if gen != self._generation:
            return
        self._player.feed(pcm, onDone=on_done)
        if gen != self._generation:
            # The cancel came while this block was going in: take it out again.
            self._player.stop()

    def _at_volume(self, pcm: bytes) -> bytes:
        volume = self._volume
        if volume == 100:
            return pcm
        return array("h", [s * volume // 100 for s in array("h", pcm)]).tobytes()

    def _speak_text(self, gen, text: str):
        speed = _speed_for_rate(self._rate)
        stream = self._sonic_stream(speed) if speed != 1.0 else None

        def _cb(pcm_ptr, count, _user):
            if gen != self._generation:
                return 1
            if stream:
                stream.writeShort(ctypes.cast(pcm_ptr, ctypes.POINTER(ctypes.c_short)), count)
                raw = bytes(stream.readShort())
            else:
                raw = ctypes.string_at(pcm_ptr, count * 2)
            if raw:
                self._play(gen, self._at_volume(raw))
            return 0

        cb = _STREAM_CB(_cb)
        self._lib.kanti_stream(text.encode("utf-8"), ctypes.c_uint32(DEFAULT_SEED), cb, None)
        if stream and gen == self._generation:
            stream.flush()
            raw = bytes(stream.readShort())
            if raw:
                self._play(gen, self._at_volume(raw))

    def _sonic_stream(self, speed: float):
        """A fresh stream from the Sonic library that NVDA ships since 2025.1."""
        from synthDrivers import _sonic

        _sonic.initialize()
        stream = _sonic.SonicStream(SAMPLE_RATE, 1)
        stream.speed = speed
        return stream
