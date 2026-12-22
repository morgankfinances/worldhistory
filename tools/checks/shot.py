import os as _os
_HERE=_os.path.dirname(_os.path.abspath(__file__))
SITE=_os.path.normpath(_os.path.join(_HERE,'..','..','site'))
OUT=_os.path.join(_HERE,'out'); _os.makedirs(OUT,exist_ok=True)
import asyncio,sys,re,os
from playwright.async_api import async_playwright
FS='/tmp/fnt/node_modules/@fontsource/'
def fontcss():
    out=[]
    for fam,ws in [('eb-garamond',['400','400-italic','500','600']),('cormorant-garamond',['500','600','700','500-italic']),('cormorant-sc',['500','600','700'])]:
        for w in ws:
            c=open(FS+fam+'/'+w+'.css').read()
            c=c.replace('url(./files/','url(https://fonts.gstatic.com/local/'+fam+'/files/')
            out.append(c)
    return '\n'.join(out)
CSS=fontcss()
async def main(url,shots,w=1500,h=950,scheme='light'):
    async with async_playwright() as p:
        b=await p.chromium.launch()
        pg=await b.new_page(viewport={'width':w,'height':h},color_scheme=scheme)
        async def route(r):
            u=r.request.url
            if 'fonts.googleapis.com' in u: await r.fulfill(body=CSS,content_type='text/css')
            elif 'fonts.gstatic.com/local/' in u:
                path=FS+u.split('/local/')[1]; await r.fulfill(body=open(path,'rb').read(),content_type='font/woff2')
            else: await r.continue_()
        await pg.route('**/*',route)
        errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(url);await pg.wait_for_timeout(1500)
        for name,js in shots:
            if js: await pg.evaluate(js); await pg.wait_for_timeout(1300)
            await pg.screenshot(path=f'{OUT}/{name}.png')
        print('errors',errs)
        await b.close()
url="file://"+SITE+"/index.html"
if __name__=="__main__":
    mode=sys.argv[1] if len(sys.argv)>1 else "a"
    if mode=='a':
        shots=[('home',None),('mid',"scroller.scrollLeft=X(-500)-50"),('late',"scroller.scrollLeft=X(1700)-50"),('sel',"select(byTitle['Black Death'],true)")]
        asyncio.run(main(url,shots))
    elif mode=='dark':
        asyncio.run(main(url,[('dark',"scroller.scrollLeft=X(1000)-50")],scheme='dark'))
    elif mode=='mob':
        asyncio.run(main(url,[('mob',None)],w=420,h=900))
    