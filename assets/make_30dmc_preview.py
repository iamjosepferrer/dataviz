"""Build the #30DayMapChallenge 2026 summary card for the dataviz README and for posts.

Usage:
    python assets/make_30dmc_preview.py path/to/30daymapchallenge [out.png]

Reads the headline map of every day from the challenge repo's 2026/README.md, in order,
and lays the 29 maps out as thumbnails on one 1080 x 1350 card (2160 x 2700 px), in the
same style as the maps. Each thumbnail carries its day number, and the 30th square is
left for this look back. The card is drawn with the challenge repo's own style module,
so the fonts and colours match the maps.
"""
import base64
import io
import re
import sys
from pathlib import Path

from PIL import Image

repo = Path(sys.argv[1]).expanduser().resolve() / "2026"
out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent / "30daymapchallenge-2026.png"
sys.path.insert(0, str(repo / "common"))
from style import C, H, W, byline, flush, page, save_png, text  # noqa: E402

ACCENT = "#E0603F"
REPO_URL = "github.com/iamjosepferrer/30daymapchallenge"

# 1. The maps, in README order: the first image of each Day section
readme = (repo / "README.md").read_text(encoding="utf-8")
maps = []
for section in re.split(r"^## (?=Day \d+:)", readme, flags=re.M)[1:]:
    day = int(re.match(r"Day (\d+):", section).group(1))
    image = re.search(r"!\[[^\]]*\]\(([^)]+\.png)\)", section)
    if image:
        maps.append((day, repo / image.group(1)))
days = [d for d, _ in maps]
assert days == list(range(1, 30)), f"expected Days 1 to 29 in the README, found {days}"
for _, path in maps:
    assert Image.open(path).size == (2 * W, 2 * H), f"{path} is not a 1080 x 1350 card at 2x"

# 2. Thumbnails: a 6 x 5 grid, the 30th square for this card
COLS, GAP, X0, TOP = 6, 10, 60, 226
TW = (W - 2 * X0 - (COLS - 1) * GAP) / COLS
TH = TW * H / W


def thumbnail(path):
    image = Image.open(path).convert("RGB").resize((round(2 * TW), round(2 * TH)), Image.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=90)
    return base64.b64encode(buffer.getvalue()).decode()


svg = []
for k in range(30):
    x, y = X0 + (k % COLS) * (TW + GAP), TOP + (k // COLS) * (TH + GAP)
    if k < len(maps):
        day, path = maps[k]
        svg.append(f'<image x="{x:.1f}" y="{y:.1f}" width="{TW:.1f}" height="{TH:.1f}" href="data:image/jpeg;base64,{thumbnail(path)}"/>')
        svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{TW:.1f}" height="{TH:.1f}" fill="none" stroke="{C["ctx"]}" stroke-width="1"/>')
        # Day number in the bottom right corner, over the map's footer
        bx, by = x + TW - 16, y + TH - 16
        svg.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="13" fill="{C["ink"]}"/>')
        svg.append(text(bx, by + 4.6, str(day), 13, 700, "#FFFFFF", "middle"))
    else:  # the 30th square: this look back
        svg.append(f'<rect x="{x + 1:.1f}" y="{y + 1:.1f}" width="{TW - 2:.1f}" height="{TH - 2:.1f}" fill="none" '
                   f'stroke="{ACCENT}" stroke-width="2" stroke-dasharray="6 5"/>')
        for i, words in enumerate(["Day 30:", "all of", "them"]):
            svg.append(f'<text class="note" x="{x + TW / 2:.1f}" y="{y + TH / 2 - 18 + i * 26:.1f}" text-anchor="middle" '
                       f'font-size="22" fill="{ACCENT}">{words}</text>')

# 3. Title, dek, byline and the repo link
head = [
    (92, "29 maps of Europe, one a day", 46, 800, C["ink"]),
    (138, "Every map from my #30DayMapChallenge 2026, each built around", 22, 400, C["ink2"]),
    (166, "one finding: from cities on Day 1 to land cover on Day 29.", 22, 400, C["ink2"]),
]
svg += [text(flush(words, size, weight), y, words, size, weight, colour) for y, words, size, weight, colour in head]
svg.append(byline(200, "30DayMapChallenge 2026"))
bottom = TOP + 5 * TH + 4 * GAP
link = f"Code, data and method for every map: {REPO_URL}"
svg.append(text(flush(link, 20, 600), bottom + 52, link, 20, 600, C["ink"]))

save_png(page("".join(svg)), out)
