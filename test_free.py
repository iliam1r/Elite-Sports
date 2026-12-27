"""Offline integration tests with explicitly fictional provider fixtures."""
import datetime, json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import auto

class FreePipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.addCleanup(auto.CACHE.clear)
        self.enterContext(patch.object(auto,'ROOT',Path(self.tmp.name)))
        self.enterContext(patch.dict(os.environ,{'FREE_PLAN_ONLY':'1','TAVILY_API_KEY':'test','GROQ_API_KEY':'test'},clear=True))
    def provider(self,url,payload,headers,timeout=35):
        if url=='https://api.tavily.com/search':
            self.assertEqual(payload['search_depth'],'basic');self.assertFalse(payload['auto_parameters'])
            day=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).date().isoformat()
            return {'results':[{'url':u,'title':'Fictional A vs Fictional B '+day,'content':'Scheduled fixture '+day+' Fictional A vs Fictional B. Synthetic expected goals A 1.5 and B 1.4; shared component 0.2.'} for u in ('https://example.org/fiction','https://example.net/fiction')]}
        self.assertEqual(url,'https://api.groq.com/openai/v1/chat/completions');self.assertNotIn('tools',payload)
        data={'sport':'soccer','event':'Fictional A vs Fictional B','participants':['Fictional A','Fictional B'],'event_time':(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=1)).isoformat(),'confirmed':True,'inputs':{'a':1.5,'b':1.4,'shared':.2},'input_sources':{k:{'url':'https://example.org/fiction','quote':'Synthetic expected goals A 1.5 and B 1.4; shared component 0.2.','explanation':'Synthetic test'} for k in ('a','b','shared')},'scenarios':[],'market_prices':[]}
        return {'choices':[{'finish_reason':'stop','message':{'content':'Synthetic report only\n```json\n'+json.dumps(data)+'\n```'}}],'usage':{'total_tokens':123}}
    def test_end_to_end_and_cache(self):
        with patch.object(auto,'post',side_effect=self.provider) as p:
            result=auto.research('Fictional A vs B');self.assertEqual(p.call_count,9);self.assertEqual(result['completed_search_calls'],8);self.assertEqual(result['inputs'],{'mode':'advanced','a':1.5,'b':1.4,'shared':.2});self.assertTrue(result['verdict'].startswith('NO BET'));self.assertTrue(auto.research('Fictional A vs B')['cached']);self.assertEqual(p.call_count,9)
    def test_no_free_confirmation(self):
        with patch.dict(os.environ,{'FREE_PLAN_ONLY':'0'}),patch.object(auto,'post') as p:
            with self.assertRaises(ValueError):auto.research('Fictional A vs B')
            p.assert_not_called()
    def test_missing_ai_key(self):
        with patch.dict(os.environ,{'GROQ_API_KEY':''}),patch.object(auto,'post',side_effect=self.provider) as p:
            with self.assertRaisesRegex(ValueError,'both free provider keys'):auto.research('Fictional A vs B')
            p.assert_not_called()
    def test_provider_quota_no_paid_fallback(self):
        def fail(url,payload,headers,timeout=35):
            if 'groq' in url:raise ValueError('HTTP 429')
            return self.provider(url,payload,headers,timeout)
        with patch.object(auto,'post',side_effect=fail) as p:
            result=auto.research('Fictional A vs B');self.assertIsNone(result['inputs']);self.assertEqual(p.call_count,9)
    def test_unknown_source_blocks_model(self):
        def bad(url,payload,headers,timeout=35):
            r=self.provider(url,payload,headers,timeout)
            if 'groq' in url:r['choices'][0]['message']['content']=r['choices'][0]['message']['content'].replace('https://example.org/fiction','https://example.org/unretrieved')
            return r
        with patch.object(auto,'post',side_effect=bad):self.assertIsNone(auto.research('Fictional A vs B')['inputs'])
    def test_wrong_fixture_blocked(self):
        with patch.object(auto,'post',side_effect=self.provider):
            result=auto.research('Unrelated club vs B');self.assertIsNone(result['inputs']);self.assertEqual(result['fixture_status'],'unresolved')
    def test_future_date_without_evidence_blocked(self):
        def bad(url,payload,headers,timeout=35):
            r=self.provider(url,payload,headers,timeout)
            if 'groq' in url:
                msg=r['choices'][0]['message'];data=json.loads(msg['content'].split('```json\n')[1].split('```')[0]);data['event_time']=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(days=7)).isoformat();msg['content']='```json\n'+json.dumps(data)+'\n```'
            return r
        with patch.object(auto,'post',side_effect=bad):self.assertEqual(auto.research('Fictional A vs B')['fixture_status'],'unresolved')
    def test_single_domain_blocked(self):
        def bad(url,payload,headers,timeout=35):
            r=self.provider(url,payload,headers,timeout)
            if 'tavily' in url:r['results']=r['results'][:1]
            return r
        with patch.object(auto,'post',side_effect=bad):self.assertEqual(auto.research('Fictional A vs B')['fixture_status'],'unresolved')
    def test_past_fixture_blocked(self):
        def bad(url,payload,headers,timeout=35):
            r=self.provider(url,payload,headers,timeout)
            if 'groq' in url:
                msg=r['choices'][0]['message'];data=json.loads(msg['content'].split('```json\n')[1].split('```')[0]);data['event_time']=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(days=1)).isoformat();msg['content']='```json\n'+json.dumps(data)+'\n```'
            return r
        with patch.object(auto,'post',side_effect=bad):self.assertEqual(auto.research('Fictional A vs B')['fixture_status'],'unresolved')
    def test_cap(self):
        auto.reserve('search',1)
        with self.assertRaises(ValueError):auto.reserve('search',1)
if __name__=='__main__':unittest.main(verbosity=2)
