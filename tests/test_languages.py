import pytest

from tinytranslate import LANGUAGE_NAMES, UnsupportedLanguageError
from tinytranslate.downloads import MODEL_FILES
from tinytranslate.languages import VARIANTS, find_language


@pytest.mark.parametrize(
    ("value", "language"),
    [
        ("en", ("en", 0)), ("EN-us", ("en", 0)), ("en_GB", ("en", 1)), ("English", ("en", 0)), ("nb-NO", ("no", 0)),
        ("fil", ("tl", 0)), ("zh-Hans-CN", ("zh", 0)), ("zh-Hant", ("zh", 1)), ("zh-Hant-SG", ("zh", 1)),
        ("zh-Hant-HK", ("zh", 2)), ("sr_latn", ("sr", 1)), ("sr-Latn-RS", ("sr", 1)), ("es-MX", ("es", 0)),
    ],
)  # fmt: skip
def test_find_language(value, language):
    assert find_language(value) == language


@pytest.mark.parametrize("value", ["", "xx", "xx-en", "klingon"])
def test_unsupported_language(value):
    with pytest.raises(UnsupportedLanguageError):
        find_language(value)


def test_every_language_has_its_models():
    expected = {f"{code}{part}.ttpack" for code in LANGUAGE_NAMES for part in ("", "_in", "_out")}
    assert set(MODEL_FILES) == {"core.ttpack"} | expected
    assert {code.split("-")[0] for code in VARIANTS} <= set(LANGUAGE_NAMES)
