"""Kanti Tiny from the library inside this plugin. Writes WAV files, 24 kHz mono."""
import ctypes
import hashlib
import os
import platform
import wave

RATE = 24000


def library(load, folder):
    """Put the voice for this computer into FOLDER. LOAD(name) gives a file out of the plugin."""
    arm = platform.machine().lower() in ("arm64", "aarch64")
    system = platform.system()
    if system == "Darwin":
        name = "darwin-arm64/libkanti.dylib" if arm else "darwin-x86_64/libkanti.dylib"
    elif system == "Windows":
        name = "windows-x86_64/kanti.dll"
    else:
        name = "linux-aarch64/libkanti.so" if arm else "linux-x86_64/libkanti.so"
    data = load("native/" + name)
    if not data:
        raise RuntimeError("There is no voice for this computer in the plugin: " + name)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, hashlib.sha256(data).hexdigest()[:12] + "-" + os.path.basename(name))
    if not os.path.exists(path):
        part = f"{path}.{os.getpid()}"
        with open(part, "wb") as f:
            f.write(data)
        os.replace(part, path)
    return path


class Voice:
    def __init__(self, path):
        self.lib = ctypes.CDLL(path)
        self.lib.kanti_say_pcm.argtypes = [ctypes.c_char_p, ctypes.c_uint32, ctypes.POINTER(ctypes.POINTER(ctypes.c_int16))]
        self.lib.kanti_free.argtypes = [ctypes.c_void_p]
        self.lib.kanti_init()

    def say(self, text, seed=0x5EED1234):
        """The samples of TEXT as bytes. Empty if there is nothing in it to say."""
        pcm = ctypes.POINTER(ctypes.c_int16)()
        n = self.lib.kanti_say_pcm(text.encode("utf-8"), seed, ctypes.byref(pcm))
        if n <= 0:
            return b""
        try:
            return ctypes.string_at(pcm, n * 2)
        finally:
            self.lib.kanti_free(pcm)

    def write(self, text, path, step=lambda done: None, stop=lambda: False):
        """Write TEXT, spoken, to PATH. Python opens the file, so names in every language work."""
        lines = [line for line in text.split("\n") if line.strip()]
        part = path + ".part"
        try:
            with open(part, "wb") as f, wave.open(f, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                for i, line in enumerate(lines, 1):
                    if stop():
                        return 0
                    sound = self.say(line)
                    if sound:
                        w.writeframes(sound + bytes(RATE // 4 * 2))  # A quarter of a second between paragraphs.
                    step(i / len(lines))
                frames = w.getnframes()
            os.replace(part, path)
            return frames / RATE
        finally:
            if os.path.exists(part):
                os.remove(part)
