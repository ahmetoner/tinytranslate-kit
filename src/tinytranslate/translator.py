import os
from collections import OrderedDict
from collections.abc import Iterator
from pathlib import Path
from threading import Lock
from typing import Literal

from tinytranslate import _native
from tinytranslate.downloads import default_model_dir, fetch_model
from tinytranslate.languages import find_language

Gender = Literal["female", "male"]
Formality = Literal["formal", "informal"]

# The bits of TINYTRANSLATE_CTRL_* in tinytranslate.h
_FORMALITY = {None: 0, "informal": 1 << 1, "formal": 1 << 2}
_SPEAKER = {None: 0, "female": 1 << 0, "male": 1 << 5}
_LISTENER = {None: 0, "female": 1 << 4, "male": 1 << 6}
_PLURAL_LISTENER = 1 << 3
_VARIANT_SHIFT = 7
# TinyTranslate silently uses 8 for anything above
MAX_BEAM_SIZE = 8


def default_threads() -> int:
    """All CPUs this process may use, but at most 4."""
    available = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1
    return min(available, 4)


class Translator:
    """
    Translates text between any two of the 82 languages. Models are downloaded and loaded when they are first needed.
    It can be shared between threads.

    max_loaded_pairs: how many pairs of a source and a target language to keep in memory, of about 25 MB each.
    model_dir: where the models are stored, by default ~/.cache/tinytranslate.
    """

    def __init__(
        self,
        *,
        threads: int | None = None,
        max_loaded_pairs: int = 4,
        model_dir: str | os.PathLike | None = None,
    ):
        self.threads = threads or default_threads()
        self.max_loaded_pairs = max(1, max_loaded_pairs)
        self.model_dir = Path(model_dir) if model_dir else default_model_dir()
        self._core: _native.Core | None = None
        self._models: OrderedDict[tuple[str, str], _native.Model] = OrderedDict()
        self._lock = Lock()

    def translate(
        self,
        text: str,
        source: str,
        target: str,
        *,
        html: bool = False,
        beam_size: int = 4,
        formality: Formality | None = None,
        speaker: Gender | None = None,
        listener: Gender | None = None,
        plural_listener: bool = False,
    ) -> str:
        """
        source, target: codes or English names. The target can have a region or script, such as "en-GB", "pt-PT",
            "zh-Hant" or "sr-Latn".
        html: whether the text has HTML tags, to be put in the right place of the translation.
        beam_size: from 1, the fastest, to 8. More is usually better.
        formality: how to address the listener, e.g. as "du" or "Sie" in German.
        speaker, listener: the gender of "I" and "you", for languages in which it changes other words.
        plural_listener: whether "you" are several people.
        """
        model, options = self._prepare(
            source, target, html, beam_size, formality, speaker, listener, plural_listener
        )  # fmt: skip
        return model.translate(text, *options)

    def stream(
        self,
        text: str,
        source: str,
        target: str,
        *,
        html: bool = False,
        beam_size: int = 4,
        formality: Formality | None = None,
        speaker: Gender | None = None,
        listener: Gender | None = None,
        plural_listener: bool = False,
    ) -> Iterator[str]:
        """
        Yields the whole translation so far, again and again until it is complete. What was already there can still
        change, unless beam_size is 1. The options are those of translate().
        """
        model, options = self._prepare(
            source, target, html, beam_size, formality, speaker, listener, plural_listener
        )  # fmt: skip
        return model.stream(text, *options)

    def load(self, source: str, target: str):
        """Downloads and loads what a translation needs in advance, to make the first one fast or to go offline."""
        self._model(find_language(source).code, find_language(target).code)

    def _prepare(
        self, source, target, html, beam_size, formality, speaker, listener, plural_listener
    ) -> tuple[_native.Model, tuple[bool, int, int]]:
        if not 1 <= beam_size <= MAX_BEAM_SIZE:
            raise ValueError(f"beam_size must be from 1 to {MAX_BEAM_SIZE}, not {beam_size}")
        source_language, target_language = find_language(source), find_language(target)
        control = (
            _choose("formality", formality, _FORMALITY)
            | _choose("speaker", speaker, _SPEAKER)
            | _choose("listener", listener, _LISTENER)
            | (_PLURAL_LISTENER if plural_listener else 0)
            | target_language.variant << _VARIANT_SHIFT
        )
        return self._model(source_language.code, target_language.code), (html, beam_size, control)

    def _model(self, source: str, target: str) -> _native.Model:
        pair = source, target
        with self._lock:
            if pair not in self._models:
                names = [source, f"{source}_in", target, f"{target}_out"]
                core, *paths = [fetch_model(f"{name}.ttpack", self.model_dir) for name in ("core", *names)]
                self._core = self._core or _native.Core(core)
                # A dropped model that another thread still uses is only freed when that thread is done
                while len(self._models) >= self.max_loaded_pairs:
                    self._models.popitem(last=False)
                self._models[pair] = _native.Model(self._core, paths, self.threads)
            self._models.move_to_end(pair)
            return self._models[pair]


def _choose(name: str, value: str | None, bits: dict[str | None, int]) -> int:
    if value not in bits:
        raise ValueError(f"{name} must be one of {', '.join(filter(None, bits))}, not {value}")
    return bits[value]
