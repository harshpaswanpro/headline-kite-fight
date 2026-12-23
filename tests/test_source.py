import hashlib

import pytest
from conftest import make_rows, write_archive

from kites import source

FAULTY = ["2013-06-25", "2014-01-10"]


def test_fetch_checks_the_fingerprint(tmp_path):
    src = tmp_path / "a.csv"
    src.write_bytes(b"hello")
    good = hashlib.sha256(b"hello").hexdigest()
    source.fetch(src.as_uri(), good, tmp_path / "x" / "b.csv")
    assert (tmp_path / "x" / "b.csv").read_bytes() == b"hello"
    with pytest.raises(ValueError, match="does not match"):
        source.fetch(src.as_uri(), "0" * 64, tmp_path / "c.csv")
    assert not (tmp_path / "c.csv").exists() and not (tmp_path / "c.csv.part").exists()


def test_uneven_chance():
    assert source.uneven_chance([1000, 1000, 1000]) > 0.9
    assert source.uneven_chance([1000, 1000, 1500]) < 1e-6
    assert source.uneven_chance([50]) == 1
    # chi-square 3.841 with 1 degree of freedom has probability 0.05
    half = (3.841 * 5000 / 2) ** 0.5
    assert source.uneven_chance([5000 + half, 5000 - half]) == pytest.approx(0.05, abs=0.004)


def test_faulty_months_and_uneven_tests_are_left_out(tmp_path):
    rows = make_rows(tests=6)
    rows += [["2013-08-01 09:00:00", "faulty", h, "p", "x", "y", 1000, 20] for h in ("One", "Two")]
    rows += [["2014-01-10 23:00:00", "last faulty day", h, "p", "x", "y", 1000, 20] for h in ("One", "Two")]
    rows += [["2014-01-11 00:30:00", "first good day", h, "p", "x", "y", 1000, 20] for h in ("One", "Two")]
    rows += [["2014-05-01 09:00:00", "uneven", "One", "p", "x", "y", 1000, 20], ["2014-05-01 09:00:00", "uneven", "Two", "p", "x", "y", 2000, 40]]
    write_archive(tmp_path / "a.csv", rows)
    c, n = source.load(tmp_path / "a.csv", FAULTY, 0.001)
    kept = {r[0] for r in c.execute("select test from kept").fetchall()}
    assert (n["tests"], n["faulty"], n["uneven"], n["kept"]) == (10, 2, 1, 7)
    assert "first good day" in kept and not kept & {"faulty", "last faulty day", "uneven"}


def test_messages_add_repeats_and_need_a_rival(tmp_path):
    row = ["2014-05-01 09:00:00", "t"]
    write_archive(tmp_path / "a.csv", [[*row, "One", "p", "x", "y", 1000, 20], [*row, "One", "p", "x", "y", 1000, 30], [*row, "Two", "p", "x", "y", 1000, 10], [*row, "Three", "other", "x", "y", 1000, 10]])
    c, _ = source.load(tmp_path / "a.csv", FAULTY, 0.001)
    assert c.execute("select headline, views, clicks from messages order by headline").fetchall() == [("One", 2000, 50), ("Two", 1000, 10)]
    assert c.execute("select count(*) from twins").fetchone()[0] == 1


@pytest.mark.parametrize("bad, words", [((0, 0), "no views"), ((100, 101), "more clicks than views")])
def test_impossible_rows_are_refused(tmp_path, bad, words):
    write_archive(tmp_path / "a.csv", [["2014-05-01 09:00:00", "t", "One", "p", "x", "y", *bad]])
    with pytest.raises(ValueError, match=words):
        source.load(tmp_path / "a.csv", FAULTY, 0.001)


def test_missing_file_and_missing_column(tmp_path):
    with pytest.raises(ValueError, match="kites fetch"):
        source.load(tmp_path / "none.csv", FAULTY, 0.001)
    (tmp_path / "a.csv").write_text("headline,clicks\na,1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no column"):
        source.load(tmp_path / "a.csv", FAULTY, 0.001)
