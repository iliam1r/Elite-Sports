import unittest
from sport_profiles import PROFILES,detect_sport
import test_free
from unittest.mock import patch
import auto
class ProfileTests(unittest.TestCase):
    def test_explicit_sports(self):
        for q,s in [('Manchester United next match','soccer'),('NBA Lakers','nba'),('NFL Bills','nfl'),('WTA final','tennis'),('MLB Dodgers','mlb'),('UFC fight night','mma'),('PDC darts','darts')]:
            self.assertEqual(detect_sport(q),s)
    def test_ambiguity_and_unknown(self):
        self.assertIsNone(detect_sport('tennis NBA'))
        self.assertIsNone(detect_sport('Fictional A vs B'))
        self.assertIsNone(detect_sport('A vs B',[{'url':'https://example.org/a','title':'NBA game'}]))
    def test_two_host_evidence(self):
        self.assertEqual(detect_sport('A vs B',[{'url':'https://example.org/a','title':'ATP match'},{'url':'https://example.net/b','title':'Tennis match'}]),'tennis')
    def test_quota_shape(self):
        self.assertEqual(len(PROFILES),7)
        self.assertTrue(all(len(p[1])==7 for p in PROFILES.values()))
class SpecializedPipelineTest(unittest.TestCase):
    setUp=test_free.FreePipelineTests.setUp
    provider=test_free.FreePipelineTests.provider
    def test_specialized_searches(self):
        with patch.object(auto,'post',side_effect=self.provider) as p:
            r=auto.research('soccer Fictional A vs B')
            self.assertEqual(r['research_profile'],'soccer')
            self.assertEqual(p.call_count,9)
            self.assertTrue(any('PPDA' in c.args[1].get('query','') for c in p.call_args_list))
if __name__=='__main__':unittest.main()
