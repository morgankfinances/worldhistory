import os as _os
_HERE=_os.path.dirname(_os.path.abspath(__file__))
SITE=_os.path.normpath(_os.path.join(_HERE,'..','..','site'))
OUT=_os.path.join(_HERE,'out'); _os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
        errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(1500)
        for name in ['India since independence','Mexico after the revolution','The nuclear Pacific']:
            i=await pg.evaluate("(n)=>THREADS.findIndex(t=>t[0]===n)",name)
            await pg.evaluate("(i)=>{enterThread(i,2)}",i); await pg.wait_for_timeout(1500)
            await pg.screenshot(path=f'{OUT}/{name.replace(" ","_")}.png')
            await pg.evaluate("exitThread()"); await pg.wait_for_timeout(400)
        print(errs, await pg.evaluate("document.documentElement.classList.contains('down')"))
        await b.close()
asyncio.run(main())
