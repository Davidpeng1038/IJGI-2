"""Read, repair and filter the register extract; build data/*.csv."""
import numpy as np, pandas as pd
from .config import *

R = np.pi / 180
def km(a, b, la, lo):
    h = np.sin((la-a)*R/2)**2 + np.cos(a*R)*np.cos(la*R)*np.sin((lo-b)*R/2)**2
    return 2*6371.0*np.arcsin(np.sqrt(h))

def dms(x):
    """23.5933 written for 23 deg 59 min 33 s -> decimal degrees."""
    s = f"{x:.4f}"; d, f = s.split(".")
    sec = int(f[2:])
    if sec >= 60: sec /= 10            # "4090" is 40 min 9.0 s (Pingtung)
    return int(d) + int(f[:2])/60 + sec/3600

# Hub coordinates in the raw file that are not decimal degrees (d.mmss notation).
DMS_HUBS = ("Hualien", "Taitung", "Pingtung", "Yilan", "Keelung")
# The raw file has the TRA station; the sales (Guiren District) surround the HSR station.
TAINAN_HSR = (22.9252, 120.2857)
SHIFTED = ("Fu Jen University", "Wenxin Forest Park", "Daan Forest Park", "Central Park")
HSR_ONLY = {"Taoyuan", "Changhua", "Yunlin", "Chiayi"}

def clean_name(s):
    return s.str.strip().str.replace(" Station", "", regex=False)

def build():
    d = pd.read_csv(RAW/"housing_price_raw.csv", encoding="utf-8-sig", low_memory=False)
    num = lambda x: pd.to_numeric(x, errors="coerce")
    sh = d["Building Age"].astype(str).str.contains("/")        # rows shifted by one column
    o = pd.DataFrame({"hub": clean_name(d["Station Name"]), "city": d["City"], "district": d["District"],
                      "land": d["Total Land Area"], "floor": num(d["Floor"].astype(str).str.split(",").str[0])})
    pick = lambda a, b: np.where(sh, num(d[a]), num(d[b]))
    o["bedrooms"] = pick("Living Rooms", "Bedrooms");      o["living"] = pick("Total Price", "Living Rooms")
    o["total_price"] = pick("Unit Price", "Total Price");  o["unit_price"] = pick("Parking Lot", "Unit Price")
    o["parking"] = pick("Main Building Area", "Parking Lot"); o["main_area"] = pick("Transaction Date", "Main Building Area")
    o["age"] = pick("Station Distance", "Building Age")
    o["date"] = pd.to_datetime(d["Transaction Date"].where(~sh, d["Building Age"]), errors="coerce")
    o["lat"], o["lon"] = d["Latitude2"], d["Longitude2"]
    hubs = pd.DataFrame({"hub": o.hub, "lat": d["Latitude1"], "lon": d["Longitude1"]}).drop_duplicates("hub").set_index("hub")
    hubs["note"] = "as recorded"
    for h in DMS_HUBS:
        hubs.loc[h, ["lat", "lon"]] = [dms(hubs.lat[h]), dms(hubs.lon[h])]; hubs.loc[h, "note"] = "d.mmss converted to decimal degrees"
    hubs.loc["Tainan", ["lat", "lon"]] = TAINAN_HSR; hubs.loc["Tainan", "note"] = "TRA station replaced by HSR station"
    o["hub_km"] = km(o.hub.map(hubs.lat), o.hub.map(hubs.lon), o.lat, o.lon)
    steps = [("Raw records", len(o))]
    for name, m in (("Positive land and main building area", (o.land > 0) & (o.main_area > 0)),
                    ("Unit price at least NT$10,000/m2", o.unit_price >= 10000),
                    ("Dated August 2012 to May 2026", (o.date >= "2012-08-01") & (o.date < "2026-06-01")),
                    ("Within 10 km of the assigned hub", o.hub_km <= 10)):
        o = o[m.reindex(o.index)]; steps.append((name, len(o)))
    o = o.reset_index().rename(columns={"index": "raw_row"})
    den = pd.read_csv(RAW/"TR_shops_density.csv"); den.columns = ["hub", "dens500", "dens1000", "dens1500"]
    den["hub"] = clean_name(den.hub); hubs = hubs.join(den.set_index("hub"))
    o = o.merge(den, on="hub", how="left", validate="m:1")
    o["address"] = pd.factorize(o.lat.map("{:.7f}".format) + "," + o.lon.map("{:.7f}".format))[0]
    o = o.sort_values(["date", "raw_row"], kind="stable").reset_index(drop=True)
    hubs["sales"] = o.hub.value_counts(); hubs["mean_unit_price"] = o.groupby("hub").unit_price.mean()
    return o, hubs.sort_values("sales", ascending=False), pd.DataFrame(steps, columns=["step", "records"]), int(sh.sum())

def index_table():
    x = pd.read_csv(REF/"housing_price_index.csv"); x["q"] = pd.PeriodIndex(x.quarter, freq="Q").map(lambda p: p.ordinal)
    return x.set_index("q").index_2016_100

def lagged_index(dates, lag=INDEX_LAG_Q):
    x = index_table(); q = pd.PeriodIndex(dates, freq="Q").map(lambda p: p.ordinal).to_numpy() - lag
    return x.reindex(np.clip(q, x.index.min(), x.index.max())).to_numpy() / 100

_mem = {}
def load():
    if "d" not in _mem:
        o = pd.read_csv(DATA/"housing_clean.csv", parse_dates=["date"])
        h = pd.read_csv(DATA/"hubs.csv", index_col="hub")
        o["idx"] = lagged_index(o.date); _mem["d"] = (o, h)
    return _mem["d"]

if __name__ == "__main__":
    o, h, s, n = build()
    o.to_csv(DATA/"housing_clean.csv", index=False); h.to_csv(DATA/"hubs.csv", index_label="hub")
    s.to_csv(DATA/"cleaning_log.csv", index=False); print(s, n)
