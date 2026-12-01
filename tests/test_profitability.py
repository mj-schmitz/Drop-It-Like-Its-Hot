"""Checks for the contribution model. Numbers here are fixtures, not market data."""

from __future__ import annotations

import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.profitability import (  # noqa: E402
    RAW_COLUMNS,
    analyze_row,
    decision_for,
    fee_base_for,
    load_products,
    main,
    marketplace_fees_for,
    price_order,
)


def _passing_raw() -> dict[str, object]:
    return {
        "product_name": "Fixture widget",
        "wholesale_unit_price": "20",
        "supplier_shipping": "5",
        "order_processing_fee": "1",
        "supplier_other_costs": "0",
        "median_sold_price_including_shipping": "80",
        "competitive_delivered_price": "80",
        "units_sold_30d": "30",
        "distinct_sellers": "3",
        "exact_match": "yes",
        "available_inventory": "12",
        "single_unit_fulfillment": "yes",
        "ebay_resale_authorization": "yes",
        "shipping_handling_acceptable": "yes",
        "returns_manageable": "yes",
        "map_restrictions": "none",
        "ip_restrictions": "none",
        "marketplace_restrictions": "none",
        "category_fee_schedule": "most_categories_no_store",
        "sales_tax_rate": "0.07",
        "return_allowance_rate": "0.03",
    }


class FeeScheduleTest(unittest.TestCase):
    def test_published_ebay_example(self) -> None:
        base = fee_base_for(Decimal("400"), Decimal("0.06"))
        self.assertEqual(base, Decimal("424.00"))
        self.assertEqual(marketplace_fees_for(base), Decimal("58.06"))

    def test_per_order_fee_threshold(self) -> None:
        self.assertEqual(marketplace_fees_for(Decimal("10.00")), Decimal("1.66"))
        self.assertEqual(marketplace_fees_for(Decimal("10.01")), Decimal("1.76"))

    def test_amount_above_7500_uses_the_lower_rate(self) -> None:
        # 13.6% of 7,500 is 1,020.00. 2.35% of 100 is 2.35. Per-order fee is 0.40.
        self.assertEqual(marketplace_fees_for(Decimal("7600")), Decimal("1022.75"))


class ContributionTest(unittest.TestCase):
    def test_fixture_contribution_adds_up(self) -> None:
        order = price_order(Decimal("80"), Decimal("26"), Decimal("0.07"), Decimal("0.03"))
        self.assertEqual(order.fee_base, Decimal("85.60"))
        self.assertEqual(order.marketplace_fees, Decimal("12.04"))
        self.assertEqual(order.advertising_allowance, Decimal("4.28"))
        self.assertEqual(order.return_allowance, Decimal("2.40"))
        self.assertEqual(order.contribution, Decimal("35.28"))
        self.assertEqual(order.margin, Decimal("35.28") / Decimal("80"))

    def test_break_even_and_targets(self) -> None:
        row = analyze_row(_passing_raw())
        self.assertEqual(row["supplier_cost"], Decimal("26.00"))
        self.assertEqual(row["break_even_delivered_price"], Decimal("34.24"))
        self.assertEqual(row["minimum_delivered_price_for_targets"], Decimal("46.24"))
        self.assertEqual(row["maximum_supplier_cost_at_competitive_price"], Decimal("45.28"))
        below = price_order(Decimal("34.23"), Decimal("26"), Decimal("0.07"), Decimal("0.03"))
        self.assertLess(below.contribution, 0)
        at_target = price_order(Decimal("46.24"), Decimal("26"), Decimal("0.07"), Decimal("0.03"))
        self.assertGreaterEqual(at_target.contribution, Decimal("7"))
        self.assertGreaterEqual(at_target.margin, Decimal("0.20"))

    def test_blank_supplier_shipping_does_not_become_zero(self) -> None:
        raw = _passing_raw()
        raw["supplier_shipping"] = ""
        row = analyze_row(raw)
        self.assertIsNone(row["supplier_cost"])
        self.assertEqual(row["qualification"], "fail")
        self.assertIn("supplier cost incomplete", row["failed_criteria"])

    def test_unknown_fields_fail_even_when_the_price_looks_profitable(self) -> None:
        raw = _passing_raw()
        raw["exact_match"] = ""
        raw["units_sold_30d"] = ""
        raw["ebay_resale_authorization"] = "unknown"
        raw["map_restrictions"] = ""
        row = analyze_row(raw)
        self.assertEqual(row["qualification"], "fail")
        self.assertIn("exact product match not confirmed", row["failed_criteria"])
        self.assertIn("completed sales", row["failed_criteria"])
        self.assertIn("eBay resale authorization not confirmed", row["failed_criteria"])
        self.assertIn("MAP restriction unresolved", row["failed_criteria"])

    def test_competitive_price_gates_the_decision_not_the_historical_price(self) -> None:
        raw = _passing_raw()
        raw["median_sold_price_including_shipping"] = "80"
        raw["competitive_delivered_price"] = "30"
        row = analyze_row(raw)
        self.assertEqual(row["qualification"], "fail")
        self.assertGreater(row["historical_contribution"], Decimal("7"))
        self.assertLess(row["competitive_contribution"], Decimal("7"))

    def test_passing_fixture_records_every_gate_as_clear(self) -> None:
        row = analyze_row(_passing_raw())
        self.assertEqual(row["qualification"], "pass")
        self.assertEqual(row["failed_criteria"], "")
        self.assertEqual(row["historical_contribution_after_10pct_price_cut"], Decimal("29.11"))
        self.assertEqual(row["competitive_contribution_after_10pct_cost_increase"], Decimal("32.68"))

    def test_return_allowance_floor(self) -> None:
        raw = _passing_raw()
        raw["return_allowance_rate"] = "0.01"
        row = analyze_row(raw)
        self.assertEqual(row["return_allowance_rate_used"], Decimal("0.03"))


class WorkbookTest(unittest.TestCase):
    def test_empty_study_sheet_withholds_the_decision(self) -> None:
        frame = load_products(ROOT / "data" / "products.csv")
        self.assertEqual(list(frame.columns), RAW_COLUMNS)
        self.assertEqual(len(frame), 0)
        with tempfile.TemporaryDirectory() as tmp:
            workbook = Path(tmp) / "product_analysis.xlsx"
            code = main(["--products", str(ROOT / "data" / "products.csv"), "--xlsx", str(workbook)])
            self.assertEqual(code, 0)
            summary = pd.read_excel(workbook, sheet_name="summary", engine="openpyxl")
            metrics = dict(zip(summary["metric"], summary["value"]))
            self.assertEqual(int(metrics["products_priced"]), 0)
            self.assertEqual(metrics["decision"], "withheld")

    def test_decision_thresholds(self) -> None:
        self.assertEqual(decision_for(4, 99), "withheld")
        self.assertEqual(decision_for(0, 100), "NO-GO")
        self.assertEqual(decision_for(4, 100), "NO-GO")
        self.assertEqual(decision_for(5, 100), "INCONCLUSIVE")
        self.assertEqual(decision_for(14, 100), "INCONCLUSIVE")
        self.assertEqual(decision_for(15, 100), "CONDITIONAL GO")


if __name__ == "__main__":
    unittest.main()
