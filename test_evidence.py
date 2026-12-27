import datetime, unittest
from auto import input_evidence, fit_scores, numeric_quote
class EvidenceTests(unittest.TestCase):
    def test_all_models(self):
        from auto import ADVANCED_FIELDS
        for sport,fields in ADVANCED_FIELDS.items():
            x={k:.2 for k in fields};quote='Fictional observed test quantity 20%';url='https://example.org/test'
            d={'sport':sport,'inputs':x,'input_sources':{k:{'url':url,'quote':quote,'explanation':'Test'} for k in fields}}
            result,_,missing=input_evidence(d,[{'url':url,'content':quote}]);self.assertEqual(result,{'mode':'advanced',**x});self.assertFalse(missing)
            d['inputs'][fields[0]]=.9;self.assertIsNone(input_evidence(d,[{'url':url,'content':quote}])[0])
    def test_numeric_quote(self):
        self.assertTrue(numeric_quote(.65,'65% of points'));self.assertFalse(numeric_quote(.65,'66% of points'));self.assertFalse(numeric_quote(.65,'65 points'))
    def test_fabricated_quote(self):
        self.assertIsNone(input_evidence({'sport':'soccer','inputs':{'a':1.5,'b':1.5,'shared':0},'input_sources':{k:{'url':'https://example.org','quote':'fabricated 1.5 or 0','explanation':'test'} for k in ('a','b','shared')}},[{'url':'https://example.org','content':'Different text 1.5 or 0'}])[0])
    def test_fit_scores(self):
        now=datetime.datetime.now(datetime.timezone.utc);names=['Fictional A','Fictional B'];url='https://example.org/test';rows=[];evidence=[]
        for i,n in enumerate(names):
            for j in range(5):
                date=(now.date()-datetime.timedelta(days=j+1)).isoformat();opp='Opponent '+str(j);q=f'{date} {n} 2-1 {opp}';rows.append({'side':i,'opponent':opp,'date':date,'for':2,'against':1,'quote':q,'url':url});evidence.append({'url':url,'content':q})
        data={'sport':'soccer','participants':names,'event_time':(now+datetime.timedelta(days=1)).isoformat(),'history':rows};x,fit=fit_scores(data,evidence,now);self.assertAlmostEqual(x['a'],1.5);self.assertEqual(fit['sample_sizes'],[5,5]);self.assertIsNone(fit_scores(data,evidence[:-1],now)[0]);data['history']+=rows;self.assertEqual(fit_scores(data,evidence,now)[1]['sample_sizes'],[5,5])
    def test_observed_fits(self):
        from auto import fit_observed
        examples={
            'soccer':{'a_xgf':1.6,'a_xga':1.2,'b_xgf':1.4,'b_xga':1.3},
            'nba':{'a_pace':99,'b_pace':101,'a_off':110,'b_off':112,'a_def':107,'b_def':111,'a_sd':10,'b_sd':11},
            'nfl':{'a_drives':11,'b_drives':12,'a_td':.2,'b_td':.3,'a_fg':.1,'b_fg':.1,'a_td_allowed':.2,'b_td_allowed':.25,'a_fg_allowed':.1,'b_fg_allowed':.15},
            'tennis':{'a_serve':.65,'b_serve':.64,'a_return':.37,'b_return':.36,'sets':3},
            'mlb':{'a_runs':4,'b_runs':5,'a_allowed':4,'b_allowed':3},
            'mma':{'a_finish':.1,'b_finish':.11,'a_finished':.12,'b_finished':.13,'a_decision':.5,'b_decision':.5,'rounds':3},
            'darts':{'a_hold':.75,'b_hold':.7,'a_break':.3,'b_break':.25,'legs':6}}
        for sport,vals in examples.items():
            url='https://example.org/fiction';q='Fictional measured stats '+', '.join(k+' = '+str(v) for k,v in vals.items())
            data={'sport':sport,'observed':vals,'observed_sources':{k:{'url':url,'quote':q,'explanation':'Synthetic fixture'} for k in vals}}
            x,meta=fit_observed(data,[{'url':url,'content':q}]);self.assertIsNotNone(x,sport);self.assertTrue(meta['sources']);self.assertIsNone(fit_observed(data,[])[0])
if __name__=='__main__':unittest.main()
