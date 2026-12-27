"""Actual loopback HTTP server; provider calls are synthetic, simulations executed by Node."""
import os, tempfile, threading, json, base64, urllib.request, urllib.error, subprocess, unittest
from pathlib import Path
from http.server import ThreadingHTTPServer
from unittest.mock import patch
import auto, server
from test_browser import EXAMPLES,state,provider
class HTTPTests(unittest.TestCase):
    def test_full_http(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(auto,'ROOT',Path(tmp)),patch.dict(os.environ,{'HOST':'127.0.0.1','APP_PASSWORD':'test-only','FREE_PLAN_ONLY':'1','TAVILY_API_KEY':'test','GROQ_API_KEY':'test'}),patch.object(auto,'post',side_effect=provider):
            srv=ThreadingHTTPServer(('127.0.0.1',0),server.Handler);threading.Thread(target=srv.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(srv.server_port)
            def req(path,body=None,auth=True):
                headers={'Content-Type':'application/json'}
                if auth:headers['Authorization']='Basic '+base64.b64encode(b'elite:test-only').decode()
                r=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers)
                try:
                    with urllib.request.urlopen(r,timeout=5) as res:return res.status,res.read()
                except urllib.error.HTTPError as e:return e.code,e.read()
            try:
                self.assertEqual(req('/healthz',auth=False)[0],200);self.assertEqual(req('/',auth=False)[0],401);self.assertEqual(req('/auto.py')[0],404);self.assertEqual(req('/')[0],200);self.assertEqual(req('/engine.js')[0],200)
                state['bad']=False
                for sport in EXAMPLES:
                    with self.subTest(sport=sport):
                        state['sport']=sport;auto.CACHE.clear();code,raw=req('/api/research',{'query':sport+' Fictional A vs Fictional B'});self.assertEqual(code,200);d=json.loads(raw);self.assertIsNotNone(d['inputs'],d);self.assertEqual(d['sport'],sport)
                        run=subprocess.run(['node','-e',"const E=require('./engine');const [s,x]=JSON.parse(process.argv[1]);console.log(JSON.stringify(E.run(s,x,100000,42,'a',0)));",json.dumps([sport,d['inputs']])],capture_output=True,text=True,check=True,timeout=15);r=json.loads(run.stdout);self.assertEqual(r['n'],100000);self.assertAlmostEqual(r['aw']+r['bw']+r['tie'],1);print(sport,'HTTP fixture → research → 100,000 actual draws: PASS')
                state['bad']=True;auto.CACHE.clear();code,raw=req('/api/research',{'query':'Fictional A vs Fictional B'});self.assertEqual(json.loads(raw)['fixture_status'],'unresolved')
            finally:state['bad']=False;auto.CACHE.clear();srv.shutdown();srv.server_close()
if __name__=='__main__':unittest.main(verbosity=2)
