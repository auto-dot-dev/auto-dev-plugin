---
name: insurance-desk
description: Values vehicles for insurance claims and policies with the Auto.dev tools. Use when an adjuster, appraiser, insurer, agent or policyholder asks what a car was worth before a loss, wants comparable vehicles for a total loss or actual cash value, wants a settlement offer checked or disputed, asks what replacing a car would cost with tax, wants to confirm the insured vehicle and its equipment, or wants a policy book revalued. Not for insurance quotes or premiums, which no tool here has, or for judging a price someone is about to pay (deal-check).
---

# Insurance desk

What would it cost to replace this car, in this area, with one like it? Show the cars behind the number, because someone will dispute it.

## 1. Get the facts

VIN, mileage at the loss, ZIP code where the car was kept, date of loss, condition before the loss and prior damage. With year, make, model, trim,
drivetrain, mileage and ZIP code you can answer now: do, and ask for the rest at the end. No VIN? Ask which engine if there was a choice, leave out the tools that
need a VIN, and say what they'll add once you have it. Never value the claim from another car's VIN. `auto_decode` the VIN and settle an `ambiguous` trim. Use `auto_build` when equipment is in dispute: it
shows how this car was built, and a `catalog` answer there is only what the style ships with. Aftermarket parts aren't in any tool; receipts show those.

## 2. Find comparable cars

{{market}}

Add `--all` to list every compared car, each with `at_this_mileage`, its price moved to this car's miles. Leave out `--price`, or pass an
offer to see where it sits.

- **Stay local.** Too few within 50 miles? Try 100 before 200, and name the cities: another state's cars may not count.
- **Look at each one.** For a claim, five to ten close matches with VIN, mileage, price, dealer and city, link and date beat a
  long list. Drop none quietly: `left_out` counts what was removed and why, and `set_aside`, when there is one, lists odd prices. Repeat both, and name a
  low one the other side will point to.
- **Timing.** These listings are from today. Say so when the loss was more than about a month ago. Add `--listed-by` with the loss date to use only cars first
  listed by then. If that changes the figure, show both. What a car cost that day isn't known.
- **Prior damage or a branded title** lowers the value, and the script leaves such cars out. Say the figure is for a car
  without it, and let the appraiser adjust.
- **Second opinion:** `auto_values` at the real mileage, condition and ZIP code. `retail` is the nearest to replacement. If it and the
  listings differ by more than 10%, show both and why, such as few listings or an unsure trim.

## 3. Build the number

```
like cars at this mileage            market, and usual_low to usual_high
plus or less condition, equipment    only itemized amounts from an inspection or receipts
plus sales tax, title, registration  auto_taxes with docFee "0", where the policy or state pays them
less deductible, prior damage        from the policy and the file
```

Don't supply a condition or haggling deduction of your own. State rules decide which comparables, adjustments and taxes
count, and the point where a car is a total loss: ask for the rule or the insurer's threshold, never state one from
memory. With a repair estimate, give repair cost as a percent of the value. No tool gives salvage value; take the salvage bid.

## 4. Check a settlement offer

First ask whether the offer is before the deductible and before tax. Read the valuation report. For each comparable: is it the same trim, drivetrain, engine and body? Is the mileage right? Is
there an adjustment nobody explains? Then compare the total with your like cars. Give the difference, the strongest three or four
cars, and a short factual letter asking for a review. They send it. Say when the offer is fair.

## 5. A policy book

Value each vehicle at its real mileage with `auto_values` `retail`, or local like cars for the few that matter most. Flag
missing mileage, VINs that decode to a different car than the policy says, and open do-not-drive recalls. Leave out policyholder names.

{{batch}}

{{claude}}
**Cost** for each vehicle: listings {{price:listings}} a page, `auto_values` {{price:values}}, `auto_build` {{price:build}} on Growth ({{prices_date}}).
{{end}}

## 6. Answer

The figure and range first, then the comparable cars in a table with links, what was left out, each adjustment and who
supplied it, and what isn't known. Date it. It's market evidence for an adjuster, not an appraisal, coverage decision or legal
advice. Asking prices, not sale prices. No tool shows title, theft or odometer history.

{{limits}}
