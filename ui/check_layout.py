"""Elrendezési ellenőrzés Playwrighttal: átfedés, levágott vagy elérhetetlen vezérlő, teljes oldalas vízszintes görgetés.

python ui/check_layout.py [--url http://localhost:8501] [--view HTML|/|/p1…] [--shots MAPPA]
--url nélkül csak a különálló StockSimulator.html fut. Hiba esetén a kilépési kód 1. A CHROMIUM_PATH külön böngészőt ad meg.
"""
import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
AUDIT = Path(__file__).with_name("audit.js").read_text(encoding="utf-8")
SIZES = [(320, 568), (375, 667), (390, 844), (430, 932), (568, 320), (667, 375), (844, 390), (932, 430), (768, 1024), (1024, 768), (1440, 900)]
# text-only zoom, as Safari's "aA" menu: every font doubles, the boxes do not
BIG = """on => { const all = [...document.querySelectorAll('body *')].filter(e => !e.closest('svg'))
  if (on) all.map(e => [e, parseFloat(getComputedStyle(e).fontSize)]).forEach(([e, s]) => { e.dataset.fs = e.style.fontSize; e.style.fontSize = 2 * s + 'px' })
  else all.forEach(e => { if ('fs' in e.dataset) { e.style.fontSize = e.dataset.fs; delete e.dataset.fs } }) }"""
RUN = dict(source="StockSimulator · historikus OHLC", strategy="0" * 12, price_basis="split_units", days=[
    dict(day="2020-02-24", cash=6027.0, equity=6027.0, holdings=[], events=[]),
    dict(day="2020-02-25", cash=9.0, equity=1234567.89, holdings=[["AAON", 38.35085, 52.15, False], ["GOOGL", 12345.6789, 1234.56, True]],
         events=[["AAON", "buy", 38.35085, 52.15, 9.0, -2009.0], ["GOOGL", "buy", 12345.6789, 1234.56, 9.0, -2009.0]])])
TABS = ["Áttekintés", "Ügyletek", "Összehasonlítás", "Szimuláció"]


def html_views(page, url):
    page.goto(url)
    for i, tab in enumerate(TABS):
        page.evaluate(f"show({i})")
        yield f"HTML {tab}"
    page.evaluate("show(0);document.querySelectorAll('.num').forEach(e => e.textContent = '−1 234 567,89%')")
    yield "HTML nagy számok"
    page.evaluate("show(3);$('from').value='2016-01-09';$('until').value='2016-01-10';setRange()")
    yield "HTML hibás dátum"
    page.evaluate("show(1);details(0)")
    yield "HTML ügylet ablak"
    page.evaluate("$('dialog').close();help()")
    yield "HTML útmutató ablak"
    page.set_content((ROOT / "replay" / "session.html").read_text(encoding="utf-8").replace("__RUN__", json.dumps(RUN)))
    page.click("#forward")
    small = page.evaluate("[...document.querySelectorAll('button,select,input')].filter(e => e.getBoundingClientRect().height < 44).map(e => e.id)")
    assert not small, f"44 pixelnél kisebb vezérlő: {small}"
    yield "Portfóliópróba lejátszó"


def settle(page):
    page.wait_for_selector("[data-testid=stMainBlockContainer]")
    page.wait_for_function("document.querySelector('[data-testid=stApp]').dataset.testScriptState === 'notRunning'", timeout=240_000)
    page.wait_for_timeout(500)


def app_view(path, *steps):
    def views(page, url):
        page.goto(url + path)
        settle(page)
        yield f"App {path}"
        for label, act in steps:
            act(page)
            page.wait_for_timeout(1500)
            settle(page)
            yield f"App {path} {label}"
    return views


def menu(page):
    """The seven pages must be reachable at every width. On a phone they are behind the menu button."""
    links = page.locator("a[href]").filter(has_text="Napi döntés")
    opener = page.get_by_test_id("stExpandSidebarButton")
    if opener.is_visible():
        opener.click()
        page.wait_for_timeout(400)
        ok = links.last.is_visible() and links.last.bounding_box()["x"] >= 0
        page.get_by_test_id("stSidebarCollapseButton").get_by_role("button").click()
        page.wait_for_timeout(400)
    else:
        ok = links.first.is_visible() if links.count() else False
    return [] if ok else ["Napi döntés"]


def ask(page):
    box = page.get_by_label("Célár", exact=True)
    box.fill("400")
    box.press("Enter")
    settle(page)
    page.get_by_role("button", name="Számítás indítása").click()


APP = {p: app_view(p) for p in ("/", "/p1", "/p4", "/p6")}
APP["detail"] = app_view("/?detail=AAPL&amount=2000&gain=0.1&days=126")
APP["/p2"] = app_view("/p2", ("eredmény", ask))
APP["/p3"] = app_view("/p3", ("keresés", lambda p: p.get_by_role("button", name="Keresés", exact=True).click()))
APP["/p5"] = app_view("/p5")


def check(job):
    key, views, url, shots, scheme = job
    found = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = browser.new_page(viewport=dict(width=1440, height=900), color_scheme=scheme, has_touch=True)
        page.set_default_timeout(60_000)
        page.on("pageerror", lambda e: found.append((key, scheme, 0, "js-error", str(e), "")))
        for view in views(page, url):
            for w, h in SIZES:
                page.set_viewport_size(dict(width=w, height=h))
                page.wait_for_timeout(350)
                if view.startswith("App") and "detail" not in view:
                    found += [(view, f"{w}x{h}", 1, "no-menu", x, "") for x in menu(page)]
                for zoom in (1, 2):
                    frames = [f for f in page.frames if f == page.main_frame or f.url.startswith("about:srcdoc")]
                    if zoom == 2:
                        [f.evaluate(BIG, True) for f in frames]
                        page.wait_for_timeout(150)
                    for f in frames:
                        found += [(view, f"{w}x{h}", zoom, *x) for x in f.evaluate(AUDIT)]
                    if shots and (zoom == 1 or w in (320, 390)):
                        page.evaluate("document.querySelector('[data-testid=stMain]')?.scrollTo(0,0);scrollTo(0,0)")
                        page.screenshot(path=shots / f"{''.join(c if c.isalnum() else '_' for c in view)}_{w}x{h}_{zoom}_{scheme}.png")
                    if zoom == 2:
                        [f.evaluate(BIG, False) for f in frames]
        browser.close()
    return found


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url")
    p.add_argument("--view", default="")
    p.add_argument("--shots", type=Path)
    a = p.parse_args()
    if a.shots:
        a.shots.mkdir(parents=True, exist_ok=True)
    jobs = [("HTML", html_views, (ROOT / "StockSimulator.html").as_uri(), a.shots, s) for s in ("light", "dark")]
    if a.url:
        jobs += [(k, v, a.url.rstrip("/"), a.shots, "light") for k, v in APP.items()] + [("/p2", APP["/p2"], a.url.rstrip("/"), a.shots, "dark")]
    jobs = [j for j in jobs if a.view in ("", j[0])]
    with ThreadPoolExecutor(3) as ex:
        found = [x for result in ex.map(check, jobs) for x in result]
    for x in found:
        print(*x, sep=" | ")
    print(f"{len(jobs)} munkamenet, {len(SIZES)} méret, 100% és 200% szöveg: {len(found)} hiba")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
