"""Build the app icon set from the real Kinneret outline.

Writes kinneret_app/static/: icon.svg (master), icon-192.png, icon-512.png,
icon-maskable-512.png, apple-touch-icon.png (180), favicon-32.png and
manifest.json. Re-run after changing the design:

    python kinneret_app/make_icons.py

PNGs are rasterised with headless Chrome/Edge, so no cairo dependency.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app_utils import LAKE_PATH  # noqa: E402
from theme import PALETTE  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"

# The lake spans x 43-149, y 87-256 in the source A4 space. A 240-unit
# square centred on it keeps the whole outline inside the 80 % safe circle
# that Android uses to mask "maskable" icons.
CX, CY, SIDE = 96.0, 171.5, 240.0
X0, Y0 = CX - SIDE / 2, CY - SIDE / 2
WATER_Y = 128.0          # waterline: lake ~75 % full, echoing the gauge
STROKE = 4.2


def icon_svg(rounded: bool) -> str:
    rx = SIDE * 0.22 if rounded else 0
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{X0} {Y0} {SIDE} {SIDE}">
  <defs>
    <linearGradient id="wg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{PALETTE['aqua_bright']}"/>
      <stop offset="100%" stop-color="{PALETTE['aqua_deep']}"/>
    </linearGradient>
    <radialGradient id="bg" cx="50%" cy="42%" r="70%">
      <stop offset="0%" stop-color="{PALETTE['ink_3']}"/>
      <stop offset="100%" stop-color="{PALETTE['ink']}"/>
    </radialGradient>
    <clipPath id="lake"><path d="{LAKE_PATH}"/></clipPath>
  </defs>
  <rect x="{X0}" y="{Y0}" width="{SIDE}" height="{SIDE}" rx="{rx}" fill="url(#bg)"/>
  <path d="{LAKE_PATH}" fill="{PALETTE['ink_2']}"/>
  <rect x="{X0}" y="{WATER_Y}" width="{SIDE}" height="{SIDE}" fill="url(#wg)" clip-path="url(#lake)"/>
  <line x1="{X0}" y1="{WATER_Y}" x2="{X0 + SIDE}" y2="{WATER_Y}" stroke="{PALETTE['aqua_bright']}"
        stroke-width="{STROKE * 0.6}" clip-path="url(#lake)"/>
  <path d="{LAKE_PATH}" fill="none" stroke="{PALETTE['aqua']}" stroke-width="{STROKE}"
        stroke-linejoin="round"/>
</svg>
"""


def _browser() -> str:
    for c in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome") or "", shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
    ):
        if c and Path(c).exists():
            return c
    raise SystemExit("Need Chrome or Edge to rasterise the icons.")


def rasterise(svg: str, size: int, out: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "icon.html"
        page.write_text(
            "<html><body style='margin:0;background:transparent'>"
            f"<img style='display:block;width:{size}px;height:{size}px' "
            f"src='data:image/svg+xml;utf8,{svg.replace('#', '%23')}'></body></html>",
            encoding="utf-8",
        )
        subprocess.run(
            [_browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
             f"--user-data-dir={tmp}/profile", "--default-background-color=00000000",
             f"--window-size={size},{size}", f"--screenshot={out}", page.as_uri()],
            check=True, capture_output=True, timeout=60,
        )


def main() -> None:
    STATIC.mkdir(exist_ok=True)
    rounded, square = icon_svg(rounded=True), icon_svg(rounded=False)
    (STATIC / "icon.svg").write_text(rounded, encoding="utf-8")
    for name, svg, size in (
        ("icon-192.png", rounded, 192),
        ("icon-512.png", rounded, 512),
        ("icon-maskable-512.png", square, 512),
        ("apple-touch-icon.png", square, 180),   # iOS rounds the corners itself
        ("favicon-32.png", rounded, 32),
    ):
        rasterise(svg, size, STATIC / name)
        print("wrote", name)

    manifest = {
        "name": "Kinneret Forecast",
        "short_name": "Kinneret",
        "description": "Sea of Galilee level monitor and 7-day forecast",
        "id": "/",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": PALETTE["ink"],
        "theme_color": PALETTE["ink"],
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png",
             "purpose": "maskable"},
        ],
    }
    (STATIC / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("wrote manifest.json")


if __name__ == "__main__":
    main()
