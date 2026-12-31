"""Kanti Tiny Audiobook: makes audio files of the chapters of a book."""
from calibre.customize import InterfaceActionBase


class KantiCalibrePlugin(InterfaceActionBase):
    name = "Kanti Tiny Audiobook"
    description = "Turn a book into an audiobook on your computer. A small English voice, 254 KB, no account and no network."
    supported_platforms = ["windows", "osx", "linux"]
    author = "Kanti AI"
    version = (1, 0, 2)
    minimum_calibre_version = (6, 0, 0)
    actual_plugin = "calibre_plugins.kanti_tts.ui:KantiAction"
