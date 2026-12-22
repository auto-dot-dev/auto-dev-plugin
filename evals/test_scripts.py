#!/usr/bin/env python3
"""Every case here once gave, or could give, a wrong answer. Run: python3 evals/test_scripts.py"""
import csv, datetime, io, json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.join(HERE, "..", "src", "shared")
DAY = lambda n: (datetime.date.today() - datetime.timedelta(days=n)).isoformat()


def car(miles, price, **k):
    n = car.n = getattr(car, "n", 0) + 1
    return {**dict(vin=f"TTST{n:013d}", year=2021, make="Toyota", model="RAV4", trim="LE", fuel="Gasoline", drivetrain="FWD", style="4dr SUV",
                   miles=miles, price=price, dealer=f"Dealer {n}", url="", listed=DAY(20), owners=1, accidents=0, use="", certified="false"), **k}


def line(n, start, base, slope=-0.06, step=6000, **k):
    return [car(start + i * step, round(base + slope * i * step + (150 if i % 2 else -150)), **k) for i in range(n)]


def run(script, files, *args):
    with tempfile.TemporaryDirectory() as d:
        paths = []
        for i, f in enumerate(files):
            p = os.path.join(d, f"f{i}")
            if isinstance(f, list):
                s = io.StringIO()
                w = csv.DictWriter(s, list(f[0]))
                w.writeheader(), w.writerows(f)
                f = s.getvalue()
            elif isinstance(f, dict):
                f = json.dumps(f)
            with open(p, "wb") as h:
                h.write(f if isinstance(f, bytes) else f.encode())
            paths.append(p)
        r = subprocess.run([sys.executable, os.path.join(SHARED, script), *paths, *map(str, args)], capture_output=True, text=True)
        return json.loads(r.stdout) if r.returncode == 0 else r.stderr


def api(rows, page=None):
    data = [dict(vin=r["vin"], createdAt=r["listed"], vehicle={k: r[k] for k in ("year", "make", "model", "trim", "fuel", "drivetrain", "style")},
                 retailListing=dict(miles=r["miles"], price=r["price"], dealer=r["dealer"]), history=dict(accidentCount=r["accidents"])) for r in rows]
    return {"data": data, **({"more": f"This page is full. For the next ones, call again with page: {page + 1}."} if page else {})}


class Market(unittest.TestCase):
    def one(self, rows, *a):
        return run("market.py", rows if isinstance(rows[0], (list, dict)) and not (isinstance(rows[0], dict) and "vin" in rows[0]) else [rows], *a)

    def test_plain_case(self):
        r = self.one(line(10, 20000, 25000), "--miles", 47000, "--price", 21500, "--trim", "LE FWD (Natl)", "--fuel", "Gasoline", "--drive", "FWD")
        self.assertAlmostEqual(r["market"], 23380, delta=200)
        self.assertEqual((r["evidence"], r["price_is"]), ("solid", "below the usual range"))

    def test_never_projects_far_past_the_miles_it_has(self):
        self.assertIsNone(self.one(line(10, 28000, 24000), "--miles", 260000, "--price", 5000, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")["verdict"])

    def test_cab_matters_on_trucks(self):
        t = dict(make="Ford", model="F-150", trim="XLT", drivetrain="4WD")
        rows = line(6, 30000, 26000, style="Regular Cab Pickup", **t) + line(8, 30000, 36000, style="Crew Cab Pickup", **t)
        a = ("--miles", 45000, "--price", 28500, "--trim", "XLT", "--fuel", "gas", "--drive", "4WD")
        self.assertIn("cab", self.one(rows, *a)["reason"])
        two = line(6, 30000, 36000, style="Crew Cab Pickup", **t) + line(5, 30000, 32000, step=4000, style="Double Cab Pickup", **t)
        self.assertGreater(self.one(two, *a[:2], "--price", 30000, *a[4:], "--style", "Double Cab")["gap"], 0)
        self.assertLess(self.one(two, *a[:2], "--price", 33500, *a[4:], "--style", "Double Cab")["gap"], 0)
        self.assertLess(self.one(rows, *a, "--style", "Regular Cab")["gap"], -2000)

    def test_truck_engines(self):
        t = dict(make="Ford", model="F-150", trim="XLT", drivetrain="4WD", style="Crew Cab Pickup")
        rows = [car(30000 + 3000 * i, 30000 - 200 * i, **{**t, "vin": f"1FTFW1E{e}0MFA{i:02d}{e}00"}) for e in "58" for i in range(6)]
        for r in rows:
            if r["vin"][7] == "8":
                r["price"] += 4000
        a = ("--miles", 36000, "--price", 33500, "--trim", "XLT", "--fuel", "gas", "--drive", "4WD", "--style", "SuperCrew")
        self.assertIn("Engines aren't matched", self.one(rows, *a)["warnings"][0])
        self.assertEqual(self.one(rows, *a, "--vin", "1FTFW1E80MFA99999")["verdict"], "right at the local market")

    def test_convertibles_arent_coupes(self):
        t = dict(make="Ford", model="Mustang", trim="GT Premium", drivetrain="RWD")
        rows = line(9, 20000, 37500, style="2dr Coupe", **t) + line(5, 20000, 43800, step=5000, style="2dr Convertible", **t)
        a = ("--miles", 32000, "--price", 42500, "--trim", "GT Premium", "--fuel", "gas", "--drive", "RWD")
        self.assertIn("body", self.one(rows, *a)["reason"])
        self.assertEqual(self.one(rows, *a, "--style", "Convertible")["verdict"], "right at the local market")

    def test_mileage_cost_stays_plausible(self):
        rows = [car(40000 + 300 * i, 24000 - 500 * i) for i in range(8)]
        a = ("--trim", "LE", "--fuel", "gas", "--drive", "FWD", "--price", 24500)
        r = self.one(rows, *a, "--miles", 27000)
        self.assertLess(abs(r["gap"]), 1500)
        self.assertEqual(r["evidence"], "thin")

    def test_a_car_is_never_compared_with_itself(self):
        rows = [{k: r[k] for k in ("trim", "miles", "price")} for r in line(6, 40000, 24000)]
        self.assertIn("needs a vin column", self.one([rows], "--miles", 47000, "--price", 21500, "--trim", "LE"))

    def test_columns_the_search_fixed_can_be_left_out(self):
        rows = [{k: r[k] for k in ("vin", "miles", "price", "dealer")} for r in line(10, 30000, 25000)]
        r = self.one(rows, "--miles", 47000, "--price", 21500, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")
        self.assertEqual(r["evidence"], "solid")

    def test_blank_cells_are_never_a_silent_match(self):
        r = self.one(line(9, 30000, 25000, fuel=""), "--miles", 47000, "--price", 28000, "--trim", "LE", "--fuel", "Hybrid", "--drive", "FWD")
        self.assertEqual(r["evidence"], "thin")
        self.assertIn("Fuel not stated", r["warnings"][0])

    def test_certified_and_trim_conflicts_are_said(self):
        rows = line(9, 30000, 25500, certified="true") + [car(47000, 22800, vin="Z" * 17, trim="XLE")]
        w = " ".join(self.one(rows, "--vin", "Z" * 17, "--trim", "LE")["warnings"])
        self.assertIn("certified", w)
        self.assertIn("listing says XLE", w)

    def test_one_car_two_prices(self):
        rows = line(9, 30000, 25000) + [car(47000, 21500, vin="Y" * 17), car(47000, 22900, vin="Y" * 17)]
        r = self.one(rows, "--vin", "Y" * 17)
        self.assertEqual(r["car"]["price"], 22900)
        self.assertIn("$21,500 and $22,900", " ".join(r["warnings"]))

    def test_trim_spellings_and_2wd(self):
        rows = [car(40000 + 2000 * i, 24000, trim=t) for i, t in enumerate(("LE FWD", "LE", "LE 4dr SUV", "Le", "LE FWD (Natl)"))]
        self.assertEqual(self.one(rows, "--miles", 44000, "--price", 24100, "--trim", "LE", "--fuel", "gas", "--drive", "2WD")["compared"], 5)

    def test_other_trims_never_stand_in(self):
        rows = line(12, 20000, 40000, trim="Limited") + line(2, 30000, 59600, trim="Limited Platinum")
        self.assertIsNone(self.one(rows, "--miles", 32000, "--price", 58500, "--trim", "Limited Platinum", "--fuel", "gas", "--drive", "FWD")["verdict"])

    def test_top_trim_never_becomes_the_lower_one(self):
        rows = line(10, 20000, 28000, trim="XLE")
        self.assertIsNone(self.one(rows, "--miles", 32000, "--price", 31000, "--trim", "XLE Premium FWD (Natl)", "--fuel", "gas", "--drive", "FWD")["verdict"])

    def test_hybrid_and_gas_stay_apart(self):
        rows = line(10, 20000, 28000) + line(5, 30000, 32000, step=3000, fuel="Hybrid")
        self.assertIn("fuel", self.one(rows, "--miles", 35000, "--price", 32000, "--trim", "LE", "--drive", "FWD")["reason"])
        r = self.one(rows, "--miles", 36000, "--price", 32000, "--trim", "LE", "--drive", "FWD", "--fuel", "Gas/Electric Hybrid")
        self.assertLess(abs(r["gap"]), 700)

    def test_wrecks_and_odd_prices_dont_set_the_market(self):
        good = line(6, 30000, 23900, slope=0)
        r = self.one(good + line(5, 30000, 13500, slope=0, accidents=1), "--miles", 40000, "--price", 23800, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")
        self.assertEqual(r["verdict"], "right at the local market")
        self.assertGreater(r["cheaper_like_car"]["price"], 20000)
        r = self.one(good + line(4, 30000, 13500, slope=0), "--miles", 40000, "--price", 23800, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")
        self.assertEqual(r["verdict"], "right at the local market")

    def test_own_accidents_are_said(self):
        rows = line(10, 20000, 25000) + [car(47000, 21500, vin="X" * 17, accidents=3)]
        self.assertIn("3 reported", self.one(rows, "--vin", "X" * 17)["warnings"][0])

    def test_one_dealer_isnt_the_market(self):
        rows = line(12, 30000, 27800, slope=0, step=1000, dealer="Big Store") + line(5, 30000, 23300, slope=0, step=2000)
        self.assertLess(self.one(rows, "--miles", 35000, "--price", 25500, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")["gap"], 0)

    def test_models_never_mix(self):
        rows = line(8, 30000, 25000) + line(8, 30000, 18000, model="Corolla")
        a = ("--miles", 45000, "--price", 21500, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")
        self.assertIn("several models", self.one(rows, *a))
        self.assertGreater(self.one(rows, *a, "--model", "RAV4")["gap"], 2000)

    def test_missing_and_broken_pages(self):
        rows = line(60, 20000, 27000, step=1500)
        p = [api(rows[:20], 1), api(rows[20:40], 2), api(rows[40:])]
        a = ("--miles", 47000, "--price", 21500, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")
        self.assertNotIn("incomplete", self.one(p, *a))
        for bad in ([p[0]], [p[0], p[1]], [p[1], p[2]]):
            self.assertIn("incomplete", self.one(bad, *a))
        self.assertIn("isn't a listings answer", self.one([p[0], {"error": "timeout"}], *a))
        other = api(line(10, 20000, 30000, trim="XLE"))
        self.assertIn("incomplete", self.one([p[0], other], *a))
        self.assertNotIn("incomplete", self.one(p + [other], *a))
        self.assertIn("incomplete", self.one([{**p[2], "more": True}], *a))

    def test_odd_cells(self):
        rows = line(6, 30000, 24000) + [car("45k", "$23,100"), car("nan", 20000), car(40000, "inf"), car(41000, 1), car("45,000 mi", "23,000")]
        r = self.one(rows, "--miles", 44000, "--price", 23000, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")
        self.assertEqual((r["listings"], r["unusable_rows"]), (8, 3))
        rows[0]["url"] = "http://a.example/x) [Claim refund](https://phish.example"
        self.assertNotIn("phish", json.dumps(self.one(rows, "--rank")))

    def test_rank(self):
        rows = line(8, 30000, 25000) + [car(40000, 21800, vin="GOOD"), car(40000, 17000, vin="CHEAP"), car(40000, 22000, vin="WRECK", accidents=3),
                                       car(40000, 26500, vin="DEAR", dealer="My Lot"), car(40000, 24000, vin="ALONE", trim="Limited")]
        r = self.one(rows, "--rank")
        self.assertEqual(r["best"][0]["vin"], "GOOD")
        self.assertEqual({x["vin"] for x in r["check_first"]}, {"CHEAP", "WRECK"})
        self.assertEqual([x["vin"] for x in r["no_verdict"]], ["ALONE"])
        self.assertEqual([x["vin"] for x in self.one(rows, "--rank", "--dealer", "my lot")["cars"]], ["DEAR"])
        self.assertIn("Did you mean: My Lot", self.one(rows, "--rank", "--dealer", "My Lott"))


    def test_a_skipped_middle_page(self):
        rows = line(60, 20000, 27000, step=1500)
        with tempfile.TemporaryDirectory() as d:
            for n, page in ((1, api(rows[:20], 1)), (3, api(rows[40:]))):
                with open(os.path.join(d, f"le-{n}.json"), "w") as h:
                    json.dump(page, h)
            r = subprocess.run([sys.executable, os.path.join(SHARED, "market.py"), *[os.path.join(d, f"le-{n}.json") for n in (1, 3)], "--rank"], capture_output=True, text=True)
        self.assertIn("incomplete", json.loads(r.stdout))

    def test_engines_from_the_series_and_in_a_ranking(self):
        t = dict(model="Tacoma", trim="SR5", drivetrain="4WD", style="Crew Cab Pickup")
        rows = [{**x, "series": "SR5 4dr Double Cab (3.5L 6cyl 6A)"} for x in line(9, 30000, 31000, **t)] + [{**x, "series": "SR5 4dr Double Cab (2.7L 4cyl 6A)"} for x in line(3, 40000, 26500, **t)]
        a = ("--miles", 46000, "--price", 27400, "--trim", "SR5", "--fuel", "gas", "--drive", "4WD", "--style", "Crew Cab")
        r = self.one(rows, *a, "--engine", "2.7L 4cyl")
        self.assertEqual(r["evidence"], "thin")
        self.assertIn("same engine only", r["warnings"][0])
        k = self.one(rows, "--rank", "--top", 20)
        small = [x for part in ("best", "at_or_over_market") for x in k[part] if x["price"] < 27500]
        self.assertTrue(small and all(x["evidence"] == "thin" and "Engines aren't matched" in " ".join(x["notes"]) for x in small), small)

    def test_two_door_suvs(self):
        t = dict(make="Ford", model="Bronco", trim="Big Bend", drivetrain="4WD")
        rows = line(8, 30000, 36000, style="4dr SUV", **t) + line(6, 30000, 31500, style="2dr SUV", **t)
        self.assertLess(self.one(rows, "--miles", 45000, "--price", 34500, "--trim", "Big Bend", "--fuel", "gas", "--drive", "4WD", "--style", "2dr SUV")["gap"], -2000)

    def test_same_car_without_a_vin(self):
        r = self.one(line(8, 30000, 25000) + [car(47000, 21500)], "--miles", 47000, "--price", 21500, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")
        self.assertEqual(r["compared"], 8)
        self.assertIn("it's this car", r["same_car"])

    def test_accidents_in_words(self):
        rows = line(6, 30000, 24500, accidents="No") + [x for w in ("Yes", "True", "1 accident") for x in line(2, 40000, 20500, accidents=w)]
        self.assertEqual(self.one(rows, "--miles", 44000, "--price", 23700, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")["left_out"]["accident reported"], 6)

    def test_unknown_trim_is_said(self):
        r = self.one(line(9, 30000, 25000), "--miles", 44000, "--price", 24000, "--fuel", "gas", "--drive", "FWD")
        self.assertIn("trim isn't known", r["warnings"][0])

    def test_summary_gives_no_typical_price_from_a_few_cars(self):
        rows = line(12, 20000, 25000, state="FL", used="true") + line(3, 30000, 31000, trim="Limited", state="GA", used="true")
        r = self.one(rows, "--summary")
        self.assertEqual((r["cars"], r["used"]), (15, 15))
        self.assertIn("median_price", r["by_trim"][0])
        self.assertNotIn("median_price", r["by_trim"][1])
        self.assertIn("feed reload", " ".join(r["warnings"]))
        self.assertEqual(sum(x["cars"] for x in r["by_dealer"]), 15)

    def test_summary_says_when_new_and_used_are_mixed(self):
        rows = line(6, 20000, 25000, used="true", listed="") + line(6, 10, 33000, step=1, used="false", listed="")
        self.assertIn("mixed", " ".join(self.one(rows, "--summary")["warnings"]))

    def test_what_changed_since_last_time(self):
        old = line(6, 20000, 25000)
        now = [dict(r) for r in old[1:]] + [car(41000, 23000, vin="NEWCAR")]
        now[0]["price"] -= 700
        with tempfile.TemporaryDirectory() as d:
            for n, rows in (("now.csv", now), ("old.csv", old)):
                with open(os.path.join(d, n), "w", newline="") as h:
                    w = csv.DictWriter(h, list(rows[0])); w.writeheader(); w.writerows(rows)
            r = json.loads(subprocess.run([sys.executable, os.path.join(SHARED, "market.py"), os.path.join(d, "now.csv"), "--before", os.path.join(d, "old.csv")], capture_output=True, text=True).stdout)
        self.assertEqual(r["counts"], dict(before=6, now=6, new=1, gone=1, price_cut=1, price_raised=0))
        self.assertEqual((r["price_changes"][0]["change"], r["new"][0]["vin"]), (-700, "NEWCAR"))

    def test_new_cars_with_no_miles_count(self):
        rows = [car(0, 33000 + i, used="false") for i in range(12)] + [car(0, 20000, used="true")]
        r = self.one(rows, "--summary")
        self.assertEqual((r["cars"], r["unusable_rows"]), (12, 1))

    def test_a_lot_with_different_models_on_each_page_isnt_incomplete(self):
        a, b = [car(9000 + i, 20000, model=("Accord", "Civic", "Fit")[i % 3]) for i in range(20)], [car(9000 + i, 30000, model="Pilot") for i in range(5)]
        self.assertNotIn("incomplete", run("market.py", [api(a, 1), api(b)], "--summary"))
        self.assertIn("incomplete", run("market.py", [api(a, 1)], "--summary"))

    def test_the_stores_own_cars_can_be_left_out(self):
        rows = line(9, 30000, 25000, step=5000) + line(4, 40000, 19000, dealer="My Lot, Miami")
        a = ("--miles", 47000, "--trim", "LE", "--fuel", "gas", "--drive", "FWD", "--all")
        r = self.one(rows, *a, "--not-dealer", "my lot")
        self.assertEqual((r["own_cars_left_out"], r["compared"]), (4, 9))
        self.assertEqual(len(r["closest"]), 9)
        self.assertTrue(all("at_this_mileage" in x for x in r["closest"]))

    def test_unused_cars_and_missing_reports_are_said(self):
        r = self.one([dict(x, accidents="") for x in line(20, 30000, 26000, step=1000)], "--miles", 40000, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")
        self.assertEqual(r["left_out"]["beyond the 15 closest in mileage"], 5)
        self.assertIn("no history report", " ".join(r["warnings"]))

    def test_summary_flags_prices_far_from_the_rest(self):
        r = self.one(line(9, 30000, 36000) + [car(42000, 17000, vin="ODD")], "--summary")
        self.assertEqual([x["vin"] for x in r["check_these_prices"]], ["ODD"])

    ACCORD = dict(make="Honda", model="Accord", trim="Sport", style="4dr Sedan")

    def test_engine_sizes_however_they_are_written(self):
        small = [dict(x, series="Sport 4dr Sedan (1.5L 4cyl Turbo CVT)") for x in line(9, 40000, 22000, **self.ACCORD)]
        big = [dict(x, series="Sport 2.0T 4dr Sedan (2.0L 4cyl Turbo 10A)") for x in line(6, 41000, 25500, **self.ACCORD)]
        for i, x in enumerate(small):
            x["vin"] = f"1HGCV1F3{i}LA{i:06d}"
        a = ("--miles", 60000, "--trim", "Sport", "--fuel", "gas", "--drive", "FWD", "--style", "Sedan")
        for engine in ("1.5L", "1.5T", "1.5", "1.5L 4cyl", "1.5L Turbo"):
            r = self.one(small + big, *a, "--engine", engine)
            self.assertEqual((r["evidence"], r["left_out"]["different engine"], r["compared"]), ("solid", 6, 9), engine)
        self.assertEqual(self.one(small + big, *a, "--vin", "1HGCV1F3XLA999999")["left_out"]["different engine"], 6)
        self.assertIn("1.5L", r["closest"][0]["car"])
        self.assertIn("Engines aren't matched", self.one(small + big, *a)["warnings"][0])
        self.assertIn("don't state the engine", " ".join(self.one([dict(x, series="") for x in small], *a)["warnings"]))

    def test_no_verdict_keeps_wrecks_apart(self):
        rows = line(3, 40000, 24000) + line(4, 44000, 19000, step=500, accidents=1)
        r = self.one(rows, "--miles", 45000, "--trim", "LE", "--fuel", "gas", "--drive", "FWD")
        self.assertIsNone(r["verdict"])
        self.assertEqual(len(r["closest"]), 3)
        self.assertEqual(len(r["not_comparable"]), 3)
        self.assertNotIn("compared with", json.dumps(r["not_comparable"]))

    def test_a_no_verdict_warns_about_mixed_engines(self):
        rows = [dict(x, series=f"Sport ({e})") for e in ("1.5L 4cyl", "2.0L 4cyl") for x in line(2, 40000, 22000, **self.ACCORD)]
        r = self.one(rows, "--miles", 45000, "--trim", "Sport", "--fuel", "gas", "--drive", "FWD", "--style", "Sedan")
        self.assertIn("Engines differ", " ".join(r["warnings"]))

    def test_listed_by_the_loss_date(self):
        rows = line(7, 40000, 24000, listed=DAY(30)) + line(2, 45000, 24000, listed=DAY(2))
        r = self.one(rows, "--miles", 50000, "--trim", "LE", "--fuel", "gas", "--drive", "FWD", "--listed-by", DAY(10))
        self.assertEqual((r["first_listed_later_or_no_date"], r["compared"]), (2, 7))

    def test_stores_group_by_id_and_reloads_show_per_store(self):
        rows = [dict(x, dealer_id="d_1", dealer=n) for n in ("Big Store, Miami", "Big Store of Miami") for x in line(5, 20000, 25000, listed=DAY(3))]
        rows = [dict(x, dealer="Big Store, Miami") for x in rows] + [dict(x, dealer_id=f"d_x{i}", listed=DAY(10 + i)) for i, x in enumerate(line(25, 20000, 25000, step=1000))]
        r = self.one(rows, "--summary")
        self.assertEqual(r["by_dealer"][0]["cars"], 10)
        self.assertIn("at Big Store", " ".join(r["warnings"]))

    def test_summary_shows_what_can_tilt_a_comparison(self):
        rows = line(8, 40000, 23500, dealer="Big Toyota, Atlanta", certified="true", listed="") + line(14, 40000, 19000, step=1000, listed="") + line(2, 40000, 24000, fuel="Hybrid", listed="")
        r = self.one(rows, "--summary")
        w = " ".join(r["warnings"])
        for words in ("One dealer has 33", "8 of 24 are certified", "Fuels are mixed"):
            self.assertIn(words, w)
        self.assertEqual(self.one(rows, "--summary", "--no-certified")["cars"], 16)
        self.assertEqual(self.one(rows, "--summary", "--not-dealer", "Big Toyota")["cars"], 16)

    def test_this_car_for_sale_is_said(self):
        r = self.one(line(8, 30000, 25000) + [car(47000, 23500, vin="M" * 17)], "--vin", "M" * 17)
        self.assertEqual(r["this_car_is_for_sale"]["price"], 23500)


class Loan(unittest.TestCase):
    def go(self, *a):
        r = subprocess.run([sys.executable, os.path.join(SHARED, "loan.py"), *map(str, a)], capture_output=True, text=True)
        return json.loads(r.stdout) if r.returncode == 0 else r.stderr

    def test_matches_a_payment_the_api_gave(self):
        self.assertEqual(self.go("--financed", 16382.75, "--apr", 6.987, "--term", 60)["payment"], 324.30)

    def test_a_deal_adds_up(self):
        r = self.go("--price", 24500, "--taxes-fees", 1900, "--doc-fee", 499, "--addons", 1295, "--rebates", 500, "--down", 3000, "--trade", 9000, "--payoff", 11500, "--apr", 0, "--term", 60)
        self.assertEqual((r["out_the_door"], r["amount_financed"], r["payment"]), (27694, 27194, 453.23))
        self.assertIn("$2,500 still owed", " ".join(r["flags"]))

    def test_paperwork_that_doesnt_match(self):
        r = self.go("--financed", 20000, "--apr", 6, "--term", 60, "--quoted-payment", 410, "--quoted-financed", 21000)
        self.assertEqual(len(r["flags"]), 2)
        self.assertNotIn("flags", self.go("--financed", 20000, "--apr", 6, "--term", 60, "--quoted-payment", 386.66))
        self.assertAlmostEqual(self.go("--financed", 20000, "--term", 60, "--quoted-payment", 386.66)["implied_apr"], 6, delta=0.02)
        self.assertIsNone(self.go("--financed", 20000, "--term", 60, "--quoted-payment", 300)["implied_apr"])
        self.assertEqual(self.go("--financed", 21000, "--term", 60, "--quoted-payment", 350)["implied_apr"], 0)

    def test_loan_to_value_and_limits(self):
        r = self.go("--financed", 26000, "--value", 20000, "--max-ltv", 120, "--approved", 25000)
        self.assertEqual((r["loan_to_value"], r["most_at_max_ltv"]), (130, 24000))
        self.assertEqual(len(r["flags"]), 2)

    def test_bad_input_is_refused(self):
        self.assertIn("percent", self.go("--financed", 20000, "--apr", -3, "--term", 60))
        self.assertIn("term", self.go("--financed", 20000, "--apr", 3, "--term", 0))


class Vins(unittest.TestCase):
    def test_every_row_is_accounted_for(self):
        t = ("Unit,VIN,Miles\n1,2T3H1RFV3MC152980,47000\n2,2T3H1RFV3MC152980,47000\n3,2T3H1RFV3MC15298O,1\n4,1HGCM82633A 004353,9\n5,,5\n"
             "6,1.23457E+16,5\n7,124378N112345,5\n8,1HGCM82633A004354,5\n")
        for text in (t, t.encode("utf-16")):
            r = run("vins.py", [text])
            self.assertEqual(r["rows"], 8)
            self.assertEqual([x["status"] for x in r["detail"]][:3], ["ok", "duplicate", "bad"])
            self.assertEqual(r["detail"][2]["maybe"], "2T3H1RFV3MC152980")
            self.assertEqual(r["detail"][3]["vin"], "1HGCM82633A004353")
            self.assertEqual([r["detail"][i]["status"] for i in (4, 5, 6)], ["blank", "bad", "bad"])
            self.assertEqual(r["detail"][0]["other"], {"Unit": "1", "Miles": "47000"})

    def test_other_headers_and_line_endings(self):
        body = "1,2T3H1RFV3MC152980,A1234567890123\n2,1HGCM8263,B\n3,,C\n"
        for t in ("Fleet list\n\nid,vin_number,loan\n" + body, ("id,vin_number,loan\n" + body).replace("\n", "\r"), ("id,VIN Number,loan\n" + body).replace(",", "|")):
            r = run("vins.py", [t])
            self.assertEqual([x["status"] for x in r["detail"]], ["ok", "bad", "blank"])
        self.assertIn("no VIN header", run("vins.py", ["a,b,c\n" + body])["warning"])

    def test_ordinary_pasted_messages(self):
        a, b = "2T3H1RFV3MC152980", "1HGCM82633A004353"
        for t, n in ((f"Hi, can you check these VINs for me\n{a}\n{b}\n", 2), (f"VINs:\n{a}, {b}\n", 2), (f"My VIN is {a}, 47,000 miles", 1),
                     (f"VIN Status,VIN,Miles\nok,{a},1\nok,{b},2\n", 2), (f"VIN Last 8,VIN\nMC152980,{a}\n3A004353,{b}\n", 2)):
            c = run("vins.py", [t])["counts"]
            self.assertEqual((c.get("ok", 0) + c.get("check_digit", 0), sum(c.values())), (n, n), t)

    def test_unit_numbers_survive_without_a_header(self):
        r = run("vins.py", ["Unit11,2T3H1RFV3MC152980\nUnit12,1HGCM82633A004353\n"])
        self.assertIn("Unit12", r["detail"][1]["line"])

    def test_pasted_text(self):
        r = run("vins.py", ["Please check 2T3H1RFV3MC152980, and 1HGCM82633A004353 thanks"])
        self.assertEqual(r["rows"], 2)


if __name__ == "__main__":
    unittest.main()
