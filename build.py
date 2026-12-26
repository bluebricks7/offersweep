"""Build the bookmarks and the Firefox userscript from src/ into dist/.

    python build.py          write dist/
    python build.py --check  fail if dist/ is out of date
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
MAX_BOOKMARK = 4800  # Chrome on Android cuts off a pasted bookmark at about 5,000 characters

USERSCRIPT = """// ==UserScript==
// @name         OfferSweep
// @namespace    offersweep
// @version      0.4.1
// @description  Adds card offers on your bank's offers page, and carries on after a page reload
// @match        https://*.chase.com/*
// @match        https://*.americanexpress.com/*
// @match        https://*.bankofamerica.com/*
// @match        https://*.citi.com/*
// @match        https://*.wellsfargo.com/*
// @match        https://*.usbank.com/*
// @grant        none
// @noframes
// @run-at       document-idle
// ==/UserScript==

const run = @@RUN@@;

setInterval(() => {
  if (/offer|deal/i.test(location.pathname + location.hash)) {
    if (!window.oS) run();
  } else if (/chase\\.com$/.test(location.hostname) && /#\\/dashboard\\/overview/i.test(location.hash)) {
    // Open Chase offers once a day after login.
    if (Date.now() - (localStorage.offerSweepOpened || 0) < 72e6) return;
    localStorage.offerSweepOpened = Date.now();
    location.hash = "#/dashboard/merchantOffers/offer-hub";
  }
}, 2000);
"""


def one_line(name):
    lines = (ROOT / "src" / name).read_text().split("\n")
    return "".join(line.strip() for line in lines if not line.startswith("//"))


def bookmark(code, name):
    text = "javascript:" + re.sub(r"/\*(ASK|END)\*/", "", code)
    for bad in ("%", "#", "//"):
        assert bad not in text, f"{name}: {bad!r} breaks a javascript: URL"
    assert text.isascii(), f"{name}: use plain ASCII"
    assert len(text) <= MAX_BOOKMARK, f"{name}: {len(text)} characters, the limit is {MAX_BOOKMARK}"
    return text


def userscript(code):
    code = re.sub(r"/\*ASK\*/.*?/\*END\*/", "", code)
    old = "await w(700);if(!on)continue;"
    assert code.count(old) == 1 and code.startswith("void(async()=>{") and code.endswith("})()")
    code = code.replace(old, "await w(700);if(!on||!/offer|deal/i.test(location.pathname+location.hash))continue;")
    return USERSCRIPT.replace("@@RUN@@", code[len("void("):-len(")()")])


def build():
    allchase, addoffers = one_line("allchase.js"), one_line("addoffers.js")
    return {
        "allchase.txt": bookmark(allchase, "allchase"),
        "addoffers.txt": bookmark(addoffers, "addoffers"),
        "offersweep.user.js": userscript(addoffers),
    }


if __name__ == "__main__":
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    for name, text in build().items():
        path = dist / name
        if "--check" in sys.argv:
            assert path.exists() and path.read_text() == text, f"{path} is out of date: run python build.py"
        else:
            path.write_text(text)
        print(f"{name}: {len(text)} characters")
