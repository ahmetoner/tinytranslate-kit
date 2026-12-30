import argparse
import logging
import sys

from tinytranslate._native import NativeError
from tinytranslate.downloads import DownloadError
from tinytranslate.languages import LANGUAGE_NAMES
from tinytranslate.translator import Translator


class _ListLanguages(argparse.Action):
    def __call__(self, parser, *_):
        for code, name in LANGUAGE_NAMES.items():
            print(f"{code}\t{name}")
        parser.exit()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tinytranslate", description="Offline translation with TinyTranslate")
    parser.add_argument("source", metavar="FROM", help="the language of the text, e.g. en")
    parser.add_argument("target", metavar="TO", help="the language to translate into, e.g. tr or pt-PT")
    parser.add_argument("text", nargs="*", metavar="TEXT", help="the text, read from the standard input by default")
    parser.add_argument(
        "--languages", action=_ListLanguages, nargs=0, default=argparse.SUPPRESS, help="list the supported languages"
    )
    parser.add_argument("--html", action="store_true", help="the text has HTML tags")
    parser.add_argument("--formality", choices=["formal", "informal"], help="how to address the listener")
    parser.add_argument("--speaker", choices=["female", "male"], help='the gender of "I"')
    parser.add_argument("--listener", choices=["female", "male"], help='the gender of "you"')
    parser.add_argument("--plural-listener", action="store_true", help='"you" are several people')
    parser.add_argument("--beam-size", type=int, default=4, metavar="N", help="from 1, the fastest, to 8 (default: 4)")
    parser.add_argument("--threads", type=int, metavar="N", help="CPU threads (default: all, at most 4)")
    return parser


def main(argv: list[str] | None = None):
    # Windows would use an encoding that lacks most languages when the input or output is not a terminal
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    options = vars(_parser().parse_args(argv))
    # Shows downloads, and expected errors without a traceback
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    try:
        text = " ".join(options.pop("text")) or sys.stdin.read()
        print(Translator(threads=options.pop("threads")).translate(text, **options))
    except (OSError, ValueError, NativeError, DownloadError) as e:
        sys.exit(f"Error: {e}")
    except KeyboardInterrupt:
        sys.exit(130)
