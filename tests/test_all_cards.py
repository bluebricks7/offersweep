"""allchase on a mock Chase account with six cards. Only requests that reach the "server" here count as added."""
import json
from urllib.parse import parse_qs, urlparse

import pytest

from build import build
from helpers import bar, html, tap, wait_for

BOOKMARK = build()["allchase.txt"]
HOME = "https://secure.chase.com/web/auth/dashboard#/dashboard/overview"
OFFERS = "https://secure.chase.com/web/auth/dashboard#/dashboard/merchantOffers/offer-hub?accountId="
#        id        label                          offers  already added
CARDS = [("111111", "Freedom Unlimited (...1111)", 60, 10), ("222222", "Sapphire Preferred (...2222)", 24, 0),
         ("333333", "Closed card (...3333)", 10, 0), ("444444", "Slate (...4444)", 0, 0),
         ("555555", "Total Checking (...5555)", 8, 8), ("666666", "Ink Cash (...6666)", 15, 2)]
CLOSED = ["333333"]
REFUSED = 13  # in the "refused offers" setup this offer never gets added, and some others fail once

SETUPS = {
    "new picker": dict(picker="new", address="updated"),
    "old picker": dict(picker="old", address="updated"),
    "card not in the address": dict(picker="new", address="missing"),
    "address stuck on the first card": dict(picker="old", address="stuck"),
    "page tries to reload": dict(picker="new", address="updated", reloads=True),
    "error with a try again link": dict(picker="new", address="updated", error=True),
    "refused offers": dict(picker="new", address="updated", refuse=True),
    "current card only marked in its text": dict(picker="new", address="updated", currentCard="text"),
    "current card not marked, second card open": dict(picker="old", address="updated", currentCard="unknown", start="222222"),
    "button with a fixed label": dict(picker="new", address="missing", fixedLabel=True),
    "no picker": dict(picker="none", address="updated"),
    "picker that does nothing": dict(picker="old", address="updated", deadPicker=True),
}


class Bank:
    def __init__(self, page, setup):
        self.page, self.setup = page, setup
        self.added = {id: set(range(added)) for id, _, _, added in CARDS}
        self.tries, self.requests, self.loads, self.error = {}, 0, 0, setup.get("error")
        self.html = html("chase_hub.html", SETUP=json.dumps(setup), CLOSED=json.dumps(CLOSED),
                         CARDS=json.dumps([[id, label] for id, label, _, _ in CARDS]))
        page.route("**/*", self.serve)
        page.goto(OFFERS + setup["start"] if "start" in setup else HOME)

    def serve(self, route):
        url = urlparse(route.request.url)
        query = parse_qs(url.query)
        if url.path.endswith("targeted-offers"):
            card, offer = query["card"][0], int(query["offer"][0])
            self.requests += 1
            self.tries[card, offer] = tries = self.tries.get((card, offer), 0) + 1
            if self.setup.get("refuse") and (offer == REFUSED or offer % 9 == 4 and tries == 1):
                return route.fulfill(status=500, body="{}")
            self.added[card].add(offer)
            return route.fulfill(json={})
        if url.path.endswith("/list"):
            card = query["card"][0]
            if self.error and card == "222222":
                self.error = False
                return route.fulfill(json={"error": True})
            total = next(offers for id, _, offers, _ in CARDS if id == card)
            return route.fulfill(json={"total": total, "added": sorted(self.added[card])})
        self.loads += route.request.resource_type == "document"
        route.fulfill(content_type="text/html", body=self.html)


@pytest.fixture(scope="module")
def banks(phone):
    banks = {name: Bank(phone(), setup) for name, setup in SETUPS.items()}
    pages = [b.page for b in banks.values()]
    pages[0].wait_for_timeout(1500)
    for page in pages:
        tap(page, BOOKMARK)
    wait_for(pages, lambda text: "Done" in text or "report" in text, 240)
    return banks


@pytest.mark.parametrize("name", SETUPS)
def test_all_cards(banks, name):
    bank, setup = banks[name], SETUPS[name]
    text = bar(bank.page)
    first_only = setup["picker"] == "none" or setup.get("deadPicker")
    missing = 0
    for id, _, offers, already in CARDS:
        want = set(range(offers))
        if id in CLOSED or first_only and id != "111111":
            want = set(range(already))
        elif setup.get("refuse"):
            want -= {REFUSED} - set(range(already))
        assert bank.added[id] == want, f"card {id}, bar: {text}"
        missing += len(want) - already
    assert bank.page.evaluate("wrong") == []
    assert bank.loads == 1, "the page reloaded"
    if not setup.get("refuse"):
        assert bank.requests == missing, "an offer was clicked twice"
    if first_only:
        assert text == {"none": "No card picker found"}.get(setup["picker"], "Could not switch cards") + ". 50 added. Tap for report"
    else:
        assert text.startswith(f"Done: 5 cards (1 empty), {missing} new offers added"), text
        assert (", 3 failed" in text) == bool(setup.get("refuse")), text


def test_weekly_run_finds_offers_deep_in_a_long_list(phone):
    page = phone()
    bank = Bank(page, SETUPS["new picker"])
    bank.added = {id: set(range(offers)) for id, _, offers, _ in CARDS}
    bank.added["111111"].discard(58)
    bank.added["666666"] -= {2, 14}
    tap(page, BOOKMARK)
    wait_for([page], lambda text: "Done" in text or "report" in text, 150)
    assert bar(page).startswith("Done: 5 cards (1 empty), 3 new offers added")
    assert bank.requests == 3


def test_stop_reload_and_sign_out(phone):
    page = phone()
    bank = Bank(page, SETUPS["old picker"] | {"start": "111111"})
    page.wait_for_timeout(1500)
    tap(page, BOOKMARK)
    page.wait_for_timeout(4000)
    page.evaluate("location.reload()")
    page.wait_for_timeout(700)
    assert bank.loads == 1, "a reload must be held back while running"
    page.evaluate("document.documentElement.lastChild.click()")
    page.wait_for_timeout(1500)
    assert bar(page).startswith("Stopped. ")
    before = bank.requests
    page.wait_for_timeout(2500)
    assert bank.requests == before, "it kept clicking after being stopped"

    page = phone()
    Bank(page, SETUPS["old picker"] | {"start": "111111"})
    page.wait_for_timeout(1500)
    tap(page, BOOKMARK)
    page.wait_for_timeout(4000)
    page.evaluate("location.href = '/web/auth/logoff'")
    page.wait_for_timeout(1000)
    assert page.url.endswith("/logoff"), "a sign-out must never be held back"


def test_refuses_to_run_elsewhere(phone):
    page, said = phone(), []
    page.route("**/*", lambda route: route.fulfill(content_type="text/html", body="<body>x"))
    page.on("dialog", lambda dialog: (said.append(dialog.message), dialog.accept()))
    page.goto("https://www.chase.com/")
    tap(page, BOOKMARK)
    page.wait_for_timeout(300)
    assert said == ["Log in to Chase and refresh the page, then run this"]
