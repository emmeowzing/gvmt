import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from adapt_oregon_journal import adapt

FIXTURE = Path(__file__).resolve().parents[1]/'data/states/or/2003-journal/reviewed-evidence.json'
SHA = 'd1ffa211095f12e6d47d7f5bcf1027dedcce263ffbb5cd7972532660c574e21b'

class JournalTest(unittest.TestCase):
    def test_verified_fixture(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'out'; m=adapt(FIXTURE,out,SHA)
            self.assertEqual(m['named_observations'],13)
            self.assertEqual(m['unnamed_yeas'],47)
            self.assertFalse(m['complete_session'])
            self.assertIsNone(m['source_pdf_sha256'])
            self.assertEqual(m['unapplied_correction_notices'],3)
            self.assertNotIn(',yea,',(out/'named-observations.csv').read_text())
    def test_hash_tampering(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError): adapt(FIXTURE,Path(t),'0'*64)
    def test_rejects_inference_counts_and_misapplied_correction(self):
        original=json.loads(FIXTURE.read_text())
        for mutation in ('names','count','correction','pdf_hash'):
            d=copy.deepcopy(original)
            if mutation=='names': d['roll_call']['categories'][0]['names']=['Invented']
            if mutation=='count': d['roll_call']['categories'][1]['count']=8
            if mutation=='correction': d['correction_notices'][0]['bill']='HB 3304'
            if mutation=='pdf_hash': d['source_pdf_sha256']='0'*64
            with tempfile.TemporaryDirectory() as t:
                f=Path(t)/'fixture.json'; f.write_text(json.dumps(d))
                with self.assertRaises(ValueError): adapt(f,Path(t)/'out',hashlib.sha256(f.read_bytes()).hexdigest())

if __name__=='__main__': unittest.main()
