import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':390,'height':844})
        ext=[]
        pg.on('request', lambda r: ext.append(r.url) if not r.url.startswith('http://localhost') else None)
        for page in ['index.html','map.html']:
            await pg.goto('http://localhost:8765/'+page); await pg.wait_for_timeout(2500)
            r=await pg.evaluate("""async()=>{await document.fonts.ready;const L=[];document.fonts.forEach(f=>{if(f.status==='loaded')L.push(f.family+' '+f.weight+' '+f.style)});return [...new Set(L)]}""")
            print(page,sorted(r))
        await pg.goto('http://localhost:8765/index.html'); await pg.wait_for_timeout(2000)
        await pg.screenshot(path='out/font_index.png')
        print('external requests:',[u for u in ext if not u.startswith('data:')][:5])
        await b.close()
asyncio.run(main())
