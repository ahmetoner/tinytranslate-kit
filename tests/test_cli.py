import io

import pytest

from tinytranslate.cli import main


def test_translate(fakes, capsys):
    main(["en", "zh-TW", "hello", "world", "--formality", "formal", "--html", "--beam-size", "1"])
    assert capsys.readouterr().out == "HELLO WORLD\n"
    assert fakes.calls == [("en-zh", "hello world", True, 1, 1 << 7 | 4)]


def test_reads_utf8_from_the_standard_input(fakes, capsys, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO("şu\nçay".encode()), encoding="latin-1"))
    main(["tr", "en"])
    assert capsys.readouterr().out == "ŞU\nÇAY\n"


def test_languages(capsys):
    with pytest.raises(SystemExit, match="0"):
        main(["--languages"])
    assert "tr\tTurkish\n" in capsys.readouterr().out


@pytest.mark.parametrize("arguments", [["en", "xx", "hello"], ["en", "tr", "hello", "--beam-size", "99"]])
def test_errors_have_no_traceback(fakes, arguments):
    with pytest.raises(SystemExit, match="Error: "):
        main(arguments)
