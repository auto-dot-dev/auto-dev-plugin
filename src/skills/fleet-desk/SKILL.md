---
name: fleet-desk
description: Manages a fleet of vehicles with the Auto.dev tools. Use when someone running company cars, vans, trucks, rentals or a government fleet wants every vehicle checked for open recalls, asks what the fleet is worth, which units to sell, replace or keep and when, what a unit costs to run, what a replacement would cost, or wants to find several matching vehicles to buy. Not for one person's own car (vehicle-data, deal-check), a dealer's stock for sale (dealer-desk), or simply decoding a list of VINs (vehicle-lists).
---

# Fleet desk

Three questions: which vehicles can't go out today, which should go, and what replaces them.

{{batch}}

Keep the unit number beside each VIN and use it in every answer. Leave out driver names. Useful columns if they have them:
mileage, ZIP code where it's kept, in-service date, yearly miles, repair spend.

## Recall sweep

`auto_open_recalls` for each VIN. Only an answered, empty list is "none reported on [date]". A 404, an error or an empty `retrievedAt`
is `unknown`, never clear. Order: `parkIt` first ("don't drive it until repaired"), then `parkOutSide` ("park it outside, away
from buildings"), then open with a fix
ready, open with no fix yet, unknown, none. For each open one give the campaign number and what it's about; repairs are free at that
make's dealer. Group by make so one call books several.
In the US, a rental company with 35 or more rental vehicles can't rent, lease or sell one with an unrepaired safety recall.

`auto_recalls` lists recalls issued, repaired or not. From it alone, call the column "recalls issued". With neither, still say what comes first: decode the units, look up each
year and model's serious recalls on nhtsa.gov if this app can search the web, order the units by that, and give the free VIN check at
https://www.nhtsa.gov/recalls to confirm each one. Mark them `unknown` until they do. To repeat it, keep the file
and compare campaign numbers next time; if this app can schedule tasks, offer it.

## What it's worth, and what to sell

`auto_values` at each unit's real mileage and an honest `condition`; working vans are rarely better than Average. `wholesale` for units that
will go to auction, `tradeIn` against a new order, `privateParty` only if they sell one by one. Total it by type of vehicle.

**Sell, keep or watch.** Compare like units with each other, using their figures:

- Sell: high miles for its group, or repair spend in the last year near or above what it's worth.
- Hold: an open recall with no fix yet. Don't sell or send it out until there is one.
- Watch: one of those, or a value that's high now because few like it are for sale.
- Keep: none.

Say which reason applies to each. Don't predict a future value: no tool has price history. Two sweeps kept side by side show the real drop.

## Cost to run, and replacements

`auto_tco` once for each year, model and trim, not for each unit. It assumes a financed car driven about 15,000 miles a year, so use it
to compare models, not as the fleet's budget. Their own fuel and repair records win.

For replacements, agree year, mileage, body and price limits, then `auto_listings` with those filters, `style` for vans and cabs
(`Cargo Van`, `Crew Cab Pickup`), `usageType` to avoid ex-rentals, and `sort: "miles.asc"`. Say how many matching units exist
within the radius and which dealers have several: that's who will talk about a group price. For new ones,
`auto_incentives` shows public offers; fleet pricing comes from the maker.

To judge whether one is priced fairly, or to price a unit they're selling to the public:

{{market}}

{{claude}}
**Cost** for each vehicle: `auto_open_recalls` {{price:openrecalls}} on Scale, `auto_values` {{price:values}} and `auto_tco` {{price:tco}} on Growth ({{prices_date}}).
{{end}}

## Answer

Counts first ("212 units: 3 do not drive, 19 open, 11 unknown"), then what to do this week, then the table or CSV. Estimates,
dated. A clean answer isn't a safety inspection.

{{limits}}
