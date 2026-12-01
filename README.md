# Drop-It-Like-Its-Hot

Feasibility study of legitimate wholesale dropshipping on eBay. The business model is treated as not viable until a locked 100-product sample shows otherwise.

Status: Step 1, platform economics. No product sample has been collected. No go / no-go decision has been made.

Open `reports/step1_platform_economics.xlsx`. The same rows are in:

- `data/platform_fees.csv` — verified fees and the labeled study allowances
- `data/access.csv` — what is already recorded and what is blocked
- `data/fee_examples.csv` — eBay's published fee example, plus that example at the 7% tax assumption
- `data/sources.csv` — URL, date, and evidence status

The study rules are in [Thesis.md](Thesis.md). The model and the sampling proposal are in [methodology.md](methodology.md). Who writes which file is in [AGENTS.md](AGENTS.md). Session notes are in [research_log.md](research_log.md).

## Agents

The open Cursor chat is the lead. Specialists live in `.cursor/agents/` and start with a clean context, so the lead must point them at `AGENTS.md`.

| Invoke | Role |
| --- | --- |
| `/supplier-researcher` | Wholesale catalog, shipping, inventory, supplier policies |
| `/market-researcher` | Completed eBay sales for the locked sample |
| `/financial-analyst` | Validation, contribution math, tests, reports |

Ask for supplier and market policy checks in one message when they can run together. eBay product research waits until `data/sample_manifest.csv` is locked. The browser subagent built into Cursor handles page interaction. Do not start that research until you choose to.

## Files

| File | Role |
| --- | --- |
| `data/sample_manifest.csv` | The 100-product sample, locked before any eBay research |
| `data/products.csv` | Raw product observations |
| `data/suppliers.csv` | Supplier policy observations |
| `data/sources.csv` | Source URL, date, and whether the claim is verified |
| `reports/product_analysis.xlsx` | Calculated contribution and pass/fail, written by the script |
| `reports/feasibility_report.md` | Findings after the sample is evaluated |

Rebuild the workbook after a CSV edit:

```bash
.venv/bin/python scripts/build_step1_workbook.py
```

## Price a product sheet later

```bash
.venv/bin/python scripts/calculate_profitability.py
```

The script reads `data/products.csv` and writes `reports/product_analysis.xlsx`. Blank cost or market fields stay blank. They are not filled with zeros, and they cannot produce a pass.

Install the pinned Python packages into `.venv` with:

```bash
bash scripts/install-research-tools.sh
.venv/bin/python -m pytest
```
