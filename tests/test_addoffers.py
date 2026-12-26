"""addoffers and the Firefox userscript on mock bank pages."""
from urllib.parse import parse_qs, urlparse

import pytest

from build import build
from helpers import bar, html, tap, wait_for

BUILT = build()
BOOKMARK, USERSCRIPT = BUILT["addoffers.txt"], BUILT["offersweep.user.js"]
OFFERS = "https://secure.chase.com/web/auth/dashboard#/dashboard/merchantOffers/offer-hub?accountId=123456789"
COUNT = 15


def finished(text):
    return "Done" in text or "report" in text


class Chase:
    def __init__(self, page, mode, count=COUNT):
        self.page, self.mode, self.added, self.loads = page, mode, set(), 0
        self.html = html("chase_one_card.html", MODE=mode, COUNT=count)
        page.route("**/*", self.serve)

    def serve(self, route):
        url = urlparse(route.request.url)
        if url.path.endswith("/add"):
            if self.mode == "refuses":
                return route.fulfill(status=500, body="{}")
            self.added.add(int(parse_qs(url.query)["offer"][0]))
            return route.fulfill(json={})
        if url.path.endswith("/list"):
            return route.fulfill(json=sorted(self.added))
        self.loads += route.request.resource_type == "document"
        route.fulfill(content_type="text/html", body="Signed out" if "logoff" in url.path else self.html)


ADDS_ALL = ["updates in place", "reloads", "goes to another page", "reloads on the details page", "reloads on the way back",
            "opens a page in place", "view changes by itself", "view changes without a back button",
            "adds on the details page", "ignores clicks while busy"]


@pytest.fixture(scope="module")
def chase(phone):
    runs = {mode: Chase(phone(), mode) for mode in ADDS_ALL + ["refuses", "signs out"]}
    pages = [run.page for run in runs.values()]
    for page in pages:
        page.goto(OFFERS)
    pages[0].wait_for_timeout(1500)
    for page in pages:
        tap(page, BOOKMARK)
    wait_for([run.page for mode, run in runs.items() if mode != "signs out"], finished, 150)
    return runs


@pytest.mark.parametrize("mode", ADDS_ALL)
def test_chase_one_card(chase, mode):
    run = chase[mode]
    assert run.added == set(range(COUNT)), bar(run.page)
    assert bar(run.page).startswith("Done: ")
    assert run.loads == 1, "the page reloaded"


def test_says_so_when_the_bank_refuses(chase, phone):
    assert bar(chase["refuses"].page) == "Some offers did not add. Tap for report"
    page = phone()  # on a long list it gives up instead of clicking through all of it
    Chase(page, "refuses", count=60)
    page.goto(OFFERS)
    page.wait_for_timeout(1500)
    tap(page, BOOKMARK)
    wait_for([page], finished, 90)
    assert bar(page) == "Clicks not adding offers. Tap for report"


def test_sign_out_is_never_held_back(chase):
    assert chase["signs out"].page.url.endswith("/logoff")


def test_forced_reload_shows_a_report_and_uses_bigger_batches(phone):
    page, reports = phone(), []
    page.on("dialog", lambda dialog: (reports.append(dialog.default_value), dialog.accept()))
    run = Chase(page, "updates in place", count=30)
    page.goto(OFFERS)
    page.wait_for_timeout(1500)
    tap(page, BOOKMARK)
    while not run.added:
        page.wait_for_timeout(100)
    page.reload()  # started by the browser, so a page script cannot stop it
    page.wait_for_timeout(1500)
    before = len(run.added)
    tap(page, BOOKMARK)
    page.wait_for_timeout(3500)
    assert len(reports) == 1 and "reload" in reports[0]
    assert "123456789" not in reports[0], "long numbers must be blanked out"
    assert len(run.added) - before >= 20
    wait_for([page], finished, 40)
    assert run.added == set(range(30))


def test_userscript_starts_itself_and_survives_reloads(phone):
    page = phone()
    run = Chase(page, "updates in place")
    page.add_init_script("addEventListener('load', () => {" + USERSCRIPT + "})")
    page.goto("https://secure.chase.com/web/auth/dashboard#/dashboard/overview")
    for _ in range(600):
        page.wait_for_timeout(100)
        if len(run.added) == COUNT:
            break
        if len(run.added) >= 5 * run.loads:
            page.reload()
    assert run.added == set(range(COUNT))
    assert run.loads >= 2


BANKS = {
    "Amex": "https://global.americanexpress.com/offers/eligible",
    "BofA": "https://secure.bankofamerica.com/customer-service/deals/",
    "Citi": "https://online.citi.com/US/ag/products-offers/merchantoffers",
    "Wells Fargo": "https://web.secure.wellsfargo.com/deals/",
    "U.S. Bank": "https://onlinebanking.usbank.com/digital/deals",
}


@pytest.fixture(scope="module")
def banks(phone):
    pages = {}
    for name, url in BANKS.items():
        page = pages[name] = phone()
        page.route("**/*", lambda route: route.fulfill(content_type="text/html", body=html("other_banks.html")))
        page.goto(url)
        tap(page, BOOKMARK)
    wait_for(list(pages.values()), finished, 90)
    return pages


@pytest.mark.parametrize("name", BANKS)
def test_other_banks(banks, name):
    page = banks[name]
    assert page.evaluate("added") == 6, bar(page)
    assert page.evaluate("wrong") == []


def test_capital_one_is_left_alone(phone):
    page, said = phone(), []
    page.on("dialog", lambda dialog: (said.append(dialog.message), dialog.accept()))
    page.route("**/*", lambda route: route.fulfill(content_type="text/html", body=html("other_banks.html")))
    page.goto("https://capitaloneoffers.com/feed")
    tap(page, BOOKMARK)
    page.wait_for_timeout(500)
    assert said == ["Open your bank offers page first"]
    assert page.evaluate("added + wrong.length") == 0


def test_built_files_are_up_to_date():
    from build import ROOT
    for name, text in BUILT.items():
        assert (ROOT / "dist" / name).read_text() == text, "run python build.py"
