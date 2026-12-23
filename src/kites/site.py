"""Write docs/index.html: one self-contained page, a kite festival over Jaipur where the kites are real headlines."""

import json
from pathlib import Path


def write_page(out: Path, data: dict) -> None:
    template = Path(__file__).with_name("site.html").read_text(encoding="utf-8")
    if template.count("/*DATA*/null") != 1:
        raise ValueError("the page template has no single data slot")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(template.replace("/*DATA*/null", text), encoding="utf-8", newline="\n")
