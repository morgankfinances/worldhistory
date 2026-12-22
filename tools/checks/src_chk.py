import os as _os
_HERE=_os.path.dirname(_os.path.abspath(__file__))
SITE=_os.path.normpath(_os.path.join(_HERE,'..','..','site'))
OUT=_os.path.join(_HERE,'out'); _os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1280,'height':900})
        errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/sources.html'); await pg.wait_for_timeout(2500)
        ids=await pg.evaluate("[...document.querySelectorAll('input')].map(i=>[i.id,i.offsetParent!==null,i.placeholder])")
        print(ids)
        t=await pg.evaluate("document.body.innerText.length"); print('text len',t)
        for w in ['Khami','Torrijos','March First','Bonneau']:
            print(w, await pg.evaluate("(w)=>document.documentElement.innerHTML.includes(w)",w))
        print('errors',errs)
        await b.close()
asyncio.run(main())
