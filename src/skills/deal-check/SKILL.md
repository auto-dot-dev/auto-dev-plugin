---
name: deal-check
description: Judges or sets the price of one specific used car against same-trim cars for sale nearby, with the Auto.dev tools. Use when the user shares a VIN, listing or asking price and asks if it's a good deal, fair or worth buying; asks what that car will cost out the door; wants help negotiating or answering a dealer; is selling or trading in their car and asks what to list it for or whether an offer is fair; or is choosing between a few specific cars. For shoppers and owners. Not for checking a finance contract's math (lender-desk), finding cars or what a model goes for (find-cars), one fact such as recalls, specs or book value (vehicle-data), or a dealership pricing, buying or appraising stock (dealer-desk).
---

# Deal Check

Is this price fair for this car, here, today? Give one verdict backed by real listings, or say there isn't enough to judge.

## 1. Get the facts

VIN, the user's ZIP code, asking price and mileage. Ask for what's missing in one question; never guess price, mileage or
ZIP code. No VIN to be had? Use year, make, model, trim, fuel, drivetrain, body and mileage, and skip the tools that need one.
On a pickup, ask for the engine too.

With a VIN, run `auto_decode`. If `ambiguous` is true, look at the names in `styles`, not only `trim`: the VIN may fit both XLE
and XLE Premium. Ask which it is, or price it for each and label both.

## 2. Pull the local market

`auto_listings` with `make`, `model`, `year`, `trim`, `drivetrain`, `zip`, `distance: "50"`, `used: "true"`,
`sort: "price.asc"`, `limit: "20"`. Use the trim as dealers write it: `LE`, not `LE FWD (Natl)`.

- Add `fuel` when the model also comes as a hybrid, plug-in or diesel. For a pickup send `drivetrain: "4WD,AWD"` or `"RWD"`,
  `fuel: "Gasoline,Flex-fuel"` for gas, and `style`, such as `Crew Cab Pickup`. For a car sold as coupe and convertible, or
  sedan and hatchback, add `type`.
- Don't filter by price or mileage: that hides half the market.
- While the answer has `more`, get the next `page`. Rows come cheapest first, so a missing page makes the market look cheap.
  Keep `limit` at 20: a larger one can be cut without saying so.
- If the answer has `trimRelaxed`, the trim as sent found nothing. With `matched`, search again with those as `trim`; with `dropped`,
  search again without `trim`. All pages either way.

## 3. Compute, don't eyeball

Pass the saved answers, each search's pages in order. If this app doesn't save them to files, write a CSV with `vin`, `miles`,
`price`, `dealer`, `accidents` (0, 1, 2, or empty for no report) and `listed`, plus `trim`, `fuel`, `drivetrain`, `style` and
`certified` only where rows differ, and `series` for a pickup or a model with several engines.
Copy every row; take links and owners from the answer when you write up. Then, from this skill's folder:

```
python3 scripts/market.py rows.csv --vin VIN --price 18900 --miles 61000 --trim "EX-L" --fuel Gasoline --drive FWD --style "4dr Sedan"
```

Add `--engine "2.7L"` when the trim came with more than one; add `--accidents 1` when the user or a report says so. It compares only
cars that match on all of these, moves each price to this car's mileage, and leaves out reported accidents, stale listings, odd prices and repeats from one
dealer.

- `verdict` null: read the `reason`. If something about the car isn't known, find it out and pass it. If there are too few like
  cars, search again at `distance: "200"`. Under five like cars there is never a verdict.
- `evidence` "thin": try `distance: "100"` or `"200"` once and say how far you went.
- Still null: give its `reason` and the `closest` cars. Don't supply a number of your own. Still thin: say so beside the verdict,
  and lead with the range, not the dollars.
- `incomplete`: get the missing page first.
- Pass on `warnings`, and mention `set_aside`: like cars left out because the price is too far from the rest.

No way to run code? Take the median price of the same-trim cars nearest in mileage, call it approximate, and show them.

## 4. Add what the question needs

- **Is it fair?** `auto_values` with `vin`, `mileage`, `zip` and `condition`; say if you assumed Clean. Its dealer retail often
  sits above local asking prices. Check that `vehicle.style` in the answer is the car's real trim: when it's another, send `style`,
  and if that fails leave the value out. Lead with the listings and never call that difference a saving.
- **What will it really cost?** Ask for the dealer's doc fee and any trade-in, and pass them to `auto_taxes` as `docFee` and
  `tradeIn`. Add `dealType`: `"finance"` for a loan, or `"lease"` with `residual`, `rate` and `months`, where `price` is the capitalized cost. Out the door = price + doc fee + `totalTaxesAndFees`, which leaves the doc fee out. No doc fee? Send `docFee: "0"`, or the tool assumes $200, and give the total before it: they run from under
  $100 to about $1,000. `auto_payments`: give `loanMonthlyPaymentWithTaxes` with the rate, term and down payment, and say
  that rate is typical for a 750 credit score. Use their own quoted rate when they have one. To change the down payment, term or rate,
  or to test a payment a dealer quoted, don't look it up again: `python3 scripts/loan.py --help` shows how.
- **Should I buy it?** `auto_open_recalls` and `auto_tco`. Cost to own already includes taxes and interest: never add it to
  the out-the-door total. `auto_build` when options are in doubt.

{{claude}}
A full check costs about {{price:dealcheck}} on Growth or Scale ({{prices_date}}). The market comparison alone is about a cent, and works
on Free. For more than three cars, give the total and wait for a yes.
{{end}}
{{chatgpt}}
The market comparison works on every account. For more than three cars, say how many lookups and wait for a yes.
{{end}}

## 5. Answer

```
[Where the price sits against the usual range]: [about $X under or over] similar cars within [N] miles.
[At this car's mileage, those come to $LOW to $HIGH.]

[Year make model trim drivetrain, miles, asking price, seller if known.] [Owners, accidents, or "no history report".]
Compared with [count and trim]. [How many of them have no history report.]

[Three to five closest cars: miles, price, dealer with link, anything to note]
[Only what was asked for: values, out the door, payment, recalls, cost to own]
[Next move, in one line]
[Listings pulled on date. Asking prices, not sale prices. Payment and cost figures are estimates.]
```

- No verdict? Open with "Not enough like cars to judge this price", then the reason and the closest real cars.
- Over 15% under market is a warning before it's good news: check the title, accidents and condition first.
- No history report isn't a clean one, and no tool here shows title, flood or odometer problems. Before they pay, suggest a
  history report and an independent inspection.
- Only `auto_open_recalls` supports "no open recalls". `auto_recalls` includes repaired ones.
- Never say "safe", "guaranteed" or what loan they'd get. Give the figures; the user decides.

## Buying: negotiate

- **Target:** `market`, less any repair or damage the user knows about.
- **Opening offer:** `usual_low`. If they already ask less than that, open slightly under the asking price and move fast.
- **Walk away:** above `usual_high`, or the user's limit.
- **Best argument:** `cheaper_like_car`, a real car for less. Quote its miles too.

Cite real cars, re-checked today. Ask for an out-the-door price in writing, and question add-ons and market adjustments.
Draft the message; the user sends it.

## Selling or trading in

Run the same comparison without `--price`.

- **Private sale:** list between `usual_low` and `market`, not above: a private seller offers no financing or warranty. If
  `privateParty` is lower, lean toward it. If it's higher than dealers ask locally, trust the listings.
- **Trade-in or instant offer:** compare it with `tradeIn`, at an honest `condition`; most owners rate theirs too high. If
  they still owe on the car, show the offer less the payoff. Below zero, that debt rolls into the next loan: say so.
- **The ad:** decoded facts plus what the user confirms, known problems included. They post it.

**Getting paid safely, for a private sale:** meet at the buyer's bank or a police station's exchange spot, see a driver's license before
a test drive, and take cash counted at the bank or a cashier's check issued in front of them. Refuse overpayments, "shipping agents" and any
request for a verification code. Hand over the title only once the money is confirmed, then file the state's notice of sale.

{{limits}}
