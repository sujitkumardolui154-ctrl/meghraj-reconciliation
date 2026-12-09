import unittest
from verification import classify
class VerificationTests(unittest.TestCase):
 def fixture(self):
  r=['2026','CITY','CITY','OCT=26','01/11/2026','001','ALPHA','001','GST','TEST1',100,9,9,118,'','ALPHA']; f=dict(zip(['fy','invoice_branch','location','month','date','sol','branch','gst','taxable','cgst','sgst','total'],[r[i] for i in [0,1,2,3,4,5,6,8,10,11,12,13]]));g={'selected':{'fields':{k:(v,'A1') for k,v in f.items()}},'location_evidence':[('CITY','SOURCE_CELL:A1')]};return r,g
 def test_direct(self):
  r,g=self.fixture();self.assertEqual(classify(r,g)[14],'');self.assertEqual(g['verification']['category'],'A')
 def test_normalized(self):
  r,g=self.fixture();g['selected']['fields']['branch']=('ALFA','A1');r[15]='ALFA';self.assertEqual(classify(r,g)[14],'');self.assertEqual(g['verification']['category'],'B')
 def test_missing(self):
  r,g=self.fixture();r[2]=None;r[14]='LOCATION_UNVERIFIED';out=classify(r,g);self.assertEqual(g['verification']['category'],'C');self.assertEqual(out[10],100);self.assertEqual(len(out),16)
 def test_conflict(self):
  r,g=self.fixture();r[14]='TOTAL_MISMATCH';self.assertEqual(classify(r,g)[14],r[14]);self.assertEqual(g['verification']['category'],'D')
 def test_unknown(self):
  r,g=self.fixture();r[14]='UNKNOWN_WARNING';self.assertEqual(classify(r,g)[14],r[14]);self.assertEqual(g['verification']['category'],'C')
 def test_quarantine(self):
  r=[None]*16;r[9]='TEST1';r[14]='CONFLICT';g={'status':'CONFLICT','selected':None};self.assertEqual(classify(r,g)[14],'CONFLICT');self.assertEqual(g['verification']['category'],'D')
