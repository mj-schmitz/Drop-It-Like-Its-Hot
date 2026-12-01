"""Conservative per-order contribution model for the feasibility study.

Raw observations stay in the input sheet. This module only adds calculated
fields. It does not fetch Wholesale2B or eBay, and it does not fill gaps.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_FLOOR, ROUND_HALF_UP
from pathlib import Path

import pandas as pd

RAW_COLUMNS = [
    "sample_id",
    "category_group",
    "product_name",
    "supplier_name",
    "supplier_product_url",
    "sku",
    "upc_gtin_mpn",
    "brand",
    "wholesale_unit_price",
    "supplier_shipping",
    "order_processing_fee",
    "supplier_other_costs",
    "available_inventory",
    "single_unit_fulfillment",
    "supplier_handling_time",
    "estimated_delivery_time",
    "shipping_handling_acceptable",
    "return_policy",
    "restocking_fee",
    "return_shipping_responsibility",
    "returns_manageable",
    "ebay_resale_authorization",
    "map_restrictions",
    "ip_restrictions",
    "marketplace_restrictions",
    "exact_match",
    "product_research_url",
    "research_date",
    "units_sold_30d",
    "distinct_sellers",
    "median_sold_price_including_shipping",
    "average_sold_price_including_shipping",
    "active_competitor_listings",
    "competitive_delivered_price",
    "competitor_handling_delivery",
    "seller_concentration_notes",
    "category_fee_schedule",
    "return_allowance_rate",
    "sales_tax_rate",
    "notes",
]

CALCULATED_COLUMNS = [
    "supplier_cost",
    "sales_tax_rate_used",
    "return_allowance_rate_used",
    "historical_revenue",
    "historical_fee_base",
    "historical_marketplace_fees",
    "historical_advertising_allowance",
    "historical_return_allowance",
    "historical_contribution",
    "historical_margin",
    "historical_contribution_after_10pct_price_cut",
    "historical_contribution_after_10pct_cost_increase",
    "competitive_revenue",
    "competitive_fee_base",
    "competitive_marketplace_fees",
    "competitive_advertising_allowance",
    "competitive_return_allowance",
    "competitive_contribution",
    "competitive_margin",
    "competitive_contribution_after_10pct_price_cut",
    "competitive_contribution_after_10pct_cost_increase",
    "break_even_delivered_price",
    "minimum_delivered_price_for_targets",
    "maximum_supplier_cost_at_competitive_price",
    "qualification",
    "failed_criteria",
]

# Verified 2026-11-30 from eBay selling fees for a seller without a Store.
# https://www.ebay.com/help/selling/fees-credits-invoices/selling-fees?id=4822
MOST_CATEGORIES_RATE = Decimal("0.136")
MOST_CATEGORIES_THRESHOLD = Decimal("7500")
MOST_CATEGORIES_ABOVE_RATE = Decimal("0.0235")
PER_ORDER_THRESHOLD = Decimal("10")
PER_ORDER_FEE_AT_OR_BELOW = Decimal("0.30")
PER_ORDER_FEE_ABOVE = Decimal("0.40")
FEE_SCHEDULE = "most_categories_no_store"

# Thesis modeling choices. Not eBay invoices.
ASSUMED_SALES_TAX_RATE = Decimal("0.07")
ADVERTISING_ALLOWANCE_RATE = Decimal("0.05")
MINIMUM_RETURN_ALLOWANCE_RATE = Decimal("0.03")
TARGET_CONTRIBUTION = Decimal("7")
TARGET_MARGIN = Decimal("0.20")
CENT = Decimal("0.01")
SEARCH_CEILING = Decimal("20000.00")

PASS = "pass"
FAIL = "fail"

YES = {"yes"}
CLEAR = {"none", "no"}


class SheetError(Exception):
    """The research sheet cannot be read."""


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _blank(value: object) -> bool:
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except TypeError:
        pass
    return str(value).strip() == ""


def _token(value: object) -> str:
    return str(value).strip().lower()


def parse_decimal(value: object) -> Decimal | None:
    if _blank(value):
        return None
    text = str(value).strip().replace("$", "").replace(",", "")
    percent = text.endswith("%")
    if percent:
        text = text[:-1].strip()
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"not a number ({value})") from exc
    if percent:
        number = number / Decimal(100)
    return number


def parse_rate(value: object, default: Decimal, name: str) -> Decimal:
    parsed = parse_decimal(value)
    rate = default if parsed is None else parsed
    if rate > 1 and rate <= 100:
        rate = rate / Decimal(100)
    if rate < 0 or rate >= 1:
        raise ValueError(f"{name} must be a fraction below 1 or a percent below 100%")
    return rate


@dataclass(frozen=True)
class PricedOrder:
    revenue: Decimal
    fee_base: Decimal
    marketplace_fees: Decimal
    advertising_allowance: Decimal
    return_allowance: Decimal
    contribution: Decimal
    margin: Decimal


def fee_base_for(revenue: Decimal, tax_rate: Decimal) -> Decimal:
    return money(revenue * (Decimal(1) + tax_rate))


def marketplace_fees_for(fee_base: Decimal) -> Decimal:
    if fee_base <= MOST_CATEGORIES_THRESHOLD:
        percentage = fee_base * MOST_CATEGORIES_RATE
    else:
        percentage = (
            MOST_CATEGORIES_THRESHOLD * MOST_CATEGORIES_RATE
            + (fee_base - MOST_CATEGORIES_THRESHOLD) * MOST_CATEGORIES_ABOVE_RATE
        )
    percentage = money(percentage)
    per_order = PER_ORDER_FEE_AT_OR_BELOW if fee_base <= PER_ORDER_THRESHOLD else PER_ORDER_FEE_ABOVE
    return percentage + per_order


def price_order(
    revenue: Decimal,
    supplier_cost: Decimal,
    tax_rate: Decimal,
    return_rate: Decimal,
) -> PricedOrder:
    if revenue <= 0:
        raise ValueError("revenue must be greater than 0")
    base = fee_base_for(revenue, tax_rate)
    fees = marketplace_fees_for(base)
    advertising = money(ADVERTISING_ALLOWANCE_RATE * base)
    returns = money(return_rate * revenue)
    contribution = money(revenue - supplier_cost - fees - advertising - returns)
    return PricedOrder(
        revenue=revenue,
        fee_base=base,
        marketplace_fees=fees,
        advertising_allowance=advertising,
        return_allowance=returns,
        contribution=contribution,
        margin=contribution / revenue,
    )


def _smallest_revenue(predicate) -> Decimal | None:
    lo = CENT
    hi = SEARCH_CEILING
    answer: Decimal | None = None
    for _ in range(64):
        if lo > hi:
            break
        mid = money((lo + hi) / 2)
        if mid < lo:
            mid = lo
        if mid > hi:
            mid = hi
        if predicate(mid):
            answer = mid
            hi = mid - CENT
        else:
            next_lo = mid + CENT
            if next_lo <= lo:
                break
            lo = next_lo
    return answer


def break_even_delivered_price(
    supplier_cost: Decimal, tax_rate: Decimal, return_rate: Decimal
) -> Decimal | None:
    return _smallest_revenue(
        lambda revenue: price_order(revenue, supplier_cost, tax_rate, return_rate).contribution
        >= 0
    )


def minimum_delivered_price(
    supplier_cost: Decimal, tax_rate: Decimal, return_rate: Decimal
) -> Decimal | None:
    def meets(revenue: Decimal) -> bool:
        order = price_order(revenue, supplier_cost, tax_rate, return_rate)
        return order.contribution >= TARGET_CONTRIBUTION and order.margin >= TARGET_MARGIN

    return _smallest_revenue(meets)


def maximum_supplier_cost(order_at_zero_cost: PricedOrder) -> Decimal | None:
    """Largest supplier cost, in cents, that still meets both profit targets."""
    room_for_seven = order_at_zero_cost.contribution - TARGET_CONTRIBUTION
    room_for_margin = order_at_zero_cost.contribution - (TARGET_MARGIN * order_at_zero_cost.revenue)
    raw = min(room_for_seven, room_for_margin)
    if raw < 0:
        return None
    cents = (raw / CENT).to_integral_value(rounding=ROUND_FLOOR)
    return cents * CENT


def _optional_money(value: object, name: str, default: Decimal | None = None) -> Decimal | None:
    try:
        parsed = parse_decimal(value)
    except ValueError as exc:
        raise ValueError(f"{name} {exc}") from exc
    if parsed is None:
        return default
    if parsed < 0:
        raise ValueError(f"{name} cannot be negative")
    return parsed


def _scenario_fields(prefix: str, order: PricedOrder | None, cost_up: PricedOrder | None, price_cut: PricedOrder | None) -> dict[str, object]:
    if order is None:
        return {
            f"{prefix}_revenue": None,
            f"{prefix}_fee_base": None,
            f"{prefix}_marketplace_fees": None,
            f"{prefix}_advertising_allowance": None,
            f"{prefix}_return_allowance": None,
            f"{prefix}_contribution": None,
            f"{prefix}_margin": None,
            f"{prefix}_contribution_after_10pct_price_cut": None,
            f"{prefix}_contribution_after_10pct_cost_increase": None,
        }
    return {
        f"{prefix}_revenue": order.revenue,
        f"{prefix}_fee_base": order.fee_base,
        f"{prefix}_marketplace_fees": order.marketplace_fees,
        f"{prefix}_advertising_allowance": order.advertising_allowance,
        f"{prefix}_return_allowance": order.return_allowance,
        f"{prefix}_contribution": order.contribution,
        f"{prefix}_margin": order.margin,
        f"{prefix}_contribution_after_10pct_price_cut": None if price_cut is None else price_cut.contribution,
        f"{prefix}_contribution_after_10pct_cost_increase": None if cost_up is None else cost_up.contribution,
    }


def _fail_if_not_yes(value: object, failure: str, failures: list[str]) -> None:
    if _token(value) not in YES:
        failures.append(failure)


def _fail_if_restricted(value: object, failure: str, failures: list[str]) -> None:
    if _blank(value) or _token(value) not in CLEAR:
        failures.append(failure)


def qualify(
    raw: dict[str, object],
    supplier_cost: Decimal | None,
    competitive: PricedOrder | None,
    inventory: Decimal | None,
) -> list[str]:
    failures: list[str] = []
    if competitive is None:
        if _blank(raw.get("competitive_delivered_price")):
            failures.append("competitive delivered price missing, so contribution was not calculated")
        elif supplier_cost is None:
            failures.append("supplier cost incomplete, so contribution was not calculated")
        else:
            failures.append("contribution was not calculated")
    else:
        if competitive.contribution < TARGET_CONTRIBUTION:
            failures.append("contribution under $7 at the competitive price")
        if competitive.margin < TARGET_MARGIN:
            failures.append("contribution margin under 20% at the competitive price")
        if competitive.contribution <= 0:
            failures.append("not profitable at the competitive price")
    units = _optional_money(raw.get("units_sold_30d"), "units_sold_30d")
    sellers = _optional_money(raw.get("distinct_sellers"), "distinct_sellers")
    if units is None or units < 30:
        failures.append("completed sales in the previous 30 days unconfirmed or under 30")
    if sellers is None or sellers < 3:
        failures.append("distinct sellers with completed sales unconfirmed or under 3")
    _fail_if_not_yes(raw.get("exact_match"), "exact product match not confirmed", failures)
    if inventory is None or inventory <= 0:
        failures.append("supplier inventory not confirmed available")
    _fail_if_not_yes(raw.get("single_unit_fulfillment"), "single-unit fulfillment not confirmed", failures)
    _fail_if_not_yes(raw.get("ebay_resale_authorization"), "eBay resale authorization not confirmed", failures)
    _fail_if_not_yes(
        raw.get("shipping_handling_acceptable"),
        "shipping and handling not confirmed acceptable",
        failures,
    )
    _fail_if_not_yes(raw.get("returns_manageable"), "return policy not confirmed manageable", failures)
    restriction_failures = 0
    before = len(failures)
    _fail_if_restricted(raw.get("map_restrictions"), "MAP restriction unresolved", failures)
    _fail_if_restricted(raw.get("ip_restrictions"), "brand or IP restriction unresolved", failures)
    _fail_if_restricted(raw.get("marketplace_restrictions"), "marketplace restriction unresolved", failures)
    restriction_failures = len(failures) - before
    if restriction_failures:
        pass
    return failures


def analyze_row(raw: dict[str, object]) -> dict[str, object]:
    schedule = _token(raw.get("category_fee_schedule")) or FEE_SCHEDULE
    if schedule != FEE_SCHEDULE:
        raise ValueError(
            f"category_fee_schedule {schedule!r} is outside the verified no-store schedule"
        )
    tax_rate = parse_rate(raw.get("sales_tax_rate"), ASSUMED_SALES_TAX_RATE, "sales_tax_rate")
    return_rate = parse_rate(
        raw.get("return_allowance_rate"),
        MINIMUM_RETURN_ALLOWANCE_RATE,
        "return_allowance_rate",
    )
    if return_rate < MINIMUM_RETURN_ALLOWANCE_RATE:
        return_rate = MINIMUM_RETURN_ALLOWANCE_RATE

    wholesale = _optional_money(raw.get("wholesale_unit_price"), "wholesale_unit_price")
    shipping = _optional_money(raw.get("supplier_shipping"), "supplier_shipping")
    processing = _optional_money(raw.get("order_processing_fee"), "order_processing_fee")
    other = _optional_money(raw.get("supplier_other_costs"), "supplier_other_costs")
    supplier_cost = None
    if None not in (wholesale, shipping, processing, other):
        supplier_cost = money(wholesale + shipping + processing + other)

    historical_revenue = _optional_money(
        raw.get("median_sold_price_including_shipping"),
        "median_sold_price_including_shipping",
    )
    competitive_revenue = _optional_money(
        raw.get("competitive_delivered_price"),
        "competitive_delivered_price",
    )
    inventory = _optional_money(raw.get("available_inventory"), "available_inventory")

    def scenario(revenue: Decimal | None, cost: Decimal | None) -> PricedOrder | None:
        if revenue is None or cost is None or revenue <= 0:
            return None
        return price_order(revenue, cost, tax_rate, return_rate)

    historical = scenario(historical_revenue, supplier_cost)
    competitive = scenario(competitive_revenue, supplier_cost)
    historical_cut = scenario(
        None if historical_revenue is None else money(historical_revenue * Decimal("0.90")),
        supplier_cost,
    )
    competitive_cut = scenario(
        None if competitive_revenue is None else money(competitive_revenue * Decimal("0.90")),
        supplier_cost,
    )
    higher_cost = None if supplier_cost is None else money(supplier_cost * Decimal("1.10"))
    historical_cost_up = scenario(historical_revenue, higher_cost)
    competitive_cost_up = scenario(competitive_revenue, higher_cost)

    break_even = None
    minimum_price = None
    max_cost = None
    if supplier_cost is not None:
        break_even = break_even_delivered_price(supplier_cost, tax_rate, return_rate)
        minimum_price = minimum_delivered_price(supplier_cost, tax_rate, return_rate)
    if competitive_revenue is not None and competitive_revenue > 0:
        zero_cost = price_order(competitive_revenue, Decimal(0), tax_rate, return_rate)
        max_cost = maximum_supplier_cost(zero_cost)

    failures = qualify(raw, supplier_cost, competitive, inventory)
    result: dict[str, object] = {
        "supplier_cost": supplier_cost,
        "sales_tax_rate_used": tax_rate,
        "return_allowance_rate_used": return_rate,
        "break_even_delivered_price": break_even,
        "minimum_delivered_price_for_targets": minimum_price,
        "maximum_supplier_cost_at_competitive_price": max_cost,
        "qualification": PASS if not failures else FAIL,
        "failed_criteria": "; ".join(failures),
    }
    result.update(_scenario_fields("historical", historical, historical_cost_up, historical_cut))
    result.update(_scenario_fields("competitive", competitive, competitive_cost_up, competitive_cut))
    return result


def load_products(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise SheetError(f"Input file not found: {path}")
    frame = pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False)
    renamed = []
    for column in frame.columns:
        text = str(column).strip().lower().replace("-", "_").replace(" ", "_")
        while "__" in text:
            text = text.replace("__", "_")
        renamed.append(text)
    if len(set(renamed)) != len(renamed):
        raise SheetError("Two columns normalize to the same name.")
    frame.columns = renamed
    missing = [column for column in ("product_name", "wholesale_unit_price") if column not in frame.columns]
    if missing and len(frame) > 0:
        raise SheetError("Missing required columns: " + ", ".join(missing))
    for column in RAW_COLUMNS:
        if column not in frame.columns:
            frame[column] = ""
    return frame


def analyze(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    kept: list[dict[str, object]] = []
    excluded: list[dict[str, object]] = []
    for position, record in enumerate(frame.to_dict(orient="records"), start=2):
        if all(_blank(record.get(column)) for column in RAW_COLUMNS):
            continue
        try:
            calculated = analyze_row(record)
        except ValueError as exc:
            excluded.append({"row_number": position, "reason": str(exc), **record})
            continue
        kept.append({**{column: record.get(column, "") for column in RAW_COLUMNS}, **calculated})
    columns = [*RAW_COLUMNS, *CALCULATED_COLUMNS]
    analysis = pd.DataFrame(kept, columns=columns)
    excluded_frame = pd.DataFrame(excluded)
    return analysis, excluded_frame


def decision_for(passing: int, evaluated: int) -> str:
    if evaluated < 100:
        return "withheld"
    if passing <= 4:
        return "NO-GO"
    if passing <= 14:
        return "INCONCLUSIVE"
    return "CONDITIONAL GO"


def summary_frame(analysis: pd.DataFrame, excluded: pd.DataFrame) -> pd.DataFrame:
    evaluated = int(len(analysis))
    passing = int((analysis["qualification"] == PASS).sum()) if evaluated else 0
    decision = decision_for(passing, evaluated)
    rows = [
        ("products_priced", evaluated),
        ("products_excluded_for_bad_input", int(len(excluded))),
        ("products_passing", passing),
        ("decision", decision),
        (
            "decision_rule",
            "After the original 100-product sample: 0-4 passing is NO-GO, "
            "5-14 is INCONCLUSIVE, 15 or more is CONDITIONAL GO. "
            "Fewer than 100 priced products withholds the decision.",
        ),
        ("sales_tax_rate_assumption", str(ASSUMED_SALES_TAX_RATE)),
        ("advertising_allowance_rate", str(ADVERTISING_ALLOWANCE_RATE)),
        ("minimum_return_allowance_rate", str(MINIMUM_RETURN_ALLOWANCE_RATE)),
        ("fee_schedule", FEE_SCHEDULE),
        (
            "model_note",
            "Contribution uses the competitive delivered price for the pass/fail gates. "
            "Historical median price is reported beside it. Missing observations fail.",
        ),
    ]
    return pd.DataFrame(rows, columns=["metric", "value"])


def write_workbook(path: Path, analysis: pd.DataFrame, excluded: pd.DataFrame, summary: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        analysis.to_excel(writer, sheet_name="analysis", index=False)
        excluded.to_excel(writer, sheet_name="excluded", index=False)
        summary.to_excel(writer, sheet_name="summary", index=False)
        for worksheet in writer.book.worksheets:
            worksheet.freeze_panes = "A2"
            if worksheet.max_row >= 1 and worksheet.max_column >= 1:
                worksheet.auto_filter.ref = worksheet.dimensions


def run(products_path: Path, workbook_path: Path) -> int:
    frame = load_products(products_path)
    analysis, excluded = analyze(frame)
    summary = summary_frame(analysis, excluded)
    write_workbook(workbook_path, analysis, excluded, summary)
    decision = summary.loc[summary["metric"] == "decision", "value"].iloc[0]
    print(f"priced {len(analysis)} row(s); excluded {len(excluded)}; decision {decision}")
    print(f"workbook {workbook_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Price data/products.csv with the study's contribution model."
    )
    parser.add_argument("--products", type=Path, default=None)
    parser.add_argument("--xlsx", type=Path, default=None)
    args = parser.parse_args(argv)
    root = repo_root()
    products_path = args.products or (root / "data" / "products.csv")
    workbook_path = args.xlsx or (root / "reports" / "product_analysis.xlsx")
    try:
        return run(products_path, workbook_path)
    except SheetError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
