#!/usr/bin/env python3
"""Check a list of VINs before spending calls. Python 3 standard library, no network.

  python3 vins.py list.csv        or        python3 vins.py < pasted.txt

A table keeps one result per row, with its row number and its other columns. Loose text gives one result per VIN found.
status: ok | check_digit (well formed, wrong check digit: usually a typo on a North American VIN, normal on others)
        | bad | duplicate | blank. `maybe` is the same VIN with a likely misread letter fixed; ask before using it.
"""
import collections, csv, io, json, re, sys

VALUE = {**{str(i): i for i in range(10)}, **dict(zip("ABCDEFGH", range(1, 9))), **dict(zip("JKLMN", range(1, 6))),
         "P": 7, "R": 9, **dict(zip("STUVWXYZ", range(2, 10)))}
WEIGHT = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2]
FORM = re.compile(r"[A-HJ-NPR-Z0-9]{17}")


def check_ok(vin):
    r = sum(VALUE[c] * w for c, w in zip(vin, WEIGHT)) % 11
    return vin[8] == ("X" if r == 10 else str(r))


def judge(cell, seen):
    raw = str(cell or "").strip()
    vin = re.sub(r"[\s\-]", "", raw).upper()
    if not vin:
        return dict(status="blank")
    if FORM.fullmatch(vin):
        if vin in seen:
            return dict(vin=vin, status="duplicate", same_as=seen[vin])
        return dict(vin=vin, status="ok" if check_ok(vin) else "check_digit")
    out = dict(vin=raw[:40], status="bad", why=f"{len(vin)} characters, not 17" if len(vin) != 17 else "has a character VINs never use")
    if re.fullmatch(r"\d(\.\d+)?E\+\d+", raw, re.I):
        out["why"] = "the spreadsheet turned it into a number; format the column as text and export again"
    fixed = vin.translate(str.maketrans("OQI", "001"))
    if fixed != vin and FORM.fullmatch(fixed) and check_ok(fixed):
        out["maybe"] = fixed
        if fixed in seen:
            out["same_as"] = seen[fixed]
    return out


raw = open(sys.argv[1], "rb").read() if len(sys.argv) > 1 else sys.stdin.buffer.read()
text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig", "replace")
text = text.replace("\r\n", "\n").replace("\r", "\n")
lines = text.split("\n")
is_vin = lambda x: bool(FORM.fullmatch(re.sub(r"[\s\-]", "", x).upper()) and re.search(r"[A-Za-z]", x))
table = None
for at, line in enumerate(lines[:10]):          # a title or blank rows can sit above the header
    if any(is_vin(w) for w in re.findall(r"[\w-]+", line)):
        break
    for sep in (",", "\t", ";", "|"):
        head = [h.strip() for h in next(csv.reader([line], delimiter=sep), [])]
        cols = [i for i, h in enumerate(head) if re.search(r"(^|[^a-z])vins?([^a-z]|$)|vehicle ?id", h, re.I)]
        if not cols:
            continue
        body = list(csv.reader(io.StringIO("\n".join(lines[at + 1:])), delimiter=sep))
        hits = {i: sum(1 for r in body if i < len(r) and is_vin(r[i])) for i in cols}
        col = max(cols, key=lambda i: hits[i])
        everywhere = sum(is_vin(w) for r in body for c in r for w in re.findall(r"[\w-]+", c))
        if hits[col] and hits[col] >= everywhere:      # a VIN outside the column means this isn't a tidy table
            table = body
            while table and not any(c.strip() for c in table[-1]):
                table.pop()
            break
    if table is not None:
        break
rows, seen = [], {}
if table is not None:
    for n, r in enumerate(table, at + 2):
        d = {"row": n, **judge(r[col] if col < len(r) else "", seen)}
        extra = {h: r[i][:80] for i, h in enumerate(head) if i != col and i < len(r) and r[i].strip()}
        if extra:
            d["other"] = extra
        rows.append(d)
        if d["status"] in ("ok", "check_digit"):
            seen[d["vin"]] = n
else:
    for n, line in enumerate(lines, 1):
        whole = re.sub(r"[\s\-]", "", line).upper()
        words = [line] if FORM.fullmatch(whole) else [w for w in re.findall(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", line) if len(w) >= 11 and re.search(r"\d", w)]
        for w in words:
            d = {"row": n, **judge(w, seen)}
            if len(words) == 1 and line.strip() != w:
                d["line"] = line.strip()[:120]          # keeps a unit number when the list has no header
            rows.append(d)
            if d["status"] in ("ok", "check_digit"):
                seen[d["vin"]] = n
counts = collections.Counter(r["status"] for r in rows)
note = {}
if table is None and sum(l.count(",") >= 2 or l.count("\t") >= 1 for l in lines) > 2:
    note = dict(warning="This looks like a table with no VIN header, so rows can be missed. Name the VIN column 'vin' and run it again.")
print(json.dumps(dict(**note, read_as="table" if table is not None else "text", rows=len(rows), counts=counts,
                      ready=[r["vin"] for r in rows if r["status"] == "ok"], detail=rows), indent=1))
