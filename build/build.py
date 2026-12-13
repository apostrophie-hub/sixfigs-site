#!/usr/bin/env python3
"""Six Figs data build.

Reads a pull file from build/source/ and writes data/roles.js for the site.

    python3 build/build.py                       # newest source file, today's date
    python3 build/build.py --today 2026-12-12    # set the date the 90 day rule counts from

What it does:
  * drops employers in EXCLUDE (by employer name or parent company)
  * drops roles first posted more than 90 days before --today
  * cleans location text (street addresses, office codes)
  * fixes a few employer names
  * writes data/roles.js as window.SF_DATA, the format index.html reads

Pay is not set here. The site estimates base pay in the browser from level, company
type, size, city, function and title, marks every estimate EST, and shows the factors.
A role whose posting lists pay should carry it at index 12 as [lowK, highK]; the site
then shows it as posted pay, not an estimate.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDE = {"dentsu"}  # employer names or parent companies that Six Figs does not list
NAME_FIX = {"interpublic": "Interpublic", "gmmb": "GMMB"}
WINDOW_DAYS = 90

US_STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts",
    "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
    "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
    "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}


def clean_place(tok):
    tok = tok.strip()
    if not tok or re.fullmatch(r"\d+", tok):
        return ""
    tok = re.sub(r",\s*(United States of America|United States|USA|US)$", "", tok)
    if not re.match(r"^\d", tok):
        tok = re.sub(r",(?=\S)", ", ", tok)
    # "1000 Nicollet Mall, Minneapolis,MN 55403-2542" -> "Minneapolis, Minnesota"
    m = re.match(r"^\d+\s.*?,\s*([A-Za-z .'-]+?),\s*([A-Z]{2})\s+\d{5}(-\d{4})?$", tok)
    if m:
        return m.group(1).strip() + ", " + US_STATES.get(m.group(2), m.group(2))
    # "NY NY 111 W 33rd St" -> "New York, New York"
    if re.match(r"^NY NY\b", tok):
        return "New York, New York"
    # "New York - 150 E 42nd" -> "New York"; "Chicago - N. State" -> "Chicago"
    m = re.match(r"^([A-Za-z .'-]+?)\s+-\s+.+$", tok)
    if m:
        return m.group(1).strip()
    return tok


def clean_loc(loc):
    if not loc:
        return loc
    parts = re.split(r";\s*", loc)
    more = 0
    m = re.search(r"\s\+(\d+) more$", parts[-1])
    if m:
        more = int(m.group(1))
        parts[-1] = parts[-1][: m.start()]
    out = []
    for p in parts:
        c = clean_place(p)
        if c and c not in out:
            out.append(c)
    if len(out) > 3:
        more += len(out) - 3
        out = out[:3]
    s = "; ".join(out)
    return s + (" +%d more" % more if more else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=None)
    ap.add_argument("--today", default=dt.date.today().isoformat())
    a = ap.parse_args()
    src = a.source or sorted(glob.glob(os.path.join(ROOT, "build", "source", "roles-*.json")))[-1]
    today = dt.date.fromisoformat(a.today)
    cutoff = today - dt.timedelta(days=WINDOW_DAYS)

    j = json.load(open(src, encoding="utf-8"))
    D, META = j["D"], j["META"]

    excluded_emp = {
        i for i, e in enumerate(D["emp"])
        if e[0].strip().lower() in EXCLUDE or (e[1] or "").strip().lower() in EXCLUDE
    }
    n_excl = n_old = 0
    keep = []
    for r in D["r"]:
        if r[1] in excluded_emp:
            n_excl += 1
            continue
        if not r[8] or dt.date.fromisoformat(r[8]) < cutoff:
            n_old += 1
            continue
        keep.append(list(r))

    # re-index employers and metros so the file only carries what it uses
    emp_map, emp = {}, []
    mt_map, mt = {}, []
    for r in keep:
        if r[1] not in emp_map:
            e = list(D["emp"][r[1]])
            e[0] = NAME_FIX.get(e[0], e[0])
            emp_map[r[1]] = len(emp)
            emp.append(e)
        r[1] = emp_map[r[1]]
        if r[5] not in mt_map:
            mt_map[r[5]] = len(mt)
            mt.append(D["mt"][r[5]])
        r[5] = mt_map[r[5]]
        r[4] = clean_loc(r[4])
        r[6] = ""

    dropped = dict(META["dropped"])
    key = "posted more than 90 days ago"
    dropped[key] = dropped.get(key, 0) + n_old
    if n_excl:
        dropped["employer Six Figs does not list"] = n_excl

    def long_date(d):
        return d.strftime("%B ") + str(d.day) + d.strftime(", %Y")

    # Some posting dates (stored in UTC) fall the day after the pull date. Say so plainly.
    pulled = dt.datetime.strptime(META["pulled"], "%B %d, %Y").date()
    latest = max(dt.date.fromisoformat(r[8]) for r in keep)
    if latest > pulled:
        pulled_label = pulled.strftime("%B ") + str(pulled.day) + " and " + str(latest.day) + pulled.strftime(", %Y") \
            if latest.month == pulled.month and (latest - pulled).days == 1 else long_date(latest)
    else:
        pulled_label = long_date(pulled)

    meta = {
        "pulled": pulled_label,
        "built": long_date(today),
        "cutoff": long_date(cutoff),
        "raw": META["raw"],
        "dropped": dropped,
        "sources": [s for s in META["sources"] if not any(x in s[0].lower() for x in EXCLUDE)],
        "gaps": META["gaps"],
    }
    out = {"D": {"emp": emp, "et": D["et"], "fn": D["fn"], "mt": mt, "wm": D["wm"], "src": D["src"], "r": keep}, "META": meta}
    path = os.path.join(ROOT, "data", "roles.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write("/* Six Figs roles. Built " + meta["built"] + " from " + os.path.basename(src) + ". Do not edit; run build/build.py. */\n")
        f.write("window.SF_DATA=")
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    print("source", os.path.basename(src), "| today", today, "| cutoff", cutoff)
    print("kept", len(keep), "| employers", len(emp), "| dropped as old", n_old, "| excluded employers", n_excl)
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
