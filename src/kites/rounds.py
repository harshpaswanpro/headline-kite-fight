"""Pick the fights for the page: a random draw from tests the word model has never seen."""

import re

import numpy as np

from .findings import WordModel, gap

# The page is for students, so tests about these subjects are left out before the draw.
SKIP = re.compile(
    r"\b(sex\w*|rape\w*|porn\w*|nude|naked|breasts?|boobs?|penis|vagina\w*|condoms?|abortion\w*|suicid\w*|kill\w*|murder\w*|dead|death|die[sd]?|dying|shot|shoot\w*|guns?|bomb\w*|war|terror\w*|"
    r"abus\w*|assault\w*|violen\w*|slave\w*|racis\w*|racial|black|white|gay|lesbian|trans\w*|lgbt\w*|muslims?|islam\w*|christian\w*|jesus|god|church|bible|jew\w*|hindu\w*|pope|priest\w*|obama|"
    r"romney|republican\w*|democrat\w*|congress\w*|senat\w*|politic\w*|president\w*|fox|drugs?|drunk|cancer|aids|hiv|hell|damn|crap\w*|ass|asses|bitch\w*|shit\w*|f\*+\w*|s\*+\w*|period\w*|"
    r"prison\w*|jail\w*|police|cops?|bull(y|ied|ies|ying)|fat|cheerleader\w*|disorder\w*|dirty|poop\w*|pee|butts?|hate[sd]?|marriage|divorc\w*|immigra\w*|israel\w*|palestin\w*|"
    r"vot(e|es|ed|er|ers|ing)|bras?|slut\w*|whore\w*|feminis\w*|sexis\w*|underwear|panties|louis c|hoffman|cosby|weinstein)\b", re.I)


def draw(gs: list[dict], model: WordModel, noise: float, clear: float, rounds: int, ties: int, seed: int, longest: int = 110) -> list[dict]:
    """Two headlines from each chosen test. "ties" of the fights have no clear winner. At most one fight comes from a test."""
    r, wins, level, used = np.random.default_rng(seed), [], [], set()
    for n in r.permutation(len(gs)):
        g = gs[n]
        if g["test"] in used or any(SKIP.search(h) for h in g["heads"]):
            continue
        i, j = (int(x) for x in r.choice(len(g["heads"]), 2, replace=False))
        a, b = g["heads"][i], g["heads"][j]
        if max(len(a), len(b)) > longest or a.lower() == b.lower():
            continue
        z = gap(g["v"][i], g["k"][i], g["v"][j], g["k"][j]) / noise
        s = model.score([a, b])
        one = {"a": a, "b": b, "va": int(g["v"][i]), "ka": int(g["k"][i]), "vb": int(g["v"][j]), "kb": int(g["k"][j]), "best": "tie" if abs(z) <= clear else "a" if z > 0 else "b",
               "guess": "a" if s[0] >= s[1] else "b"}
        side, room = (level, ties) if one["best"] == "tie" else (wins, rounds - ties)
        if len(side) < room:
            side.append(one)
            used.add(g["test"])
        if len(wins) + len(level) == rounds:
            break
    if len(wins) + len(level) < rounds:
        raise ValueError(f"only {len(wins) + len(level)} suitable fights were found")
    out = wins + level
    return [out[i] for i in r.permutation(len(out))]
