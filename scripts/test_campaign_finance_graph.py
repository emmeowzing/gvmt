"""Tests for the graph's aggregation gate; no external data or credentials."""
import tempfile
from decimal import Decimal
from pathlib import Path
import unittest

from plot_campaign_finance import load_edges, plot

HEADER = 'aggregation_status,transaction_id,donor_committee_id,committee_id,transaction_type,amount\n'


class FinanceGraphTests(unittest.TestCase):
    def load(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'edges.csv'
            path.write_text(HEADER + rows)
            return load_edges(path)

    def test_only_verified_rows_sum(self):
        rows = ('pending_report_chain_verification,a,C1,C2,24K,999\n'
                'verified_report_chain,b,C1,C2,24K,2.15\nverified_report_chain,c,C1,C2,24K,3.05\n')
        self.assertEqual(self.load(rows), {('C1', 'C2'): Decimal('5.20')})

    def test_duplicates_fail(self):
        with self.assertRaises(ValueError):
            self.load('verified_report_chain,b,C1,C2,24K,5\nverified_report_chain,b,C1,C2,24K,5\n')

    def test_no_report_chain_no_plot(self):
        with self.assertRaises(ValueError):
            plot({}, Path('unused.png'))

    def test_refunds_not_contributions(self):
        with self.assertRaises(ValueError):
            self.load('verified_report_chain,b,C1,C2,24K,-5\n')
