---
name: market-report
description: Describes a slice of the US car market from live dealer listings with the Auto.dev tools. Use when an analyst, automaker, investor, journalist, lender or dealer group wants supply, typical asking prices, mileage, trim mix, new against used, days listed or who holds the stock for a model, segment or region; wants cities, states or models compared; wants a dealer landscape or territory list; or wants to see what changed since an earlier look. Not for one shopper's price question (find-cars), one car (deal-check) or one dealer's own lot (dealer-desk). It has asking prices, not sales.
---

# Market report

A dated picture of what's for sale and at what price. It can be quoted only if it says how it was drawn.

## 1. Pin the question

Vehicles (make, model, years, trims), new or used, area (ZIP code and radius, or states), and what they'll do with the answer. If it's
broad ("used trucks"), pick a definition, say it, and go. Never mix new and used in one price.

## 2. Draw it fairly

Each answer holds 20 listings and gives no total, so plan the pages and say how many. Above 25, wait for a yes.

- **Small enough to read whole** (up to about ten pages): every page, `sort: "miles.asc"`, `limit: "20"`. Say it's everything
  listed with that trim or filter: cars listed without a trim are missed. If the answer mentions `trimRelaxed`, tell them what it matched instead.
- **Bigger:** split it and read whole slices: one year, one trim, one metro, a mileage band such as `miles: "30000-40000"`. Use the same slices for
  everything you compare.
- **Never describe prices from the first pages of a price sort:** those are the cheapest cars. Sorting by date bunches up on
  whichever dealer reloaded last.
- **How many are there?** With `limit: "1"`, ask for `page` 25, 50, 100: a car on page 50 means at least 50. Report a floor
  ("at least 50"), or count smaller slices and add them.
- **Regions:** first check that the same kinds of seller are in both places. When a big one in one city (Tesla's own stores, CarMax, Carvana) is missing in the
  other, look for it with `dealerName`. Not in the data at all? Say so in the first lines, and compare without it. Then use the same model, years, trim and mileage band in each, and run it again with
  `--no-certified` and with `--not-dealer` for any store holding over a quarter of either place. If the answer changes, lead with that. Otherwise a mileage gap looks like a price gap. Under about 3%
  apart is noise, and moving a car costs money.

With 20 or more usable cars, quote the median. With 5 to 19, give it as a small sample. Under five, give only the low and high. Split by fuel, drivetrain, cab or
engine when that moves the price; "not stated" isn't a drivetrain, only a store that leaves it blank.

## 3. Count it

Save each answer. If this app doesn't, write a CSV with
`vin,year,make,model,trim,series,fuel,drivetrain,style,miles,price,dealer,state,used,url,listed,accidents,certified,dealer_id`, every row. From this skill's folder:

```
python3 scripts/market.py rav4-*.json --summary
python3 scripts/market.py today-*.json --before last-*.json
```

`--summary` gives the price and mileage spread, and the mix by year, trim, state and dealer, with days listed. It drops repeats, and rows with
no real price or mileage; `unusable_rows` counts those rows. `--before` shows what's new, gone or repriced since the same search was
saved. `check_these_prices` lists ones far from the rest of their trim. Pass on `warnings`. If it says `incomplete`, get the missing page first.

## 4. Dealers

Group by `dealerId`, not only the name. `auto_dealers` finds stores by `zip` and `radius`, `state` or `make`; reading one by `id` adds
`usedInventory`, `avgUsedPrice` and `avgDomUsed`, its average days on market. For a territory or partner list: stock in the price band that
matters, the make mix, and who has the oldest stock. Business contacts only, for the user's own outreach, never a mass mailing.

## 5. New cars

Count by trim and dealer with days listed: old new-car stock shows where supply is long. `auto_incentives` for the model and ZIP code
shows what the maker is offering. Prices are the dealer's advertised ones and may include offers the buyer must qualify for.

## 6. Say what it means, and no more

Lead with the finding. Then three to five numbers, what they mean for this reader, and one method line: how many listings, which
slices, where, what date, how many were dropped.

- Never claim demand, sales, turn rate, market share of sales, or a price trend from one look. Two saved looks can show a change.
- "Gone" isn't "sold". `days_listed` is when Auto.dev first saw the car, and a dealer reload resets it.
- Private sales and dealers without a feed aren't in it.

A chart helps for a price spread or a region comparison. Use this app's own charts and plain axes. For anything they'll keep, give the rows as a
spreadsheet too. Publishing the rows, or a feed of them, needs an agreement with Auto.dev.

{{claude}}
**Cost.** {{price:listings}} a page on Growth ({{prices_date}}), and free on the Free plan within its 1,000 calls a month.
{{end}}

{{limits}}
