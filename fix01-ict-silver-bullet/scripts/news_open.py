"""Red folder days for the locked years.

Forex Factory to 7 April 2025, where that file ends. After that the Babypips calendar, for the kinds of
release that Forex Factory marked red at least half the time in the 12 months before (KEEP).
Where both exist they agree on 122 of 131 weekdays.
"""

import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = "ADP CB CL CPI ECI EL FED FPMI GDP ISMM ISMS JOLTS MIN NFP PCE POW PPI RS TR".split()
BIG = "NFP CPI FED".split()
END = pd.Timestamp("2025-04-07")
d = pd.read_csv(ROOT + "/ext/ff.csv", usecols=["DateTime", "Currency", "Impact", "Event"], dtype=str)
d = d[(d.Currency == "USD") & d.Impact.str.startswith("High")]
ny = pd.to_datetime(d.DateTime, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
d = d.assign(
    date=pd.to_datetime(d.DateTime.str[:10]).where(d.DateTime.str[11:16].eq("00:00"), ny.dt.normalize())
)
d = d[(d.date >= "2023-05-04") & (d.date <= END)]
b3 = [
    "Non-Farm Employment Change",
    "CPI m/m",
    "CPI y/y",
    "Core CPI m/m",
    "FOMC Statement",
    "Federal Funds Rate",
]
rows = {}
for t, e in zip(d.date, d.Event):
    rows[t] = max(rows.get(t, 0), int(e in b3))
for l in open(ROOT + "/ext/bp/events.txt"):
    a, b = l.split()
    if a[10] == "*" and a[:10] != "2025-04-02":
        continue  # no clock time, postponed by the shutdown
    t = (
        pd.Timestamp(a[:10])
        if a[10] == "*"
        else pd.Timestamp(a + ":00", tz="UTC").tz_convert("America/New_York").tz_localize(None).normalize()
    )
    k = [x for x in b.split(",") if x in KEEP]
    if k and t > END and t <= pd.Timestamp("2026-05-01"):
        rows[t] = max(rows.get(t, 0), int(any(x in BIG for x in k)))
o = pd.DataFrame(sorted(rows.items()), columns=["date", "big3"])
o.to_csv(ROOT + "/tables/red_open.csv", index=False)
print(len(o), o.date.min().date(), o.date.max().date(), "big3", o.big3.sum())
