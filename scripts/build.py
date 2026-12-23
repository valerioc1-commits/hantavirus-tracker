"""Reproducible, offline build from reviewed public aggregate snapshots."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "source"
PROCESSED = ROOT / "data" / "processed"
FIPS = dict(zip(
    "01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56".split(),
    "Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|District of Columbia|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|West Virginia|Wisconsin|Wyoming".split("|")
))
OUTCOMES = {"Alive", "Dead", "Unknown"}
WHO_COUNTS = ("confirmed","probable","suspected","inconclusive","reported_deaths")
WHO_OPTIONAL = ("confirmed_deaths","probable_deaths")


def integer(value):
    """Require a nonnegative whole number; no silent coercion."""
    if isinstance(value, bool) or not str(value).isdigit():
        raise ValueError(f"Invalid count: {value!r}")
    return int(value)


def group_cdc(data):
    """CDC public aggregate rows can share keys: sum, never drop them."""
    records = data["Data"]
    if not isinstance(records, list) or not records:
        raise ValueError("Missing CDC records")
    groups = Counter()
    for row in records:
        state, period, outcome = (row[k] for k in
                                  ("StateFIPS","IllnessOnsetYear","Outcome"))
        if state not in FIPS or outcome not in OUTCOMES:
            raise ValueError(f"Unrecognized state or outcome: {state}, {outcome}")
        if period not in ("Before 1993", "Unknown"):
            if not isinstance(period, str) or not period.isdigit() or not 1993 <= int(period) <= date.today().year:
                raise ValueError(f"Invalid onset year: {period}")
        groups[state, period, outcome] += integer(row["CaseCount"])
    return [(state, FIPS[state], period, outcome, count)
            for (state, period, outcome), count in sorted(groups.items())]


def read_who(path):
    with path.open(encoding="utf-8", newline="") as f:
        reports = list(csv.DictReader(f))
    if not reports:
        raise ValueError("No reviewed WHO reports")
    keys = set()
    for r in reports:
        if r["report_id"] in keys:
            raise ValueError("Duplicate WHO report ID")
        keys.add(r["report_id"])
        for key in ("published_date", "as_of_date"):
            date.fromisoformat(r[key])
        if r["as_of_date"] > r["published_date"]:
            raise ValueError("Report cutoff after publication")
        if not r["source_url"].startswith("https://www.who.int/emergencies/disease-outbreak-news/item/"):
            raise ValueError("Non-WHO source")
        if not r["revision_note"] or r["status"] not in {"under investigation","contained"}:
            raise ValueError("Missing revision note or invalid status")
        for key in WHO_COUNTS:
            r[key] = integer(r[key])
        for key in WHO_OPTIONAL:
            r[key] = integer(r[key]) if r[key] != "" else None
        total = sum(r[k] for k in WHO_COUNTS[:4])
        if r["reported_deaths"] > total:
            raise ValueError("Deaths exceed reported cases")
        if r["confirmed_deaths"] is not None and r["confirmed_deaths"] > r["confirmed"]:
            raise ValueError("Confirmed deaths exceed confirmed cases")
        if r["probable_deaths"] is not None and r["probable_deaths"] > r["probable"]:
            raise ValueError("Probable deaths exceed probable cases")
        if all(r[k] is not None for k in WHO_OPTIONAL):
            if sum(r[k] for k in WHO_OPTIONAL) != r["reported_deaths"]:
                raise ValueError("Death classification does not reconcile")
    if len({(r["event_id"], r["published_date"]) for r in reports}) != len(reports):
        raise ValueError("Ambiguous report ordering")
    return sorted(reports, key=lambda r: (r["event_id"], r["published_date"]))


def query(conn, statement):
    return [dict(row) for row in conn.execute(statement).fetchall()]


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"Empty export: {path.name}")
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build(source=SOURCE, output=PROCESSED, dashboard=ROOT/"dashboard"/"index.html"):
    metadata = json.loads((source/"metadata.json").read_text(encoding="utf-8"))
    raw = (source/"cdc_annual_public.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != metadata["cdc"]["sha256"]:
        raise ValueError("CDC snapshot hash mismatch; review source changes first")
    data = json.loads(raw)
    grouped = group_cdc(data)
    if len(data["Data"]) != metadata["cdc"]["expected_rows"]:
        raise ValueError("CDC source row count mismatch")
    if sum(row[-1] for row in grouped) != metadata["cdc"]["expected_total"]:
        raise ValueError("CDC national total does not reconcile")
    who = read_who(source/"who_outbreak_reports.csv")
    output.mkdir(parents=True, exist_ok=True)
    db = output/"hantavirus.sqlite"
    # Rebuild in a temporary file and replace the old database only after success.
    pending = output/"hantavirus.build.sqlite"
    if pending.exists():
        pending.unlink()
    conn = sqlite3.connect(pending)
    try:
        conn.row_factory = sqlite3.Row
        conn.executescript((ROOT/"sql"/"schema.sql").read_text(encoding="utf-8"))
        conn.executemany("INSERT INTO us_surveillance VALUES (?,?,?,?,?)", grouped)
        columns = list(who[0])
        conn.executemany(
            f"INSERT INTO outbreak_reports ({','.join(columns)}) VALUES ({','.join(':'+c for c in columns)})", who
        )
        conn.commit()
        us = query(conn,"SELECT * FROM us_surveillance ORDER BY state_fips,onset_period,outcome")
        years = query(conn,"SELECT * FROM us_by_year ORDER BY onset_period")
        states = query(conn,"SELECT * FROM us_by_state ORDER BY cases DESC,state_name")
        timeline = query(conn,"SELECT * FROM outbreak_timeline ORDER BY event_id,published_date")
        latest = query(conn,"SELECT * FROM outbreak_latest ORDER BY event_id")
        summary = query(conn,"SELECT SUM(cases) AS cases FROM us_surveillance")[0]
        if summary["cases"] != metadata["cdc"]["expected_total"]:
            raise ValueError("SQL total mismatch")
        quality = {"cdc_raw_rows":len(data["Data"]), "cdc_grouped_rows":len(us),
                   "cdc_cases":summary["cases"],
                   "cdc_unknown_outcome_cases":sum(r["cases"] for r in us if r["outcome"]=="Unknown"),
                   "cdc_unknown_onset_cases":sum(r["cases"] for r in us if r["onset_period"]=="Unknown"),
                   "cdc_pre_1993_cases":sum(r["cases"] for r in us if r["onset_period"]=="Before 1993"),
                   "who_report_count":len(timeline), "checks":"passed"}
        payload = {"metadata":metadata,"quality":quality,"us":us,"years":years,
                   "states":states,"timeline":timeline,"latest":latest}
    finally:
        conn.close()
    pending.replace(db)
    for name, rows in (("us_surveillance",us),("us_by_year",years),
                       ("us_by_state",states),("outbreak_timeline",timeline),
                       ("outbreak_latest",latest)):
        write_csv(output/(name+".csv"), rows)
    (output/"quality.json").write_text(json.dumps(quality,indent=2)+"\n",encoding="utf-8")
    (output/"dashboard_data.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    template = (ROOT/"dashboard"/"template.html").read_text(encoding="utf-8")
    # Escape "<" so values cannot close the embedded JSON script element.
    embedded = json.dumps(payload,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    dashboard.write_text(template.replace("/*__DATA__*/",embedded),encoding="utf-8")
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    result = build()
    print(json.dumps(result["quality"], indent=2))
