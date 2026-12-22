"""Start-here list, lane order, compare mode and the map panel."""
import asyncio, os
from playwright.async_api import async_playwright
os.makedirs('out', exist_ok=True)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1920, 'height': 1080}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(2000)
        await pg.evaluate("localStorage.clear()"); await pg.reload(); await pg.wait_for_timeout(2000)
        print('start-here rows', await pg.evaluate("document.querySelectorAll('.tlist.start button').length"), 'of', await pg.evaluate("START.length"))
        await pg.screenshot(path='out/f_home.png')
        await pg.click('.tlist.start button'); await pg.wait_for_timeout(2500)
        print('thread opened', await pg.evaluate("thread&&thread.name"))
        # lane order
        o0 = await pg.evaluate("[...document.querySelectorAll('.row[data-lane]')].map(r=>r.dataset.lane).join()")
        await pg.evaluate("moveLane('easia',-1);moveLane('easia',-1)")
        o1 = await pg.evaluate("[...document.querySelectorAll('.row[data-lane]')].map(r=>r.dataset.lane).join()")
        print('order changed', o0 != o1, o1, 'reset shown', await pg.evaluate("!document.getElementById('ordReset').hidden"))
        await pg.reload(); await pg.wait_for_timeout(2000)
        print('order kept after reload', o1 == await pg.evaluate("[...document.querySelectorAll('.row[data-lane]')].map(r=>r.dataset.lane).join()"))
        await pg.click('#ordReset'); print('reset', o0 == await pg.evaluate("[...document.querySelectorAll('.row[data-lane]')].map(r=>r.dataset.lane).join()"))
        # compare
        await pg.click('#cmpBtn'); await pg.wait_for_timeout(600)
        print('compare lanes', await pg.evaluate("[...document.querySelectorAll('.row[data-lane]')].map(r=>r.dataset.lane).join()"))
        await pg.select_option('#cmpA', 'andes'); await pg.select_option('#cmpB', 'africa'); await pg.wait_for_timeout(500)
        print('compare lanes', await pg.evaluate("[...document.querySelectorAll('.row[data-lane]')].map(r=>r.dataset.lane).join()"))
        await pg.evaluate("scrollToYear(1400,false)"); await pg.wait_for_timeout(900); await pg.screenshot(path='out/f_cmp.png')
        await pg.evaluate("goTo(byTitle['Tang empire'])"); await pg.wait_for_timeout(2500)
        print('leaving compare restores lanes', await pg.evaluate("document.querySelectorAll('.row[data-lane]').length"), await pg.evaluate("document.getElementById('cmpBtn').getAttribute('aria-pressed')"))
        # map
        await pg.click('#mapTog'); await pg.wait_for_timeout(5000)
        fr = pg.frames[-1]
        print('map frame', fr.url.split('/')[-1], 'ready', await pg.evaluate("mapReady"), 'caption', await fr.evaluate("document.getElementById('ecap').textContent"), '| transform', await fr.evaluate("document.getElementById('zg').getAttribute('transform')"))
        await pg.screenshot(path='out/f_map.png')
        await pg.evaluate("goTo(byTitle['Inca empire'])"); await pg.wait_for_timeout(3500)
        print('map follows:', await fr.evaluate("document.getElementById('ecap').textContent"), '|', await fr.evaluate("document.getElementById('zg').getAttribute('transform')"))
        mk = await fr.query_selector('#mks g.mk:not(.sel)')
        if mk:
            await mk.click(); await pg.wait_for_timeout(3000)
            print('click on map selects in chart', await pg.evaluate("events[selected].title"), '=', await fr.evaluate("document.getElementById('ecap').textContent"))
        await pg.click('#autoBtn'); await pg.wait_for_timeout(6000)
        print('tour: chart', await pg.evaluate("events[selected]&&events[selected].title"), '| map', await fr.evaluate("document.getElementById('ecap').textContent"))
        await pg.screenshot(path='out/f_tour.png')
        await pg.click('#autoBtn'); await pg.click('#mapHide'); await pg.wait_for_timeout(400)
        print('map hidden', await pg.evaluate("!document.querySelector('.main').classList.contains('mapon')"))
        print('errors', errs); await b.close()
asyncio.run(main())
