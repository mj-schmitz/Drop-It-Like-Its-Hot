#!/usr/bin/env python3
"""Combine the Step 1 CSVs into one workbook. The CSVs remain the source."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SHEETS = {
    "platform_fees": ROOT / "data" / "platform_fees.csv",
    "access": ROOT / "data" / "access.csv",
    "fee_examples": ROOT / "data" / "fee_examples.csv",
    "sources": ROOT / "data" / "sources.csv",
}


def main() -> int:
    destination = ROOT / "reports" / "step1_platform_economics.xlsx"
    destination.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(destination, engine="openpyxl") as writer:
        for name, path in SHEETS.items():
            frame = pd.read_csv(path, dtype=str, encoding="utf-8-sig", keep_default_na=False)
            frame.to_excel(writer, sheet_name=name, index=False)
            sheet = writer.sheets[name]
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for column in sheet.columns:
                width = max(len(str(cell.value or "")) for cell in column)
                sheet.column_dimensions[column[0].column_letter].width = min(max(width + 2, 18), 80)
    print(destination)
    return 0


if __name__ == "__main__":
    sys.exit(main())
