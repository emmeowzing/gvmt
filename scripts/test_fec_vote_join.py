import unittest
from join_fec_votes import join,prepare_transactions,normalize_votes,write
import tempfile,gzip,csv
from pathlib import Path

def bridge(**kwargs):return dict(valid_from='2023-01-01',valid_to='2025-01-01',match_method='official_exact_id',verification_status='verified',source_url='https://www.fec.gov/example',**kwargs)
def tx(tid='T1',dt='2024-01-01',amount='100',**kw):
    r=dict(transaction_id=tid,committee_id='C1',organization_id='CORG',organization_kind='registered_committee',transaction_date=dt,filing_received_date='2024-01-15',amount=amount,transaction_type='organization_receipt',amendment_key=tid,revision='1',record_status='active',amendment_status='verified_latest',aggregation_status='verified_additive',source_url='https://www.fec.gov/example');r.update(kw);return r
class TemporalTests(unittest.TestCase):
    def setUp(self):
        self.c=[bridge(candidate_id='H1',bioguide_id='B1')];self.m=[bridge(candidate_id='H1',committee_id='C1')];self.v=[dict(event_id='roll1',vote_date='2024-02-01',bioguide_id='B1',cast_code='1',chamber='House',party_code='100')]
    def runjoin(self,t):return join(t,self.c,self.m,self.v,['CORG'])
    def test_strict_before(self):
        rows,_,_=self.runjoin([tx(),tx('T2','2024-02-01'),tx('T3','2024-02-02')]);self.assertEqual(rows[0]['gross_observed_receipts'],'100');self.assertEqual(rows[0]['matched_transactions'],1)
    def test_refund_not_unexposed(self):
        rows,_,_=self.runjoin([tx(),tx('R1','2024-01-20','-100',transaction_type='organization_refund')]);self.assertEqual(rows[0]['net_observed_amount'],'0');self.assertEqual(rows[0]['observed_exposure'],'observed_receipt')
    def test_amendment_latest(self):
        rows,_,_=self.runjoin([tx(amount='100'),tx(amount='60',revision='2')]);self.assertEqual(rows[0]['net_observed_amount'],'60')
    def test_conflicting_revision_quarantined(self):
        rows,_,audit=self.runjoin([tx(amount='100'),tx(amount='60')]);self.assertEqual(rows[0]['matched_transactions'],0);self.assertEqual(audit['quarantined_transactions'][0]['reason'],'conflicting_latest_revision')
    def test_invalid_committee_interval(self):
        self.m[0]['valid_from']='';rows,_,audit=self.runjoin([tx()]);self.assertEqual(rows[0]['matched_transactions'],0);self.assertEqual(audit['mapped_transaction_rows'],0)
    def test_exclusive_end(self):
        self.m[0]['valid_to']='2024-01-01';rows,_,_=self.runjoin([tx()]);self.assertEqual(rows[0]['matched_transactions'],0)
    def test_candidate_invalid_at_vote(self):
        self.c[0]['valid_to']='2024-02-01';rows,_,a=self.runjoin([tx()]);self.assertEqual(rows,[]);self.assertEqual(a['excluded_vote_rows']['no_valid_candidate_identity_at_vote'],1)
    def test_ambiguous_candidate(self):
        self.m.append(bridge(candidate_id='H2',committee_id='C1'));rows,_,a=self.runjoin([tx()]);self.assertEqual(rows[0]['matched_transactions'],0)
    def test_no_name_match(self):
        self.c[0]['match_method']='name_match';rows,_,_=self.runjoin([tx()]);self.assertEqual(rows,[])
    def test_pending_report_chain(self):
        rows,_,a=self.runjoin([tx(aggregation_status='pending_report_chain_verification')]);self.assertEqual(rows[0]['matched_transactions'],0);self.assertEqual(a['quarantined_transactions'][0]['reason'],'unverified_amendment_or_additivity')
    def test_no_personal_entities(self):
        rows,_,_=self.runjoin([tx(organization_kind='individual')]);self.assertEqual(rows[0]['matched_transactions'],0)
    def test_nonactual_votes(self):
        self.v[0]['cast_code']='9';rows,_,a=self.runjoin([tx()]);self.assertEqual(rows,[]);self.assertEqual(a['excluded_vote_rows']['not_actual_yea_nay'],1)
    def test_denominators(self):
        self.c.append(bridge(candidate_id='H2',bioguide_id='B2'));self.v.append(dict(self.v[0],bioguide_id='B2',cast_code='6'));self.v.append(dict(self.v[0],bioguide_id='B3',cast_code='6'))
        rows,ss,_=self.runjoin([tx()]);s=next(r for r in ss if r['party_code']=='100' and r['observed_exposure']=='observed_receipt');self.assertEqual(s['n_actual_mapped_votes'],1);self.assertEqual(s['n_actual_mapped_cohort'],2);self.assertEqual(s['n_actual_exact_id_vote_population'],3)
    def test_duplicate_vote_not_double_counted(self):
        self.v.append(dict(self.v[0]));rows,_,_=self.runjoin([tx()]);self.assertEqual(len(rows),1)
    def test_conflicting_canonical_votes_stop(self):
        self.v.append(dict(self.v[0],cast_code='6'))
        with self.assertRaises(ValueError):self.runjoin([tx()])
    def test_unknown_type_sign_rejected(self):
        for t in [tx(amount='-20'),tx(amount='20',transaction_type='organization_refund'),tx(transaction_type='independent_expenditure')]:
            rows,_,_=self.runjoin([t]);self.assertEqual(rows[0]['matched_transactions'],0)
    def test_newer_unverified_blocks_older_verified(self):
        rows,_,audit=self.runjoin([tx(),tx(revision='2',amendment_status='unverified')]);self.assertEqual(rows[0]['matched_transactions'],0)
    def test_missing_new_revision_blocks_chain(self):
        rows,_,audit=self.runjoin([tx(),tx(revision='')]);self.assertEqual(rows[0]['matched_transactions'],0)
    def test_public_filing_strictly_before_vote(self):
        for filing in ['2024-02-01','2024-02-02','']:
            rows,_,_=self.runjoin([tx(filing_received_date=filing)]);self.assertEqual(rows[0]['matched_transactions'],0)
    def test_hindsight_explicit(self):
        rows,_,_=join([tx(filing_received_date='2024-03-01')],self.c,self.m,self.v,['CORG'],knowledge_mode='hindsight');self.assertEqual(rows[0]['matched_transactions'],1);self.assertEqual(rows[0]['knowledge_mode'],'hindsight')
    def test_exact_transaction_bridge_not_generalized(self):
        self.m[0].update(valid_from='',valid_to='',validity_scope='exact_transaction',valid_transaction_id='T1')
        rows,_,_=self.runjoin([tx(),tx('T2')]);self.assertEqual(rows[0]['matched_transactions'],1)
    def test_normalize_votes_decimal_party(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);(d/'votes-by-congress').mkdir()
            write(d/'member_terms.csv',[dict(person_id='icpsr:1',congress='118',chamber='House',bioguide_id='B1',party_code='100.0')])
            write(d/'rollcalls.csv',[dict(event_id='R1',congress='118',source_url='https://voteview.com')])
            with gzip.open(d/'votes-by-congress/congress-118.csv.gz','wt',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['person_id','event_id','chamber','cast_code','date']);w.writeheader();w.writerow(dict(person_id='icpsr:1',event_id='R1',chamber='House',cast_code='1',date='2023-02-01'))
            rows=normalize_votes(d,118);self.assertEqual(rows[0]['party_code'],'100');self.assertEqual(rows[0]['bioguide_id'],'B1');self.assertNotIn('knowledge_mode',rows[0])
    def test_invalid_publication_date(self):
        rows,_,audit=self.runjoin([tx(filing_received_date='not-a-date')]);self.assertEqual(rows[0]['matched_transactions'],0)
if __name__=='__main__':unittest.main()
