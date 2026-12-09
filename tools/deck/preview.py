from playwright.sync_api import sync_playwright
import json, re
css=open('/d/project/deck.css').read()
order=json.load(open('/d/project/deck.json'))['order']
head="<link rel=stylesheet href='https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;600;700&display=swap'><style>html,body{margin:0}section{position:relative;width:1920px;height:1080px;box-sizing:border-box;overflow:hidden;page-break-after:always}aside{display:none}*{animation:none!important}@page{size:1920px 1080px;margin:0}"+css+"</style>"
secs=[]; rep={}
with sync_playwright() as p:
    b=p.chromium.launch(args=['--allow-file-access-from-files']); pg=b.new_page(viewport={"width":1920,"height":1080})
    for i,s in enumerate(order,1):
        html=open(f'/d/project/slides/{s}.html').read(); secs.append(html)
        open('/d/_prev.html','w').write(f"<html><head>{head}</head><body>{html}</body></html>"); pg.goto('file:///d/_prev.html'); pg.wait_for_timeout(900)
        rep[s]=pg.evaluate("""()=>{const sec=document.querySelector('section');let worst=0,who='',wide=0,ww='';sec.querySelectorAll('*').forEach(e=>{if(e.closest('aside')||e.classList.contains('pg')||e.classList.contains('src')||e.closest('.clip')||e.closest('.vis')||e.closest('.stack'))return;const b=e.getBoundingClientRect();if(b.width&&b.bottom>worst){worst=b.bottom;who=e.tagName+'.'+e.className}if(b.width&&b.right>wide){wide=b.right;ww=e.tagName+'.'+e.className}});const bad=[...document.images].filter(i=>!i.naturalWidth).map(i=>i.src);return {maxBottom:Math.round(worst),who,maxRight:Math.round(wide),ww,bad}}""")
        pg.screenshot(path=f'/out/slide-{i}-{s}.png')
    open('/d/_prev.html','w').write(f"<html><head>{head}</head><body>{''.join(secs)}</body></html>"); pg.goto('file:///d/_prev.html'); pg.wait_for_timeout(1500)
    pg.pdf(path='/out/Promotion_CV_Skill_deck.pdf',width='1920px',height='1080px',print_background=True)
    b.close()
print(json.dumps(rep,indent=0))
