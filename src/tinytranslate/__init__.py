"""Offline translation between 82 languages, based on TinyTranslate."""

from tinytranslate._native import NativeError
from tinytranslate.downloads import DownloadError
from tinytranslate.languages import LANGUAGE_NAMES, UnsupportedLanguageError
from tinytranslate.translator import Translator

__all__ = [
    "LANGUAGE_NAMES",
    "DownloadError",
    "NativeError",
    "Translator",
    "UnsupportedLanguageError",
]
