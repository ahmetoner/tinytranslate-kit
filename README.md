# tinytranslate

Offline translation for Python, between 82 languages and on any CPU. Based on
[TinyTranslate](https://github.com/dkaraush/tinytranslate) by [dkaraush](https://github.com/dkaraush).

- Small: about 47 MB for the first pair of languages and 10 MB for each new one, downloaded when first used
- Translates directly between any two languages, not through English
- Regional variants, formality, and the gender of the speaker and the listener
- Keeps HTML tags, line breaks and emoji in place
- No dependencies, and a permissive license

This is an independent Python package, not an official release of TinyTranslate, which is
[in early development](https://github.com/dkaraush/tinytranslate#readme).

## Installation

```shell
pip install tinytranslate
```

There are wheels for Linux and macOS on x86-64 and ARM64, and for Windows on x86-64. Elsewhere, pip builds the library
from source, which requires [Rust](https://rustup.rs).

## Python

```python
from tinytranslate import Translator

translator = Translator()
translator.translate("The weather is nice today.", "en", "tr")  # "Bugün hava güzel."
```

Languages are codes or English names. The target can have a region or script, such as `en-GB`, `pt-PT`, `es-AR`,
`zh-Hant` or `sr-Latn`; [languages.py](https://github.com/ahmetoner/tinytranslate-kit/blob/main/src/tinytranslate/languages.py)
has all of them.

If you know who is talking to whom, say so:

```python
text = "Can you help me with your car?"
translator.translate(text, "en", "de", formality="informal")  # "Kannst du mir bei deinem Auto helfen?"
translator.translate(text, "en", "de", formality="formal")  # "Können Sie mir bei Ihrem Auto helfen?"
translator.translate("I was tired.", "en", "pl", speaker="female")  # also listener=, plural_listener=
```

HTML tags are kept with `html=True`:

```python
translator.translate('<b>Hello</b>, see <a href="https://example.com">the docs</a>.', "en", "tr", html=True)
```

A long translation can be shown while it is being made. Each step has the whole text so far:

```python
for text in translator.stream(article, "en", "fr"):
    print(text)
```

A `Translator` can be shared between threads. `translator.load("en", "tr")` downloads and loads the models in advance.

## Command line

```shell
tinytranslate en tr "The weather is nice today."
tinytranslate en pt-PT < article.txt
tinytranslate --languages
```

## Models

Models are stored in `~/.cache/tinytranslate`, or in `$XDG_CACHE_HOME/tinytranslate`. Pass `model_dir` to `Translator`
to use another directory. They are downloaded from the TinyTranslate repository on GitHub; set `TINYTRANSLATE_MODEL_URL`
to the URL of a copy of its `models` directory to use a mirror. Once a model is there, no network is needed.

At most 4 pairs of languages of about 25 MB each are kept in memory; change it with `max_loaded_pairs`.

## Limits

- The language of the text is not detected, it has to be given.
- Of many sentences in a row that are nearly the same, such as a list of similar items, the model can skip or repeat some.
  Translate such items one by one.
- White space at the beginning and the end of the text is removed.
- Without `html=True`, text between `<` and `>` can still be
  [taken for a tag](https://github.com/dkaraush/tinytranslate/issues/1).

## Development

Requires Python 3.11 or later, [uv](https://docs.astral.sh/uv/), git and [Rust](https://rustup.rs).

```shell
uv sync                          # builds the TinyTranslate library and installs the package
uv run pytest -m "not models"    # fast, without the library and models
uv run pytest                    # everything; downloads about 58 MB of models
uv run ruff check
```

Set `TINYTRANSLATE_LIBRARY` to the path of a built library to install without Rust. The TinyTranslate version of both the
library and the models is pinned in `src/tinytranslate/models.json`; `scripts/update_models.py` updates it.

To release, set the version in `pyproject.toml` and push a tag such as `v0.1.0`: the Release workflow builds and tests
the wheels and publishes them to PyPI.

## License

[MIT](https://github.com/ahmetoner/tinytranslate-kit/blob/main/LICENCE). The wheels contain TinyTranslate, which is
licensed under the [Apache License 2.0](https://github.com/ahmetoner/tinytranslate-kit/blob/main/LICENSE-tinytranslate),
as are its models.
