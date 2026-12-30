from pathlib import Path

import pytest

from tinytranslate import _native, translator


class Fakes:
    """Stands in for the native library and the downloads, so that most tests need neither."""

    def __init__(self):
        self.fetched, self.loaded, self.freed, self.calls = [], [], [], []


@pytest.fixture
def fakes(monkeypatch):
    fakes = Fakes()

    class Model:
        def __init__(self, core, paths, threads):
            self.name = f"{paths[0].stem}-{paths[2].stem}"
            fakes.loaded.append(self.name)

        def translate(self, text, *options):
            fakes.calls.append((self.name, text, *options))
            return text.upper()

        def stream(self, text, *options):
            fakes.calls.append((self.name, text, *options))
            for end in range(1, len(text) + 1):
                yield text[:end]

        def __del__(self):
            fakes.freed.append(self.name)

    def fetch_model(name, model_dir):
        fakes.fetched.append(name)
        return Path(name)

    monkeypatch.setattr(_native, "Core", lambda path: path)
    monkeypatch.setattr(_native, "Model", Model)
    monkeypatch.setattr(translator, "fetch_model", fetch_model)
    return fakes
