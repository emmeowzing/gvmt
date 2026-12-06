import unittest
from career_alignment import caucus_delta,normalize_party
class AlignmentTests(unittest.TestCase):
 def test_integral_party_codes(self):
  self.assertEqual(normalize_party("200.0"),"200");self.assertEqual(normalize_party("100.0"),"100")
 def test_democrat_self_excluded(self):
  self.assertIsNone(caucus_delta((1,'100'),5,5,-5,5,5))
  self.assertEqual(caucus_delta((1,'100'),6,6,-5,5,5),1)
 def test_republican_self_excluded(self):
  self.assertIsNone(caucus_delta((-1,'200'),5,5,-5,5,5))
  self.assertEqual(caucus_delta((-1,'200'),5,5,-6,6,5),1)
 def test_independent_does_not_shift_reference(self):
  self.assertEqual(caucus_delta((1,'328'),5,5,-5,5,5),1)
 def test_unanimity_is_not_caucus_separation(self):
  self.assertEqual(caucus_delta((1,'100'),6,6,5,5,5),0)
 def test_reversed_reference(self):
  self.assertEqual(caucus_delta((-1,'100'),-6,6,5,5,5),-1)
if __name__=='__main__':unittest.main()
