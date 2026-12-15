"""
Shared code for the data stories: one finding, one chart, one PNG for LinkedIn and X.

The look is the one from the 2026 #30DayMapChallenge maps: Oat card colour, Gabarito, a 46 px headline,
a handwritten note in Shantell Sans, the byline under the dek and a Method / Source footer at the bottom.
Each story folder keeps its own make_chart.py with what is really its own: the data, the claims it checks
and the chart. Everything else lives here.

    import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import common as c
"""

import base64
import html
import math
import os
import shutil
import subprocess
from pathlib import Path

import pandas as pd
import requests
from PIL import ImageFont

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".cache"  # fonts and rendered pages, shared by every story

W = 1080  # canvas width in px; height is 1350 (4:5) or 1080 (square). PNGs are exported at 2x.
X0, X1 = 60, 1020  # content edges
C = dict(
    page="#F5EFE3", card="#DDD3C1", ink="#1F2433", ink2="#4B5060", muted="#4B5060",
    blue="#2E5A93", apricot="#B36F1E", sage="#3A8758", ctx="#A8A196", ctxl="#CFC5B3",
)
BYLINE = "Chart by Josep Ferrer, @iamjosepferrer on LinkedIn and X, databites.tech"
FONT_URLS = {
    "Gabarito.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/gabarito/Gabarito%5Bwght%5D.ttf",
    "ShantellSans.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/shantellsans/ShantellSans%5BBNCE%2CINFM%2CSPAC%2Cwght%5D.ttf",
}
EU = {"BE": "Belgium", "BG": "Bulgaria", "CZ": "Czechia", "DK": "Denmark", "DE": "Germany", "EE": "Estonia",
      "IE": "Ireland", "EL": "Greece", "ES": "Spain", "FR": "France", "HR": "Croatia", "IT": "Italy", "CY": "Cyprus",
      "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg", "HU": "Hungary", "MT": "Malta", "NL": "Netherlands",
      "AT": "Austria", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SI": "Slovenia", "SK": "Slovakia",
      "FI": "Finland", "SE": "Sweden"}


# DATA

def eurostat(dataset, **params):
    """A Eurostat table as a long DataFrame: one column per dimension, plus `value`.

    Pass filters as keyword arguments; a list asks for several values, e.g. unit=["THS_HW", "THS_PER"].
    """
    url = f"https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{dataset}"
    query = [("format", "JSON"), ("lang", "EN")]
    for key, values in params.items():
        query += [(key, v) for v in (values if isinstance(values, list) else [values])]
    print(f"Downloading {dataset} from Eurostat")
    response = requests.get(url, params=query, timeout=180)
    response.raise_for_status()
    data = response.json()
    dims, sizes = data["id"], data["size"]
    labels = [sorted(data["dimension"][d]["category"]["index"], key=data["dimension"][d]["category"]["index"].get)
              for d in dims]
    rows = []
    for flat, value in data["value"].items():
        i, index = int(flat), []
        for size in reversed(sizes):
            index.append(i % size)
            i //= size
        rows.append([labels[k][j] for k, j in enumerate(reversed(index))] + [value])
    frame = pd.DataFrame(rows, columns=dims + ["value"])
    frame["time"] = frame["time"].astype(int)
    return frame.drop(columns=["freq"], errors="ignore")


def snapshot(path, download, refresh=False):
    """Read the committed data snapshot, or rebuild it with `download()` when missing or on --refresh."""
    path = Path(path)
    if refresh or not path.exists():
        download().to_csv(path, index=False)
        print(f"Saved {path.name}")
    return pd.read_csv(path)


def check_claims(checks):
    """checks: {sentence on the chart: bool}. Stops the build if one fails."""
    failed = [claim for claim, passed in checks.items() if not passed]
    print(f"Claims checked: {len(checks) - len(failed)} of {len(checks)} pass")
    if failed:
        raise SystemExit("These claims no longer hold:\n  " + "\n  ".join(failed))


# TYPE

def fetch_fonts():
    folder = CACHE / "fonts"
    folder.mkdir(parents=True, exist_ok=True)
    for name, url in FONT_URLS.items():
        path = folder / name
        if not path.exists():
            print(f"Downloading font {name}")
            response = requests.get(url, timeout=180)
            response.raise_for_status()
            path.write_bytes(response.content)
    return folder


def _font(size, weight=400):
    font = ImageFont.truetype(str(fetch_fonts() / "Gabarito.ttf"), size)
    font.set_variation_by_axes([weight])
    return font


def width(words, size, weight=400):
    return _font(size, weight).getlength(words)


def flush(words, size, weight=400, x=X0):
    """Where to start `words` so the ink of its first letter sits exactly on `x`, whatever the size."""
    big = _font(200, weight)
    return x - big.getbbox(words[0], anchor="ls")[0] * size / 200


def wrap(words, size, room, weight=400):
    line, lines = "", []
    for word in words.split(" "):
        candidate = f"{line} {word}".strip()
        if width(candidate, size, weight) <= room:
            line = candidate
        else:
            lines.append(line)
            line = word
    return lines + [line]


# DRAWING

def _luminance(colour):
    r, g, b = (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    hi, lo = sorted([_luminance(a), _luminance(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def text_shade(colour, minimum=4.5):
    """The same hue, mixed towards ink just enough for text to reach `minimum` contrast on the card.

    Marks keep the token colour; only labels use this, since apricot and sage are too light for text.
    """
    ink = [int(C["ink"][i:i + 2], 16) for i in (1, 3, 5)]
    base = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    for step in range(0, 101):
        t = step / 100
        mixed = "#" + "".join(f"{round(b + (k - b) * t):02X}" for b, k in zip(base, ink))
        if contrast(mixed, C["card"]) >= minimum:
            return mixed
    return C["ink"]


def text(x, y, words, size, weight=400, fill=None, anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill or C["ink"]}" '
            f'text-anchor="{anchor}">{html.escape(str(words))}</text>')


def line(x1, y1, x2, y2, colour, w=1, extra=""):
    return f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{colour}" stroke-width="{w}" {extra}/>'


def dot(x, y, r, fill, ring=2.5):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{C["card"]}" stroke-width="{ring}"/>'


def polyline(points, colour, w=4):
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return (f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="{w}" '
            f'stroke-linejoin="round" stroke-linecap="round"/>')


def band(top_points, bottom_points, colour=None, opacity=0.75):
    """Shade the area between two lines."""
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in list(top_points) + list(bottom_points)[::-1])
    return f'<polygon points="{pts}" fill="{colour or C["ctxl"]}" opacity="{opacity}"/>'


def note(lines, x, y, step=22, anchor="start", size=18):
    """The one handwritten note per chart."""
    spans = "".join(f'<tspan x="{x:.1f}" dy="{step if k else 0}">{html.escape(l)}</tspan>' for k, l in enumerate(lines))
    return (f'<text class="note" x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{C["ink"]}" '
            f'text-anchor="{anchor}">{spans}</text>')


def arrow(start, control, end):
    """A curved arrow from the note to the mark, as on the maps."""
    (sx, sy), (qx, qy), (tx, ty) = start, control, end
    a = math.atan2(ty - qy, tx - qx)
    head = " ".join(f"L{tx + 11 * math.cos(a + math.pi + t):.1f} {ty + 11 * math.sin(a + math.pi + t):.1f} "
                    f"M{tx:.1f} {ty:.1f}" for t in (-0.5, 0.5))
    return (f'<path d="M{sx:.1f} {sy:.1f} Q {qx:.1f} {qy:.1f}, {tx:.1f} {ty:.1f} {head}" fill="none" '
            f'stroke="{C["ink"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')


def header(headline_lines, dek, size=46, dek_size=22, byline=True, byline_size=18):
    """Headline (one entry per line), dek and, unless byline=False, the byline under it. Returns svg and the y below."""
    out, y = [], 80
    for words in headline_lines:
        assert width(words, size, 800) <= X1 - X0, f"Headline line too long: {words}"
        out.append(text(flush(words, size, 800), y, words, size, 800))
        y += round(size * 1.09)
    y += round(dek_size * 1.25) - round(size * 1.09) + 12
    for words in wrap(dek, dek_size, X1 - X0):
        out.append(text(flush(words, dek_size), y, words, dek_size, 400, C["ink2"]))
        y += round(dek_size * 1.28)
    if not byline:
        return out, y - round(dek_size * 1.28) + 18
    y += 6 + byline_size - 18
    out.append(text(flush("C", byline_size, 600), y, BYLINE, byline_size, 600, C["ink2"]))
    return out, y + 18


def footer(items, height, size=17, byline=None):
    """Method / Source notes at the bottom: a bold label, then text wrapped to the content width.

    With `byline`, that text sits bottom right on the last line ("Chart: Josep Ferrer" on social cards).
    Returns svg and the y where the footer's first line starts.
    """
    x, step = round(flush("M", size, 700), 1), round(size * 1.2)
    full = (X1 - X0) - (width(byline, size, 600) + 32 if byline else 0)
    rows = []
    for label, body in items:
        room = full - width(label + " ", size, 700)
        line_, lines = "", []
        for word in body.split(" "):
            candidate = f"{line_} {word}".strip()
            if width(candidate, size) <= room:
                line_ = candidate
            else:
                lines.append(line_)
                line_, room = word, full
        lines.append(line_)
        for k, words in enumerate(lines):
            first = f'<tspan font-weight="700" fill="{C["ink2"]}">{html.escape(label)}</tspan> ' if k == 0 else ""
            rows.append(first + html.escape(words))
    y = height - 38 - step * (len(rows) - 1)
    out = [f'<text x="{x}" y="{y + k * step}" font-size="{size}" fill="{C["muted"]}">{r}</text>' for k, r in enumerate(rows)]
    if byline:
        out.append(text(X1, height - 38, byline, size, 600, C["ink2"], "end"))
    return out, y - size


# OUTPUT

def page(svg, height):
    folder = fetch_fonts()
    fonts = {name: base64.b64encode((folder / f"{name}.ttf").read_bytes()).decode() for name in ("Gabarito", "ShantellSans")}
    css = (f"@font-face{{font-family:Gabarito;src:url(data:font/ttf;base64,{fonts['Gabarito']});font-weight:400 900}}"
           f"@font-face{{font-family:Shantell;src:url(data:font/ttf;base64,{fonts['ShantellSans']});font-weight:300 800}}"
           f"*{{margin:0;padding:0}}body{{background:{C['card']}}}svg{{display:block}}"
           "text{font-family:Gabarito,sans-serif}.note{font-family:Shantell,cursive;font-weight:500}")
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body>'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}">'
            f'<rect width="{W}" height="{height}" fill="{C["card"]}"/>{"".join(svg)}</svg></body></html>')


def find_chrome():
    """Locate an installed Chrome, Chromium or Edge."""
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"):
        if shutil.which(name):
            return shutil.which(name)
    for path in (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ):
        if Path(path).exists():
            return path
    raise SystemExit("Chrome not found. Install it, or set the CHROME variable to its path.")


def screenshot(page_html, out, height, scale=2):
    """Open the page in headless Chrome and save it as a PNG."""
    CACHE.mkdir(parents=True, exist_ok=True)
    page_path = CACHE / f"page-{Path(out).stem}.html"
    page_path.write_text(page_html, encoding="utf-8")
    out = Path(out).resolve()
    command = [
        find_chrome(), "--headless", "--disable-gpu", "--hide-scrollbars",
        f"--window-size={W},{height}", f"--force-device-scale-factor={scale}",
        "--virtual-time-budget=5000", f"--screenshot={out}", page_path.as_uri(),
    ]
    if hasattr(os, "geteuid") and os.geteuid() == 0:  # Chrome refuses to run sandboxed as root
        command.insert(1, "--no-sandbox")
    subprocess.run(command, check=True, capture_output=True)


def cli(description, default_out, run):
    """Shared command line: --out, --scale, --refresh. `run(args)` returns (svg list, height)."""
    import argparse
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--out", default=str(default_out))
    parser.add_argument("--scale", type=float, default=2, help="pixel density; 2 gives 2160 px wide")
    parser.add_argument("--refresh", action="store_true", help="download current figures from Eurostat first")
    args = parser.parse_args()
    svg, height = run(args)
    screenshot(page(svg, height), args.out, height, args.scale)
    print(f"Saved {args.out}")
