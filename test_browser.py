"""Optional local browser smoke test. Uses synthetic providers, never real credentials."""
import datetime,json,os,tempfile,threading,base64
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import auto,server
EXAMPLES={'soccer':{'a':1.6,'b':1.6,'shared':.2},'nba':{'poss':100,'a1':.05,'a2':.35,'a3':.13,'a4':.002,'b1':.05,'b2':.35,'b3':.13,'b4':.002},'nfl':{'drives':11,'atd':.23,'afg':.16,'btd':.23,'bfg':.16},'tennis':{'a':.65,'b':.65,'sets':3},'mlb':{'a':4.2,'b':4.2,'ka':3,'kb':3},'mma':{'fa':.12,'fb':.12,'da':.5,'rounds':3},'darts':{'a':.72,'b':.72,'legs':6}}
state={'sport':'soccer','bad':False}
def provider(url,payload,headers,timeout=35):
    sport=state['sport'];x=EXAMPLES[sport];date=datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1);u='https://example.org/synthetic';q='Fictional model input values: '+', '.join(f'{k} = {v}' for k,v in x.items())+'.'
    if 'tavily' in url:
        return {'results':[{'url':host,'title':f'Fictional A vs Fictional B {date.date().isoformat()}','content':f'Scheduled upcoming fixture {date.date().isoformat()} Fictional A vs Fictional B. {q}'} for host in [u,'https://example.net/synthetic']]}
    data={'sport':sport,'event':'Fictional A vs Fictional B','participants':['Fictional A','Fictional B'],'event_time':date.isoformat(),'confirmed':True,'inputs':x,'input_sources':{k:{'url':u,'quote':q,'explanation':'Synthetic only'} for k in x},'scenarios':[],'market_prices':[]}
    if state['bad']:data['event_time']=(date-datetime.timedelta(days=2)).isoformat()
    return {'choices':[{'finish_reason':'stop','message':{'content':'## Synthetic evidence only\nTest example — not a real match.\n```json\n'+json.dumps(data)+'\n```'}}],'usage':{'total_tokens':123}}

def main():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory() as tmp,patch.object(auto,'ROOT',Path(tmp)),patch.dict(os.environ,{'HOST':'127.0.0.1','APP_PASSWORD':'test-only','FREE_PLAN_ONLY':'1','TAVILY_API_KEY':'test','GROQ_API_KEY':'test'}),patch.object(auto,'post',side_effect=provider):
        srv=ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=srv.serve_forever,daemon=True).start();url='http://127.0.0.1:'+str(srv.server_port)
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);ctx=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,http_credentials={'username':'elite','password':'test-only'});page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                assert ctx.request.get(url+'/healthz').json()['ok'];assert ctx.request.get(url+'/auto.py').status==404;assert pw.request.new_context().get(url+'/').status==401
                for sport in EXAMPLES:
                    state['sport']=sport;auto.CACHE.clear();page.goto(url+'/');page.locator(f'[data-sport="{sport}"]').click();page.locator('#query').fill('Fictional A vs Fictional B');page.locator('#go').click();page.wait_for_function("document.querySelector('#go').disabled===false && document.querySelector('#results').hidden===false",timeout=20000)
                    assert '100,000' in page.locator('#metrics').inner_text(),(sport,page.locator('#status').inner_text(),page.locator('#modelStatus').inner_text());assert page.locator('#probBar').is_visible();assert page.locator('#verdict').inner_text().startswith('NO BET');assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth');print(sport,'mobile HTTP + mocked providers + actual 100,000-draw worker: PASS',flush=True)
                    if sport=='soccer' and os.getenv('PREVIEW'):page.screenshot(path=os.getenv('PREVIEW'),full_page=True)
                state['bad']=True;auto.CACHE.clear();page.goto(url+'/');page.locator('#query').fill('Fictional A vs Fictional B');page.locator('#go').click();page.wait_for_function("document.querySelector('#go').disabled===false && document.querySelector('#results').hidden===false",timeout=20000);assert 'blocked' in page.locator('#status').inner_text().lower();assert page.locator('#probBar').is_hidden();assert not errors,errors;print('Invalid event, auth, health, secret-file block, mobile overflow and JS error checks: PASS');browser.close()
        finally:srv.shutdown();srv.server_close()
if __name__=='__main__':main()
