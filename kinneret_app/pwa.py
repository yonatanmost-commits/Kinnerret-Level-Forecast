"""Make the dashboard installable: home-screen / taskbar icon and install UI.

Streamlit Cloud serves the app inside a same-origin wrapper page whose
<head> hard-codes Streamlit's own icon and manifest. Browsers read
"Add to Home Screen" / "Install app" data from that top page, so the
script here rewrites the top page's manifest, apple-touch-icon and
theme-color links to point at our files in kinneret_app/static/
(served under <app root>/app/static/ via server.enableStaticServing).
Run locally there is no wrapper, so it patches the app page itself.

Public:
  inject_head()     every page, via theme.inject_theme()
  install_prompt()  the "Add to home screen" popover on the home page
"""
from __future__ import annotations

import streamlit as st

from theme import PALETTE

_HEAD_JS = """
<script>
(function () {
  var app = window, top = window;
  try { if (window.top.document) top = window.top; } catch (e) {}
  // On Streamlit Cloud the app lives under /~/+/ ; locally at the root.
  var prefix = (app.location.pathname.match(/^\\/~\\/\\+/) || [""])[0];
  var base = app.location.origin + prefix + "/app/static/";
  top.__knStatic = base;

  // Build the element whole, then swap it in. Chrome's install check only
  // registers a manifest link element inserted with rel="manifest" already
  // set; one mutated into a manifest after insertion is never picked up.
  function tag(doc, sel, name, attrs) {
    var old = doc.head.querySelector(sel);
    if (old && Object.keys(attrs).every(function (k) {
      return old.getAttribute(k) === attrs[k]; })) return;
    var el = doc.createElement(name);
    for (var k in attrs) el.setAttribute(k, attrs[k]);
    if (old) old.replaceWith(el); else doc.head.appendChild(el);
  }
  var docs = [top.document];
  if (app.document !== top.document) docs.push(app.document);
  docs.forEach(function (d) {
    tag(d, 'link[rel="manifest"]', "link", {rel: "manifest", href: base + "manifest.json"});
    tag(d, 'link[rel="apple-touch-icon"]', "link",
        {rel: "apple-touch-icon", href: base + "apple-touch-icon.png"});
    tag(d, 'meta[name="theme-color"]', "meta", {name: "theme-color", content: "%(ink)s"});
    tag(d, 'meta[name="apple-mobile-web-app-title"]', "meta",
        {name: "apple-mobile-web-app-title", content: "Kinneret"});
    tag(d, 'meta[name="apple-mobile-web-app-capable"]', "meta",
        {name: "apple-mobile-web-app-capable", content: "yes"});
    tag(d, 'meta[name="mobile-web-app-capable"]', "meta",
        {name: "mobile-web-app-capable", content: "yes"});
    tag(d, 'meta[name="apple-mobile-web-app-status-bar-style"]', "meta",
        {name: "apple-mobile-web-app-status-bar-style", content: "black-translucent"});
  });

  // Chrome / Edge / Android offer one-click install once the manifest is
  // valid; keep the event so the home-page button can trigger it.
  if (!top.__knInstallHooked) {
    top.__knInstallHooked = true;
    top.addEventListener("beforeinstallprompt", function (e) {
      e.preventDefault(); top.__knInstall = e;
      top.dispatchEvent(new Event("kn-installable"));
    });
    top.addEventListener("appinstalled", function () { top.__knInstall = null; });
  }
})();
</script>
"""


def head_snippet() -> str:
    """The <script> that points the browser at our manifest and icons."""
    return _HEAD_JS % {"ink": PALETTE["ink"]}


def inject_head() -> None:
    st.html(head_snippet(), unsafe_allow_javascript=True)


_BUTTON = """
<div id="kn-install-wrap" style="display:none;margin:0 0 0.6rem;">
  <button id="kn-install" style="font-family:var(--mono, monospace);font-weight:700;
      font-size:0.85rem;letter-spacing:0.04em;color:%(ink)s;background:%(aqua)s;
      border:0;border-radius:999px;padding:0.55rem 1.2rem;cursor:pointer;">
    Install now
  </button>
</div>
<script>
(function () {
  var top = window;
  try { if (window.top.document) top = window.top; } catch (e) {}
  var wrap = document.getElementById("kn-install-wrap");
  var btn = document.getElementById("kn-install");
  function refresh() { wrap.style.display = top.__knInstall ? "block" : "none"; }
  refresh();
  top.addEventListener("kn-installable", refresh);
  btn.addEventListener("click", function () {
    var e = top.__knInstall; if (!e) return;
    e.prompt();
    e.userChoice.finally(function () { top.__knInstall = null; refresh(); });
  });
})();
</script>
"""

_STEPS = """
**iPhone / iPad (Safari)** — tap **Share** ⬆, then **Add to Home Screen**.

**Android (Chrome)** — menu **⋮** → **Add to Home screen** (or **Install app**).

**Windows (Chrome / Edge)** — click the install icon at the right of the
address bar, or menu **⋯** → *Apps* / *Cast, save and share* → **Install**.
Then right-click its taskbar icon → **Pin to taskbar**.
"""


def install_prompt() -> None:
    """Popover with a one-click install (where the browser allows it) and
    per-platform steps for the rest."""
    with st.popover("Add to home screen", icon=":material/install_mobile:"):
        st.html(_BUTTON % {"ink": PALETTE["ink"], "aqua": PALETTE["aqua"]},
                unsafe_allow_javascript=True)
        st.markdown(_STEPS)
