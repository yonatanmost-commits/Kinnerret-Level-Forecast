"""Acceptance: the dashboard can be saved to a phone home screen / taskbar
with the lake-outline icon.

Spec:
  1. Static serving is on, so kinneret_app/static/* is reachable by URL.
  2. A web-app manifest exists with name, standalone display, root scope
     and start_url, and PNG icons at 192 and 512 px (one maskable).
  3. Every icon the manifest names, plus a 180 px apple-touch-icon, exists
     at its stated pixel size.
  4. The icon is the lake: the master SVG uses the same outline path the
     gauge draws.
  5. The head snippet points the page at that manifest and touch icon.
"""
import json
import tomllib
from pathlib import Path

from PIL import Image

import app_utils
import pwa

APP = Path(__file__).resolve().parent.parent / "kinneret_app"
STATIC = APP / "static"


def _manifest():
    return json.loads((STATIC / "manifest.json").read_text(encoding="utf-8"))


def test_static_serving_enabled():
    cfg = tomllib.loads((APP / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert cfg["server"]["enableStaticServing"] is True


def test_manifest_is_installable():
    m = _manifest()
    assert m["name"] and m["short_name"]
    assert m["display"] == "standalone"
    assert m["start_url"] == "/" and m["scope"] == "/"
    sizes = {i["sizes"] for i in m["icons"]}
    assert {"192x192", "512x512"} <= sizes
    assert any("maskable" in i.get("purpose", "") for i in m["icons"])


def test_icon_files_have_stated_sizes():
    for icon in _manifest()["icons"]:
        w, h = map(int, icon["sizes"].split("x"))
        with Image.open(STATIC / icon["src"]) as im:
            assert im.size == (w, h), icon["src"]
    with Image.open(STATIC / "apple-touch-icon.png") as im:
        assert im.size == (180, 180)


def test_icon_is_the_lake_outline():
    svg = (STATIC / "icon.svg").read_text(encoding="utf-8")
    assert app_utils.LAKE_PATH in svg


def test_head_snippet_links_manifest_and_touch_icon():
    html = pwa.head_snippet()
    assert "manifest.json" in html
    assert "apple-touch-icon.png" in html
    for name in ("manifest.json", "apple-touch-icon.png"):
        assert (STATIC / name).exists()


def test_head_script_has_no_markup_inside():
    """Streamlit's st.html silently skipped the whole script when a comment
    inside it contained a literal tag (it read '<link>' as markup)."""
    for html in (pwa.head_snippet(), pwa._BUTTON):
        body = html.split("<script>", 1)[1].rsplit("</script>", 1)[0]
        assert "<" not in body.replace("<=", "").replace(" < ", ""), body
