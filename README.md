# OfferSweep

Adds card-linked offers with one tap, in Chrome on an Android phone. There is no app, extension or computer involved: each script is a bookmark that runs on the bank's own page while you are logged in.

| Bookmark | File to paste | What it adds |
|---|---|---|
| `allchase` | [`dist/allchase.txt`](dist/allchase.txt) | Every offer on every card in Chase's offers picker |
| `addoffers` | [`dist/addoffers.txt`](dist/addoffers.txt) | Every offer on the bank page that is open |

## Which banks work

| Bank | Bookmark | Status |
|---|---|---|
| Chase, all cards | `allchase` | Works on a real account (December 2026) |
| Chase, one card | `addoffers` | Works on a real account (December 2026) |
| Bank of America, Amex, Citi, Wells Fargo, U.S. Bank | `addoffers` | Only tested on mock pages |
| Capital One | none | Not supported |

Capital One is left out on purpose. Its [online offers](https://www.capitalone.com/learn-grow/money-management/capital-one-offers/) only count if you open the store from the offer and buy within 24 hours, so adding them ahead of time does not help.

## Set up

1. In Chrome, bookmark any page.
2. Open **⋮ → Bookmarks** and edit that bookmark.
3. Name it `allchase` and replace the URL with everything in `dist/allchase.txt`. It should end with `on=G=0})()`.
4. For the other banks, do the same with `addoffers` and `dist/addoffers.txt`. It should end with `O('Error')}})()`.

If the end is missing, the paste was cut off. Copy the file again.

## Use

1. Log in to the bank in Chrome and refresh the page once. For `addoffers`, open the bank's offers or deals page too.
2. Type the bookmark's name in the address bar and tap the entry with the star. Pressing Enter runs a web search instead.
3. Keep the screen on until the green bar at the bottom says "Done". Tapping the bar stops the script.

Offers change often, so run it about once a week.

## If something goes wrong

| What you see | What to do |
|---|---|
| Nothing happens | Edit the bookmark and check that the URL still starts with `javascript:` |
| "Tap for report" | Tap the bar and copy the report. It shows where the script stopped |
| "No card picker found" or "Could not switch cards" | Chase changed its card picker. Use `addoffers` on each card until the script is fixed |
| "No offers found" | The bank changed its page, or the offers page is not open |

The report blanks out long numbers. It lists page element names and button labels that repeat, so read it before you share it.

## Firefox

[`dist/offersweep.user.js`](dist/offersweep.user.js) is the `addoffers` script for the Tampermonkey extension in Firefox. It starts by itself on an offers page and carries on after a page reload. It does one card at a time and has only been tested on mock pages.

## Privacy and limits

- The scripts run only in your browser tab. They send nothing anywhere and never see your password.
- They only click the page's own "add offer" buttons. They cannot be used to pay or move money.
- They skip Bank of America's Daily Essentials deals, which [expire 4 hours after you activate them](https://www.moneycrashers.com/card-linked-offers/).
- They stop working when a bank changes its page.
- Banks may not allow automated clicking. Read your bank's terms before you use or share this.

## Change the scripts

The readable versions are in `src/`. After a change, rebuild and test:

```
pip install pytest playwright
playwright install chromium
python build.py
python -m pytest
```

The tests take about 7 minutes. They run the real bookmarks against mock bank pages and never contact a bank.

`build.py` fails if a bookmark is over 4,800 characters, because Chrome on Android cuts off a pasted bookmark at about 5,000.

## Credit

The names used to find Chase's card picker were checked against [jtrobman/chase-offers](https://github.com/jtrobman/chase-offers).
