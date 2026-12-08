import unittest
from intelligence import *
class Regression(unittest.TestCase):
    def test_scan(self):
        self.assertEqual(list(scan([[]]*500+[['MXP/999'],['MXP1000']])),[('MXP999',501,1),('MXP1000',502,1)])
    def test_exact(self):
        self.assertEqual(match('A-B', [('AB','00001')])[0],('AB','00001'))
    def test_alias(self):
        self.assertEqual(match('old',[('New','00002')],{'OLD':['00002']})[0],('New','00002'))
    def test_ambiguous(self):
        self.assertEqual(match('AB',[('AB','1'),('AB','2')])[1],'CONFLICT')
    def test_fuzzy(self):
        self.assertIsNone(match('ABX',[('AB','1')])[0])
    def test_wrong_sol(self):
        self.assertIsNone(match('AB',[('AB','1')],sol='2')[0])
    def test_location(self):
        self.assertEqual(location('Malda','Kolkata')[1],'LOCATION_CONFLICT')
        self.assertEqual(location('Malda')[0],'MALDA')
    def test_financial(self):
        self.assertEqual(financial_qa(100,9,9,118),'PASS')
        self.assertEqual(financial_qa(100,None,9,118),'MISSING_FINANCIAL')
        self.assertEqual(financial_qa(100,9,9,119),'TOTAL_MISMATCH')
    def test_blank(self):
        self.assertEqual(blank_qa({'x':0},{'x':None}),['x'])
    def test_duplicate(self):
        self.assertEqual(duplicate_qa([('X',1),('X',2)]),{'X':'CONFLICT'})
if __name__=='__main__':unittest.main()
