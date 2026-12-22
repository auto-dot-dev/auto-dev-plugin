---
name: vehicle-lists
description: Cleans a list of VINs and adds Auto.dev data to each row, returning one checked table or CSV. Use when the user has several VINs, a spreadsheet or a pasted list and wants typos found, vehicles decoded, or specs, options, recalls, values or cost to own added to every row. Not for one vehicle (vehicle-data, deal-check), shopping (find-cars), pricing a dealer's lot (dealer-desk), a fleet's recalls or resale (fleet-desk), a loan book (lender-desk) or an insurance book (insurance-desk).
---

# Vehicle lists

One table, every row accounted for{{claude}}, no surprise cost{{end}}. Work in this order and don't skip the sample.

## 1. Clean the list

Save it to a file and, from this skill's folder, run `python3 scripts/vins.py list.csv`. It returns one result per row, with
the row number and the other columns. Spend calls only on `ready`. Ask about the rest first:

- `maybe` is the same VIN with a likely misread letter fixed (O for 0). Offer it; don't assume it. `same_as` means it's already
  in the list.
- `check_digit` is usually a typo on a North American VIN and normal on many others. `auto_decode` still answers for one, often
  with the wrong car, so its answer proves nothing. "Run the valid ones" doesn't include these.
- `duplicate` rows keep their place and reuse the first one's answer.

Leave out borrower, driver and customer names: Auto.dev needs VIN, mileage and ZIP code only.

## 2. Agree the columns{{claude}} and the cost{{end}}

{{claude}}
| Column | Tool | Plan | Growth | Scale |
| --- | --- | --- | --- | --- |
| Year, make, model, trim, engine | `auto_decode` | Free | {{price:decode}} | |
| Specifications | `auto_specs` | Growth | {{price:specs}} | |
| Factory options and colors | `auto_build` | Growth | {{price:build}} | |
| Recalls issued | `auto_recalls` | Growth | {{price:recalls}} | |
| Recalls still open | `auto_open_recalls` | Scale | {{price:openrecalls}} | |
| Used values | `auto_values` | Growth | {{price:values}} | |
| Cost to own | `auto_tco` | Growth | {{price:tco}} | |

Prices are per vehicle, checked {{prices_date}}. Say the number of calls and the total. **Wait for a yes** when it's more
than 25 calls or $1. On Free, every call counts toward 1,000 a month.
{{end}}
{{chatgpt}}
Decode gives year, make, model, trim and engine. Add only what they need: specs, build (factory options), recalls issued,
open recalls, values or cost to own. Say how many lookups that is, and **wait for a yes** above 25.
{{end}}

Over 100 vehicles, suggest the API instead: `POST /vin/bulk` decodes up to 5,000 VINs in one call{{claude}}, on Scale only{{end}}{{chatgpt}}, where their plan includes it{{end}}. `auto_docs` has the
details, and you can write the script to read the key from an environment variable. Never ask for an API key in chat.

## 3. Sample, then run

For more than ten vehicles, run three, show those rows and fix what's wrong. Then run the rest in small parallel batches.
Start with the {{claude}}paid tool the job depends on{{end}}{{chatgpt}}tool the job depends on, when it is one an account may be missing{{end}}, on one VIN: if the account lacks it, say so first and offer what it can do. Then decode,
and skip further calls on a VIN that doesn't decode. Give every cell a status:

- `ok`, or `partial` when the answer is `ambiguous`, names missing fields or carries a `reason`
- `none on file` for a 404
- `unknown` for a 503 or timeout after one retry
- `not included` when the account lacks that tool. Stop that column at the first refusal.

## 4. The common jobs

- **Recall sweep.** Use `auto_open_recalls`. Only an answered, empty list is "none reported on [date]". A 404, an error or a
  make without coverage is `unknown`, never clear. Sort `parkIt` and `parkOutSide` first, then open, unknown, none. Tell a
  dealer, rental or fleet user to confirm with the maker before a car goes out. From `auto_recalls` alone, the column is
  "recalls issued", never "open".
- **Values.** Use each vehicle's real mileage and say which figure the column holds: `retail`, `privateParty`, `tradeIn` or `wholesale`.
  Flag missing mileage instead of letting the tool assume it. When `prices` is null, the VIN fits several styles: mark it
  `partial` and ask.
- **Something's off.** When the list says one model and the VIN decodes to another, show both and don't pick.

## 5. Check and deliver

Every input row appears once in the output, duplicates and bad ones included; count them. Give the totals first ("48 rows: 45
decoded, 2 malformed, 1 unknown"), then what needs attention, then the table or CSV with a `checked_on` column. In a CSV, put
an apostrophe before any text cell that starts with `=`, `+`, `-` or `@`, so a spreadsheet can't run it. Offer to rerun only
the unknowns.

The file is for the user's own work. Passing the data on as a feed, a data file for others or a resale product needs an
agreement with Auto.dev.

{{limits}}
