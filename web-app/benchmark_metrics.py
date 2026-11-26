"""Text normalization and error rates for the Speech Lab benchmark.

Both rates are Levenshtein edit distances divided by the reference length, after
the same normalization: lowercase, punctuation removed (apostrophes inside
words kept), whitespace collapsed. Accents are kept, so a missing accent counts
as an error.
"""

import re
import unicodedata

_APOSTROPHE = "'"


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower().replace("’", _APOSTROPHE)
    kept = []
    for index, char in enumerate(text):
        if char == _APOSTROPHE:
            inside = 0 < index < len(text) - 1 and text[index - 1].isalnum() and text[index + 1].isalnum()
            kept.append(char if inside else " ")
        elif unicodedata.category(char).startswith(("P", "S")):
            kept.append(" ")
        else:
            kept.append(char)
    return re.sub(r"\s+", " ", "".join(kept)).strip()


def _distance(reference: list, hypothesis: list) -> int:
    previous = list(range(len(hypothesis) + 1))
    for i, ref_item in enumerate(reference, start=1):
        current = [i]
        for j, hyp_item in enumerate(hypothesis, start=1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (ref_item != hyp_item),
                )
            )
        previous = current
    return previous[-1]


def _rate(reference: list, hypothesis: list) -> float:
    if not reference:
        raise ValueError("The reference text is empty after normalization.")
    return _distance(reference, hypothesis) / len(reference)


def wer(reference: str, hypothesis: str) -> float:
    return _rate(normalize(reference).split(), normalize(hypothesis).split())


def cer(reference: str, hypothesis: str) -> float:
    return _rate(list(normalize(reference)), list(normalize(hypothesis)))
