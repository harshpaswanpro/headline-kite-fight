import csv
import json
import math
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest
import yaml
from conftest import make_rows, write_archive

from kites import planner, reports, site
from kites.__main__ import run, settings
from kites.copycheck import check

ROOT = Path(__file__).parents[1]
CFG = yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))


def test_people_each():
    # Textbook answer for 5% against 6%, 80% power, 5% significance: 8,155 to 8,158 depending on rounding
    assert planner.people_each(0.05, 0.2, 1.0) == pytest.approx(8157, abs=2)
    assert planner.people_each(0.05, 0.2, 1.365) == pytest.approx(8157 * 1.365**2, rel=0.001)
    for bad in ((0, 0.2), (0.05, 0), (0.6, 0.9)):
        with pytest.raises(ValueError):
            planner.people_each(*bad, 1.0)


def test_largest_of_m_draws():
    z = np.random.default_rng(1).normal(size=(200_000, 6))
    for m, e in planner.LARGEST.items():
        assert z[:, :m].max(1).mean() == pytest.approx(e, abs=0.008)


def test_expect_matches_a_simulation():
    r, spread, noise, rate, m, people = np.random.default_rng(2), 0.206, 1.365, 0.05, 4, 8000
    true = r.normal(0, spread, (100_000, m))
    seen = true + r.normal(0, noise * math.sqrt((1 - rate) / (people / m * rate)), true.shape)
    best, rows = seen.argmax(1), np.arange(len(true))
    e = planner.expect(people, m, rate, spread, noise)
    assert e["promised"] == pytest.approx(100 * math.expm1(seen[rows, best].mean()), abs=0.4)
    assert e["delivered"] == pytest.approx(100 * math.expm1(true[rows, best].mean()), abs=0.4)
    with pytest.raises(ValueError):
        planner.expect(100, 9, 0.05, 0.2, 1.0)


@pytest.mark.parametrize("text, names", [
    ("आज का 15 मिनट का अभ्यास तैयार है।", []),
    ("जल्दी करें, सीमित सीट", ["Rush"]),
    ("100% selection  GUARANTEE!", ["Promise", "Shouting", "Shouting"]),
    ("Don’t fail in REET", ["Fear"]),
    ("RPSC and CET practice", []),
    ("राजस्थान का नंबर 1 ऐप", ["Proof"]),
])
def test_copy_check(text, names):
    assert [x["name"] for x in check(text, CFG["rules"])] == names


def test_planned_tests_are_honest_and_sized():
    log = reports.test_log(CFG["plans"], CFG["rules"], 1.365)
    assert len(log) == 3 and all(x["status"] == "planned" and x["people_per_message"] > 1000 and "what_happened" not in x for x in log)
    with pytest.raises(ValueError, match="Rush"):
        reports.test_log([{**CFG["plans"][0], "b": "आखिरी मौका"}], CFG["rules"], 1.365)


def test_settings_refuse_nonsense(tmp_path):
    (tmp_path / "config.yml").write_text(yaml.safe_dump({**CFG, "ties": 11}), encoding="utf-8")
    with pytest.raises(ValueError, match="config.yml"):
        settings(tmp_path)


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    root = tmp_path_factory.mktemp("project")
    cfg = {**CFG, "archive": {**CFG["archive"], "file": "data/small.csv"}, "repeats": 100, "ties": 3}
    (root / "config.yml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    (root / "data").mkdir()
    write_archive(root / "data" / "small.csv", make_rows())
    return root, run(root)


def test_run_writes_everything(made):
    root, found = made
    for name in ("reports/test_log.csv", "reports/wording.csv", "reports/summary.json", "assets/wording.png", "assets/winners.png", "assets/twins.png", "docs/index.html"):
        assert (root / name).stat().st_size > 100, name
    with (root / "reports/test_log.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == reports.LOG and rows[0]["message_a"] == CFG["plans"][0]["a"] and rows[0]["what_happened"] == ""
    assert "z" not in json.loads((root / "reports/summary.json").read_text(encoding="utf-8"))["twins"]
    assert len(found["fights"]) == 10


def test_page_holds_the_same_numbers(made):
    root, found = made
    html = (root / "docs/index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r"^const D=(.*);$", html, re.M).group(1))
    assert data["fights"] == found["fights"] and data["spread"] == found["spread"] and data["rules"] == CFG["rules"]
    assert not re.search(r"<(script|link|img)[^>]+(src|href)=", html), "the page must not load anything from elsewhere"


def test_page_data_cannot_end_the_script(tmp_path):
    site.write_page(tmp_path / "i.html", {"x": "</script><b>"})
    assert "</script><b>" not in (tmp_path / "i.html").read_text(encoding="utf-8")


def test_commands(tmp_path):
    shutil.copy(ROOT / "config.yml", tmp_path)

    def kites(*a):
        env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
        return subprocess.run([sys.executable, "-m", "kites", "--root", str(tmp_path), *a], capture_output=True, text=True, encoding="utf-8", env=env)

    with ThreadPoolExecutor(4) as pool:
        ok, fine, bad, none = pool.map(lambda a: kites(*a), [("plan", "--rate", "5"), ("check", "आज 10 सवाल हल करें"), ("check", "Hurry, last chance!"), ("run",)])
    assert ok.returncode == 0 and "15,1" in ok.stdout
    assert fine.returncode == 0
    assert bad.returncode == 1 and "Rush" in bad.stdout and "Shouting" in bad.stdout
    assert none.returncode == 1 and "kites fetch" in none.stdout and "Traceback" not in none.stderr
