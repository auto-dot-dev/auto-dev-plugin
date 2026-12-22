**Pull the like cars.** `auto_listings` with `make`, `model`, `year`, `trim`, `drivetrain`, `zip`, `distance: "50"`, `used: "true"`,
`sort: "price.asc"`, `limit: "20"`, and no price, mileage or history filter: those hide part of the market. Write the trim as
dealers do: `LE`, not `LE FWD (Natl)`. Add `fuel` when the model also comes as a hybrid, plug-in or diesel. For a pickup, use
`drivetrain: "4WD,AWD"` or `"RWD"` and a `style` such as `Crew Cab Pickup`. While the answer has `more`, get the next `page`; an empty one means you have
them all. Rows
come cheapest first, so a missing page makes the market look cheap. Works on every account.

**Compute, don't eyeball.** Save each answer to a file, pages in order. If this app doesn't, write a CSV with
`vin,year,make,model,trim,series,fuel,drivetrain,style,miles,price,dealer,url,owners,accidents,use,certified,listed`, every row, then recheck the
prices and miles of the closest five. From this skill's folder:

```
python3 scripts/market.py rows.csv --vin VIN --miles 61000 --price 18900 --trim "EX-L" --fuel Gasoline --drive FWD --style "4dr Sedan" --engine "1.5L"
```

Pass the engine whenever the trim came with more than one; the listings' `series` shows it.

It compares only cars alike in trim, fuel, drivetrain and body, and moves each price to this car's mileage. `market` is the
middle; `usual_low` to `usual_high` is the usual range. Without `--price` there's no verdict, only the market. No `market`: read the `reason`, then search once more at `distance: "200"`.
Under five like cars there is never a figure: list `closest` and give no value of your own. `not_comparable` holds the
ones left out for an accident, age or engine: never quote those as like cars. `evidence` "thin": call it rough. Always say how far you searched. Pass on `warnings`. If `this_car_is_for_sale` appears, say where, for how much and how long.
A blank or odd link: write "no link in the listing". These are asking prices,
never sale prices. No way to run code? Take the median of the same-trim cars nearest in mileage, and call it approximate.
