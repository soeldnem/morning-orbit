"""Optional browser check of the private page with a stand-in store. Needs playwright: python3 tests/ui_check.py"""
import http.server,threading,functools,os
from playwright.sync_api import sync_playwright as P
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','page')
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=root)); threading.Thread(target=srv.serve_forever,daemon=True).start()
MOCK="""window.__w=[];const docs=[['r1',{text:'Space leads',active:true}],['r2',{text:'Old rule',active:false}]].map(([id,d])=>({id,exists:true,data:()=>d}));
window.claude={use:async n=>n!=='db'?null:{doc:p=>({set:async d=>{window.__w.push([p,d])}}),collection:c=>({where(){return this},onSnapshot(f){f({docs:c==='rules'?docs:[],metadata:{fromCache:false}})}})}}"""
with P() as p:
    b=p.chromium.launch()
    for mock in(1,0):
        g=b.new_page(viewport={'width':390,'height':844},device_scale_factor=2); er=[]; g.on('pageerror',lambda e:er.append(str(e)))
        if mock: g.add_init_script(MOCK)
        g.goto(f'http://127.0.0.1:{srv.server_port}/index.html'); g.wait_for_selector('#list li'); g.wait_for_timeout(500)
        assert g.evaluate('document.documentElement.scrollWidth')<=390
        n=g.locator('#list li').count(); assert n>=6
        g.locator('[id^=v-][id$="--1"]').first.click(); g.locator('[id^=w-]').first.click(); g.fill('#txt','More Mars'); g.click('#send'); g.wait_for_timeout(200)
        if mock:
            assert g.locator('#rules li').count()==1; g.locator('#rules button').click()
            w=g.evaluate('window.__w'); assert [x[0].split('/')[0] for x in w]==['feedback','feedback','notes','rules'] and w[3][1]=={'text':'Space leads','active':False},w
            assert g.input_value('#txt')=='' and g.is_hidden('#store'); g.screenshot(path='work/ui.png',full_page=True)
        else: assert g.is_visible('#store') and g.input_value('#txt')=='More Mars'
        g.locator('.jump').nth(1).click(); g.wait_for_timeout(500); assert ', 0:00' not in g.inner_text('#now'); assert not er,er
    print('ui ok')
