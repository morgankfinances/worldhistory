import os as _os
_HERE=_os.path.dirname(_os.path.abspath(__file__))
SITE=_os.path.normpath(_os.path.join(_HERE,'..','..','site'))
OUT=_os.path.join(_HERE,'out'); _os.makedirs(OUT,exist_ok=True)
import sys,asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1440,'height':900})
        errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
        await pg.goto('file://'+SITE+'/index.html'); await pg.wait_for_timeout(1200)
        n=await pg.evaluate("THREADS.length"); bad=[]
        for i in range(n):
            r=await pg.evaluate("""(i)=>{noTrip=true;enterThread(i,0);const L=THREADS[i][1].length;let ok=document.querySelectorAll('#panel .steps button').length===L&&document.querySelectorAll('#panel .dot').length===L&&chart.querySelectorAll('.ev.inth').length===L;
              for(let k=1;k<L;k++){stepThread(1);if(thread.at!==k||!document.querySelector('#panel .via'))ok=false}
              return ok&&!!document.querySelector('#panel .via .lk')}""",i)
            if not r: bad.append(i)
        print('threads',n,'bad',bad)
        await pg.evaluate("exitThread()")
        # cross-section, period, search, toggles
        await pg.evaluate("selectYear(1492)"); print('year',await pg.evaluate("document.querySelector('#panel h2').textContent"))
        await pg.evaluate("selectPeriod('easia',3,true)"); print('period',await pg.evaluate("document.querySelector('#panel h2').textContent"))
        await pg.fill('#q','iran'); await pg.wait_for_timeout(200); print('search',await pg.evaluate("[...document.querySelectorAll('#qres button')].slice(0,3).map(b=>b.textContent)"))
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(900); print('thread',await pg.evaluate("thread&&thread.name"))
        await pg.click('#chip-env'); await pg.wait_for_timeout(300); await pg.click('#chip-env'); await pg.click('.tog[data-tog="eur"]'); await pg.wait_for_timeout(200); await pg.click('.tog[data-tog="eur"]')
        await pg.keyboard.press('Escape')
        await pg.evaluate("scrollToYear(1900,false)"); await pg.wait_for_timeout(700)
        print(await pg.evaluate("""()=>({W:W,chartH:chart.offsetHeight,lanes:[...chart.querySelectorAll('.row')].map(r=>r.offsetHeight).join(',')})"""))
        await pg.screenshot(path=OUT+'/n_mod.png')
        print(errs); await b.close()
        # narrow + dark
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':420,'height':900},color_scheme='dark')
        errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto('file://'+SITE+'/index.html'); await pg.wait_for_timeout(1200)
        await pg.evaluate("enterThread(6,2)"); await pg.wait_for_timeout(900)
        await pg.screenshot(path=OUT+'/n_mob.png'); 
        await pg.evaluate("document.getElementById('panel').scrollIntoView()"); await pg.wait_for_timeout(300); await pg.screenshot(path=OUT+'/n_mob2.png')
        print(errs, await pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1")); await b.close()
asyncio.run(main())
