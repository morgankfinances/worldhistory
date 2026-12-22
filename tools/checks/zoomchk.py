import os as _os
_HERE=_os.path.dirname(_os.path.abspath(__file__)); OUT=_os.path.join(_HERE,'out'); _os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1920,'height':1080}); errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(2500)
        await pg.evaluate("try{localStorage.removeItem('wt.zoom')}catch(e){}"); await pg.reload(); await pg.wait_for_timeout(2500)
        stat="(()=>{const a=[...document.querySelectorAll('.ev')];return {z:ZM,W,n:a.length,lab:a.filter(x=>!x.classList.contains('m-no')).length,h:document.getElementById('chart').offsetHeight}})()"
        print('z1',await pg.evaluate(stat)); await pg.screenshot(path=f'{OUT}/z1.png')
        await pg.evaluate("scrollToYear(1400,false)"); await pg.wait_for_timeout(900); await pg.screenshot(path=f'{OUT}/z1_1400.png')
        y0=await pg.evaluate("Math.round(Y(scroller.scrollLeft+600))")
        await pg.mouse.move(600+await pg.evaluate("scroller.getBoundingClientRect().left+labelW()"),500)
        await pg.keyboard.down('Control'); await pg.mouse.wheel(0,-300); await pg.keyboard.up('Control'); await pg.wait_for_timeout(900)
        print('wheel in',await pg.evaluate(stat),'anchor year before/after',y0,await pg.evaluate("Math.round(Y(scroller.scrollLeft+600))")); await pg.screenshot(path=f'{OUT}/z_in.png')
        await pg.click('[data-zoom="all"]'); await pg.wait_for_timeout(900)
        print('all',await pg.evaluate(stat),await pg.evaluate("[scroller.scrollWidth,scroller.clientWidth]")); await pg.screenshot(path=f'{OUT}/z_all.png')
        await pg.click('[data-zoom="one"]'); await pg.wait_for_timeout(600)
        # sticky label inside a long bar
        r=await pg.evaluate("(()=>{scrollToYear(1500,false);return new Promise(res=>setTimeout(()=>{const lw=labelW(),L=scroller.getBoundingClientRect().left+lw;const c=[...document.querySelectorAll('.ev.m-in')].filter(b=>{const r=b.getBoundingClientRect();return r.left<L-200&&r.right>L+300});res(c.slice(0,3).map(b=>[b.textContent.trim().slice(0,30),Math.round(b.querySelector('.lbl').getBoundingClientRect().left-L)]))},700))})()")
        print('sticky labels (px right of lane label edge):',r)
        # thread still works
        await pg.evaluate("enterThread(THREADS.findIndex(t=>t[0]==='After Columbus'),0)"); await pg.wait_for_timeout(1500)
        print('thread',await pg.evaluate("[document.querySelectorAll('.ev.inth').length,document.querySelectorAll('.ev.inth.m-no').length,thread.ids.length]")); await pg.screenshot(path=f'{OUT}/z_thread.png')
        print('errors',errs); await b.close()
asyncio.run(main())
