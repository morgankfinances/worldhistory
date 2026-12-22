import os as _os
_HERE=_os.path.dirname(_os.path.abspath(__file__))
SITE=_os.path.normpath(_os.path.join(_HERE,'..','..','site'))
OUT=_os.path.join(_HERE,'out'); _os.makedirs(OUT,exist_ok=True)
import asyncio,sys
from playwright.async_api import async_playwright
sys.path.insert(0,_HERE)
from shot import fontcss,FS
CSS=fontcss()
LIB={'d3@7.9.0/dist/d3.min.js':'/tmp/mapdeps/node_modules/d3/dist/d3.min.js','topojson-client@3.1.0/dist/topojson-client.min.js':'/tmp/mapdeps/node_modules/topojson-client/dist/topojson-client.min.js'}
async def main(h,w,ht,scheme,name,js=None):
    async with async_playwright() as p:
        b=await p.chromium.launch();pg=await b.new_page(viewport={'width':w,'height':ht},color_scheme=scheme)
        async def route(r):
            u=r.request.url
            if 'fonts.googleapis.com' in u: await r.fulfill(body=CSS,content_type='text/css')
            elif 'fonts.gstatic.com/local/' in u: await r.fulfill(body=open(FS+u.split('/local/')[1],'rb').read(),content_type='font/woff2')
            elif 'cdn.jsdelivr.net' in u:
                k=u.split('/npm/')[1]; await r.fulfill(body=open(LIB[k],'rb').read(),content_type='application/javascript')
            else: await r.continue_()
        await pg.route('**/*',route)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
        await pg.goto('http://localhost:8765/map.html'+h);await pg.wait_for_timeout(2500)
        if js: await pg.evaluate(js);await pg.wait_for_timeout(2200)
        await pg.screenshot(path=f'{OUT}/{name}.png',full_page=True)
        print(name,'errors',errs)
        await b.close()
if __name__=="__main__":
  for a in [('#at-1450',1500,950,'light','z1',None),('#alexandria-and-the-ptolemies',1500,950,'light','z2',"document.querySelector('[data-zoom]').click()"),('#at-1450',1500,950,'dark','z3',"document.getElementById('zin').click()"),('#at-1450',390,844,'light','z4',None)]:
    asyncio.run(main(*a))
