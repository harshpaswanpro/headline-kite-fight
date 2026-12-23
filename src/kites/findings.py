"""What the headline tests say about noise, winners and wording."""

import math
import re
from collections import Counter

import numpy as np

HABITS = {
    "Says he or she": lambda h: bool(re.search(r"\b(he|she|his|her|him)\b", h, re.I)),
    "Has a number": lambda h: bool(re.search(r"\d", h)),
    "More than 15 words": lambda h: len(h.split()) > 15,
    "Hides the answer (this, why, how)": lambda h: bool(re.search(r"\b(this|these|here's|what happen\w*|the reason|why|how)\b", h, re.I)),
    "Says you": lambda h: bool(re.search(r"\b(you|your|you're|you'll|you've)\b", h, re.I)),
    "Two sentences": lambda h: bool(re.search(r"[.!?][\"'”’]?\s+\S", h)),
    "Has a quote": lambda h: bool(re.search(r"[\"“]|(^|\s)'", h)),
    "Happy words": lambda h: bool(re.search(r"\b(best|love\w*|amazing|awesome|beautiful\w*|great|perfect\w*|happy|brilliant|incredible|hope)\b", h, re.I)),
    "A word in CAPITALS": lambda h: bool(re.search(r"\b[A-Z]{3,}\b", h)),
    "Ends with a question": lambda h: h.strip().rstrip("\"'”’").endswith("?"),
    "Exclamation mark": lambda h: "!" in h,
}


def gap(v1: float, c1: float, v2: float, c2: float) -> float:
    """How far apart two click rates are, in textbook standard errors."""
    p = (c1 + c2) / (v1 + v2)
    if not 0 < p < 1:
        return 0.0
    return (c1 / v1 - c2 / v2) / math.sqrt(p * (1 - p) * (1 / v1 + 1 / v2))


def resample(a: np.ndarray, repeats: int, r: np.random.Generator) -> np.ndarray:
    """Column totals of a, for many random redraws of its rows. Each row is one test, so whole tests are redrawn."""
    return np.concatenate([a[r.integers(0, len(a), (min(200, repeats - done), len(a)))].sum(1) for done in range(0, repeats, 200)])


def groups(c) -> list[dict]:
    """One entry per test and picture: the headlines that competed under the same picture, oldest test first."""
    out: dict = {}
    for test, pic, head, v, k in c.execute("select test, picture, headline, views, clicks from messages order by made, test, picture, headline").fetchall():
        out.setdefault((test, pic), {"test": test, "heads": [], "v": [], "k": []})
        g = out[test, pic]
        g["heads"].append(head)
        g["v"].append(v)
        g["k"].append(k)
    return [{**g, "v": np.array(g["v"], float), "k": np.array(g["k"], float)} for g in out.values()]


def twins(c, repeats: int, seed: int) -> dict:
    """Versions that looked the same to readers should tie. How often do they not?"""
    by_test: dict = {}
    for test, *x in c.execute("select * from twins").fetchall():
        by_test.setdefault(test, []).append(gap(*x))
    parts = np.array([[len(z), sum(q * q for q in z), sum(abs(q) > 1.96 for q in z)] for z in by_test.values()])
    n, sq, far = parts.sum(0)
    r = np.random.default_rng(seed)
    draws = resample(parts, repeats, r)
    draws = draws[:, 1:] / draws[:, :1]
    low, high = np.quantile(np.sqrt(draws[:, 0]), [0.025, 0.975])
    alarm = np.quantile(draws[:, 1], [0.025, 0.975]) * 100
    return {"pairs": int(n), "tests": len(parts), "noise": round(math.sqrt(sq / n), 3), "noise_low": round(low, 2), "noise_high": round(high, 2),
            "false_alarms": round(100 * far / n, 1), "alarm_low": round(alarm[0], 1), "alarm_high": round(alarm[1], 1), "z": [round(q, 3) for z in by_test.values() for q in z]}


def spread(gs: list[dict], noise: float, enough: int) -> float:
    """How much headlines for the same story truly differ (standard deviation of log click rate), after taking out the noise."""
    top = bottom = 0.0
    for g in gs:
        m = g["k"] >= enough
        if m.sum() < 2:
            continue
        w, y = g["k"][m], np.log(g["k"][m] / g["v"][m])
        top += float((w * (y - np.average(y, weights=w)) ** 2).sum()) - (m.sum() - 1) * noise**2
        bottom += float(w.sum() - (w**2).sum() / w.sum())
    if bottom == 0:
        raise ValueError("no test has two messages with enough clicks")
    return math.sqrt(max(top / bottom, 0.0))


def winners(gs: list[dict], noise: float, tau: float, clear: float) -> dict:
    """How often one headline clearly beats the next, and how much of the winner's lead is likely to be real."""
    naive = sure = 0
    promised, real = [], []
    for g in gs:
        rate = g["k"] / g["v"]
        o = np.argsort(rate)
        z = gap(g["v"][o[-1]], g["k"][o[-1]], g["v"][o[-2]], g["k"][o[-2]])
        naive, sure = naive + (z > clear), sure + (z / noise > clear)
        if g["k"].min() < 5:
            continue
        y, e = np.log(rate), noise**2 / g["k"]
        w = 1 / (tau**2 + e)
        mid = np.average(y, weights=w)
        i = int(np.argmax(y))
        promised.append(y[i] - y.mean())
        shrunk = mid + tau**2 * w * (y - mid)
        real.append(shrunk[i] - shrunk.mean())
    n = len(gs)
    return {"sets": n, "tests": len({g["test"] for g in gs}), "headlines": int(sum(len(g["heads"]) for g in gs)), "naive": round(100 * naive / n, 1), "sure": round(100 * sure / n, 1),
            "promised": round(100 * math.expm1(np.mean(promised)), 1), "real": round(100 * math.expm1(np.mean(real)), 1)}


def second_try(c) -> dict:
    """A few tests ran two headlines twice, side by side. Pick the winner on one run, then look at the other run."""
    runs: dict = {}
    for t, p, h, v, k in c.execute("select test, picture, headline, views, clicks from shown join kept using (test) order by id").fetchall():
        runs.setdefault((t, p), {}).setdefault(h, []).append((v, k))
    first, again, wins = [], [], 0
    for sets in runs.values():
        both = {h: r for h, r in sets.items() if len(r) >= 2}
        if len(both) < 2:
            continue
        for a, b in ((0, 1), (1, 0)):
            rate = [{h: (r[i][1] + 0.5) / r[i][0] for h, r in both.items()} for i in (a, b)]
            best = max(rate[0], key=rate[0].get)
            lead = [math.log(q[best]) - np.mean([math.log(q[h]) for h in q if h != best]) for q in rate]
            first.append(lead[0])
            again.append(lead[1])
            wins += rate[1][best] == max(rate[1].values())
    if not first:
        return {"picks": 0}
    return {"picks": len(first), "sets": len(first) // 2, "won_again": round(100 * wins / len(first)), "first": round(100 * math.expm1(np.mean(first))), "again": round(100 * math.expm1(np.mean(again)))}


def ratio(gs: list[dict], has) -> np.ndarray:
    """Per test, the two halves of a Mantel-Haenszel click-rate ratio: headlines with a habit against those without, under the same picture."""
    per: dict = {}
    for g in gs:
        m = np.array([has(h) for h in g["heads"]])
        if m.all() or not m.any():
            continue
        va, vb, a = g["v"][m].sum(), g["v"][~m].sum(), per.setdefault(g["test"], [0.0, 0.0])
        a[0] += g["k"][m].sum() * vb / (va + vb)
        a[1] += g["k"][~m].sum() * va / (va + vb)
    return np.array(list(per.values()))


def habits(gs: list[dict], repeats: int, seed: int) -> list[dict]:
    """Clicks for headlines with each habit. The range is wide enough to cover all the habits looked at together."""
    r, out, half = np.random.default_rng(seed), [], len(gs) // 2
    tail = 0.025 / len(HABITS)
    for name, has in HABITS.items():
        a, halves = ratio(gs, has), [ratio(g, has) for g in (gs[:half], gs[half:])]
        if not all(len(h) for h in halves):
            continue  # too rare to check on both the early and the late tests
        est = a[:, 0].sum() / a[:, 1].sum()
        s = resample(a, repeats, r)
        wide = _z(tail) * np.log(s[:, 0] / s[:, 1]).std()
        parts = [(x := h.sum(0))[0] / x[1] for h in halves]
        lo, hi = est * math.exp(-wide), est * math.exp(wide)
        out.append({"name": name, "tests": len(a), "change": round(100 * (est - 1), 1), "low": round(100 * (lo - 1), 1), "high": round(100 * (hi - 1), 1),
                    "early": round(100 * (parts[0] - 1), 1), "late": round(100 * (parts[1] - 1), 1), "sure": bool((lo > 1 or hi < 1) and (parts[0] > 1) == (parts[1] > 1))})
    return sorted(out, key=lambda x: -x["change"])


def _z(tail: float) -> float:
    """The normal quantile for a small upper tail, by bisection."""
    lo, hi = 0.0, 10.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if 0.5 * math.erfc(mid / math.sqrt(2)) > tail else (lo, mid)
    return lo


def words(h: str) -> set[str]:
    return set(re.findall(r"[a-z']+|\d+", h.lower().replace("’", "'")))


class WordModel:
    """Ridge regression on words and habits. It learns which of two headlines for one story gets more clicks."""

    def __init__(self, gs: list[dict], common: int, ridge: float):
        count = Counter(w for g in gs for h in g["heads"] for w in words(h))
        self.vocab = {w: i for i, (w, n) in enumerate(sorted(count.items(), key=lambda x: (-x[1], x[0]))[:common]) if n >= 5}
        size = len(self.vocab) + len(HABITS)
        self.weights, rows, ys = np.zeros(size), [], []
        for g in gs:
            m = g["k"] > 0
            if m.sum() < 2:
                continue
            x, y, w = self.table([h for h, ok in zip(g["heads"], m, strict=True) if ok]), np.log(g["k"][m] / g["v"][m]), g["k"][m]
            x, y = x - np.average(x, axis=0, weights=w), y - np.average(y, weights=w)
            rows.append(x * np.sqrt(w)[:, None])
            ys.append(y * np.sqrt(w))
        x, y = np.concatenate(rows), np.concatenate(ys)
        self.weights = np.linalg.solve(x.T @ x + np.eye(size) * ridge, x.T @ y)

    def table(self, heads: list[str]) -> np.ndarray:
        x = np.zeros((len(heads), len(self.weights)))
        for i, h in enumerate(heads):
            for w in words(h) & self.vocab.keys():
                x[i, self.vocab[w]] = 1
            x[i, len(self.vocab):] = [has(h) for has in HABITS.values()]
        return x

    def score(self, heads: list[str]) -> np.ndarray:
        return self.table(heads) @ self.weights


def guessing(gs: list[dict], model: WordModel, noise: float, clear: float, repeats: int, seed: int) -> dict:
    """On later tests with a clear gap between two headlines, how often does the word model pick the better one?"""
    per: dict = {}
    for g in gs:
        s, a = model.score(g["heads"]), per.setdefault(g["test"], [0, 0])
        for i in range(len(s)):
            for j in range(i):
                z = gap(g["v"][i], g["k"][i], g["v"][j], g["k"][j]) / noise
                if abs(z) > clear:
                    a[0] += (s[i] > s[j]) == (z > 0)
                    a[1] += 1
    a = np.array([x for x in per.values() if x[1]])
    if not len(a):
        return {"pairs": 0}
    r = np.random.default_rng(seed)
    s = resample(a, repeats, r)
    low, high = np.quantile(s[:, 0] / s[:, 1], [0.025, 0.975])
    return {"pairs": int(a[:, 1].sum()), "tests": len(a), "right": round(100 * a[:, 0].sum() / a[:, 1].sum(), 1), "low": round(100 * low, 1), "high": round(100 * high, 1)}
