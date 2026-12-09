import unittest
from rule86 import missing_source_row

class Rule86Tests(unittest.TestCase):
    def test_missing(self):
        r = [None] * 16
        r[9] = 'TEST0001'
        r[14] = 'MISSING_SOURCE'
        g = {'status': 'MISSING_SOURCE', 'selected': None}
        self.assertEqual(missing_source_row(r, g), tuple([None]*9+[r[9]]+[None]*6))
        self.assertEqual(g['verification']['disposition'], 'RULE_86_NO_ACTION')

    def test_conflict_not_suppressed(self):
        self.assertIsNone(missing_source_row([None]*16, {'status':'CONFLICT'}))
