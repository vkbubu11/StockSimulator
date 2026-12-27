"""A szimulációs lejátszó független ellenőrzése (#74). Futtatás: python replay/audit_player.py (Playwright és Chromium kell; CHROMIUM_PATH)

A várt állapotot az ügyletnaplóból és a napi zárásokból itt, Pythonban számolja újra, a lap saját függvényei nélkül, és a képernyőn
látható szöveghez hasonlítja. Az idő a böngésző virtuális órájával telik, így a négy sebesség üteme pontosan mérhető."""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright

HTML = Path(__file__).resolve().parents[1] / "StockSimulator.html"
SOURCE = HTML.read_text(encoding="utf-8")
FEE = .001  # per side, as the page states
SPEEDS = (1, 2, 5, 10)
READ = """() => { const rows = t => t ? [...t.querySelectorAll('tbody tr')].map(r => [...r.cells].map(c => c.innerText.trim())) : []
  const box = [...document.querySelectorAll('#snapshot section')]
  return {today: $('today').textContent, counter: $('counter').textContent, cards: [...document.querySelectorAll('#snapshot .num')].map(e => e.innerText),
          held: rows(box[1].querySelector('table')), log: rows(box[2].querySelector('table')), play: $('play').textContent,
          previous: $('previous').disabled, next: $('next').disabled, slider: +$('slider').value} }"""


def embedded(name):
    return json.JSONDecoder().raw_decode(SOURCE.split(f"const {name}=", 1)[1])[0]


DATA, MARKS = embedded("data"), embedded("marks")


def number(text):
    return float(re.sub(r"[\s%+]", "", text).replace("−", "-").replace(",", "."))


def equity_curve(trades, days):
    """Account value per session: cash plus holdings at the day's close, starting from 1."""
    equity, cash, held, opened = [], 1., [], {}
    for t in trades:
        opened.setdefault(t[2], []).append(t)
    for i, day in enumerate(days):
        for t in opened.get(day, ()):
            spent = equity[i - 1] * t[8]
            cash -= spent * (1 + FEE)
            held.append((t, spent))
        for t, spent in [h for h in held if h[0][4] == day]:
            cash += spent * (1 + t[6]) * (1 - FEE)
            held.remove((t, spent))
        equity.append(cash + sum(spent * MARKS[t[0]][day] / t[3] for t, spent in held))
    return equity


def expected(trades, equity, days, start, day):
    base = equity[max(0, days.index(start) - 1)]
    held = sorted((t[0], t[2] < start, t[2], t[3], MARKS[t[0]][day], MARKS[t[0]][day] / t[3] - 1) for t in trades if t[2] <= day < t[4])
    log = [(t[2], t[0], "Vétel", t[3], None) for t in trades if start <= t[2] <= day] + [(t[4], t[0], "Eladás", t[3] * (1 + t[6]), t[6]) for t in trades if start <= t[4] <= day]
    return equity[days.index(day)] / base - 1, held, sorted(log, key=lambda x: (x[0], x[1], x[2]))


def compare(shown, trades, equity, days, start, day, playing=False):
    change, held, log = expected(trades, equity, days, start, day)
    near = lambda text, value, tol=.00501: abs(number(text) - value) <= tol
    dots = lambda s: s.replace("-", ".")
    assert shown["today"] == dots(day), (shown["today"], day)
    assert near(shown["cards"][0], 100 * change), ("return", shown["cards"][0], change)
    assert [int(number(c)) for c in shown["cards"][1:]] == [len(held), sum(x[2] == "Vétel" for x in log), sum(x[2] == "Eladás" for x in log)], "counts"
    rows = sorted(shown["held"])
    assert len(rows) == len(held), "holdings"
    for row, (ticker, carried, entry, price, close, gain) in zip(rows, held):
        assert row[0].split() == [ticker, "áthozott"][:1 + carried] and row[2] == dots(entry), (row, ticker, carried)
        assert near(row[1], 100 * gain) and near(row[3], price) and near(row[4], close), row
    newest = [r[0] for r in shown["log"]]
    assert newest == sorted(newest, reverse=True) and all(d <= dots(day) for d in newest), "log order or a later date"
    assert len(shown["log"]) == (min(25, len(log)) if playing else len(log)), ("log length", len(shown["log"]), len(log))
    wanted = {(dots(d), t, a): (p, g) for d, t, a, p, g in log}
    assert len(wanted) == len(log)
    for d, t, a, price, gain, _ in shown["log"]:
        p, g = wanted.pop((d, t, a))
        assert near(price, p) and (gain == "–" if g is None else near(gain, 100 * g)), (d, t, a, price, gain)


def weekend_before(days, i):
    """A Saturday whose next session is days[i] or later."""
    d = date.fromisoformat(days[i])
    return str(d - timedelta(days=(d.weekday() - 5) % 7))


def audit(job):
    period, model = job
    trades, nav = DATA[period][model]
    days = [n[0] for n in nav]
    equity = equity_curve(trades, days)
    assert max(abs(a - n[1]) for a, n in zip(equity, nav)) < 1e-6, "archived equity"
    done = dict(idő=0, nap=0, lejátszott=0, jövő=0)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = browser.new_page(viewport=dict(width=1280, height=900))
        page.clock.install(time=0)
        page.clock.pause_at(1000)  # from here only run_for moves the time
        errors, requests = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url))
        page.goto(HTML.as_uri())
        page.evaluate("show(3)")
        page.select_option("#period", period)
        page.select_option("#strategy", model)

        def window(a, b):
            page.fill("#from", a)
            page.fill("#until", b)

        def shown():
            return page.evaluate(READ)

        # 1. whole period: a sample of sessions plus every session with a trade opened and closed on the same day
        same = [t for t in trades if t[2] == t[4]]
        assert same
        page.get_by_role("button", name="Teljes időszak").click()  # the range of the previous strategy stays otherwise
        sample = sorted({*range(0, len(days), 97), len(days) - 1, *(days.index(t[2]) for t in same)})
        for i in sample:
            page.evaluate("i => seek(i)", i)
            compare(shown(), trades, equity, days, days[0], days[i])
            done["nap"] += 1

        # a position bought on the first day of the window is not a carried one
        for t in [t for t in trades if t[4] > t[2]][::200]:
            window(t[2], days[-1])
            compare(shown(), trades, equity, days, t[2], t[2])

        # 2. windows: weekend start with carried holdings, around a same-day trade; the end of the period
        carried = [days.index(t[2]) for t in same if sum(x[2] < days[days.index(t[2]) - 3] and x[4] > t[2] for x in trades)]
        middle = carried[len(carried) // 2]
        for k, a, b in ((0, weekend_before(days, middle), days[middle + 6]), (1, days[-9], days[-1])):
            left = next(i for i, d in enumerate(days) if d >= a)
            right = days.index(b)
            if k == 0:
                assert date.fromisoformat(a).weekday() == 5 and any(t[2] < days[left] <= t[4] for t in trades)
            states = {}
            for speed in SPEEDS:
                window(a, b)
                compare(shown(), trades, equity, days, days[left], days[left])
                page.click(f'#speeds button[value="{speed}"]')
                page.click("#play")
                assert shown()["play"].endswith("Szünet")
                for i in range(left + 1, right + 1):
                    page.clock.run_for(1000 // speed - 1)
                    assert shown()["today"] == days[i - 1].replace("-", "."), "too early"
                    page.clock.run_for(1)
                    s = shown()
                    compare(s, trades, equity, days, days[left], days[i], playing=i < right)
                    states.setdefault(days[i], []).append((s["cards"], s["held"], s["log"], s["counter"]))
                    done["lejátszott"] += 1
                    if i == left + 2 < right:  # pause freezes the day; one step back and forth returns the same state
                        page.click("#play")
                        frozen = shown()
                        page.clock.run_for(5000)
                        assert shown() == frozen and frozen["play"].endswith("Lejátszás"), "pause"
                        page.click("#previous")
                        compare(shown(), trades, equity, days, days[left], days[i - 1])
                        page.click("#next")
                        assert shown() == frozen, "step back and forward"
                        page.click("#play")
                end = shown()
                assert end["next"] and end["play"].endswith("Újra") and not end["previous"], "closing day"
                page.clock.run_for(5000)
                assert shown() == end, "runs past the closing day"
            for day, seen in states.items():
                assert len(seen) == len(SPEEDS) and all(s == seen[0] for s in seen), ("speed changes the state", day)

        # 3. nothing after the shown day may influence the screen: rewrite the whole future and render again
        for i in (left, middle, len(days) // 2):
            window(days[0], days[-1])
            page.evaluate("i => seek(i)", i)
            before = page.evaluate("$('snapshot').innerHTML")
            page.evaluate("""day => { const keep = JSON.stringify([rows, nav]); window.undo = () => { const [r, n] = JSON.parse(keep); r.forEach((x, i) => Object.assign(rows[i], x)); n.forEach((x, i) => Object.assign(nav[i], x)) }
              for (const r of rows) { if (r[4] > day) { r[4] = '2099-01-01'; r[5] = 'stop'; r[6] = -.99; r[7] = 9999 } if (r[2] > day) { r[0] = 'JOVO'; r[3] = 1 } }
              for (const n of nav) if (n[0] > day) { n[1] = 99; n[2] = -.99; n[3] = 99 }
              for (const m of Object.values(marks)) for (const d in m) if (d > day) m[d] *= 7
              renderDay() }""", days[i])
            assert page.evaluate("$('snapshot').innerHTML") == before, ("future data on screen", days[i])
            page.evaluate("""day => { undo(); for (const m of Object.values(marks)) for (const d in m) if (d > day) m[d] /= 7 }""", days[i])
            done["jövő"] += 1

        assert not errors, errors
        assert all(u.startswith("file:") for u in requests), requests  # nothing is sent or written
        browser.close()
    return f"{period:5} {model:10} {done['nap']} nap a teljes időszakból, {done['lejátszott']} lejátszott lépés, {done['jövő']} jövőcsere: OK"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    jobs = [(p, m) for p in DATA for m in DATA[p]]
    assert len(jobs) == 8
    with ThreadPoolExecutor(4) as ex:
        for line in ex.map(audit, jobs):
            print(line, flush=True)


if __name__ == "__main__":
    main()
