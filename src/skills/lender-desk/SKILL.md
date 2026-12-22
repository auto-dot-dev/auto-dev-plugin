---
name: lender-desk
description: Checks vehicles and deals for auto lenders with the Auto.dev tools. Use when someone at a bank, credit union, finance company, buy-here-pay-here lot or loan servicer asks what collateral is worth, wants loan to value or an advance checked, wants a buyer's order or loan contract checked before funding, wants to confirm the vehicle matches the application, wants a loan book or portfolio revalued, or needs a price for a repossession or lease return. Also use when a buyer uploads a purchase contract and asks if the numbers add up. Not for a shopper asking if a price is fair (deal-check). Never decides credit.
---

# Lender desk

Is this the car on the application, what is it worth today, and do the numbers add up? You supply evidence. The lender decides.

Never ask for a credit score, income, name or account number, and never say whether to approve someone. If a file has them, don't send them to
any tool or repeat them. Judge the car and the arithmetic, never the borrower or their neighborhood.

## 1. Is it the right car?

`auto_decode` the VIN. Compare year, make, model, trim, engine and drivetrain with the application, and the VIN across every document. A VIN that
differs between documents, or a bad check digit, stops the review: have it read off the car.

Watch for a higher trim or options than the car has, which inflates its value. When `ambiguous` is true or options were added to the
value, check `auto_build`; `catalog` there is what the style ships with, not proof. Compare the stated mileage with the dealer's listing if there is one.
Run `auto_open_recalls` too: a do-not-drive recall stops funding until it's repaired.

## 2. What is it worth?

- **Lending value:** `auto_values` with real `mileage`, the buyer's `zip` and `condition`. Condition not given? Use `Average`, say so, and list it as missing: the
  tool's own default is Clean, which flatters the loan. Use the figure the lender's policy names. If they don't
  say, show `wholesale` and `retail`, and work from `wholesale`: it's nearer what a repossession brings. When `prices` is null,
  the VIN fits several styles: choose with the documents, then send `style`.
- **Local check:** like cars for sale nearby. A price above the usual range and over 5% above `market` needs a
  reason. When book retail and `market` (or, with too few cars, the closest clean asking prices)
  differ by over 10%, show both.

{{market}}

If `auto_values` isn't available, loan to value against local asking prices is a best case: say it's retail asking, and that
wholesale is lower.

## 3. Check a deal

Read the uploaded documents first and ask only for what's missing. Then recompute it, independent of the paperwork:

```
python3 scripts/loan.py --price 31800 --taxes-fees 2240 --doc-fee 350 --addons 900 --down 2500 --trade 8000 --payoff 9100 \
  --apr 8.4 --term 66 --quoted-payment 655 --quoted-financed 33890 --value WHOLESALE --max-ltv 115
```

Use the lender's limits. Don't supply your own; say the limit wasn't given. Compare taxes and fees with `auto_taxes` at the buyer's
registration ZIP code, sending the contract's `price`, `docFee`, `tradeIn` and `dealType` (`"finance"` for a loan); its total leaves the doc fee out. If they differ, see whether leaving out the
trade-in credit, or counting the doc fee on both lines, explains it. Then give the first status that fits, and list what falls under the others:

| Status | When |
| --- | --- |
| Stop | VIN doesn't match or decodes to another car; branded title; a do-not-drive recall |
| Fix first | Over the lender's limit; payment, amount financed or totals don't match; taxes and fees off by more than $50 or 2% of them, whichever is larger; price well above like cars |
| Missing | A document, the title, insurance, or a check you couldn't run, such as recalls |
| Numbers check out | Everything above was checked and is fine. It isn't an approval |

Most useful check: a quoted payment above what the terms give means more is in the loan, the rate differs, or the first payment is later than a month. The script does
monthly payments only, so work weekly or biweekly ones out separately. Ask
for the itemized amount financed. Call it a mismatch, never fraud. You can't tell whether a document is genuine.

For a buyer checking their own contract: same steps, plain words, then the exact line to send the dealer. Add-ons are optional.

## 4. A loan book

Columns: `row`, VIN, mileage, value today (which figure), balance, loan to value, change since last time, status. Use each
vehicle's real mileage; with none, mark it and don't guess. Total the balance over the lender's limit, then list the worst first. Group by
make, model or year when they want concentration. One date shows today's value, not a trend: keep the file and compare next time.

{{batch}}

{{claude}}
**Cost** for each vehicle: `auto_decode` {{price:decode}} and `auto_values` {{price:values}} on Growth; a full deal check adds `auto_taxes` {{price:taxes}} and
`auto_open_recalls` {{price:openrecalls}} on Scale ({{prices_date}}).
{{end}}

## 5. A repossession or return

`wholesale` at an honest `condition` for an auction sale; `usual_low` from like cars for a retail one, less reconditioning, transport and
fees. Check open recalls before it's sold. For a lease return, compare the contract's residual with both.

## 6. Answer

Status and the one fact behind it first. Then the money, top to bottom, so every dollar shows; loan to value with the figure
used; what doesn't match; what was checked and is fine; what's missing. Date it. Estimates, not an appraisal, and not legal or
credit advice. No tool shows title, liens, theft or odometer history: ask for the title and a history report.

{{limits}}
