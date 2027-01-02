"""Red folder days from the Forex Factory calendar: USD events with high impact, to 3 May 2023.

Events without a clock time sit at 00:00 of the right date in the file. All others are converted to
New York time. The jobs report, CPI and FOMC days are checked against tables/release_dates.csv.
"""

import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

d = pd.read_csv(ROOT + "/ext/ff.csv", usecols=["DateTime", "Currency", "Impact", "Event"], dtype=str)
d = d[(d.Currency == "USD") & (d.Impact.str.startswith("High"))].copy()
ny = pd.to_datetime(d.DateTime, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
blank = d.DateTime.str[11:16].eq("00:00")
d["date"] = pd.to_datetime(d.DateTime.str[:10]).where(blank, ny.dt.normalize())
d["hm"] = ny.dt.strftime("%H:%M").where(~blank, "")
d = d[(d.date >= "2010-06-01") & (d.date <= "2023-05-03")].sort_values("date")
# how many rows have no clock time
print("no clock:", (d.hm == "").mean().round(3))
v = pd.read_csv(ROOT + "/tables/release_dates.csv", parse_dates=["date"])
v = v[(v.date >= "2010-06-01") & (v.date <= "2023-05-03")]
for a, b in [
    ("Employment Situation", ["Non-Farm Employment Change"]),
    ("CPI", ["CPI m/m", "CPI y/y", "Core CPI m/m"]),
    ("FOMC decision", ["FOMC Statement", "Federal Funds Rate"]),
]:
    A = set(v[v.event == a].date)
    B = set(d[d.Event.isin(b)].date)
    print(
        a,
        len(A),
        "ff",
        len(B),
        "both",
        len(A & B),
        "only in the list",
        sorted(x.date().isoformat() for x in A - B)[:12],
        "only in Forex Factory",
        sorted(x.date().isoformat() for x in B - A)[:12],
    )
t = (
    d[d.hm != ""]
    .groupby("Event")
    .hm.agg(
        lambda s: s.value_counts().index[0] + " %.0f%%" % (100 * s.value_counts(normalize=True).iloc[0])
    )
)
c = d.Event.value_counts()
print(pd.DataFrame({"n": c, "t": t}).sort_values("n", ascending=False).head(50).to_string())
print(
    "weekday of days", pd.Series(d.date.unique()).dt.day_name().value_counts().to_dict(), d.date.nunique()
)
d[["date", "hm", "Event"]].to_csv(ROOT + "/data/red_raw.csv", index=False)
y = d.groupby(d.date.dt.year).date.nunique()
print(y.to_dict())
