#!/usr/bin/env python3
"""The money in one car deal, line by line. Python 3 standard library, no network.

  python3 loan.py --price 31800 --taxes-fees 2240 --doc-fee 350 --addons 900 --down 2500 --apr 8.4 --term 66
Taxes and fees are `totalTaxesAndFees`, which leaves the doc fee out. Payments are monthly.
  add --trade 9000 --payoff 11500        a trade-in, and what is still owed on it
      --rebates 1000                     taken off the price
      --quoted-payment 489               does the paperwork's payment match its own terms?
      --quoted-financed 27100            does its amount financed match?
      --value 21800                      loan to value against this figure (say which: wholesale, trade-in or retail)
      --max-ltv 120  --approved 25000    the lender's own limits
  python3 loan.py --financed 27694 --terms 48,60,72 --aprs 5.9,7.9,9.9        a grid
  python3 loan.py --budget 450 --apr 7.9 --term 60 --down 3000                 the most that payment can finance

APR is a percent. Nothing here is an approval, an offer or a rate for anyone.
"""
import argparse, json, sys


def payment(owed, apr, term):
    r = apr / 1200
    return owed / term if not r else owed * r / (1 - (1 + r) ** -term)


def financed_by(pay, apr, term):
    r = apr / 1200
    return pay * term if not r else pay * (1 - (1 + r) ** -term) / r


def implied_apr(owed, pay, term):
    """The rate that turns this amount and payment into each other, or None when no ordinary rate does."""
    if pay * term < owed:
        return None
    if pay * term - owed < 0.01 * term:
        return 0.0
    lo, hi = 0.0, 100.0
    if payment(owed, hi, term) < pay:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if payment(owed, mid, term) < pay else (lo, mid)
    return round(hi, 2)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    money = lambda s: float(str(s).replace("$", "").replace(",", ""))
    for f in ("price", "financed", "apr", "budget", "quoted-payment", "quoted-financed", "value", "max-ltv", "approved"):
        a.add_argument("--" + f, type=money)
    for f in ("taxes-fees", "doc-fee", "addons", "rebates", "down", "trade", "payoff"):
        a.add_argument("--" + f, type=money, default=0.0)
    a.add_argument("--term", type=int)
    a.add_argument("--terms", default="")
    a.add_argument("--aprs", default="")
    o = a.parse_args()
    nums = [v for v in vars(o).values() if isinstance(v, (int, float))]
    if any(v < 0 for v in nums) or o.term == 0 or (o.apr or 0) > 100:
        sys.exit("Amounts can't be negative, the term must be at least a month, and APR is a percent such as 7.9.")
    out, flags = {}, []
    if o.budget is not None:
        if o.apr is None or not o.term:
            sys.exit("Pass --apr and --term with --budget.")
        most = financed_by(o.budget, o.apr, o.term)
        print(json.dumps(dict(payment=o.budget, can_finance=round(most, 2), total_out_the_door=round(most + o.down + o.trade - o.payoff, 2),
                              note="Out the door includes tax, fees and doc fee, so the car's price has to be lower."), indent=1))
        return
    owed = o.financed
    if o.price is not None:
        otd = o.price + o.taxes_fees + o.doc_fee + o.addons - o.rebates
        owed = otd - o.down - (o.trade - o.payoff)
        out.update(price=o.price, taxes_and_fees=o.taxes_fees, doc_fee=o.doc_fee, addons=o.addons, rebates=-o.rebates or 0.0, out_the_door=round(otd, 2),
                   down=-o.down or 0.0,
                   **({"still_owed_on_trade_added": round(o.payoff - o.trade, 2)} if o.payoff > o.trade else {"trade_less_payoff": round(o.payoff - o.trade, 2) or 0.0}), amount_financed=round(owed, 2))
        if o.payoff > o.trade:
            flags.append(f"${o.payoff - o.trade:,.0f} still owed on the trade-in is added to this loan.")
        if o.addons:
            flags.append(f"Add-ons are {o.addons / o.price:.1%} of the price.")
    if owed is None:
        sys.exit("Pass --price with the deal's figures, or --financed.")
    if owed <= 0:
        out["note"] = "Nothing left to finance."
        print(json.dumps(out, indent=1))
        return
    if o.apr is not None and o.term:
        pay = payment(owed, o.apr, o.term)
        out.update(amount_financed=round(owed, 2), apr=o.apr, term=o.term, payment=round(pay, 2), total_interest=round(pay * o.term - owed, 2))
        if o.quoted_payment:
            gap, rate = o.quoted_payment - pay, implied_apr(owed, o.quoted_payment, o.term)
            out.update(quoted_payment=o.quoted_payment, quoted_less_computed=round(gap, 2), over_the_whole_loan=round(gap * o.term, 2))
            if abs(gap) > max(2, 0.005 * pay):
                more = financed_by(o.quoted_payment, o.apr, o.term) - owed
                flags.append(f"The quoted payment is ${abs(gap):,.2f} a month {'above' if gap > 0 else 'below'} what these terms give. At this rate and term it means about "
                             f"${abs(more):,.0f} {'more' if more > 0 else 'less'} is financed; on this amount it means {'no ordinary rate' if rate is None else f'{rate}% APR'}. "
                             "Rule out a later first payment or a weekly schedule first.")
            else:
                out["quoted_payment_matches"] = True
        if o.term > 72:
            flags.append(f"{o.term} months: more interest, and longer owing more than the car would sell for.")
    elif o.quoted_payment and o.term:
        out.update(amount_financed=round(owed, 2), implied_apr=implied_apr(owed, o.quoted_payment, o.term))
    if o.quoted_financed and abs(o.quoted_financed - owed) > 5:
        flags.append(f"The paperwork finances ${o.quoted_financed:,.2f}; these lines add up to ${owed:,.2f}. Ask what the ${abs(o.quoted_financed - owed):,.2f} is.")
    if o.value:
        ltv = owed / o.value * 100
        out.update(value_used=o.value, loan_to_value=round(ltv, 1))
        if o.max_ltv:
            most = o.value * o.max_ltv / 100
            out["most_at_max_ltv"] = round(most, 2)
            if owed > most:
                flags.append(f"Over the {o.max_ltv:g}% limit by ${owed - most:,.0f}.")
    if o.approved and owed > o.approved:
        flags.append(f"${owed - o.approved:,.0f} over the approved amount.")
    if o.terms and o.aprs:
        out["amount_financed"] = round(owed, 2)
        out["grid"] = [dict(term=t, apr=r, payment=round(payment(owed, r, t), 2), total_interest=round(payment(owed, r, t) * t - owed, 2))
                       for t in (int(x) for x in o.terms.split(",") if x.strip()) for r in (float(x) for x in o.aprs.split(",") if x.strip())]
    if flags:
        out["flags"] = flags
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
