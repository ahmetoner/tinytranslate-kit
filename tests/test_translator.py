import pytest

from tinytranslate import Translator, UnsupportedLanguageError


def test_translate(fakes):
    assert Translator().translate("hello", "en", "tr") == "HELLO"
    assert fakes.fetched == ["core.ttpack", "en.ttpack", "en_in.ttpack", "tr.ttpack", "tr_out.ttpack"]
    assert fakes.calls == [("en-tr", "hello", False, 4, 0)]


# The bits of TINYTRANSLATE_CTRL_* in tinytranslate.h
@pytest.mark.parametrize(
    ("target", "options", "control"),
    [
        ("de", {"formality": "informal"}, 2),
        ("de", {"formality": "formal"}, 4),
        ("pl", {"speaker": "female", "listener": "male"}, 1 | 64),
        ("pl", {"speaker": "male", "listener": "female", "plural_listener": True}, 32 | 16 | 8),
        ("zh-HK", {"formality": "formal"}, 2 << 7 | 4),
    ],
)
def test_control_options(fakes, target, options, control):
    Translator().translate("hello", "en", target, **options)
    assert fakes.calls[0][-1] == control


def test_other_options(fakes):
    Translator().translate("<b>hello</b>", "en", "tr", html=True, beam_size=1)
    assert fakes.calls == [("en-tr", "<b>hello</b>", True, 1, 0)]


@pytest.mark.parametrize("options", [{"formality": "polite"}, {"speaker": "x"}, {"beam_size": 0}, {"beam_size": 9}])
def test_invalid_options(fakes, options):
    with pytest.raises(ValueError, match=next(iter(options))):
        Translator().translate("hello", "en", "tr", **options)
    assert fakes.loaded == []


def test_unsupported_language(fakes):
    with pytest.raises(UnsupportedLanguageError, match="klingon"):
        Translator().translate("hello", "en", "klingon")


def test_stream(fakes):
    assert list(Translator().stream("abc", "en", "tr", beam_size=1)) == ["a", "ab", "abc"]
    assert fakes.calls == [("en-tr", "abc", False, 1, 0)]


def test_keeps_the_most_recently_used_models(fakes):
    translator = Translator(max_loaded_pairs=2)
    # A variant uses the same model
    for target in ("de", "fr", "de-CH", "tr", "de", "fr"):
        translator.translate("hello", "en", target)
    assert fakes.loaded == ["en-de", "en-fr", "en-tr", "en-fr"]
    assert fakes.freed == ["en-fr", "en-tr"]


def test_load(fakes):
    translator = Translator()
    translator.load("en", "tr")
    translator.translate("hello", "en", "tr")
    assert fakes.loaded == ["en-tr"]
