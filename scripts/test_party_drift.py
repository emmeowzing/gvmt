import unittest
from party_drift import disagreement,normalize_party
class DriftTests(unittest.TestCase):
 def test_integral_party_codes(self):
  self.assertEqual(normalize_party("200.0"),"200");self.assertEqual(normalize_party("100.0"),"100");self.assertEqual(normalize_party("328"),"328")
 def test_self_exclusion_can_make_reference_too_small(self):self.assertEqual(disagreement(1,'100',5,5,-5,5),(None,'small_reference'))
 def test_agreement(self):self.assertEqual(disagreement(1,'100',6,6,-5,5),(0,'scored'))
 def test_disagreement(self):self.assertEqual(disagreement(-1,'100',4,6,-5,5),(1,'scored'))
 def test_other_party_excluded(self):self.assertEqual(disagreement(1,'328',5,5,-5,5),(None,'no_dr_baseline'))
 def test_unanimity_not_disputed(self):self.assertEqual(disagreement(1,'100',6,6,5,5),(None,'not_disputed'))
 def test_tie_excluded(self):self.assertEqual(disagreement(1,'100',1,7,-5,5),(None,'tied_reference'))
 def test_party_switch_uses_event_party(self):
  self.assertEqual(disagreement(1,'100',4,6,-4,6),(0,'scored'))
  self.assertEqual(disagreement(1,'200',4,6,-4,6),(1,'scored'))
if __name__=='__main__':unittest.main()
