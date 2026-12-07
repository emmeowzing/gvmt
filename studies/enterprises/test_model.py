from datetime import date
from decimal import Decimal
import unittest

from model import ComparableTotals, converter

A = date(2024,1,1)
B = date(2024,12,31)


def val(n, revenue, profit, cap, market_date=B, currency="USD"):
    return ComparableTotals(frozenset({n}),currency,A,B,
                            Decimal(revenue) if revenue is not None else None,
                            Decimal(profit) if profit is not None else None,
                            Decimal(cap) if cap is not None else None,market_date)


class ComparableTotalsTest(unittest.TestCase):
    def test_add_money_not_multiples(self):
        a,b = val("a",100,10,100), val("b",250,15,450)
        s=sum([a,b])
        self.assertEqual(s.revenue,350)
        self.assertEqual(s.profit,25)
        self.assertEqual(s.pe_ratio,22)
        self.assertNotEqual(s.pe_ratio, a.pe_ratio+b.pe_ratio)
        self.assertEqual(converter.unstructure(s)["period_end"], "2024-12-31")

    def test_absent_and_negative(self):
        s=val("a",50,None,None)+val("b",10,-12,60)
        self.assertIsNone(s.profit)
        self.assertIsNone(s.pe_ratio)
        self.assertIsNone(val("b",10,-12,60).pe_ratio)

    def test_mismatch_and_double_count(self):
        a=val("a",50,10,80)
        with self.assertRaises(ValueError):
            a+a
        with self.assertRaises(ValueError):
            a+val("b",10,10,60,currency="EUR")
        self.assertIsNone((a+val("b",10,10,60,date(2024,12,30))).pe_ratio)
