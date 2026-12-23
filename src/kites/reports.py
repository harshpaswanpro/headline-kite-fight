"""Write the files a small team would use: the test log, the wording table and the numbers behind the page."""

import csv
import json
from pathlib import Path

from .copycheck import check
from .planner import people_each

LOG = ["status", "goal", "who", "message_a", "message_b", "we_expect", "would_change_our_mind", "people_per_message", "what_happened", "still_unclear", "try_next"]


def table(path: Path, data: list[dict], columns: list[str] | None = None) -> None:
    """The byte-order mark lets Excel show Hindi correctly."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, columns or list(data[0]), lineterminator="\n", restval="")
        w.writeheader()
        w.writerows(data)


def test_log(plans: list[dict], rules: list[dict], noise: float) -> list[dict]:
    """Planned tests, ready to be filled in. A plan whose message breaks the honest-copy rules is refused."""
    out = []
    for p in plans:
        for side in "ab":
            if bad := check(p[side], rules):
                raise ValueError(f"planned message '{p[side]}': {bad[0]['name']}, {bad[0]['why']}")
        out.append({"status": "planned", "goal": p["goal"], "who": p["who"], "message_a": p["a"], "message_b": p["b"], "we_expect": p["expect"], "would_change_our_mind": p["change_mind"],
                    "people_per_message": people_each(p["rate"], p["lift"], noise)})
    return out


def write(out: Path, found: dict, log: list[dict]) -> None:
    table(out / "test_log.csv", log, LOG)
    table(out / "wording.csv", found["habits"])
    slim = {**found, "twins": {k: v for k, v in found["twins"].items() if k != "z"}}
    (out / "summary.json").write_text(json.dumps(slim, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
