import math

import numpy as np
import pytest
from conftest import NOISE, SPREAD

from kites import findings as f
from kites import rounds
from kites.__main__ import split


def test_gap_by_hand():
    # 5% and 6% of 10,000: pooled 5.5%, standard error 0.003224
    assert f.gap(10000, 600, 10000, 500) == pytest.approx(3.102, abs=0.001)
    assert f.gap(10000, 500, 10000, 600) == pytest.approx(-3.102, abs=0.001)
    assert f.gap(100, 0, 100, 0) == 0


def test_twins_find_the_noise_that_was_put_in(loaded):
    t = f.twins(loaded[0], 400, 1)
    assert t["pairs"] == 800 and t["tests"] == 400
    assert t["noise"] == pytest.approx(NOISE, abs=0.08) and t["noise_low"] < NOISE < t["noise_high"]
    assert t["false_alarms"] > 10


def test_spread_finds_the_gap_that_was_put_in(loaded):
    assert f.spread(f.groups(loaded[0]), NOISE, 5) == pytest.approx(SPREAD, abs=0.03)


def test_spread_is_zero_when_headlines_do_not_differ():
    r = np.random.default_rng(2)
    gs = [{"v": np.full(4, 5000.0), "k": r.binomial(5000, 0.03, 4).astype(float)} for _ in range(500)]
    assert f.spread(gs, 1.0, 5) < 0.04
    with pytest.raises(ValueError, match="enough clicks"):
        f.spread([{"v": np.array([10.0, 10.0]), "k": np.array([1.0, 0.0])}], 1.0, 5)


def test_a_winner_promises_more_than_it_delivers(loaded):
    c, _ = loaded
    gs = f.groups(c)
    w = f.winners(gs, NOISE, SPREAD, 1.96)
    assert w["promised"] > w["real"] > 0 and w["sure"] < w["naive"]
    two = f.second_try(c)
    assert two["picks"] == 800 and two["sets"] == 400 and two["first"] > two["again"] > 0 and two["won_again"] > 50


def test_shrunk_lead_matches_the_truth():
    """Made-up tests where the true rates are known: the "real" figure must match what the winners truly had."""
    r, gs, truth = np.random.default_rng(3), [], []
    for i in range(3000):
        true = r.normal(0, SPREAD, 4)
        k = r.poisson(100 * np.exp(true)).astype(float)
        gs.append({"test": i, "heads": list("abcd"), "v": np.full(4, 10000.0), "k": k})
        truth.append(true[np.argmax(k)] - true.mean())
    assert f.winners(gs, 1.0, SPREAD, 1.96)["real"] == pytest.approx(100 * math.expm1(np.mean(truth)), abs=1.2)


def test_habits_find_a_planted_effect():
    r = np.random.default_rng(4)
    gs = [{"test": i, "heads": ["Plain words", "Loud words!"], "v": np.array([20000.0, 20000.0]), "k": np.array([r.poisson(600), r.poisson(480)], float)} for i in range(200)]
    out = {h["name"]: h for h in f.habits([*gs, *with_every_habit()], 300, 1)}
    loud = out["Exclamation mark"]
    assert loud["change"] == pytest.approx(-20, abs=3) and loud["sure"] and loud["low"] < -20 < loud["high"]


def with_every_habit():
    """Two tests per habit with no difference, one in each half, so each habit can be measured."""
    samples = ["She left", "It has 3 parts", " ".join(["word"] * 16), "This is it", "You did it", "One thing. Two things", 'They say "yes"', "Best day", "A BIG day", "Is it?", "Wow!"]
    return [{"test": f"{s}{i}", "heads": ["Plain words", s], "v": np.array([1000.0, 1000.0]), "k": np.array([50.0, 50.0])} for i in range(2) for s in samples]


def test_habit_rules():
    h = f.HABITS
    assert h["Ends with a question"]('Is it "real?"') and not h["Ends with a question"]("Is it? Yes.")
    assert h["A word in CAPITALS"]("A HUGE day") and not h["A word in CAPITALS"]("A US day")
    assert h["Says he or she"]("He ran") and not h["Says he or she"]("The shed")


def test_word_model_learns_and_guesses():
    r = np.random.default_rng(6)
    gs = [{"test": i, "heads": [f"cats story{i % 9}", f"taxes story{i % 9}"], "v": np.array([9000.0, 9000.0]), "k": np.array([r.poisson(500), r.poisson(300)], float)} for i in range(120)]
    m = f.WordModel(gs[:80], 100, 10)
    assert m.score(["cats today", "taxes today"])[0] > m.score(["cats today", "taxes today"])[1]
    g = f.guessing(gs[80:], m, 1.0, 1.96, 100, 1)
    assert g["right"] == 100 and g["pairs"] == 40
    assert f.guessing([], m, 1.0, 1.96, 100, 1) == {"pairs": 0}


def test_split_keeps_a_test_on_one_side():
    gs = [{"test": t} for t in "aabbbc"]
    assert split(gs, 0.5) == 5 and split(gs, 0.34) == 2


def fights():
    r = np.random.default_rng(7)
    return [{"test": i, "heads": [f"Sunny day {i}", f"Rainy day {i}"], "v": np.array([5000.0, 5000.0]), "k": np.array([r.poisson(250), r.poisson(250 if i % 2 else 120)], float)} for i in range(60)]


def test_rounds_follow_the_numbers():
    gs = fights()
    m = f.WordModel(gs, 50, 10)
    out = rounds.draw(gs, m, 1.3, 1.96, 10, 3, 1)
    assert len(out) == 10 and sum(x["best"] == "tie" for x in out) == 3 and out == rounds.draw(gs, m, 1.3, 1.96, 10, 3, 1)
    assert len({x["a"].split()[-1] for x in out}) == 10
    for x in out:
        z = f.gap(x["va"], x["ka"], x["vb"], x["kb"]) / 1.3
        assert x["best"] == ("tie" if abs(z) <= 1.96 else "a" if z > 0 else "b")


def test_rounds_leave_out_hard_subjects():
    gs = [{**g, "heads": [g["heads"][0] + " and a murder", g["heads"][1]]} for g in fights()]
    with pytest.raises(ValueError, match="only 0"):
        rounds.draw(gs, f.WordModel(gs, 50, 10), 1.3, 1.96, 10, 3, 1)
