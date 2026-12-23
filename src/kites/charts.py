"""Three charts for the README."""

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK, SOFT, PINK, TEAL, GREY = "#27184a", "#665c7d", "#c2185b", "#00796b", "#a9a3b8"


def _axes(title: str, note: str, tall: float = 4.4, left: float = 0.06):
    fig, ax = plt.subplots(figsize=(9, tall), dpi=150)
    fig.subplots_adjust(top=1 - 0.88 / tall, bottom=0.6 / tall, left=left, right=0.96)
    fig.text(0.02, 1 - 0.31 / tall, title, fontsize=14, fontweight="bold", color=INK)
    fig.text(0.02, 1 - 0.6 / tall, note, fontsize=10, color=SOFT)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#cfc9da")
    ax.tick_params(colors=SOFT, length=0)
    ax.set_yticks([])
    return fig, ax


def _save(fig, out: Path) -> None:
    fig.savefig(out, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def draw(found: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    hs = found["habits"]
    fig, ax = _axes("Questions and exclamation marks lost clicks", "Clicks for headlines with each habit, against headlines without it for the same story and picture", 5.4, 0.33)
    for i, h in enumerate(reversed(hs)):
        colour = GREY if not h["sure"] else TEAL if h["change"] > 0 else PINK
        whole = math.floor(h["change"] + 0.5)
        ax.plot([h["low"], h["high"]], [i, i], color=colour, linewidth=2.2, solid_capstyle="round")
        ax.plot(h["change"], i, "o", color=colour, markersize=8)
        ax.text(h["high"] + 0.8, i, f"{whole:+d}%" if whole else "0%", va="center", color=INK, fontweight="bold" if h["sure"] else "normal")
    ax.axvline(0, color="#cfc9da", linewidth=1, zorder=0)
    ax.set_yticks(range(len(hs)), [h["name"] for h in reversed(hs)], color=INK)
    ax.set_xticks([-20, -10, 0, 10, 20], ["-20%", "-10%", "same", "+10%", "+20%"])
    ax.set_xlabel("Grey: too close to call", color=SOFT)
    _save(fig, out / "wording.png")

    w, two = found["winners"], found["second_try"]
    fig, ax = _axes("Most of a winner's lead is luck", "How far the best headline was ahead of the average for the same story")
    bars = [("Measured in the test", w["promised"], GREY), ("Likely to be real", w["real"], TEAL)]
    if two["picks"]:
        bars += [(f"{two['sets']} stories run twice:\nfirst run", two["first"], GREY), ("same headline,\nsecond run", two["again"], TEAL)]
    for i, (_, v, colour) in enumerate(bars):
        x = i + (0.5 if i > 1 else 0)
        ax.bar(x, v, color=colour, width=0.66)
        ax.text(x, v + 0.8, f"+{v:.0f}%", ha="center", color=INK, fontweight="bold", fontsize=12)
    ax.set_xticks([i + (0.5 if i > 1 else 0) for i in range(len(bars))], [b[0] for b in bars], color=INK)
    ax.set_ylim(0, max(b[1] for b in bars) * 1.15)
    _save(fig, out / "winners.png")

    t = found["twins"]
    fig, ax = _axes("Identical headlines should tie. They often did not", f"{t['pairs']:,} pairs of versions that looked the same to readers, by how far apart their click rates came out")
    n, edges, patches = ax.hist([max(-6, min(6, z)) for z in t["z"]], bins=[x / 4 for x in range(-24, 25)], color=GREY, rwidth=0.9)
    for patch, a in zip(patches, edges, strict=False):
        if a >= 2 or a < -2:
            patch.set_facecolor(PINK)
    ax.text(3.1, max(n) * 0.5, f"{t['false_alarms']:.0f}% look like a clear win\nor loss. The textbook\nallows 5%.", color=PINK, fontweight="bold")
    ax.set_xticks([-6, -4, -2, 0, 2, 4, 6])
    ax.set_xlabel("Gap in textbook standard errors", color=SOFT)
    _save(fig, out / "twins.png")
