"""Checks that every text colour of design E is readable on the background it is drawn on.

Each pair must reach WCAG 2 AA for normal text, a contrast ratio of 4.5:1. The colours come
from the substitutions in common/base.yaml; the pairs are the tile and button states in
tools/lvgl_common.py (STATES) plus the labels the screens draw on the page and on panels.
Exits 1, listing the failures, if any pair falls short.

Run from anywhere: python3 tools/check_contrast.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lvgl_common import STATES  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "common" / "base.yaml"
MINIMUM = 4.5

# Labels drawn straight on the page (c_bg) or on a panel (c_panel): values, captions, titles and
# big numbers in amber, cautions and warnings, the veil text of an unpowered panel.
LABELS = ["c_text", "c_muted", "c_accent", "c_warn", "c_bad"]
GROUNDS = ["c_bg", "c_panel"]

# States drawn as inactive on purpose: WCAG exempts the text of inactive controls (1.4.3).
EXEMPT = {"na": "not installed or no value: deliberately dim"}


def palette():
    colours = {}
    for line in BASE.read_text().splitlines():
        m = re.match(r'\s*(c_\w+):\s*"0x([0-9A-Fa-f]{6})"', line)
        if m:
            colours[m.group(1)] = m.group(2)
    return colours


def luminance(hex_):
    def channel(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def ratio(fg, bg):
    hi, lo = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def pairs():
    out = [(f"{fg} on {bg}", fg, bg) for fg in LABELS for bg in GROUNDS]
    for state, (bg, _, fg) in STATES.items():
        if state not in EXEMPT:
            out.append((f"state {state}: {fg} on {bg}", fg, bg))
    return out


def main():
    colours = palette()
    failed = []
    for name, fg, bg in pairs():
        r = ratio(colours[fg], colours[bg])
        mark = "ok  " if r >= MINIMUM else "FAIL"
        print(f"{mark} {r:5.2f}  {name}")
        if r < MINIMUM:
            failed.append(name)
    for state, why in EXEMPT.items():
        print(f"skip        state {state}: {why}")
    if failed:
        print(f"\n{len(failed)} pair(s) below {MINIMUM}:1", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
