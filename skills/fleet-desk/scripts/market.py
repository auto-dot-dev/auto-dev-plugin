#!/usr/bin/env python3
"""Compare used-car asking prices with like cars only. Python 3 standard library, no network.

One car:   python3 market.py le-1.json le-2.json --vin 2T3H1RFV3MC152980
           python3 market.py rows.csv --vin 2T3H1RFV3MC152980 --miles 47000 --price 21500 --trim "LE FWD (Natl)" --fuel Gasoline --drive FWD
Many cars: python3 market.py xle-1.json xle-2.json le-1.json --rank [--budget 25000] [--no-accidents] [--top 20]
A lot:     python3 market.py *.json --rank --dealer "Kendall Toyota"
A market:  python3 market.py rav4-1.json rav4-2.json --summary
Changes:   python3 market.py today-1.json today-2.json --before last-1.json last-2.json

Input is saved auto_listings answers (JSON), each search's pages in order, or a CSV with any of these columns:
  vin,year,make,model,trim,series,fuel,drivetrain,style,miles,price,dealer,state,used,url,listed,owners,accidents,use,certified,dealer_id
vin, miles and price are required. Leave a whole column out only when the search already fixed it for every row (searched
with drivetrain FWD: no drivetrain column needed). An empty cell means the listing doesn't say.

Like cars share year, make, model, trim, fuel, drivetrain and body or cab. When too few do, the answer is "verdict": null with
a reason, never a guess from cars that differ. Engines are matched where the VIN or series shows them.
"""
import argparse, collections, csv, datetime, io, json, math, re, statistics, sys
from urllib.parse import urlsplit

MIN_LIKE = 5          # below this, no verdict: one odd price would decide it
SOLID = 8             # below this, the answer is marked thin
NEAREST = 15          # compare with at most this many, closest in mileage
PER_DEALER = 3        # so one store can't be the market
WINDOW = 30000        # compare only cars within this many miles
REACH = 15000         # how far past the compared cars a price may be projected
PER_1000 = 0.0035     # share of the price 1,000 miles usually costs, until these listings show otherwise
LIMITS = (0.0015, 0.008)
FLOOR = 1500          # lower prices are placeholders
OLD_DAYS = 180
FAR_BELOW = 0.15


def num(x):
    m = re.fullmatch(r"\$?\s*(-?[\d,]*\.?\d+)\s*(k|mi|miles)?", str("" if x is None else x).strip(), re.I)
    if not m:
        return None
    n = float(m[1].replace(",", "")) * (1000 if (m[2] or "").lower() == "k" else 1)
    return n if math.isfinite(n) else None


def drive_of(x):
    t = str(x or "").lower()
    if re.search(r"all.?wheel|four.?wheel|awd|4wd|4x4|4matic|quattro|xdrive", t):
        return "AWD/4WD"
    return "FWD" if re.search(r"front|fwd", t) else "RWD" if re.search(r"rear|rwd", t) else "2WD" if re.search(r"4x2|2wd|two.?wheel", t) else ""


def fuel_of(x):
    t = str(x or "").lower()
    for name, words in (("plug-in hybrid", r"plug|phev"), ("hybrid", r"hybrid|gas/electric|hev"), ("electric", r"electric|bev"),
                        ("diesel", r"diesel"), ("gas", r"gas|unleaded|flex|e85|petrol|premium|regular")):
        if re.search(words, t):
            return name
    return ""


def body_of(style):
    """The same trim comes in bodies and cabs thousands of dollars apart."""
    t = str(style or "").lower()
    for name, words in (("convertible", r"convertible|cabriolet|roadster|spyder|spider|targa"), ("coupe", r"coupe"), ("sedan", r"sedan"),
                        ("hatchback", r"hatch|liftback"), ("wagon", r"wagon(?! van)|estate"), ("double cab", r"double cab"), ("crewmax", r"crew ?max"),
                        ("mega cab", r"mega"), ("extended cab", r"extended|super ?cab|king cab|access|quad"), ("crew cab", r"crew"),
                        ("regular cab", r"regular cab|standard cab|single cab"), ("cargo van", r"cargo"), ("passenger van", r"passenger van|wagon van"),
                        ("2-door suv", r"2dr (suv|sport utility)|2.door suv"), ("suv", r"suv|crossover|sport utility")):
        if re.search(words, t):
            return name
    return ""


def engine_of(vin, series, cab):
    """'2.7L 4cyl' from the series. For pickups the VIN's 8th character is surer, except Toyota's, which doesn't hold it."""
    if cab and re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", vin) and vin[1] != "T":
        return "VIN code " + vin[7]
    m = re.search(r"\b(\d\.\d)\s*[LT]?\b(?:\D{0,12}?(\d{1,2})\s*-?cyl)?", str(series or ""), re.I)
    return f"{m[1]}L" + (f" {m[2]}cyl" if m[2] else "") if m else ""


def same_engine(a, b):
    """'1.5L' is '1.5L 4cyl'. A size and a VIN code can't be told apart, so they never match."""
    if not a or not b:
        return False
    return a == b or (a[:3] == b[:3] and not a.startswith("VIN") and not (a[4:] and b[4:]))


def count_of(x):
    t = str("" if x is None else x).strip().lower()
    return 1.0 if t in ("yes", "y", "true") else 0.0 if t in ("no", "n", "false", "none", "none reported") else num(re.sub(r"\s*accidents?.*", "", t))


FILLER = r"awd|4wd|fwd|rwd|2wd|4x4|4x2|\d?dr|cvt|auto|automatic|manual|sedan|coupe|convertible|hatchback|suv|wagon|pickup|truck|van"


def trim_of(x):
    """'LE FWD (Natl)' and 'LE 4dr SUV' are 'LE'. 'XLE Premium FWD' stays 'XLE Premium'."""
    words = re.sub(r"\([^)]*\)", " ", str(x or "")).split()
    kept = list(words)
    while kept and re.fullmatch(FILLER, kept[-1].lower()):
        kept.pop()
    return " ".join(kept or words)


def from_api(x):
    v, r, h = x.get("vehicle") or {}, x.get("retailListing") or {}, x.get("history") or {}
    trim = v.get("trim") or re.split(r"\s+\d?dr\b", str(v.get("series") or ""))[0]
    acc = h.get("accidentCount")
    if acc is None and h.get("accidents") is not None:
        acc = 1 if h["accidents"] else 0
    return dict(vin=x.get("vin") or v.get("vin"), year=v.get("year"), make=v.get("make"), model=v.get("model"), trim=trim, series=v.get("series"),
                fuel=v.get("fuel"), drivetrain=v.get("drivetrain"), style=v.get("style") or v.get("type"), miles=r.get("miles"), price=r.get("price"),
                dealer=", ".join(str(p) for p in (r.get("dealer"), r.get("city")) if p), dealer_id=r.get("dealerId"), url=r.get("vdp"), listed=x.get("createdAt"),
                state=r.get("state"), used=r.get("used"), owners=h.get("ownerCount"), accidents=acc, use=h.get("usageType"), certified=r.get("cpo"))


def pages_in(d, name):
    """A saved tool answer is the page itself, or text blocks that hold it."""
    if isinstance(d, dict) and isinstance(d.get("content"), list):
        d = d["content"]
    if isinstance(d, list) and d and all(isinstance(b, dict) and "text" in b for b in d):
        found = []
        for b in d:
            try:
                p = json.loads(b["text"])
            except (TypeError, ValueError):
                continue
            if isinstance(p, dict):
                found.append(p)
        d = next((p for p in found if isinstance(p.get("data"), list)), None)
    if not isinstance(d, dict) or not isinstance(d.get("data"), list):
        sys.exit(f"{name} isn't a listings answer. Run that page again; without it there is no fair comparison.")
    return d


def is_cab(body):
    return body.endswith(("cab", "crewmax"))


def names_skip(paths):
    """le-1.json and le-3.json without le-2.json."""
    sets = collections.defaultdict(set)
    for p in paths:
        m = re.search(r"([^/\\]*?)(\d{1,2})\.\w+$", p)
        if m and int(m[2]) <= 20:
            sets[m[1]].add(int(m[2]))
    return any(len(n) > 1 and n != set(range(1, len(n) + 1)) for n in sets.values())


def gap_in(files):
    """True when a search's next page isn't there. Pages of one search must follow each other."""
    due, was = 0, None
    for more, n, kinds in files:
        if due and ((n and n != due) or (not n and len(was) <= 2 and not (kinds & was) and kinds)):
            return True
        if not due and n > 1:
            return True
        due, was = (n or due or 1) + 1 if more else 0, kinds
    return bool(due)


def load(paths):
    natural = lambda p: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", p)]
    rows, seen_pages, table = [], {}, False
    for p in paths:
        raw = open(p, "rb").read()
        text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig", "replace")
        if text.lstrip()[:1] in ("[", "{"):
            try:
                page = pages_in(json.loads(text), p)
            except ValueError:
                sys.exit(f"{p} is cut short or isn't JSON. Save it again.")
            new = [from_api(x) for x in page["data"] if isinstance(x, dict)]
            rows += new
            m = re.search(r"page: (\d+)", str(page.get("more") or ""))
            seen_pages[p] = (bool(page.get("more")), int(m[1]) - 1 if m else 0, {(str(x["model"]), str(x["trim"])) for x in new})
        else:
            table = True
            read = csv.DictReader(io.StringIO(text, newline=None))
            for r in read:
                rows.append({(k or "").strip().lower(): v for k, v in r.items() if isinstance(v, str)})
            if read.fieldnames and "vin" not in [str(h).strip().lower() for h in read.fieldnames]:
                sys.exit(f"{p} needs a vin column. Without it, the car being checked can end up compared with itself.")
    orders = [list(seen_pages), sorted(seen_pages, key=natural)]
    missing = bool(seen_pages) and (names_skip(seen_pages) or all(gap_in([seen_pages[p] for p in o]) for o in orders))
    out, seen, bad = [], {}, 0
    for r in rows:
        miles, price, vin = num(r.get("miles")), num(r.get("price")), str(r.get("vin") or "").strip().upper()
        is_new = str(r.get("used")).strip().lower() == "false"
        if miles is None or price is None or miles < 0 or (miles == 0 and not is_new) or price < FLOOR:
            bad += 1
            continue
        if vin and vin in seen:
            old = seen[vin]
            if abs(old["price"] - price) >= 100:      # one car, two prices: judge it on the higher and say so
                old["two_prices"] = sorted({*old.get("two_prices", []), old["price"], price})
                old["price"] = max(old["price"], price)
            continue
        row = {**r, "vin": vin, "miles": miles, "price": price, "trim": trim_of(r.get("trim")), "fuel": fuel_of(r.get("fuel")),
               "drive": drive_of(r.get("drivetrain")), "body": body_of(r.get("style")), "accidents": count_of(r.get("accidents")),
               "owners": num(r.get("owners")), "dealer": str(r.get("dealer") or "").strip()}
        row["fixed"] = {k for k, col in (("trim", "trim"), ("fuel", "fuel"), ("drive", "drivetrain"), ("body", "style")) if col not in r}
        row["engine"] = engine_of(vin, r.get("series"), is_cab(row["body"]))
        seen[vin] = row
        out.append(row)
    return out, bad, missing, table


def family(r):
    return tuple(str(r.get(k) or "").strip().lower() for k in ("year", "make", "model"))


def days(r):
    try:
        return (datetime.date.today() - datetime.date.fromisoformat(str(r.get("listed"))[:10])).days
    except ValueError:
        return None


def same(key, want, got):
    return got == want or (key == "drive" and "2WD" in (want, got) and {want, got} <= {"2WD", "FWD", "RWD"})


def like_cars(car, rows):
    """Rows that match on everything that moves the price, what couldn't be confirmed, or a reason there's no telling."""
    pool, unsure = rows, []
    for key, word in (("trim", "trim"), ("fuel", "fuel"), ("drive", "drivetrain"), ("body", "body or cab")):
        low = lambda v: v.lower() if key == "trim" else v
        kinds = sorted({r[key] for r in pool if r[key]}, key=str.lower)
        if not car[key]:
            if key == "trim" and kinds:
                unsure.append(f"this car's trim isn't known; compared with {kinds[0]}")
            if len({low(k) for k in kinds}) > 1:
                return [], unsure, f"the {word} isn't known, and it changes the price. These listings have: {', '.join(kinds)}"
            continue
        known = [r for r in pool if (key in r["fixed"]) or (r[key] and same(key, low(car[key]), low(r[key])))]
        blank = [r for r in pool if not r[key] and key not in r["fixed"]]
        others = [k for k in kinds if not same(key, low(car[key]), low(k))]
        if not known and others:
            return [], unsure, f"no listing here has {word} '{car[key]}'. They have: {', '.join(others)}"
        if blank and not others and len(known) < SOLID:          # nothing contradicts them, and they're needed
            known = known + blank
            unsure.append(f"{word} not stated on {len(blank)} of {len(known)} listings, so they may not be like for like")
        pool = known
    return pool, unsure, None


def per_mile(rows, price):
    """Dollars per mile, measured inside each group of like cars and held near the usual figure when there's little to go on."""
    g, sxy, sxx = collections.defaultdict(list), 0.0, 0.0
    for r in rows:
        g[(r["trim"].lower(), r["fuel"], r["drive"], r["body"])].append(r)
    for rs in g.values():
        mm, pm = statistics.fmean(r["miles"] for r in rs), statistics.fmean(r["price"] for r in rs)
        sxy += sum((r["miles"] - mm) * (r["price"] - pm) for r in rs)
        sxx += sum((r["miles"] - mm) ** 2 for r in rs)
    usual, weight = -PER_1000 * price / 1000, 4 * 15000 ** 2
    slope = (sxy + weight * usual) / (sxx + weight)
    return max(-LIMITS[1] * price / 1000, min(-LIMITS[0] * price / 1000, slope))


def compare(car, rows, offer):
    """rows: every other listing of this year, make and model."""
    left = collections.Counter()

    mine, by_miles = car.get("engine", ""), lambda r: abs(r["miles"] - car["miles"])
    usable = lambda r: not r["accidents"] and (days(r) or 0) <= OLD_DAYS

    def none(why, near=()):
        """The cars that would have counted, then the ones that wouldn't. Never mixed: the first list gets quoted."""
        fits = lambda r: usable(r) and not (mine and r["engine"] and not same_engine(mine, r["engine"]))
        kinds = {r["engine"] for r in near if r["engine"]}
        warn = ["Engines differ among these cars" + (": quote only ones with this car's engine." if mine else ", and this car's isn't known. Get it before quoting any.")] if len(kinds) > 1 else []
        return dict(verdict=None, reason=why, left_out={k: v for k, v in left.items() if v}, warnings=[u[0].upper() + u[1:] + "." for u in unsure] + warn,
                    like=sorted(filter(fits, near), key=by_miles), not_comparable=sorted((r for r in near if not fits(r)), key=by_miles))

    unsure = []
    like, unsure, why = like_cars(car, rows)
    if why:
        return none(why)
    left["accident reported"] = sum(1 for r in like if r["accidents"])
    left[f"listed over {OLD_DAYS} days"] = sum(1 for r in like if not r["accidents"] and not usable(r))
    good = [r for r in like if usable(r)]
    engines, engine = {r["engine"] for r in good if r["engine"]}, True
    if len(engines) > 1:
        alike = [r for r in good if same_engine(mine, r["engine"])]
        engine = len(alike) >= MIN_LIKE
        if engine:
            left["different engine"] = len(good) - len(alike)
            good = alike
    elif mine and engines and not any(same_engine(mine, e) for e in engines):
        engine = False
    elif is_cab(car["body"]) and not (mine and engines):
        engine = None
    if len(good) < MIN_LIKE:
        return none(f"only {len(good)} like cars", like)
    lo, hi = min(r["miles"] for r in good), max(r["miles"] for r in good)
    close = [r for r in good if abs(r["miles"] - car["miles"]) <= WINDOW]
    left[f"over {WINDOW:,} miles apart"] = len(good) - len(close)
    if len(close) < MIN_LIKE:
        return none(f"only {len(close)} usable like cars within {WINDOW:,} miles of this car's {car['miles']:,.0f}", like)
    if not min(r["miles"] for r in close) - REACH <= car["miles"] <= max(r["miles"] for r in close) + REACH:
        return none(f"no like car close to {car['miles']:,.0f} miles; the usable ones run from {lo:,.0f} to {hi:,.0f}", like)
    slope = per_mile([r for r in rows if usable(r) and r["fuel"] == close[0]["fuel"]], statistics.median(r["price"] for r in close))
    at = lambda r: r["price"] - slope * (r["miles"] - car["miles"])
    mid = statistics.median(at(r) for r in close)
    kept = [r for r in close if 0.7 * mid <= at(r) <= 1.5 * mid]
    odd = [r for r in close if r not in kept]
    left["price far from the rest"] = len(odd)
    kept.sort(key=lambda r: abs(r["miles"] - car["miles"]))
    store, chosen = collections.Counter(), []
    for r in kept:
        name = r["dealer"].lower()
        if name and store[name] >= PER_DEALER:
            left["same dealer"] += 1
        elif len(chosen) < NEAREST:
            store[name] += 1
            chosen.append(r)
        else:
            left[f"beyond the {NEAREST} closest in mileage"] += 1
    for r in chosen:
        r["at_this_mileage"] = round(at(r), -1)
    if len(chosen) < MIN_LIKE:
        return none(f"only {len(chosen)} like cars once odd prices and repeats from one dealer are left out", like)
    adj = sorted(at(r) for r in chosen)
    mid = statistics.median(adj)
    q = statistics.quantiles(adj, n=4, method="inclusive") if len(adj) >= 5 else (adj[0], mid, adj[-1])
    label = " ".join(x for x in (car["trim"], car["fuel"] if car["fuel"] not in ("", "gas") else "", car["drive"], car["body"] if car["body"] != "suv" else "") if x)
    near = sum(1 for r in chosen if abs(r["miles"] - car["miles"]) <= REACH)
    solid = len(chosen) >= SOLID and near >= MIN_LIKE and chosen and min(r["miles"] for r in chosen) <= car["miles"] <= max(r["miles"] for r in chosen)
    out = dict(market=round(mid, -1), usual_low=round(q[0], -2), usual_high=round(q[2], -2), compared=len(chosen), compared_with=label or "same model",
               evidence="solid" if solid and not unsure and engine is not False else "thin", within_15000_miles=near, per_1000_miles=round(slope * 1000),
               no_history_report=sum(1 for r in chosen if r["accidents"] is None), left_out={k: v for k, v in left.items() if v}, like=chosen, odd=odd)
    warn = [u[0].upper() + u[1:] + "." for u in unsure]
    if engine is not True:
        warn.append("Engines aren't matched, and they can move the price by thousands. " + ("Compare with the same engine only." if engine is False and mine else "Get the VIN or the engine."))
    blank = sum(1 for r in chosen if r["accidents"] is None)
    if blank * 2 >= len(chosen):
        warn.append(f"{blank} of {len(chosen)} compared cars have no history report, so accidents among them would go unseen.")
    cpo = sum(1 for r in chosen if certified(r))
    if cpo * 2 > len(chosen) and not car.get("certified"):
        warn.append(f"{cpo} of {len(chosen)} compared cars are listed as certified, which costs more. This one isn't.")
    if car["accidents"]:
        warn.append(f"This car has {car['accidents']:.0f} reported accident{'s' if car['accidents'] > 1 else ''}; the compared cars report none, so it should cost less than they do.")
    if offer:
        gap, small = round((mid - offer) / 100) * 100, abs(mid - offer) < max(300, 0.02 * mid)
        out.update(gap=gap, percent=round((mid - offer) / mid * 100, 1),
                   price_is="in the usual range" if small or q[0] <= offer <= q[2] else "below the usual range" if offer < q[0] else "above the usual range",
                   verdict="right at the local market" if small else f"about ${abs(gap):,.0f} {'under' if gap > 0 else 'over'} similar cars")
        if (mid - offer) / mid > FAR_BELOW:
            warn.append("Far below market: check the title, accidents and condition.")
    if engine is True and not any(r["engine"] for r in chosen) and car["fuel"] in ("", "gas", "diesel"):
        warn.append("These rows don't state the engine. If this trim came with more than one, add the listings' series column and run it again.")
    out["warnings"] = warn
    return out


def certified(r):
    return str(r.get("certified")).strip().lower() in ("true", "yes", "1")


def notes(r, c=None):
    n, d, use = [], days(r), str(r.get("use") or "")
    if r["accidents"]:
        n.append(f"{r['accidents']:.0f} accident{'s' if r['accidents'] > 1 else ''}" + ("; compared with cars that report none" if c and c.get("gap") is not None else ""))
    if c and (c.get("percent") or 0) > FAR_BELOW * 100:
        n.append("far below market: check the title, accidents and condition")
    if d is not None and d > OLD_DAYS:
        n.append(f"first listed {d} days ago: may be gone")
    if re.search(r"rental|taxi|fleet|commercial|government|multiple", use, re.I):
        n.append(f"past use: {use}")
    if r.get("two_prices"):
        n.append("listed at " + " and ".join(f"${p:,.0f}" for p in r["two_prices"]) + ": confirm the price")
    if r["accidents"] is None:
        n.append("no history report")
    if certified(r):
        n.append("listed as certified")
    return n


def link(x):
    x = str(x or "").strip()
    if not re.fullmatch(r"https?://[^\s()<>\[\]\"'|\\]{4,400}", x):
        return ""
    return x if urlsplit(x).hostname else ""


def show(r, c=None):
    d = dict(vin=r["vin"], car=" ".join(str(x) for x in (r.get("year"), r.get("make"), r.get("model"), r["trim"], "" if r["engine"].startswith("VIN") else r["engine"][:4],
             r["fuel"] if r["fuel"] != "gas" else "", r["drive"], r["body"] if r["body"] != "suv" else "") if x), miles=round(r["miles"]), price=round(r["price"]), owners=None if r["owners"] is None else round(r["owners"]),
             listed=str(r.get("listed") or "")[:10], days_listed=days(r), dealer=r["dealer"][:80], url=link(r.get("url")), notes=notes(r, c))
    if not c and r.get("at_this_mileage"):
        d["at_this_mileage"] = r["at_this_mileage"]
    if c and "gap" in c:
        d.update({k: c[k] for k in ("market", "usual_low", "usual_high", "gap", "percent", "price_is", "compared", "evidence")})
        d["notes"] += [w for w in c.get("warnings", []) if not w.startswith(("Far below", "This car has"))]
    elif c:
        d.update(verdict=None, reason=c["reason"])
    return d


def rank(rows, o):
    mine = None
    if o.dealer:
        want = re.sub(r"\W+", " ", o.dealer.lower()).strip()
        named = lambda r: want in [re.sub(r"\W+", " ", d.lower()).strip() for d in (r["dealer"], r["dealer"].rsplit(",", 1)[0])]
        if not any(named(r) for r in rows):
            alike = sorted({r["dealer"] for r in rows if want.split()[0] in r["dealer"].lower()})[:8]
            sys.exit(f"No listing here is from '{o.dealer}'. " + (f"Did you mean: {'; '.join(alike)}?" if alike else "Pull that dealer's cars first."))
        mine = named
    fam = collections.defaultdict(list)
    for r in rows:
        fam[family(r)].append(r)
    best, check, over, blind = [], [], [], []
    for r in rows:
        if (mine and not mine(r)) or (o.budget and r["price"] > o.budget) or (o.no_accidents and r["accidents"] != 0):
            continue
        c = compare({**r, "certified": certified(r)}, [x for x in fam[family(r)] if x is not r and not (mine and mine(x))], r["price"])
        s = show(r, c)
        if c.get("gap") is None:
            blind.append(s)
        elif r["accidents"] or c["percent"] > FAR_BELOW * 100 or (days(r) or 0) > OLD_DAYS:
            check.append(s)
        else:
            (best if c["percent"] > 0 and c["verdict"] != "right at the local market" else over).append(s)
    for part in (best, check, over):
        part.sort(key=lambda s: -s["percent"])
    if mine:
        return dict(cars=sorted(best + check + over, key=lambda s: s["percent"]) + blind, priced=len(best + check + over), no_verdict=len(blind))
    n = o.top
    return dict(counts=dict(under_market=len(best), check_first=len(check), at_or_over_market=len(over), no_verdict=len(blind)),
                best=best[:n], check_first=check[:n], at_or_over_market=over[:n], no_verdict=blind[:n])


def spread(values):
    v = sorted(values)
    q = statistics.quantiles(v, n=4, method="inclusive") if len(v) > 1 else [v[0]] * 3
    return dict(low=round(v[0]), quarter=round(q[0]), median=round(q[1]), three_quarters=round(q[2]), high=round(v[-1]))


def group(rows, key, top):
    """Only groups of MIN_LIKE or more get a median: a typical price from three cars isn't one."""
    g = collections.defaultdict(list)
    for r in rows:
        g[str(key(r) or "not stated").strip()].append(r)
    big = sorted(g.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    out = [dict(name=k, cars=len(v), share=round(len(v) / len(rows) * 100, 1), low=round(min(x["price"] for x in v)), high=round(max(x["price"] for x in v)),
                **(dict(median_price=round(statistics.median(x["price"] for x in v)), median_miles=round(statistics.median(x["miles"] for x in v)),
                        **({"thin": True} if len(v) < SOLID else {})) if len(v) >= MIN_LIKE else {})) for k, v in big[:top]]
    if len(big) > top:
        out.append(dict(name=f"{len(big) - top} others", cars=sum(len(v) for _, v in big[top:])))
    return out


def summary(rows, top):
    if not rows:
        return dict(cars=0)
    age = [d for d in map(days, rows) if d is not None]
    same_kind = collections.defaultdict(list)
    for r in rows:
        same_kind[(family(r), r["trim"].lower(), r["drive"], r["body"])].append(r)
    far = [r for v in same_kind.values() if len(v) >= MIN_LIKE for r in v if not 0.7 <= r["price"] / statistics.median(x["price"] for x in v) <= 1.5]
    is_used = [str(r.get("used")).strip().lower() for r in rows]
    known = [r for r in rows if r["accidents"] is not None]
    stores = {str(r["dealer_id"]): r["dealer"] for r in reversed(rows) if r.get("dealer_id")}
    model = lambda r: " ".join(str(r.get(k) or "") for k in ("make", "model"))
    out = dict(cars=len(rows), new=sum(u == "false" for u in is_used), used=sum(u == "true" for u in is_used), price=spread([r["price"] for r in rows]),
               miles=spread([r["miles"] for r in rows]), certified=sum(1 for r in rows if certified(r)),
               history=dict(with_report=len(known), of_those_with_an_accident=sum(1 for r in known if r["accidents"])),
               by_model=group(rows, model, top), by_year=group(rows, lambda r: r.get("year"), top), by_trim=group(rows, lambda r: r["trim"], top),
               by_fuel=group([r for r in rows if r["fuel"]], lambda r: r["fuel"], top), by_drivetrain=group(rows, lambda r: r["drive"], top), by_cab_or_body=group(rows, lambda r: r["body"], top), by_state=group(rows, lambda r: r.get("state"), top), by_dealer=group(rows, lambda r: stores.get(str(r.get("dealer_id") or "")) or r["dealer"], top))
    if age:
        out["days_listed"] = dict(median=round(statistics.median(age)), up_to_30=sum(d <= 30 for d in age), from_31_to_60=sum(30 < d <= 60 for d in age),
                                  from_61_to_90=sum(60 < d <= 90 for d in age), over_90=sum(d > 90 for d in age))
        for name, these in [("", rows)] + sorted((d, [r for r in rows if r["dealer"] == d]) for d in {r["dealer"] for r in rows} if d):
            day, n = collections.Counter(str(r.get("listed"))[:10] for r in these).most_common(1)[0]
            if n < 8 or n * 3 <= len(these):
                continue
            out["warnings"] = [f"{n} of {len(these)} cars{' at ' + name if name else ''} share one first-listed day, {day}. That's usually a feed reload, so don't rely on days listed."]
            break
    if far:
        out["check_these_prices"] = [show(r) for r in far[:top]]
        out.setdefault("warnings", []).append(f"{len(far)} price{'s are' if len(far) > 1 else ' is'} far from the rest of the same trim. Say so, and don't quote the low end from them.")
    biggest = out["by_dealer"][0]
    if biggest["name"] != "not stated" and biggest["share"] > 25 and biggest["cars"] >= MIN_LIKE:
        out.setdefault("warnings", []).append(f"One dealer has {biggest['share']:g}% of these cars, so its pricing can set the median. Give it without that store too.")
    if out["certified"] * 5 >= len(rows):
        out.setdefault("warnings", []).append(f"{out['certified']} of {len(rows)} are certified, which costs more. Compare without them before comparing places.")
    if len(out["by_fuel"]) > 1:
        out.setdefault("warnings", []).append("Fuels are mixed here. Hybrids and electrics are priced differently, so split them.")
    if out["new"] and out["used"]:
        out.setdefault("warnings", []).append("New and used cars are mixed here. Search them separately for a price.")
    return out


def changes(now, before, top):
    """What a second look at the same search shows. A car that's gone may be sold or just taken down."""
    a, b = {r["vin"]: r for r in before if r["vin"]}, {r["vin"]: r for r in now if r["vin"]}
    row = lambda r: {k: v for k, v in show(r).items() if k in ("vin", "car", "miles", "price", "dealer", "url", "days_listed")}
    moved = sorted((dict(row(b[v]), was=round(a[v]["price"]), change=round(b[v]["price"] - a[v]["price"])) for v in a.keys() & b.keys()
                    if abs(b[v]["price"] - a[v]["price"]) >= 1), key=lambda r: (r["change"], r["vin"]))
    new, gone = [row(b[v]) for v in sorted(b.keys() - a.keys(), key=lambda v: b[v]["price"])], [row(a[v]) for v in sorted(a.keys() - b.keys(), key=lambda v: a[v]["price"])]
    return dict(counts=dict(before=len(a), now=len(b), new=len(new), gone=len(gone), price_cut=sum(r["change"] < 0 for r in moved), price_raised=sum(r["change"] > 0 for r in moved)),
                price_changes=moved[:top], new=new[:top], gone=gone[:top],
                note="Gone means no longer in this search: sold, moved, taken down, or listed without a usable price." + (f" Lists stop at {top}; use --top for more." if max(len(new), len(gone), len(moved)) > top else ""))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("files", nargs="+")
    for f in ("vin", "year", "make", "model", "trim", "fuel", "drive", "style", "engine", "dealer"):
        a.add_argument("--" + f, default="")
    a.add_argument("--price", type=num, help="asking price or offer")
    a.add_argument("--miles", type=num)
    a.add_argument("--accidents", type=num, help="accidents on the car, when it isn't in the listings")
    a.add_argument("--rank", action="store_true")
    a.add_argument("--budget", type=num)
    a.add_argument("--not-dealer", default="", help="leave this store's own cars out of the comparison")
    a.add_argument("--listed-by", default="", help="only cars first listed by this day, such as 2026-12-10")
    a.add_argument("--all", action="store_true", help="list every compared car, not only the closest five")
    a.add_argument("--no-accidents", action="store_true", help="with --rank: only cars whose report shows none")
    a.add_argument("--top", type=int, default=10)
    a.add_argument("--no-certified", action="store_true", help="with --summary: leave certified cars out")
    a.add_argument("--summary", action="store_true", help="describe the whole set of listings")
    a.add_argument("--before", nargs="+", default=[], help="the same search saved earlier: shows what's new, gone or repriced")
    o = a.parse_args()
    rows, bad, missing, table = load(o.files)
    out = dict(listings=len(rows), unusable_rows=bad)
    if missing:
        out["incomplete"] = "A results page is missing, or a search's pages aren't in order. Fix that before giving a verdict."
    if table:
        out["pages"] = "Not checked for a CSV. Make sure the last answer you copied had no `more`."
    if o.before:
        old, _, gap, _ = load(o.before)
        if gap or missing:
            out["incomplete"] = "A results page is missing on one side, so cars can look new or gone when they aren't. Fix that first."
        out.update(changes(rows, old, o.top))
        print(json.dumps(out, indent=1))
        return
    if o.summary:
        if o.no_certified:
            rows = [r for r in rows if not certified(r)]
        if o.not_dealer:
            want = re.sub(r"\W+", " ", o.not_dealer.lower()).strip()
            rows = [r for r in rows if not re.sub(r"\W+", " ", r["dealer"].lower()).strip().startswith(want)]
        out.update(summary(rows, o.top))
        print(json.dumps(out, indent=1))
        return
    if o.rank:
        out.update(rank(rows, o))
        print(json.dumps(out, indent=1))
        return
    vin = o.vin.strip().upper()
    if o.listed_by:
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", o.listed_by):
            sys.exit("--listed-by needs a day such as 2026-12-10.")
        later = [r for r in rows if str(r.get("listed") or "9")[:10] > o.listed_by and r["vin"] != vin]
        rows, out["first_listed_later_or_no_date"] = [r for r in rows if r not in later], len(later)
    if o.not_dealer:
        want = re.sub(r"\W+", " ", o.not_dealer.lower()).strip()
        own = [r for r in rows if want in [re.sub(r"\W+", " ", d.lower()).strip() for d in (r["dealer"], r["dealer"].rsplit(",", 1)[0])] and r["vin"] != vin]
        rows, out["own_cars_left_out"] = [r for r in rows if r not in own], len(own)
    me = next((r for r in rows if vin and r["vin"] == vin), None)
    rest = [r for r in rows if r is not me]
    fam = tuple((getattr(o, k) or str((me or {}).get(k) or "")).strip().lower() for k in ("year", "make", "model"))
    rest = [r for r in rest if all(not want or not got or want == got for want, got in zip(fam, family(r)))]
    if not me and o.miles is not None and o.price is not None:
        twins = [r for r in rest if r["miles"] == o.miles and r["price"] == o.price]
        rest = [r for r in rest if r not in twins]
        if twins:
            out["same_car"] = f"Left out {len(twins)} listing with this exact mileage and price: it's this car. VIN {twins[0]['vin']}."
    if len({family(r) for r in rest}) > 1:
        sys.exit("These rows hold several models or years. Pass --year, --make and --model for the car you're checking.")
    miles, price = o.miles if o.miles is not None else (me or {}).get("miles"), o.price if o.price is not None else (me or {}).get("price")
    if miles is None:
        sys.exit("That car isn't in these listings. Pass --miles, and --price if there is one.")
    base = me or dict(trim="", fuel="", drive="", body="", accidents=None)
    car = dict(miles=miles, trim=trim_of(o.trim) or base["trim"], fuel=fuel_of(o.fuel) or base["fuel"], drive=drive_of(o.drive) or base["drive"],
               body=body_of(o.style) or base["body"], accidents=o.accidents if o.accidents is not None else base["accidents"])
    engine = (me or {}).get("engine") or engine_of(vin, o.engine, is_cab(car["body"]))
    if not engine and len(vin) == 17:            # cars whose VINs start alike have the same engine, when they all say so
        twins = {r["engine"] for r in rest if r["engine"] and r["vin"][:8] == vin[:8]}
        engine = twins.pop() if len(twins) == 1 else ""
    c = compare({**car, "vin": vin, "engine": engine, "certified": certified(me) if me else False}, rest, price)
    like, odd, unfit = c.pop("like", []), c.pop("odd", []), c.pop("not_comparable", [])
    warn = c.pop("warnings", [])
    if me and o.trim and me["trim"] and me["trim"].lower() != car["trim"].lower():
        warn.append(f"The listing says {me['trim']}; you passed {car['trim']}. Find out which it is: the price depends on it.")
    if me and me.get("two_prices"):
        warn.append("This car is " + notes(me)[[n.startswith("listed at") for n in notes(me)].index(True)] + ".")
    out.update(car={**car, "price": price, "in_listings": bool(me)}, **c)
    if warn:
        out["warnings"] = warn
    out["closest"] = [show(r) for r in (like if o.all else like[:5])]
    if unfit:
        out["not_comparable"] = [show(r) for r in (unfit if o.all else unfit[:3])]
    if me:
        out["this_car_is_for_sale"] = show(me)
    if odd:
        out["set_aside"] = [show(r) for r in odd[:3]]
    if price and c.get("market"):
        out["cheaper_like_car"] = next((show(r) for r in like if r["price"] < price), None)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
