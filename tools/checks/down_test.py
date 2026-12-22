import os as _os
_HERE=_os.path.dirname(_os.path.abspath(__file__))
SITE=_os.path.normpath(_os.path.join(_HERE,'..','..','site'))
OUT=_os.path.join(_HERE,'out'); _os.makedirs(OUT,exist_ok=True)
import asyncio,sys
from playwright.async_api import async_playwright
U='file://'+SITE+'/index.html'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch()
    ctx=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    await pg.goto(U);await pg.wait_for_timeout(1800)
    print('mode',await pg.evaluate("vmode"),'cols',await pg.evaluate("vLayout()"),'cards',await pg.locator('.vc').count(),'rows',await pg.locator('.vr').count(),'H',await pg.evaluate("document.documentElement.scrollHeight"))
    await pg.evaluate("scrollTo(0,document.getElementById('vview').offsetTop)");await pg.wait_for_timeout(300)
    await pg.screenshot(path=OUT+'/d1.png')
    # tap a card mid-page
    await pg.evaluate("scrollTo(0,document.getElementById('vview').offsetTop+5200)");await pg.wait_for_timeout(300)
    c=pg.locator('.vc').nth(120);t=await c.inner_text();await c.evaluate("e=>e.scrollIntoView({block:'center'})");await pg.wait_for_timeout(200);bb=await c.bounding_box();await pg.touchscreen.tap(bb['x']+bb['width']/2,bb['y']+bb['height']/2);await pg.wait_for_timeout(900)
    print('tapped',t.split('\n')[0],'| sheet open',await pg.evaluate("panel.classList.contains('open')"),'title',await pg.locator('#panel h2').first.inner_text())
    await pg.screenshot(path=OUT+'/d2.png')
    # scroll inside sheet
    await pg.evaluate("panel.scrollTop=600");await pg.wait_for_timeout(200);await pg.screenshot(path=OUT+'/d3.png')
    # close
    await pg.click('.grab .sx');await pg.wait_for_timeout(500);print('closed',await pg.evaluate("!panel.classList.contains('open')"),'peek',await pg.locator('#peek').is_visible())
    # thread
    await pg.evaluate("enterThread(THREADS.findIndex(t=>t[0]==='The Silk Roads'),0)");await pg.wait_for_timeout(1600)
    print('thread layout',await pg.evaluate("vLayout()"),'steps',await pg.locator('.vc .stp').count(),'sel',await pg.evaluate("selected"),await pg.locator('#panel h2').first.inner_text())
    await pg.screenshot(path=OUT+'/d4.png')
    await pg.evaluate("stepThread(1)");await pg.wait_for_timeout(1500);print('step2',await pg.locator('#panel h2').first.inner_text(),'y',await pg.evaluate("scrollY"))
    await pg.screenshot(path=OUT+'/d5.png')
    await pg.evaluate("exitThread()");await pg.wait_for_timeout(500)
    # picker
    await pg.evaluate("sheetClose()");await pg.evaluate("scrollTo(0,document.getElementById('vview').offsetTop)");await pg.wait_for_timeout(300)
    await pg.click('.vreg');await pg.wait_for_timeout(400);await pg.screenshot(path=OUT+'/d6.png')
    await pg.click('[data-vall]');await pg.wait_for_timeout(400)
    print('merged',await pg.evaluate("vLayout()"),'cards',await pg.locator('.vc').count())
    await pg.evaluate("scrollTo(0,document.getElementById('vview').offsetTop+20000)");await pg.wait_for_timeout(300);await pg.screenshot(path=OUT+'/d7.png')
    # year
    await pg.evaluate("selectYear(1450)");await pg.wait_for_timeout(800);await pg.screenshot(path=OUT+'/d8.png')
    # hash route
    await pg.goto(U+'#black-death');await pg.wait_for_timeout(1800);print('route',await pg.locator('#panel h2').first.inner_text(),await pg.evaluate("panel.classList.contains('open')"))
    await pg.screenshot(path=OUT+'/d9.png')
    # switch to across
    await pg.evaluate("setLayout('across')");await pg.wait_for_timeout(1200);print('across ev',await pg.locator('#chart .ev').count(),'scroller vis',await pg.locator('#scroller').is_visible())
    await pg.screenshot(path=OUT+'/d10.png')
    print('errors',errs)
    await b.close()
asyncio.run(main())
