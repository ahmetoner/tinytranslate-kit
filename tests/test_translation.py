"""Tests with the native library and the real models, about 58 MB."""

from concurrent.futures import ThreadPoolExecutor

import pytest

from tinytranslate import NativeError, Translator, _native
from tinytranslate.downloads import default_model_dir, fetch_model

pytestmark = pytest.mark.models


@pytest.fixture(scope="module")
def translator():
    return Translator()


@pytest.mark.parametrize("beam_size", [1, 4])
def test_translate(translator, beam_size):
    result = translator.translate("The weather is nice today.", "en", "de", beam_size=beam_size)
    assert "Wetter" in result and "heute" in result


def test_formality(translator):
    text = "Can you help me with your car?"
    assert "Sie" in translator.translate(text, "en", "de", formality="formal")
    assert "du" in translator.translate(text, "en", "de", formality="informal").lower().split()


def test_variant(translator):
    text = "The color of the theater"
    assert translator.translate(text, "en", "en-GB") == "The colour of the theatre"


def test_html_and_line_breaks(translator):
    result = translator.translate('<b>Hello</b>, <a href="https://example.com/?a=1">world</a>', "en", "de", html=True)
    assert result.startswith("<b>Hallo</b>") and '<a href="https://example.com/?a=1">' in result
    assert translator.translate("One.\n\nTwo.", "en", "de").count("\n") == 2


def test_empty_text(translator):
    assert translator.translate("", "en", "de") == ""
    assert "".join(translator.stream("", "en", "de")) == ""


@pytest.mark.parametrize("beam_size", [1, 4])
def test_stream_ends_with_the_translation(translator, beam_size):
    text = "The weather is nice today. Shall we go to the beach?"
    steps = list(translator.stream(text, "en", "de", beam_size=beam_size))
    assert len(steps) > 5
    assert steps[-1] == translator.translate(text, "en", "de", beam_size=beam_size)


def test_long_text_is_not_cut_off(translator):
    # Varied, because the model can skip some of many sentences that are nearly the same
    people = [
        "My brother",
        "The teacher",
        "Our neighbour",
        "A young doctor",
        "The old farmer",
        "Her cousin",
        "The pilot",
    ]
    things = [
        "bought a boat",
        "found two chairs",
        "sold the red bicycle",
        "painted a small house",
        "repaired three lamps",
    ]
    years = range(1800, 1870)
    text = " ".join(f"{people[year % 7]} {things[year % 5]} in {year}." for year in years)
    result = translator.translate(text, "en", "de")
    assert [year for year in years if str(year) not in result] == []


def test_threads_can_share_a_translator():
    translator = Translator(max_loaded_pairs=1)
    texts = [f"There are {number} apples on the table." for number in range(20, 40)]
    expected = [translator.translate(text, "en", "de") for text in texts]
    with ThreadPoolExecutor(4) as executor:
        # The other target makes the threads drop models that are in use
        results = list(executor.map(lambda text: translator.translate(text, "en", "de"), texts))
        list(executor.map(lambda index: translator.translate(texts[index], "en", ["de", "en"][index % 2]), range(20)))
    assert results == expected


def test_corrupt_model(tmp_path):
    path = tmp_path / "core.ttpack"
    path.write_bytes(b"not a model")
    with pytest.raises(NativeError, match=r"core\.ttpack: ."):
        _native.Core(path)
    core = _native.Core(fetch_model("core.ttpack", default_model_dir()))
    with pytest.raises(NativeError, match=r"core\.ttpack"):
        _native.Model(core, [path] * 4, 1)
