"""kites fetch: download the headline archive. kites run: analyse it. kites plan: size a test. kites check: check a message."""

import argparse
import logging
import sys
from pathlib import Path

import yaml

from . import planner, reports, source
from .copycheck import check

log = logging.getLogger("kites")
NOISE, SPREAD = 1.365, 0.206   # from the archive; "kites run" measures both again


def settings(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    if not 0 < cfg["train_share"] < 1 or not 0 <= cfg["ties"] <= cfg["rounds"] or cfg["clear"] <= 0 or not 0 <= cfg["uneven"] < 1:
        raise ValueError("config.yml: check train_share, rounds, ties, clear and uneven")
    return cfg


def split(gs: list[dict], share: float) -> int:
    """Where the later tests begin. A test is never on both sides."""
    cut = int(len(gs) * share)
    while 0 < cut < len(gs) and gs[cut]["test"] == gs[cut - 1]["test"]:
        cut += 1
    return cut


def study(c, counts: dict, cfg: dict) -> dict:
    from . import findings, rounds

    gs, twins = findings.groups(c), findings.twins(c, cfg["repeats"], cfg["seed"])
    noise = twins["noise"]
    tau = findings.spread(gs, noise, cfg["enough_clicks"])
    cut = split(gs, cfg["train_share"])
    model = findings.WordModel(gs[:cut], cfg["common_words"], cfg["ridge"])
    return {"counts": counts, "twins": twins, "spread": round(tau, 4), "winners": findings.winners(gs, noise, tau, cfg["clear"]), "second_try": findings.second_try(c),
            "habits": findings.habits(gs, cfg["repeats"], cfg["seed"]), "guessing": findings.guessing(gs[cut:], model, noise, cfg["clear"], cfg["repeats"], cfg["seed"]),
            "fights": rounds.draw(gs[cut:], model, noise, cfg["clear"], cfg["rounds"], cfg["ties"], cfg["seed"])}


def run(root: Path) -> dict:
    from . import charts, site  # slow to load, and only needed here

    cfg = settings(root)
    c, counts = source.load(root / cfg["archive"]["file"], cfg["faulty"], cfg["uneven"])
    found = study(c, counts, cfg)
    plans = reports.test_log(cfg["plans"], cfg["rules"], found["twins"]["noise"])
    reports.write(root / "reports", found, plans)
    charts.draw(found, root / "assets")
    site.write_page(root / "docs" / "index.html", {**found, "clear": cfg["clear"], "rules": cfg["rules"], "plans": [{**p, "n": x["people_per_message"]} for p, x in zip(cfg["plans"], plans, strict=True)]})
    w = found["winners"]
    log.info("winners looked %.0f%% better than average but were probably about %.0f%% better; the word model picked right %.0f%% of the time", w["promised"], w["real"], found["guessing"]["right"])
    return found


def main() -> None:
    p = argparse.ArgumentParser(prog="kites", description=__doc__)
    p.add_argument("--root", type=Path, default=Path.cwd(), help="folder with config.yml")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("fetch")
    sub.add_parser("run")
    a = sub.add_parser("plan")
    a.add_argument("--rate", type=float, required=True, help="taps per 100 people today")
    a.add_argument("--lift", type=float, default=20, help="smallest gain worth noticing, in percent")
    a.add_argument("--messages", type=int, default=2, choices=sorted(planner.LARGEST))
    a.add_argument("--noise", type=float, default=NOISE, help="1 = textbook; measure your own by sending one message to two groups")
    sub.add_parser("check").add_argument("message")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    try:
        if a.command == "fetch":
            cfg = settings(a.root)["archive"]
            source.fetch(cfg["url"], cfg["sha256"], a.root / cfg["file"])
            log.info("the archive is ready")
        elif a.command == "run":
            run(a.root)
        elif a.command == "plan":
            n = planner.people_each(a.rate / 100, a.lift / 100, a.noise)
            e = planner.expect(n * a.messages, a.messages, a.rate / 100, SPREAD, a.noise)
            log.info("%s people for each of %d messages. The winner will look %.0f%% better than average; expect about %.0f%%", f"{n:,}", a.messages, e["promised"], e["delivered"])
        else:
            problems = check(a.message, settings(a.root)["rules"])
            for x in problems:
                log.warning("%s (%s): %s", x["name"], ", ".join(x["words"]), x["why"])
            if problems:
                sys.exit(1)
            log.info("no problems found; still check that every fact is true")
    except (OSError, ValueError) as e:
        log.error("%s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
