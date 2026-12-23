---
name: find-cars
description: Finds and compares new or used cars for sale across US dealers with the Auto.dev tools, and builds a ranked shortlist with links. Use when the user wants to shop for a car, search listings by make, model, price, mileage, location, drivetrain, color, owners or accident history, see what's available near them, find the best-priced ones, ask what a model is going for, compare models or trims, browse one dealer's cars, or check for new listings since last time. Not for judging one specific car's price (deal-check), looking up a VIN (vehicle-data), a dealership's own pricing or buying (dealer-desk), several matching vehicles for a fleet (fleet-desk), or a market study (market-report).
---

# Find cars

Turn what the user wants into a short list they can act on. Works on every Auto.dev account.

## 1. Settle the search

Get the ZIP code, budget and must-haves. Ask one question at most, for whatever is missing and matters; otherwise search and
state what you assumed. If they describe a need ("a safe first car under $15,000"), suggest two or three models and why, then
search those. Take a budget as the price before tax and fees unless they say otherwise, and flag cars that tax would push over.

## 2. Search with filters, not by reading

`auto_listings` takes strings.

- **Who, what, how much:** `make`, `model`, `trim`, `year`, `price`, `miles`. Ranges are `min-max`, such as `2020-2023`.
  Use the maker's spelling: `F-150`, `CX-5`, `RAV4`, `Model 3`.
- **Where:** `zip` with `distance` in miles (50 if left out), or a two-letter `state`.
- **Kind:** `used`, `cpo`; `type` for Sedan, Coupe, Hatchback or Wagon; `bodyStyle` for SUV, Truck, Minivan or Van; `style`
  for a truck's cab, such as `Crew Cab Pickup`.
- **Details:** `drivetrain`, `fuel`, `seats`, `transmission`, `exteriorColor`, `engine`. Colors and engines match the whole
  name, so use `*white*` and `2.0L*`.
- **History:** `accidents: "false"`, `oneOwner: "true"`, `usageType: "Personal Use"`. Each also drops cars with no history
  report, so say so.
- **One dealer:** `dealerName`, `dealerDomain` or `dealerId`.
- **New since:** `createdAt: "2026-12-15-"` returns cars first listed since that day.

Send `sort: "price.asc"` and `limit: "20"`, and follow `page` while the answer has `more`. A larger `limit` can be cut to 20
without saying so, which hides the rest. Two or three pages are enough to shortlist from; if there are more, narrow by trim,
year or mileage first.

**Nothing or too few?** Check the model's spelling, then widen one thing at a time: distance, then year, then price. Say what
you widened.

## 3. Rank by value, not by price

The cheapest cars are usually the oldest, highest-mileage or wrong. From the search, note the five or so that look best on
price, miles, owners and history. Then, for each different year and trim among them, pull that whole market: the same
`make`, `model`, `year`, `trim`, `zip` and `distance`, every page, but **without** `price`, `miles` or history filters. A search
capped at the budget hides the dearer half and makes everything look average.

Pass only those market answers to the script, each search's pages in order. If this app doesn't save them to files, write a
CSV with `vin,year,make,model,trim,series,fuel,drivetrain,style,miles,price,dealer,owners,accidents,use,certified,listed`, every
row, `accidents` as 0, 1, 2 or empty for no report,
and take links from the answers. From this skill's folder:

```
python3 scripts/market.py xle-1.json xle-2.json le-1.json --rank --budget 25000 --no-accidents
```

Leave out `--no-accidents` unless they asked for it. Each car is scored only against others with the same year, trim, fuel,
drivetrain and body. `best` is the ranking, cut to ten; `counts` says how many there are, and `--top 20` shows more. Show
`check_first` cars only with their notes. `no_verdict` cars have too few like them: judge those on their merits, with no dollar
claim. `evidence` "thin" means the gap is rough: say "roughly". If it says `incomplete`, get the missing page. Without code,
compare each finalist with the same-trim cars closest in mileage and call the ranking approximate.

**New cars:** skip the script. Compare the same trim across dealers. `vehicle.baseMsrp` leaves out options and destination, so
never call a price over or under sticker from it. Offer `auto_incentives` for the model and ZIP code.

**"What are they going for?"** Give the middle and the range by trim, with the mileage they're at.

## 4. Give a shortlist

Three to five cars in a table: year, model and trim (say hybrid), price, miles, owners, how it compares, dealer and city, and a
link from `vdp`. If the link is blank, very long or goes to a search page, name the dealer instead. Under it:

- Your pick in one line, and what it gives up. It needn't be the script's first: weigh miles, owners and past use too.
- What the listings can't show. `history` null means no report, not a clean one. No listing shows title problems.
- The date, because cars sell. These are asking prices, and the dealer's own page can differ.

Then offer the next step: check one car's price in full (`deal-check`), or run the same search later. If this app can schedule
tasks, offer that, and use `createdAt` for only what's new. Never promise to watch otherwise.

No tool can hold a car, buy it or contact the dealer.

{{limits}}
