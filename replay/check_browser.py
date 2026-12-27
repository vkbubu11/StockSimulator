"""Run with Playwright and its Chromium browser installed."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

html = (Path(__file__).resolve().parents[1] / 'StockSimulator.html')
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    for width in (390, 1440):
        page = browser.new_page(viewport={"width":width,"height":920})
        page.set_default_timeout(6000)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        if os.getenv('REPLAY_INLINE'):
            page.set_content(html.read_text(encoding='utf-8'))
        else:
            page.goto(html.as_uri())
        page.click("text=Szimuláció")
        for period in ('early','main'):
            page.select_option('#period',period)
            for model in ('base','adaptive','fixed30','adaptive30'):
                page.select_option('#strategy',model)
                assert page.evaluate("""() => {
                  for (const i of [0,1,7,100,400,900,nav.length-1]){
                    seek(i)
                    const state=dailyState(rows,marks,nav[i][0],nav[0][0])
                    if(state.holdings.length!==nav[i][3] ||
                       state.events.some(e=>e[0]>nav[i][0]) ||
                       state.holdings.some(h=>!h[3])) return false
                  }
                  return true
                }""")
        page.select_option('#strategy','fixed30')
        assert page.input_value('#until') == '2026-07-23'
        page.select_option('#strategy','base')
        assert page.input_value('#until') == '2026-12-09'
        page.fill('#until','2020-05-01')
        page.select_option('#strategy','adaptive30')
        assert page.input_value('#until') == '2020-05-01'
        page.fill('#from','2016-01-09')
        page.fill('#until','2016-01-24')
        assert page.inner_text('#today')=='2016.01.11'
        assert "áthozott" in page.inner_text('#snapshot')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        for speed in [1,2,5,10]:
            page.click(f'#speeds button[value="{speed}"]')
            page.click('#play')
            page.wait_for_function('pos>left')
            page.click('#play')
            assert page.evaluate('tick===null')
            page.evaluate('seek(left)')
        page.click('#play')
        page.wait_for_function('pos===right && tick===null')
        assert page.inner_text('#today')=='2016.01.22'
        page.click('#previous')
        assert page.inner_text('#today')=='2016.01.21'
        page.fill('#until','2016-01-10')
        assert not page.locator('#player').is_visible()
        assert not errors,errors
        print(width,'OK')
        page.close()
