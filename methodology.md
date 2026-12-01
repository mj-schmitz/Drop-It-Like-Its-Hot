# Methodology

The study question is whether legitimate wholesale dropshipping on eBay is viable as a side business. `Thesis.md` is the brief. This file records the model, the Step 1 evidence, and the sampling procedure that is waiting for approval.

Nothing in `data/products.csv` is market data yet. The sheet has a header and no rows.

## Verified facts

Checked 2026-11-30. Each claim is also a row in `data/sources.csv`.

eBay, for a seller without a Store, charges most categories 13.6% of the total amount of the sale up to $7,500 and 2.35% on the portion above $7,500, plus $0.30 per order at $10.00 or less and $0.40 per order above $10.00. The total amount includes the item price, shipping collected from the buyer, and sales tax. eBay's own example is a $400 item, free shipping, and 6% sales tax: the fee base is $424 and the final value fee is $58.06. The first 250 listings in a month have a $0 insertion fee. After that, insertion is $0.35. Insertion is not part of the per-order contribution below, because this study has no listings.

Wholesale fulfillment is allowed. Buying the item from a retailer after the eBay sale is not. Product Research is free inside Seller Hub. Sourcing Insights requires a Basic Store or higher and is out of scope. The October 2024 seller update says desktop Seller Hub opt-in requires at least one completed sale.

A free Wholesale2B account can browse products and wholesale prices. It does not require a credit card. Paid plans are separate: the pricing page lists the eBay integration at $49.99 per month and a data download plan at $99.99 per month. If Wholesale2B handles the supplier order, its help page says it adds 5% to the wholesale order. The page does not define whether shipping is inside that 5%. A $2 per-order fee applies only to an optional bulk-entry service at 30 or more orders a day.

Selling limits are account-specific. The English help page reviewed on this date says to read them in Seller Hub. It does not publish one number for every new account.

## Assumptions, labeled as assumptions

- Buyer sales tax is 7% of revenue unless a row sets `sales_tax_rate`. eBay's fee example uses 6%. Seven percent is the study standard from `Thesis.md`, not a measured tax rate.
- The advertising allowance is 5% of the same total-amount fee base eBay uses for Promoted Listings. It is a cushion, not an ad that has run. Promoted Listings itself is charged only after a click and a sale.
- The return allowance is at least 3% of revenue (item price plus buyer-paid shipping, not including tax). A higher rate on the row replaces it. A lower rate is raised to 3%.
- One unit is one order, so the model charges the full per-order fee to that unit.
- The seller is US-registered and the buyer delivery address is in the US. The 1.65% international fee is not included.
- The seller is not Below Standard, so the extra performance final value fee is not included.
- Sales tax on eBay's own fees, which eBay says can apply in Hawaii, New Mexico, South Dakota, Texas, Washington, and West Virginia, is not included. The seller's state is not recorded.
- The five sample groups use the no-Store "most categories" schedule, including ordinary parts in eBay Motors Parts & Accessories. A product in a special fee category must not be left on that default. The calculator rejects any other `category_fee_schedule`.
- Store subscription rates are lower and are not used. No Store subscription is approved.
- The Wholesale2B 5% handling fee is not inserted automatically. If that fulfillment path is the one under test, the dollar amount goes in `order_processing_fee`.
- Blank supplier shipping, processing, or other cost means the cost is unknown. It is not treated as zero.

## Contribution model

Revenue is the delivered price: item price plus buyer-paid shipping. Historical revenue is `median_sold_price_including_shipping`. The price used for pass/fail is `competitive_delivered_price`.

Supplier cost is wholesale unit price plus supplier shipping plus order processing plus other unavoidable supplier costs.

Fee base is revenue × (1 + sales tax rate), rounded to the cent.

Marketplace fees are the most-categories percentage on that fee base, rounded to the cent, plus the per-order fee.

Advertising allowance is 5% of the fee base, rounded to the cent.

Return allowance is the return rate times revenue, rounded to the cent.

Contribution is revenue minus supplier cost minus marketplace fees minus the advertising allowance minus the return allowance.

Contribution margin is contribution divided by revenue.

The workbook also reports contribution after a 10% delivered-price cut and after a 10% supplier-cost increase, the break-even delivered price, the lowest delivered price that produces both $7 contribution and a 20% margin, and the highest supplier cost that still meets both targets at the competitive price.

## Pass rule

A row passes only when every item below is true. A blank or unknown value fails that item. The workbook lists every failure, not only the first.

- Contribution at the competitive delivered price is at least $7.
- Contribution margin at that price is at least 20%.
- Contribution at that price is greater than zero.
- At least 30 completed sales in the previous 30 days.
- At least 3 distinct sellers with completed sales.
- `exact_match` is `yes`.
- `available_inventory` is a number greater than zero.
- `single_unit_fulfillment` is `yes`.
- `ebay_resale_authorization` is `yes`.
- `shipping_handling_acceptable` is `yes`. This is a recorded judgment after reading the supplier's handling time and delivery estimate. The sheet does not invent a day limit.
- `returns_manageable` is `yes`. This is a recorded judgment after reading the restocking fee and who pays return shipping.
- `map_restrictions`, `ip_restrictions`, and `marketplace_restrictions` are each `none` or `no`.

The go / no-go counts in `Thesis.md` run only after 100 priced products. Fewer than that, the workbook decision is `withheld`.

## What is free, and what is blocked

| Need | Access on 2026-11-30 |
| --- | --- |
| eBay fee schedule, dropshipping policy, Product Research description | Public |
| Wholesale2B plan prices, free-account terms, 5% handling-fee explanation | Public |
| Wholesale unit price, supplier shipping, stock, handling, returns, MAP, and eBay authorization for a real product | Free Wholesale2B account. Sign-in required. The public homepage on 2026-11-30 was a signup page, not a catalog. |
| Completed eBay sales, median sold price, seller counts | Seller Hub Product Research. Sign-in required. Desktop opt-in, per the October 2024 update, requires one prior sale. |
| Sourcing Insights, an eBay Store, a Wholesale2B selling plan | Paid. Not approved. |

## Proposed sample procedure

Not approved. Not started.

After sign-in, and only after this procedure is accepted:

1. For each of the five groups in `Thesis.md`, open that Wholesale2B category and set the sort to a stable catalog key if one exists (product ID or SKU ascending). If the only orders are featured, relevance, or best-seller, do not use them. Capture the visible product identifiers in catalog order and draw a seeded sample instead. Write down the sort or the seed in `research_log.md` before saving any rows.
2. Take the first 20 products in that sequence for the group. Do not skip products with missing identifiers, no stock, no price, or a resale restriction. Those rows stay in the sample and fail later.
3. Save all 100 rows to `data/sample_manifest.csv` and the matching raw fields to `data/products.csv`. Lock the manifest before opening Product Research.
4. Then, for each locked row, record the eBay observations in the remaining columns. Do not replace a weak product with a different one.
5. Run `python3 scripts/calculate_profitability.py` and commit the sheet, the workbook, and the source log together.

Active listing prices are not a substitute for completed sales. A missing Product Research field stays blank.

## Financial tiers

These labels describe contribution at the competitive delivered price. They do not replace the pass rule. `research/profitability.py` still scores only the $7 and 20% targets. It does not write a tier column yet.

- Tier A: contribution at least $7 and margin at least 20%.
- Tier B: contribution at least $4 and margin at least 12%, and the row is not Tier A.
- Tier C: contribution at least $2 and margin at least 8%, and the row is not Tier A or B.
- Tier D: anything below Tier C.

A fully qualified product meets the whole pass rule. That includes Tier A economics plus demand, an exact match, inventory, fulfillment, authorization, handling, returns, and clear restrictions. The go / no-go counts use fully qualified products only. Tiers B and C are reported separately and are not treated as expected sales.
