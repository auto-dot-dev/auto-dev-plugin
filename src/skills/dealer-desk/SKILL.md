---
name: dealer-desk
description: Runs a car dealer's or wholesale buyer's daily work with the Auto.dev tools. Use when someone at a dealership, dealer group, auction or wholesaler asks what to pay or bid for a car, wants a trade appraised or an auction run list priced, wants a used car or the whole lot priced to market, asks what to reprice, which units are aging or what to stock, wants to know how they compare with competitors or what changed on another lot, needs a vehicle description written or a payment desked, or wants a morning lot check. Not for a shopper judging a dealer's price (deal-check) or shopping for themselves (find-cars).
---

# Dealer desk

A manager wants a number they can act on in a minute and defend. Lead with the number and the move; put the method in one line.

## 1. Know the store once

You need the store's name or website, ZIP code and the radius its shoppers search (50 miles if they don't say). For buying, also
reconditioning, pack, transport, auction fees and target gross. Ask only for what this job needs, in one question. Never invent these:
if they don't know one, show the line blank. Offer a short store profile they can paste into this project's instructions, so nobody types it twice.

## 2. The market for a car

{{market}}

Add `--not-dealer "Dealer Name"` so the store isn't compared with itself.

## 3. The jobs

**Appraise a trade, or set a bid.** `auto_decode` first; settle `ambiguous` trims before pricing. Then:

```
expected sale price   usual_low to market, less the store's usual discount from asking
less reconditioning, pack, transport, auction or buy fees, target gross
= the most to pay
```

Lead with the `usual_low` version unless they say they'll wait for full market. Then check `wholesale` from `auto_values`, with real
`mileage` and an honest `condition`: it's nearer what other dealers pay. Open at the lower of the two, and never go above the most to pay. Show `tradeIn` as
what the customer may see elsewhere. If this very car is already for sale for less than the expected sale
price, use its asking price instead and lead with that bid. If a close like car asks no more than the expected sale price, say so: the customer will find it. Condition not given? Use `Average` and say so; the tool's own default is Clean.

**Too few like cars to price it?** Add up their costs and gross, and say the most to pay is what they'd sell it for less that total. Show it worked at the closest
`closest` asking price, and at this car's own if it's for sale. Give `wholesale` with the sale price it would need, never as the bid. Then ask what they'd sell it for. Add open recalls (`auto_open_recalls`), and how many like cars are already for
sale nearby. With an accident or a title brand, plan below `usual_low`. A walk-around decides condition; no tool sees it.

**Run list.** One row per car: most to pay, expected sale price, like cars nearby, recall flag, and Bid, Careful or Pass. Pull each
year, make, model and trim once, not once per VIN. Pass where there are too few like cars to price, unless they know the car.
Sort by room between the likely wholesale price and the most to pay.

**Price a car, or the lot.** Get the lot's cars from `auto_listings` with `dealerId`, `dealerDomain` or `dealerName`
(`dealerName` also brings similar names: keep only the right store), `used: "true"`, `limit: "20"`, every page. Pull each year,
make, model and trim's market once, then:

```
python3 scripts/market.py *.json --rank --dealer "Dealer Name"
```

It lists the lot's cars, dearest against the market first. Call one overpriced only above the usual range and over 5% above
`market`. Cars at the end of `cars` with no `verdict` (`no_verdict` counts them) are priced on judgment: say so.

**Aging.** Group that result by `days_listed` (0-30, 31-60, 61-90, over 90). Aged and above market: give the price that reaches
`market`, or `usual_low` to move it now. Aged and already at market: price isn't the problem, so check photos, the description and the trim in the
listing. Use the store's own days in stock when they have them; `days_listed` counts from when Auto.dev first saw the car.

**Competitors.** Run the lot job for each store and compare count, price against market and days listed. To see what
changed, keep the saved answers: `python3 scripts/market.py today-*.json --before last-*.json` shows new, gone and repriced cars. Gone
may mean sold or just taken down.

**What to stock.** Count like listings by model and trim, with price range and days listed. That's supply. No tool shows
sales, so never claim demand, turn rate, days' supply or units sold.

**Morning check.** The lot job, then at most five lines: what to reprice and to what, what turned 60 days, which competitor
undercut which car, any do-not-drive recall. Compare with last time when they have that file. If this app can schedule tasks, offer it.

**Find cars to buy, or dealers to call.** `auto_dealers` by `zip` and `radius`, or `state` and `make`, then read each store by `id`:
`usedInventory` and `avgDomUsed` show who is sitting on stock. An auction or wholesaler can call them about consigning; a dealer
can offer to buy. They make the call.

**Write the description.** Read `references/vehicle-ads.md` first.

**Desk a payment.** `auto_payments` or `auto_taxes` once with the buyer's registration ZIP code, `docFee`, `tradeIn` and `downPayment`.
On `auto_taxes` add `dealType`: `"finance"`, or `"lease"` with `residual`, `rate` and `months`.
Then change terms without more lookups:

```
python3 scripts/loan.py --price 31800 --taxes-fees 2240 --doc-fee 350 --down 2500 --trade 8000 --payoff 9100 --apr 8.4 --term 66
python3 scripts/loan.py --financed 32990 --terms 48,60,72 --aprs 6.9,7.9,8.9
```

`totalTaxesAndFees` leaves the doc fee out, so add it once. Show negative equity on its own line, and the total of payments beside any payment. Use the lender's rate when they have it; otherwise say it's typical for a 750 credit score.
Quote the same terms to every customer in the same position. Don't draft an ad that states a payment, rate or down payment:
those need disclosures the store's compliance people must write. California adds its own rules for prices and
payments quoted to a buyer (the CARS Act, since October 1, 2026): use the store's approved forms there.

**Before it's sold.** `auto_open_recalls` at intake and before delivery. A new car can't be delivered with an open recall under
federal law; for a used one, follow the store's policy, hold anything marked `parkIt` or `parkOutSide`, and
tell the buyer about any open recall, above all when the ad says inspected or certified.

{{batch}}

{{claude}}
**Cost.** On Growth: listings {{price:listings}} a page; per car, `auto_decode` {{price:decode}}, `auto_specs` {{price:specs}}, `auto_payments` {{price:payments}}, `auto_values` {{price:values}}, `auto_build` {{price:build}}. On Scale, `auto_taxes`
{{price:taxes}} and `auto_open_recalls` {{price:openrecalls}} ({{prices_date}}).
{{end}}

## 4. Answer

- One car: the number, the usual range, how many like cars within how far, three to five of the closest, and what's still open.
- Several: one table, one row per car, sorted by the decision, totals first. Offer a spreadsheet for long ones.
- Numbers from the store (reconditioning, pack, gross) are labelled as theirs. Keep them out of anything a customer will see.

{{limits}}
