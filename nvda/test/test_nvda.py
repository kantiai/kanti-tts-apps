#!/usr/bin/env python3
"""Test NVDA kanti_tiny SynthDriver against a lightweight NVDA harness and all 50 sentences."""
import ctypes
import logging
import os
import sys
import threading
import types
from pathlib import Path


def fnv1a(data: bytes) -> int:
    s = 2166136261
    for b in data:
        s = ((s ^ b) * 16777619) & 0xFFFFFFFF
    return s


def install_nvda_stubs():
    """Register minimal NVDA module interfaces (nvwave, speech.commands, synthDriverHandler)."""
    class Signal:
        def __init__(self):
            self.handlers = []

        def register(self, fn):
            self.handlers.append(fn)

        def notify(self, **kwargs):
            for fn in list(self.handlers):
                fn(**kwargs)

    class WavePlayer:
        last_instance = None

        def __init__(self, channels, samplesPerSec, bitsPerSample, outputDevice="default"):
            assert isinstance(outputDevice, str), "NVDA wants a device name"
            assert channels == 1 and samplesPerSec == 24000 and bitsPerSample == 16
            self.buf = bytearray()
            self.stopped = False
            self.closed = False
            WavePlayer.last_instance = self

        def feed(self, data: bytes, size=None, onDone=None):
            self.buf.extend(data)
            if onDone:
                onDone()

        def stop(self):
            self.stopped = True

        def pause(self, switch):
            pass

        def idle(self):
            pass

        def close(self):
            self.closed = True

    class IndexCommand:
        def __init__(self, index):
            self.index = index

    class CharacterModeCommand:
        def __init__(self, state):
            self.state = state

    class BreakCommand:
        def __init__(self, time=0):
            self.time = time

    class BaseSynthDriver:
        def __init_subclass__(cls):
            # NVDA turns _get_x and _set_x into the attribute x.
            for key in {n[5:] for n in dir(cls) if n.startswith("_get_") or n.startswith("_set_")}:
                setattr(cls, key, property(getattr(cls, "_get_" + key), getattr(cls, "_set_" + key, None)))

        def _get_availableVoices(self):
            return self._getAvailableVoices()

        def _get_language(self):
            return self.availableVoices[self.voice].language

        VoiceSetting = classmethod(lambda cls: "voice")
        RateSetting = classmethod(lambda cls: "rate")
        VolumeSetting = classmethod(lambda cls: "volume")

    class VoiceInfo:
        def __init__(self, id, displayName, language=None):
            self.id, self.displayName, self.language = id, displayName, language

    class SonicStream:
        """Stands in for Sonic: drops or repeats samples to reach the speed."""

        def __init__(self, sampleRate, channels):
            self.data, self.speed = [], 1.0

        def writeShort(self, data, numSamples):
            self.data += data[:numSamples]

        def readShort(self):
            out = [self.data[int(i * self.speed)] for i in range(int(len(self.data) / self.speed))]
            self.data = []
            return (ctypes.c_short * len(out))(*out)

        def flush(self):
            pass

    config_mod = types.ModuleType("config")
    config_mod.conf = {"audio": {"outputDevice": "default"}}
    log_mod = types.ModuleType("logHandler")
    log_mod.log = logging.getLogger("nvda")
    drivers_mod = types.ModuleType("synthDrivers")
    sonic_mod = types.ModuleType("synthDrivers._sonic")
    sonic_mod.initialize = lambda: None
    sonic_mod.SonicStream = SonicStream
    drivers_mod._sonic = sonic_mod
    sys.modules.update({
        "config": config_mod, "logHandler": log_mod,
        "synthDrivers": drivers_mod, "synthDrivers._sonic": sonic_mod,
    })

    nvwave_mod = types.ModuleType("nvwave")
    nvwave_mod.WavePlayer = WavePlayer

    speech_mod = types.ModuleType("speech")
    speech_cmd_mod = types.ModuleType("speech.commands")
    speech_cmd_mod.IndexCommand = IndexCommand
    speech_cmd_mod.CharacterModeCommand = CharacterModeCommand
    speech_cmd_mod.BreakCommand = BreakCommand
    speech_mod.commands = speech_cmd_mod

    sdh_mod = types.ModuleType("synthDriverHandler")
    sdh_mod.SynthDriver = BaseSynthDriver
    sdh_mod.VoiceInfo = VoiceInfo
    sdh_mod.synthIndexReached = Signal()
    sdh_mod.synthDoneSpeaking = Signal()

    sys.modules["nvwave"] = nvwave_mod
    sys.modules["speech"] = speech_mod
    sys.modules["speech.commands"] = speech_cmd_mod
    sys.modules["synthDriverHandler"] = sdh_mod
    return WavePlayer, IndexCommand, sdh_mod.synthIndexReached, sdh_mod.synthDoneSpeaking


def main():
    lib_path = sys.argv[1]
    sent_path = sys.argv[2]
    exp_path = sys.argv[3]
    os.environ["KANTI_LIB"] = lib_path

    WavePlayer, IndexCommand, idx_sig, done_sig = install_nvda_stubs()

    addon_dir = Path(__file__).resolve().parent.parent / "addon" / "synthDrivers"
    sys.path.insert(0, str(addon_dir))
    import kanti_tiny

    assert kanti_tiny.SynthDriver.check()
    driver = kanti_tiny.SynthDriver()
    player = WavePlayer.last_instance

    reached = []
    done_ev = threading.Event()
    idx_sig.register(lambda synth, index: reached.append(index))
    done_sig.register(lambda synth: done_ev.set())

    with open(sent_path, "r", encoding="utf-8") as fs, open(exp_path, "r", encoding="utf-8") as fe:
        sentences = [l.rstrip("\r\n") for l in fs]
        expected = [tuple(map(int, l.split())) for l in fe]
    assert len(sentences) == 50 and len(expected) == 50

    try:
        for text, (idx, exp_n, exp_h) in zip(sentences, expected):
            player.buf.clear()
            reached.clear()
            done_ev.clear()
            driver.speak([text, IndexCommand(idx)])
            assert done_ev.wait(timeout=15.0), f"timeout on line {idx}"
            assert reached == [idx], f"index not reached on line {idx}"
            pcm = bytes(player.buf)
            assert len(pcm) == exp_n * 2 and fnv1a(pcm) == exp_h, (
                f"nvda mismatch line {idx}: got ({len(pcm)//2}, {fnv1a(pcm)}) expected ({exp_n}, {exp_h})"
            )

        assert driver.voice in driver.availableVoices and driver.language == "en_US"

        def spoken(seq):
            player.buf.clear()
            reached.clear()
            done_ev.clear()
            driver.speak(seq)
            assert done_ev.wait(timeout=15.0), "timeout"
            return len(player.buf) // 2

        normal = expected[0][1]
        driver.rate = 100
        fast = spoken([sentences[0]])
        assert abs(fast - normal / 4) < normal * 0.02, (fast, normal)
        driver.rate, driver.volume = 50, 50
        assert spoken([sentences[0]]) == normal
        driver.volume = 100
        # An index with no sound before it still arrives, in order.
        spoken([IndexCommand(1), sentences[0], IndexCommand(2), IndexCommand(3)])
        assert reached == [1, 2, 3], reached
        # Speech asked for right after a cancel is spoken, what came before is not.
        reached.clear()
        done_ev.clear()
        driver.speak([sentences[1], IndexCommand(8)])
        driver.cancel()
        driver.speak([sentences[0], IndexCommand(9)])
        assert done_ev.wait(timeout=15.0) and reached == [9], reached

        # Cancel test
        driver.cancel()
        assert player.stopped
        print("kanti-nvda: 50 of 50 sentences match sample for sample (SynthDriver + voice, rate, volume, index, cancel)")
    finally:
        driver.terminate()
        assert player.closed


if __name__ == "__main__":
    main()
