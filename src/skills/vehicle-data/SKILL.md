---
name: vehicle-data
description: Looks up facts about one vehicle, or a car dealer, with the Auto.dev tools. Use when the user gives a VIN or license plate and asks what the car is, or about its specs, trim, factory options, photos, recalls, book value, payment, interest rate, taxes and fees, or cost of ownership; asks what their car is worth; asks about rebates or APR offers on a new car; looks up a dealer's details; or asks how the Auto.dev API works. Not for shopping (find-cars), whether a price is fair or what to list a car for (deal-check), or a list of vehicles (vehicle-lists). Never finds who owns a car.
---

# Vehicle data

Answer from the Auto.dev tools, not from memory; the table near the end says what to do when one isn't in the plan. Call only what the question needs. Start with
`auto_decode`, then try one tool the plan may not include; once that works, run the rest in parallel.

| The user wants | Tool |
| --- | --- |
| What a VIN is: year, make, model, trim, engine, drivetrain | `auto_decode` |
| Photos | `auto_photos` |
| Specifications | `auto_specs` |
| How this exact car was built: factory options, colors | `auto_build` |
| Recalls not yet repaired on this car | `auto_open_recalls` |
| Every recall issued for this car, repaired or not | `auto_recalls` |
| Used value: retail, private party, trade-in, wholesale | `auto_values` |
| Monthly payment, or typical rates | `auto_payments`, `auto_apr` |
| Taxes and fees | `auto_taxes` |
| Five-year cost to own | `auto_tco` |
| Manufacturer offers on a new car | `auto_incentives` |
| A dealer's details and inventory statistics | `auto_dealers`; its `id` reads one dealer |
| License plate to VIN | `auto_plate` |
| Parameters, fields, or a question about the API | `auto_docs` |

"Tell me about this car" is `auto_decode` and `auto_photos`, plus what they seem to care about. Use `fetch` only when they
want everything on one VIN and another tool beyond photos has already worked on this account.

{{claude}}
**Cost.** On Growth and Scale each answer is billed. Most cost a cent or less; `auto_incentives`, `auto_build`,
`auto_values`, `auto_tco`, `auto_open_recalls`, `auto_plate` and `fetch` cost $0.04 to $0.20. Don't repeat a call whose
answer is in the conversation. For more than 10 of those, say how many and the total, and wait for a yes. Current
prices: https://www.auto.dev/pricing.
{{end}}
{{chatgpt}}
**Keep lookups in proportion.** Don't repeat one whose answer is in the conversation. Before more than 10 for one
request, say how many and wait for a yes.
{{end}}

## Inputs

- **VIN**: 17 characters, never I, O or Q. Strip spaces and dashes and uppercase it. If it's malformed, ask; don't call.
- **ZIP code**: ask for it. Taxes, payments, rates and incentives need it, and values are national without it.
- **Values**: send the real `mileage` and `condition` (Excellent, Clean, Average, Rough) when known.
- **Payments and taxes**: need a price. Pass `docFee`, `tradeIn` and `downPayment` when known. Left out, the loan runs 72 months (`term` on `auto_payments`, `months` on `auto_taxes`):
  say which term you used.
- **A lease**: `auto_taxes` with `dealType: "lease"` gives the taxes and fees on it. `price` is the capitalized cost, and it also needs
  `residual` in dollars, `rate` (APR, which is the money factor times 2,400) and `months`. Ask for what's missing; never guess a residual.
  A state it can't do yet answers with an error: say lease tax isn't covered there, and don't give the purchase figure in its place.
  No tool quotes a lease payment.
- **Never ask for** a credit score, income or debts. No tool takes them.
- **Plates**: one at a time, for a car the user owns, is buying, selling or servicing. It gives the vehicle, never the owner.
  Refuse lists of plates, and any use to identify, follow or find a person.
- **`send_feedback`** sends text to Auto.dev. Use it only when asked to, without VINs, plates, ZIP codes or names.

## Read it correctly

- **Recalls.** Only `auto_open_recalls` says what is still unrepaired. `auto_recalls` includes repaired ones, so never
  call a car clear, or a recall open, from it; a dealer for that make, or NHTSA's free check, can. Lead with any recall marked
  `parkIt` or `parkOutSide`, and tell the user to follow it. Never call a car safe.
- **Ambiguous VIN.** When `ambiguous` is true, the VIN fits several trims. Read `styles` as well as `trim`, name them and ask. In `auto_values`, null
  `prices` means choose from `styles`. Send `ambiguity: "true"` only for a best guess, and call it one.
- **Partial answers.** Build data with a `reason` is partial, and `catalog` is what the style ships with, not proof of
  what this car has. Specs often have gaps. Say what's missing.
- **Offers** from `auto_incentives` are for new cars only. Special APR and cash back usually can't be combined: run
  `auto_payments` once each way and compare total cost. Dealer cash goes to the dealer, but the user can ask for it.
- **Rates** are typical ones, at a 750 credit score for payments and 720 for `auto_apr`. Not a loan offer or financial
  advice, and never say what the user qualifies for.
- **Values, payments, taxes and cost to own are estimates.** Say the mileage, condition and ZIP code they're for.
- No tool has title, theft, lien or odometer history. Say so when the user is about to rely on it.

For a different down payment, term or rate, use `python3 scripts/loan.py --help` instead of another lookup.

Lead with year, make, model and trim, then the answer. Summarize; don't paste JSON.

{{limits}}
