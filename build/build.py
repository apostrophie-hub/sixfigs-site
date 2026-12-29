#!/usr/bin/env python3
"""Six Figs data build.

Reads the pull files in build/source/ and writes data/roles.js for the site.

    python3 build/build.py                       # newest source files, today's date
    python3 build/build.py --today 2026-12-28    # set the date the 30 day rule counts from

There are two kinds of source file:
  * exec-YYYY-MM-DD.json: executive roles (VP and up) at agencies, brands, platforms, tech
    companies and retail media networks, each one opened on the employer's own site. These make the new section at the top of the list. A role leaves the section when
    it was posted more than 30 days ago. The site applies the same rule again in the browser, so
    old roles drop off even when nobody runs this script.
  * roles-YYYY-MM-DD.json: a wide pull of all functions. The November 2026 pull stays on the
    site, marked with the date it was checked.

What it does:
  * puts every role in one of four job types: Creative, Media, CXM or PR (see jobtypes.py)
  * drops employers in EXCLUDE (by employer name or parent company)
  * drops wide pull roles first posted before ARCHIVE_CUTOFF
  * cleans location text (street addresses, office codes)
  * fixes a few employer names
  * writes data/roles.js as window.SF_DATA, the format index.html reads

Pay is not set here. The site estimates base pay in the browser from level, company
type, size, city, function and title, marks every estimate EST, and shows the factors.
A role whose posting lists pay should carry it at index 12 as [lowK, highK]; the site
then shows it as posted pay, not an estimate. updates-YYYY-MM-DD.json does this for roles that
were opened again after the pull: {"<posting URL>": {"pay": [lowK, highK], "checked": "date"}}.
Index 13 is the job type and index 14 is the date of a later check.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jobtypes import TYPES, job_type  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCLUDE = set()  # employer names or parent companies that Six Figs does not list, in lower case
NAME_FIX = {"interpublic": "Interpublic", "gmmb": "GMMB"}
ARCHIVE_CUTOFF = "2026-09-13"  # first posting date the November 2026 pull goes back to
EXEC_DAYS = 30  # the executive section holds roles posted in the last 30 days only

GROUPS = ["Agency", "Brand", "Platform or publisher", "Tech", "Retail media"]  # company types; the order matches index.html
VP_TITLE = re.compile(r"\b(vp|svp|evp|vice president|head|chief (?!of staff)|president|managing director|general manager)\b", re.I)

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
    cutoff = dt.date.fromisoformat(ARCHIVE_CUTOFF)
    updates = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "build", "source", "updates-*.json"))):
        updates.update(json.load(open(f, encoding="utf-8")))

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
        r = list(r)
        while len(r) < 13:
            r.append(0)
        r.append(job_type(r[0], r[2], D["emp"][r[1]]))
        up = updates.get(r[10])
        r.append(up["checked"] if up else 0)
        if up and up.get("pay"):
            r[12] = up["pay"]
        keep.append(r)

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
        # the pull filed "client partner" and "partner manager" titles outside agencies as VP level; they are not
        if r[3] == 4 and emp[r[1]][2] > 1 and not VP_TITLE.search(r[0]):
            r[3] = 2
        r[4] = clean_loc(r[4])
        r[6] = ""

    dropped = dict(META["dropped"])
    key = "first posted before " + cutoff.strftime("%B ") + str(cutoff.day)
    dropped[key] = dropped.pop("posted more than 90 days ago", 0) + n_old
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

    # executive section
    ex_src = sorted(glob.glob(os.path.join(ROOT, "build", "source", "exec-*.json")))[-1]
    ex = json.load(open(ex_src, encoding="utf-8"))
    oldest = (today - dt.timedelta(days=EXEC_DAYS)).isoformat()
    xroles = []
    for x in ex["roles"]:
        if x["posted"] < oldest or x["agency"].lower() in EXCLUDE or x["parent"].lower() in EXCLUDE:
            continue
        for m in x["metros"]:
            if m not in mt:
                mt.append(m)
        xroles.append([x["id"], x["title"], x["agency"], x["parent"], x["agencyType"], TYPES.index(x["jobType"]), x["level"],
                       x["loc"], [mt.index(m) for m in x["metros"]], x["mode"], x["posted"], x["pay"] or 0, x["url"], x["openings"],
                       D["fn"].index(x["fn"]), GROUPS.index(x["group"])])
    xroles.sort(key=lambda x: x[10], reverse=True)
    checked = dt.date.fromisoformat(ex["checked"])
    meta["exec"] = {"checked": long_date(checked), "days": EXEC_DAYS}
    out = {"X": xroles, "D": {"emp": emp, "et": D["et"], "fn": D["fn"], "mt": mt, "wm": D["wm"], "src": D["src"], "jt": TYPES, "r": keep}, "META": meta}
    path = os.path.join(ROOT, "data", "roles.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write("/* Six Figs roles. Built " + meta["built"] + " from " + os.path.basename(src) + ". Do not edit; run build/build.py. */\n")
        f.write("window.SF_DATA=")
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")
    print("source", os.path.basename(src), "| today", today, "| cutoff", cutoff)
    print("kept", len(keep), "| employers", len(emp), "| dropped as old", n_old, "| excluded employers", n_excl)
    n = [0] * 4
    for r in keep:
        n[r[13]] += 1
    print("job types", dict(zip(TYPES, n)))
    n = [0] * 4
    for x in xroles:
        n[x[5]] += 1
    print("company types", {g: sum(1 for x in xroles if x[15] == i) for i, g in enumerate(GROUPS)})
    print("executive section", len(xroles), "from", os.path.basename(ex_src), dict(zip(TYPES, n)))
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
