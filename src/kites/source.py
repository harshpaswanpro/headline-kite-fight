"""Download the headline archive, check it, and leave out tests that cannot be trusted."""

import hashlib
import logging
import math
import urllib.request
from pathlib import Path

import duckdb
import numpy as np

log = logging.getLogger("kites")
COLUMNS = {"created_at", "clickability_test_id", "headline", "eyecatcher_id", "excerpt", "lede", "impressions", "clicks"}


def fingerprint(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(url: str, sha256: str, out: Path) -> None:
    if out.exists() and fingerprint(out) == sha256:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    part = out.with_name(out.name + ".part")
    with urllib.request.urlopen(url, timeout=60) as r, part.open("wb") as f:
        while block := r.read(1 << 20):
            f.write(block)
    if (got := fingerprint(part)) != sha256:
        part.unlink()
        raise ValueError(f"the download does not match the expected file: {got}")
    part.replace(out)


def uneven_chance(views: list[int]) -> float:
    """How often chance alone splits readers this unevenly (chi-square test, Wilson-Hilferty approximation)."""
    v, df = np.array(views, float), len(views) - 1
    if df < 1:
        return 1.0
    x = float(((v - v.mean()) ** 2 / v.mean()).sum())
    z = ((x / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
    return 0.5 * math.erfc(z / math.sqrt(2))


def load(path: Path, faulty: list[str], uneven: float) -> tuple[duckdb.DuckDBPyConnection, dict]:
    """Make the tables in tables.sql and return them with a count of what was left out, and why."""
    if not path.exists():
        raise ValueError("the headline archive is not here yet: run 'kites fetch' first")
    c = duckdb.connect()
    c.execute("create view raw as select * from read_csv('" + path.as_posix().replace("'", "''") + "', header=true, all_varchar=true)")
    if missing := COLUMNS - {r[0] for r in c.execute("describe raw").fetchall()}:
        raise ValueError(f"the archive has no column {', '.join(sorted(missing))}")
    c.execute("create table kept (test varchar)")
    c.execute(Path(__file__).with_name("tables.sql").read_text(encoding="utf-8"))
    for what, rule in {"no headline": "headline is null", "no views": "views is null or views <= 0", "more clicks than views": "clicks > views or clicks < 0"}.items():
        if n := c.execute(f"select count(*) from shown where {rule}").fetchone()[0]:
            raise ValueError(f"the archive has {n} versions with {what}")
    good, split = [], 0
    for test, views in c.execute("select test, list(shown.views) from shown join tests t using (test) where not (t.made::date between ?::date and ?::date) group by test order by test", faulty).fetchall():
        if uneven_chance(views) < uneven:
            split += 1
        else:
            good.append(test)
    c.execute("insert into kept select unnest(?)", [good])
    every, versions, views, clicks = c.execute("select count(distinct test), count(*), sum(views), sum(clicks) from shown").fetchone()
    counts = {"tests": every, "versions": versions, "views": int(views), "clicks": int(clicks), "faulty": every - split - len(good), "uneven": split, "kept": len(good)}
    log.info("%s tests: %s kept, %s from the faulty months, %s split unevenly", *(f"{counts[k]:,}" for k in ("tests", "kept", "faulty", "uneven")))
    return c, counts
