"""Refresh public fight-desk snapshots. Run from the repository root."""
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree
from zoneinfo import ZoneInfo
from lxml import html

root = Path("dist")
now = datetime.now(timezone.utc)
central = ZoneInfo("America/Chicago")
stamp = now.astimezone(central).strftime("%b %d, %Y").upper()
page = (root / "index.html").read_text()
original = page
errors = []

def get(url):
    with urlopen(url, timeout=25) as response:
        return response.read()

def section(key, value):
    global page
    a, b = f"<!--{key}-->", f"<!--/{key}-->"
    if page.count(a) != 1 or page.count(b) != 1:
        raise ValueError("missing section " + key)
    before, tail = page.split(a)
    _, after = tail.split(b)
    page = before + a + value + b + after

def link(url, host):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in (host, "www." + host):
        raise ValueError("unexpected source link")
    return escape(url, quote=True)

def news():
    nodes = ElementTree.fromstring(get("https://www.ufc.com/rss/news")).findall("./channel/item")
    links = {}
    for n in nodes:
        url = link(n.findtext("link"), "ufc.com")
        date = parsedate_to_datetime(n.findtext("pubDate")).astimezone(central)
        if date <= now and url not in links:
            links[url] = f'<a href="{url}">{escape(n.findtext("title"))} · {date:%b %d}</a>'
        if len(links) == 5:
            break
    if not links:
        raise ValueError("empty news feed")
    section("newsfeed", "<h3>Latest from UFC</h3>" + "".join(links.values()))

def scoreboard():
    start, end = now - timedelta(days=45), now + timedelta(days=120)
    url = f"https://site.api.espn.com/apis/site/v2/sports/mma/ufc/scoreboard?dates={start:%Y%m%d}-{end:%Y%m%d}&limit=100"
    events = sorted(json.loads(get(url))["events"], key=lambda e: e["date"])
    upcoming = [e for e in events if e["status"]["type"]["state"] == "pre" and datetime.fromisoformat(e["date"].replace("Z","+00:00")) > now]
    if not upcoming:
        raise ValueError("no upcoming cards confirmed")
    cards = []
    for event in upcoming[:4]:
        date = datetime.fromisoformat(event["date"].replace("Z", "+00:00")).astimezone(central)
        url = link(event["links"][0]["href"], "espn.com")
        venue = (event.get("venues") or [{}])[0].get("fullName", "")
        cards.append(f'<a class="deck-card" href="{url}"><time datetime="{date:%Y-%m-%d}">{date:%b} <b>{date:%d}</b></time><div><strong>{escape(event["name"])}</strong><small>{escape(venue)}</small></div></a>')
    section("schedule", "".join(cards))
    finals = [e for e in events if e["status"]["type"]["completed"]]
    if finals:
        event = finals[-1]
        # Match the verified top two pairings by name, independent of ESPN feed order.
        if f'data-espn-event="{event["id"]}"' in page:
            return
        settings = json.loads(Path("scripts/featured.json").read_text())
        start = datetime.fromisoformat(settings["start"])
        event_time = datetime.fromisoformat(event["date"].replace("Z","+00:00"))
        if abs(event_time - start) > timedelta(hours=12):
            return
        card = json.loads((root / "card.json").read_text())
        rows = []
        for label, pair in zip(("Main event", "Co-main event"), card[:2]):
            names = {normalized(name) for name in pair[:2]}
            for bout in event["competitions"]:
                sides = bout["competitors"]
                if len(sides) != 2 or not bout["status"]["type"]["completed"]:
                    continue
                if {normalized(side["athlete"]["displayName"]) for side in sides} != names:
                    continue
                winners = [side for side in sides if side.get("winner")]
                if len(winners) == 1:
                    winner = winners[0]
                    loser = next(side for side in sides if side != winner)
                    rows.append(f'<li><b>{label}</b><strong>{escape(winner["athlete"]["displayName"])}</strong> def. {escape(loser["athlete"]["displayName"])}</li>')
                break
        if len(rows) != 2:
            raise ValueError("Verify main and co-main results directly with UFC")
        url = link(event["links"][0]["href"], "espn.com")
        section("resultsfeed", f'<div class="sectionhead" data-espn-event="{escape(str(event["id"]))}"><span class="slash"></span><h2>LATEST RESULTS</h2></div><h3>{escape(event["name"])}</h3><ul class="outcomes">' + "".join(rows) + f'</ul><a class="source" href="{url}">Full results at ESPN</a>')

def normalized(name):
    return "".join(c for c in unicodedata.normalize("NFKD", name).lower() if c.isalnum())

def moneylines():
    settings = json.loads(Path("scripts/featured.json").read_text())
    url = settings["url"]
    link(url, "ufc.com")
    card = json.loads((root / "card.json").read_text())
    pairs = {}
    if now < datetime.fromisoformat(settings["start"]):
        doc = html.fromstring(get(url))
        def nodes(parent, cls):
            return parent.xpath('.//*[contains(concat(" ", normalize-space(@class), " "), " ' + cls + ' ")]')
        def collect(names, prices):
            if len(names) != 2 or len(prices) != 2:
                return
            keys = [normalized(" ".join(n.itertext())) for n in names]
            values = ["".join(n.itertext()).strip() for n in prices]
            if all(re.fullmatch(r"[+-]?\d+", v) and abs(int(v)) >= 100 for v in values):
                pairs[frozenset(keys)] = dict(zip(keys, map(int, values)))
        for fight in nodes(doc, "c-listing-fight"):
            collect(nodes(fight, "c-listing-fight__corner-name"), nodes(fight, "c-listing-fight__odds-amount"))
        colors = ["red", "blue"]
        names = [n for c in colors for side in nodes(doc, "field--name-" + c + "-corner")[:1] for n in nodes(side,"field--name-name")[:1]]
        prices = [n for c in colors for n in nodes(doc,"field--name-" + c + "-corner-fight-odds")[:1]]
        collect(names, prices)
        if not pairs:
            raise ValueError("no readable UFC moneylines")
    for row in card:
        names = list(map(normalized,row[:2]))
        prices = pairs.get(frozenset(names), {})
        row[3:5] = [prices.get(n) for n in names]
    file = root / "card.json"
    changed = card != json.loads(file.read_text())
    if changed:
        file.write_text(json.dumps(card, ensure_ascii=False) + "\n")
    return changed

odds_changed = False
for name, refresh in [("news",news),("schedule/results",scoreboard),("odds",moneylines)]:
    try:
        result = refresh()
        if name == "odds":
            odds_changed = bool(result)
    except Exception as exc:
        errors.append(f"{name}: {exc}")
if odds_changed or "<!--oddsstamp-->Pending" in page and not any(e.startswith("odds:") for e in errors):
    section("oddsstamp", now.astimezone(central).strftime("%b %d, %Y · %I:%M %p %Z"))
if original != page or odds_changed:
    section("updated", "LAST UPDATED · " + stamp)
    (root / "index.html").write_text(page)
if errors:
    print("\n".join(errors),file=sys.stderr)
    sys.exit(2)
