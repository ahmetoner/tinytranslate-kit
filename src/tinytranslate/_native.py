"""ctypes bindings for the C API of TinyTranslate (include/tinytranslate.h)."""

import ctypes
import os
import sys
import weakref
from collections.abc import Iterator
from functools import cache
from pathlib import Path

# The version these bindings are written for, see tinytranslate_version() in tinytranslate.h
API_VERSION = 3
ERROR_SIZE = 512

_PTR, _STR, _SIZE = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t
_U16, _U32, _INT = ctypes.c_uint16, ctypes.c_uint32, ctypes.c_int
_SIGNATURES = {
    "tinytranslate_version": (_U32, []),
    "tinytranslate_core_load_file": (_PTR, [_STR, _STR, _SIZE]),
    "tinytranslate_core_free": (None, [_PTR]),
    "tinytranslate_load_file": (_PTR, [_PTR, _STR, _STR, _STR, _STR, _STR, _SIZE]),
    "tinytranslate_free": (None, [_PTR]),
    "tinytranslate_set_threads": (None, [_PTR, _U32]),
    "tinytranslate_translate": (_PTR, [_PTR, _STR, _SIZE, _INT, _U32, _U16, ctypes.POINTER(_SIZE)]),
    "tinytranslate_string_free": (None, [_PTR]),
    "tinytranslate_stream_new": (_PTR, [_PTR, _STR, _SIZE, _INT, _U32, _U16]),
    "tinytranslate_stream_next": (_STR, [_PTR]),
    "tinytranslate_stream_free": (None, [_PTR]),
}


class NativeError(RuntimeError):
    """The TinyTranslate library is missing, or failed to load a model or to translate."""


def _library_path() -> Path:
    name = {"win32": "tinytranslate.dll", "darwin": "libtinytranslate.dylib"}.get(sys.platform, "libtinytranslate.so")
    path = Path(os.getenv("TINYTRANSLATE_LIBRARY") or Path(__file__).with_name(name))
    if not path.exists():
        raise NativeError(f"The TinyTranslate library was not found at {path}")
    return path


@cache
def library() -> ctypes.CDLL:
    lib = ctypes.CDLL(str(_library_path()))
    for name, (result, arguments) in _SIGNATURES.items():
        function = getattr(lib, name)
        function.restype, function.argtypes = result, arguments
    if lib.tinytranslate_version() != API_VERSION:
        raise NativeError(
            f"TinyTranslate has version {lib.tinytranslate_version()}, but version {API_VERSION} is required"
        )
    return lib


class Core:
    """The part of the model that all languages share. It is freed when the last Model that uses it is."""

    def __init__(self, path: Path):
        self._lib = library()
        error = ctypes.create_string_buffer(ERROR_SIZE)
        self.handle = self._lib.tinytranslate_core_load_file(os.fsencode(path), error, ERROR_SIZE)
        if not self.handle:
            raise NativeError(f"Could not load {path.name}: {error.value.decode(errors='replace')}")
        weakref.finalize(self, self._lib.tinytranslate_core_free, self.handle)


class Model:
    """
    Translates from one language into another. Several threads can use it at the same time.

    paths: the vocabulary and the encoder of the source language, and the vocabulary and the decoder of the target.
    """

    def __init__(self, core: Core, paths: list[Path], threads: int):
        self._lib = library()
        error = ctypes.create_string_buffer(ERROR_SIZE)
        self._handle = self._lib.tinytranslate_load_file(core.handle, *map(os.fsencode, paths), error, ERROR_SIZE)
        if not self._handle:
            names = ", ".join(path.name for path in paths)
            raise NativeError(f"Could not load {names}: {error.value.decode(errors='replace')}")
        weakref.finalize(self, self._lib.tinytranslate_free, self._handle)
        self._lib.tinytranslate_set_threads(self._handle, threads)

    def translate(self, text: str, html: bool, beam_size: int, control: int) -> str:
        data, size = text.encode(), _SIZE()
        result = self._lib.tinytranslate_translate(
            self._handle, data, len(data), html, beam_size, control, ctypes.byref(size)
        )
        if not result:
            raise NativeError("Translation failed")
        try:
            return ctypes.string_at(result, size.value).decode()
        finally:
            self._lib.tinytranslate_string_free(result)

    def stream(self, text: str, html: bool, beam_size: int, control: int) -> Iterator[str]:
        """Yields the whole translation so far after every step."""
        data = text.encode()
        stream = self._lib.tinytranslate_stream_new(self._handle, data, len(data), html, beam_size, control)
        if not stream:
            raise NativeError("Translation failed")
        try:
            while (result := self._lib.tinytranslate_stream_next(stream)) is not None:
                yield result.decode()
        finally:
            self._lib.tinytranslate_stream_free(stream)
