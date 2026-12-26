import time
from pathlib import Path

HERE = Path(__file__).parent
CLICK_LINK = """text => { const a = document.createElement('a'); a.href = text;
    document.body.append(a); a.click(); a.remove() }"""


def html(name, **values):
    text = (HERE / name).read_text()
    for key, value in values.items():
        assert f"__{key}__" in text
        text = text.replace(f"__{key}__", str(value))
    return text


def tap(page, bookmark):
    """Run a bookmark the way Chrome does, as a javascript: URL."""
    page.evaluate(CLICK_LINK, bookmark)


def bar(page):
    """What the green bar says."""
    return page.evaluate("""[...document.documentElement.children]
        .filter(e => e.tagName == 'BUTTON').map(e => e.textContent).join(' || ')""")


def wait_for(pages, finished, seconds):
    """Let all pages run side by side until every one is finished."""
    end = time.time() + seconds
    while time.time() < end and not all(finished(bar(p)) for p in pages):
        pages[0].wait_for_timeout(500)
