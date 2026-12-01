# Research log

Times are America/Indianapolis.

## 2026-11-30

Step 1 only. No catalog sample.

Read `Thesis.md` and checked the public eBay and Wholesale2B pages listed in `data/sources.csv`. The fee schedule, the dropshipping rule, the free Wholesale2B browse account, the paid plan prices, and the 5% order-handling fee are recorded in `methodology.md` as verified or as labeled assumptions.

Did not sign in to Wholesale2B or eBay. Did not create an account, a listing, or a subscription. Did not collect a product price or a sold-count.

Opened the Wholesale2B homepage in Chrome. It showed Login, Signup, and a free-trial popup. The page behind the popup is marketing, including a few promotional sample prices. Those prices were not copied into `data/products.csv`.

The numbers that can be checked without an account are in `data/platform_fees.csv`, `data/access.csv`, `data/fee_examples.csv`, and `reports/step1_platform_economics.xlsx`.

Blockers before any sample:

- Wholesale2B shows wholesale prices only after a free account sign-in. The public pages confirm that the browse account has no charge and does not need a credit card. They do not show a usable catalog.
- eBay Product Research is inside Seller Hub. The October 2024 seller update says desktop opt-in requires at least one completed sale. This study is not allowed to create a listing to unlock that. Need to know whether the existing account already has a sale.
- The account's monthly selling limit is visible only in Seller Hub. It was not copied from a secondary page.
- Supplier shipping, restocking, return shipping, MAP, and eBay authorization are per supplier. They are not on the Wholesale2B marketing pages.

The sampling procedure in `methodology.md` is a proposal. It has not been approved and it has not been run.

`data/products.csv` and `data/sample_manifest.csv` are headers only, on purpose.

## 2026-11-30 — agent roles

Added three project subagents and `AGENTS.md`. No catalog was opened. No account was created. The sampling procedure is still a proposal.

File ownership stays on the existing sheets. Supplier observations and eBay observations share `data/products.csv` in separate columns. The calculator already reads that file, so a second raw workbook was not created.
