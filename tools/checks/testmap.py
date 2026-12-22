import os as _os
_HERE=_os.path.dirname(_os.path.abspath(__file__))
SITE=_os.path.normpath(_os.path.join(_HERE,'..','..','site'))
OUT=_os.path.join(_HERE,'out'); _os.makedirs(OUT,exist_ok=True)
import asyncio,sys
from playwright.async_api import async_playwright
sys.path.insert(0,_HERE)
from shotmap import LIB,CSS,FS
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':1400,'height':900})
    async def route(r):
      u=r.request.url
      if 'fonts.googleapis.com' in u: await r.fulfill(body=CSS,content_type='text/css')
      elif 'fonts.gstatic.com/local/' in u: await r.fulfill(body=open(FS+u.split('/local/')[1],'rb').read(),content_type='font/woff2')
      elif 'cdn.jsdelivr.net' in u: await r.fulfill(body=open(LIB[u.split('/npm/')[1]],'rb').read(),content_type='application/javascript')
      else: await r.continue_()
    await pg.route('**/*',route)
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    await pg.goto('http://localhost:8765/map.html#at-1450');await pg.wait_for_timeout(2000)
    print('markers',await pg.locator('#mks g.mk').count(),'badges',await pg.locator('#rgs g.bd').count())
    bb=await pg.locator('#rgs g.bd').first.bounding_box();print(bb)
    print(await pg.evaluate(f"(()=>{{return document.elementsFromPoint({bb['x']+bb['width']/2},{bb['y']+bb['height']/2}).slice(0,6).map(e=>e.tagName+'.'+e.getAttribute('class')+'#'+e.id).join(' | ')+' :: '+getComputedStyle(document.querySelector('#rgs g.bd .med')).pointerEvents+' '+getComputedStyle(document.querySelector('#rgs g.bd')).visibility}})()"))
    await pg.mouse.click(bb['x']+bb['width']/2,bb['y']+bb['height']/2);await pg.wait_for_timeout(300)
    print('picked',await pg.locator('#float .card h2').inner_text(),'| url',pg.url.split('#')[1])
    await pg.goto('http://localhost:8765/map.html#at-1250-bce');await pg.wait_for_timeout(1500)
    n=await pg.locator('#mks g.mk').count();print('markers at 1250 BCE',n)
    if n: await pg.locator('#mks g.mk').first.click(force=True);await pg.wait_for_timeout(300);print('picked',await pg.locator('#float .card h2').inner_text())
    await pg.click('#keyBtn');await pg.wait_for_timeout(200);print('key open',await pg.locator('#keyp').is_visible(),'float side',await pg.evaluate("document.getElementById('float').className"))
    await pg.hover('#keySyms [data-k].on');await pg.wait_for_timeout(200);print('dimmed',await pg.locator('#map .dim').count())
    await pg.keyboard.press('Escape');print('key closed',await pg.locator('#keyp').is_hidden())
    await pg.click('#listBtn');await pg.wait_for_timeout(600);print('list shown',await pg.locator('#side').is_visible(),'float hidden',await pg.locator('#float').is_hidden())
    await pg.click('#listBtn');await pg.wait_for_timeout(600)
    for _ in range(2): await pg.click('#zin');await pg.wait_for_timeout(800)
    print('k',await pg.evaluate("d3.zoomTransform(document.getElementById('map')).k"),'labels',await pg.locator('#labs text').count())
    await pg.click('#zreset');await pg.wait_for_timeout(900);print('k after reset',await pg.evaluate("d3.zoomTransform(document.getElementById('map')).k"))
    await pg.click('#playBtn');await pg.wait_for_timeout(4000);await pg.click('#playBtn');print('year after play',await pg.locator('#yr').inner_text())
    print('errors',errs);await b.close()
asyncio.run(main())
