# Operating manual

This file is the shared brief for the lead agent and the three specialists. `Thesis.md` is the study brief. `methodology.md` is the model, the verified fees, and the sampling procedure. Do not restate those documents inside a subagent prompt. Read them.

The business is not viable until the locked 100-product sample says otherwise. Budget is $0. No subscriptions, purchases, listings, business registration, or storefront.

## Roles

| Agent | Job | Writes |
| --- | --- | --- |
| Lead (this conversation) | Plan work, delegate, review findings, append the source log and research log | `research_log.md`, `data/sources.csv`, and this file when the user changes the operating rules |
| `/supplier-researcher` | Wholesale catalog, shipping, inventory, supplier policies, resale authorization | `data/sample_manifest.csv` before lock, supplier columns in `data/products.csv`, `data/suppliers.csv` |
| `/market-researcher` | Completed eBay sales, exact matches, sold prices, competition | eBay columns in `data/products.csv`, only after the manifest is locked |
| `/financial-analyst` | Validation, contribution math, tests, reports | `scripts/`, `research/`, `tests/`, `reports/` |

Specialists return new source rows in their summary. The lead appends those rows to `data/sources.csv`. Two specialists must not edit the same file in one pass.

Cursor's built-in browser subagent does the page interaction. These specialists decide what to record. They do not invent a second browser tool.

## Order of work

1. Platform fees and access. Already started. See `methodology.md` and `reports/step1_platform_economics.xlsx`.
2. User approves the sampling procedure.
3. Supplier researcher draws the 100-product sample and locks `data/sample_manifest.csv`.
4. Market researcher fills eBay columns for that locked list.
5. Financial analyst prices the sheet and writes the report.
6. Lead reviews conflicts and states the go / no-go result. Fewer than 100 priced products means the decision stays withheld.

Supplier and market policy checks can run in parallel before the sample. The 100-product eBay study cannot start before the manifest is locked.

## Sample

Five groups, 20 products each: replacement parts, pet supplies, tools and workshop accessories, home and garden, RV accessories. Lock the manifest before opening eBay Product Research. Do not drop a product that lacks a price, an identifier, stock, or resale permission. Those rows fail later.

## Money

Use the contribution model in `methodology.md`. The implementation is `research/profitability.py`.

Financial tiers describe contribution at the competitive delivered price. They are not the pass rule.

| Tier | Contribution | Margin |
| --- | --- | --- |
| A | at least $7 | at least 20% |
| B | at least $4 | at least 12% |
| C | at least $2 | at least 8% |
| D | below Tier C | below Tier C |

A fully qualified product meets every item in the pass rule, including Tier A economics. The decision counts fully qualified products only:

- Fewer than 5: no-go.
- 5–14: inconclusive.
- 15 or more: a possible small live test, still subject to approval.

Report Tier B and Tier C products separately. Do not treat them as expected sales, and do not assume this store can capture the market's sold count.

## Evidence

Prefer official eBay and supplier pages. Record the URL and the date. Label assumptions. Active listing prices are not sold prices. Do not bypass a login wall. Ask the user to sign in, then continue from the page they opened.

## Credentials

Do not commit `.env` files, cookies, browser profiles, tokens, or files under `data/private/`. Research CSVs in `data/` stay in git. Private account exports do not.
