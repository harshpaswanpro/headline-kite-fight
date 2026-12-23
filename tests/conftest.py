"""A small made-up archive in the same format as the real one, with a known amount of noise and a known gap between headlines."""

import csv

import numpy as np
import pytest

from kites import source

HEAD = ["", "created_at", "clickability_test_id", "headline", "eyecatcher_id", "excerpt", "lede", "impressions", "clicks"]
NOISE, SPREAD = 1.4, 0.25
STORIES = ["A Dog Finds A Friend", "Why This Town Turned Off Its Lights", "3 Maps That Explain Rain", "He Built A Boat From Bottles", "Look At This Garden!", "Is This The Quietest Room?"]


def write_archive(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEAD)
        w.writerows([i, *r] for i, r in enumerate(rows))


def make_rows(tests=400, seed=5):
    """Four versions a test: two headlines, each shown twice. Clicks carry extra noise of a known size."""
    r, rows = np.random.default_rng(seed), []
    for t in range(tests):
        day = f"2014-{3 + t // 60:02d}-{1 + (t % 60) // 3:02d} 10:00:00"
        for h in r.choice(len(STORIES), 2, replace=False):
            rate = 0.03 * np.exp(r.normal(0, SPREAD))
            for _ in range(2):
                views = int(r.poisson(4000))
                extra = np.exp(r.normal(0, np.sqrt((NOISE**2 - 1) / (4000 * rate))))
                rows.append([day, f"t{t:04d}", f"{STORIES[h]} {t}", "pic", "x", "y", views, int(r.binomial(views, min(0.9, rate * extra)))])
    return rows


@pytest.fixture(scope="session")
def archive(tmp_path_factory):
    path = tmp_path_factory.mktemp("archive") / "small.csv"
    write_archive(path, make_rows())
    return path


@pytest.fixture(scope="session")
def loaded(archive):
    return source.load(archive, ["2013-06-25", "2014-01-10"], 0.001)
