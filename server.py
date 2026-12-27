"""Private, dependency-free local server. Do not expose publicly without auth/TLS."""
import os, json, re, time, threading, urllib.request, urllib.parse, urllib.error, hmac, base64
from auto import research
from datetime import datetime, timezone
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
ROOT=Path(__file__).resolve().parent
CACHE={}; LOCK=threading.Lock()
def fetch(provider,path,query,ttl):
    if os.getenv('FREE_PLAN_ONLY')!='1':raise ValueError('Free-plan confirmation required.')
    key=os.getenv('ODDS_API_KEY' if provider=='odds' else 'APISPORTS_KEY','')
    if not key: raise ValueError('No API key configured. See README.')
    cachekey=(provider,path,tuple(sorted(query.items())))
    with LOCK:
        if cachekey in CACHE and time.monotonic()-CACHE[cachekey][0]<ttl:return CACHE[cachekey][1]
        host='https://api.the-odds-api.com' if provider=='odds' else 'https://v3.football.api-sports.io'
        headers={'Accept':'application/json'}
        params=dict(query)
        if provider=='odds':params['apiKey']=key
        else:headers['x-apisports-key']=key
        req=urllib.request.Request(host+path+'?'+urllib.parse.urlencode(params),headers=headers)
        try:
            with urllib.request.urlopen(req,timeout=20) as r:
                raw=json.loads(r.read(15_000_000)); quota={k:v for k,v in r.headers.items() if k.lower().startswith(('x-requests','x-ratelimit'))}
        except urllib.error.HTTPError as e:raise ValueError(f'Provider returned HTTP {e.code}; check key, quota and access.') from None
        except Exception:raise ValueError('Provider network or response error.') from None
        if isinstance(raw,dict) and raw.get('errors'):raise ValueError('Provider reported an error; check account, date or quota.')
        data=raw if provider=='odds' else raw.get('response',[])
        result={'data':data,'retrieved':datetime.now(timezone.utc).isoformat(),'quota':quota,'provider':provider}
        CACHE[cachekey]=(time.monotonic(),result);return result
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT),**kw)
    def log_message(self,fmt,*args):pass
    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cache-Control','no-store')
        super().end_headers()
    def reply(self,obj,code=200):
        raw=json.dumps(obj).encode();self.send_response(code);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def authorized(self):
        password=os.getenv('APP_PASSWORD','')
        if not password:return os.getenv('HOST','127.0.0.1') in ('127.0.0.1','localhost','::1')
        expected='Basic '+base64.b64encode(('elite:'+password).encode()).decode()
        if hmac.compare_digest(self.headers.get('Authorization',''),expected):return True
        return False
    def challenge(self):
        self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Elite private"');self.send_header('Cache-Control','no-store');self.end_headers()
    def do_POST(self):
        if not self.authorized():return self.challenge()
        if self.path!='/api/research':return self.reply({'error':'Unknown endpoint'},404)
        if self.headers.get('Sec-Fetch-Site') not in (None,'same-origin','none'):return self.reply({'error':'Cross-origin request blocked'},403)
        if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.reply({'error':'Expected JSON'},415)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=4096:raise ValueError('Invalid body size')
            data=json.loads(self.rfile.read(n));return self.reply(research(data.get('query')))
        except (ValueError,AttributeError) as e:return self.reply({'error':str(e)},400)
    def do_HEAD(self):
        if urllib.parse.urlsplit(self.path).path=='/healthz':
            self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();return
        if not self.authorized():return self.challenge()
        # Do not expose unlisted files through the base handler's HEAD method.
        self.send_error(405)
    def do_GET(self):
        if urllib.parse.urlsplit(self.path).path=='/healthz':return self.reply({'ok':True,'version':'0.5-specialist'})
        if not self.authorized():return self.challenge()
        u=urllib.parse.urlsplit(self.path);p=u.path;q=urllib.parse.parse_qs(u.query)
        if not p.startswith('/api/'):
            if p=='/':self.path='/auto.html';p='/auto.html'
            if p not in ('/auto.html','/auto-ui.js','/index.html','/app.js','/engine.js','/worker.js','/manifest.json','/sw.js','/icon.svg'):self.send_error(404);return
            self.path=p;return super().do_GET()
        try:
            if p=='/api/status':return self.reply({'odds':bool(os.getenv('ODDS_API_KEY')),'football':bool(os.getenv('APISPORTS_KEY')),'ai':bool(os.getenv('GROQ_API_KEY')),'search':bool(os.getenv('TAVILY_API_KEY')),'free':os.getenv('FREE_PLAN_ONLY')=='1'})
            if p=='/api/sports':return self.reply(fetch('odds','/v4/sports/',{},3600))
            if p=='/api/odds':
                sport=q.get('sport',[''])[0]
                if not re.fullmatch(r'[a-z0-9_]{1,100}',sport):raise ValueError('Invalid sport')
                return self.reply(fetch('odds',f'/v4/sports/{sport}/odds/',{'regions':'eu','markets':'h2h','oddsFormat':'decimal'},300))
            if p=='/api/football':
                date=q.get('date',[''])[0];datetime.strptime(date,'%Y-%m-%d')
                return self.reply(fetch('football','/fixtures',{'date':date},600))
            return self.reply({'error':'Unknown endpoint'},404)
        except ValueError as e:return self.reply({'error':str(e)},400)
if __name__=='__main__':
    host=os.getenv('HOST','127.0.0.1');
    if host not in ('127.0.0.1','localhost','::1') and not os.getenv('APP_PASSWORD'):raise SystemExit('Set APP_PASSWORD before binding externally. HTTPS proxy required.')
    port=int(os.getenv('PORT','8000'));print(f'Elite Intelligence: http://{host}:{port} (private local server)');ThreadingHTTPServer((host,port),Handler).serve_forever()
