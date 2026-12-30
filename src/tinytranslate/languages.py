from typing import NamedTuple

LANGUAGE_NAMES = {
    "af": "Afrikaans", "am": "Amharic", "ar": "Arabic", "as": "Assamese", "az": "Azerbaijani", "ba": "Bashkir",
    "be": "Belarusian", "bg": "Bulgarian", "bn": "Bengali", "bs": "Bosnian", "ca": "Catalan", "cs": "Czech",
    "cy": "Welsh", "da": "Danish", "de": "German", "el": "Greek", "en": "English", "es": "Spanish", "et": "Estonian",
    "fa": "Persian", "fi": "Finnish", "fr": "French", "gl": "Galician", "gu": "Gujarati", "he": "Hebrew",
    "hi": "Hindi", "hr": "Croatian", "hu": "Hungarian", "hy": "Armenian", "id": "Indonesian", "is": "Icelandic",
    "it": "Italian", "ja": "Japanese", "jv": "Javanese", "ka": "Georgian", "kk": "Kazakh", "km": "Khmer",
    "kn": "Kannada", "ko": "Korean", "ku": "Kurdish", "ky": "Kyrgyz", "lo": "Lao", "lt": "Lithuanian",
    "lv": "Latvian", "mk": "Macedonian", "ml": "Malayalam", "mn": "Mongolian", "mr": "Marathi", "ms": "Malay",
    "mt": "Maltese", "my": "Burmese", "ne": "Nepali", "nl": "Dutch", "no": "Norwegian", "or": "Odia",
    "pa": "Punjabi", "pl": "Polish", "ps": "Pashto", "pt": "Portuguese", "ro": "Romanian", "ru": "Russian",
    "si": "Sinhala", "sk": "Slovak", "sl": "Slovenian", "so": "Somali", "sq": "Albanian", "sr": "Serbian",
    "sv": "Swedish", "ta": "Tamil", "te": "Telugu", "tg": "Tajik", "th": "Thai", "tk": "Turkmen", "tl": "Tagalog",
    "tr": "Turkish", "tt": "Tatar", "uk": "Ukrainian", "ur": "Urdu", "uz": "Uzbek", "vi": "Vietnamese",
    "yue": "Cantonese", "zh": "Chinese",
}  # fmt: skip

# The regional variants and scripts to translate into, numbered as in ctrl_mask_for_locale() of TinyTranslate. Other
# codes give 0, the default: MSA, German of Germany, US English, Latin American Spanish, French of France, Brazilian
# Portuguese, Cyrillic Serbian, Latin Uzbek and Simplified Chinese.
VARIANTS = {
    "ar-eg": 1, "ar-lev": 2, "ar-lb": 2, "ar-sy": 2, "ar-jo": 2, "ar-ps": 2,
    "ar-glf": 3, "ar-ae": 3, "ar-sa": 3, "ar-kw": 3, "ar-qa": 3, "ar-bh": 3, "ar-om": 3,
    "de-at": 1, "de-ch": 2,
    "en-gb": 1, "en-au": 2, "en-ca": 3,
    "es-es": 1, "es-ar": 2,
    "fr-ca": 1,
    "pt-pt": 1,
    "sr-latn": 1,
    "uz-cyrl": 1,
    "zh-hant": 1, "zh-tw": 1, "zh-hant-hk": 2, "zh-hant-mo": 2, "zh-hk": 2, "zh-mo": 2,
}  # fmt: skip

# Other codes and names in use for the languages above
_ALIASES = {
    "castilian": "es", "cmn": "zh", "farsi": "fa", "fil": "tl", "filipino": "tl", "flemish": "nl", "in": "id",
    "iw": "he", "jw": "jv", "kmr": "ku", "mandarin": "zh", "mo": "ro", "myanmar": "my", "nb": "no", "nn": "no",
    "ory": "or", "panjabi": "pa", "sinhalese": "si",
    **{name.lower(): code for code, name in LANGUAGE_NAMES.items()},
}  # fmt: skip


class UnsupportedLanguageError(ValueError):
    pass


class Language(NamedTuple):
    code: str
    variant: int = 0


def find_language(value: str) -> Language:
    """Finds the language that a code ("en", "en-GB", "zh_Hant", "nb") or an English name stands for."""
    base, *subtags = value.strip().lower().replace("_", "-").split("-")
    code = _ALIASES.get(base, base)
    if code not in LANGUAGE_NAMES:
        raise UnsupportedLanguageError(f"Unsupported language: {value}")
    # The most specific variant that is known, e.g. "zh-hant" for "zh-Hant-SG"
    for length in range(len(subtags), 0, -1):
        if variant := VARIANTS.get("-".join([code, *subtags[:length]])):
            return Language(code, variant)
    return Language(code)
