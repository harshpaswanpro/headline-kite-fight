"""Stop messages that rush, scare or promise. The rules live in config.yml and the page uses the same list."""

import re


def _tidy(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("’", "'").lower()).strip()


def check(text: str, rules: list[dict]) -> list[dict]:
    """Every problem in a message, in the order of the rules."""
    low, found = _tidy(text), []
    for r in rules:
        if hits := [w for w in r["words"] if _tidy(w) in low]:
            found.append({"name": r["name"], "why": r["why"], "words": hits})
    if "!" in text:
        found.append({"name": "Shouting", "why": "In the real tests, headlines with an exclamation mark got fewer clicks.", "words": ["!"]})
    if caps := [w for w in re.findall(r"\b[A-Z]{3,}\b", text) if w not in {"RPSC", "REET", "RSSB", "CET", "NEET", "PYQ", "PYQS", "MCQ", "MCQS"}]:
        found.append({"name": "Shouting", "why": "In the real tests, words in capitals did not help.", "words": caps})
    return found
