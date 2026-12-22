import os as _os
_HERE=_os.path.dirname(_os.path.abspath(__file__)); OUT=_os.path.join(_HERE,'out'); _os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); errs=[]
        for w,h in [(1920,1080),(2560,1300)]:
            pg=await b.new_page(viewport={'width':w,'height':h}); pg.on('pageerror',lambda e:errs.append(str(e)))
            await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(2500)
            r=await pg.evaluate("(()=>{const m=document.querySelector('.main').getBoundingClientRect();return [Math.round(m.left),Math.round(innerWidth-m.right),document.documentElement.scrollHeight]})()")
            print(w,'left/right margin, page height',r)
            await pg.screenshot(path=f'{OUT}/wide_{w}.png')
            await pg.close()
        pg=await b.new_page(viewport={'width':1600,'height':900}); pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/references.html#ref-1200'); await pg.wait_for_timeout(2500)
        print('refs',await pg.evaluate("[document.querySelectorAll('#refs li').length,document.getElementById('count').textContent,!!document.querySelector('li:target')]"))
        await pg.screenshot(path=f'{OUT}/refs.png')
        # link from an event panel
        await pg.goto('http://localhost:8765/index.html#rainbow-warrior-sunk'); await pg.wait_for_timeout(2500)
        print('panel links',await pg.evaluate("[...document.querySelectorAll('.panel a.n')].slice(0,2).map(a=>a.getAttribute('href'))"))
        print('errors',errs); await b.close()
asyncio.run(main())
