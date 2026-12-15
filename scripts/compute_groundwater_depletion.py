"""
compute_groundwater_depletion.py
Derives depletion rate per monitoring point from PRSC groundwater levels.
Reads:  public/data/punjab_gis_groundwater_levels.geojson
Writes: public/data/punjab_groundwater_depletion.geojson
Run:    weekly (after fetch_punjab_gis.py)
"""
import json, math

BASE = "public/data"

SEASON_COLS = [
    "may_03","aug_03","nov_03","jan_04","may_04","aug_04","nov_04","jan_05",
    "may_05","aug_05","nov_05","jan_06","may_06","aug_06","nov_06","jan_07",
    "may_07","aug_07","nov_07","jan_08","may_08","aug_08","nov_08","jan_09",
    "may_13","aug_13","june_12_13","oct_12_13","june_13_14","oct_13_14",
]
COL_YEAR = {
    "may_03":2003,"aug_03":2003,"nov_03":2003,"jan_04":2004,
    "may_04":2004,"aug_04":2004,"nov_04":2004,"jan_05":2005,
    "may_05":2005,"aug_05":2005,"nov_05":2005,"jan_06":2006,
    "may_06":2006,"aug_06":2006,"nov_06":2006,"jan_07":2007,
    "may_07":2007,"aug_07":2007,"nov_07":2007,"jan_08":2008,
    "may_08":2008,"aug_08":2008,"nov_08":2008,"jan_09":2009,
    "may_13":2013,"aug_13":2013,
    "june_12_13":2013,"oct_12_13":2013,"june_13_14":2014,"oct_13_14":2014,
}

def parse_val(v):
    if v is None: return None
    if isinstance(v, (int, float)): return float(v) if v > 0 else None
    s = str(v).strip()
    if not s or s in ("0","0.0","N.R","DWLR Fitted","NR","-","NA"): return None
    try: return float(s)
    except: return None

with open(BASE + "/punjab_gis_groundwater_levels.geojson", encoding="utf-8") as f:
    src = json.load(f)

out_features = []
for ft in src["features"]:
    p = ft["properties"]
    readings = [(COL_YEAR[c], parse_val(p.get(c))) for c in SEASON_COLS]
    readings = [(y, v) for y, v in readings if v is not None and 0.5 < v < 100]
    if len(readings) < 3: continue
    readings.sort()
    years = [r[0] for r in readings]; vals = [r[1] for r in readings]
    n = len(readings); xm = sum(years)/n; ym = sum(vals)/n
    num = sum((years[i]-xm)*(vals[i]-ym) for i in range(n))
    den = sum((years[i]-xm)**2 for i in range(n))
    slope = num/den if den else 0
    total_drop = readings[-1][1] - readings[0][1]
    severity = "Critical" if slope>=0.5 else "Severe" if slope>=0.3 else "Moderate" if slope>=0.1 else "Stable" if slope>=0 else "Recovering"
    out_features.append({"type":"Feature","geometry":ft["geometry"],"properties":{
        "village":p.get("village",""),"block":p.get("block",""),
        "site_no":p.get("siteno"),
        "earliest_mbl":round(readings[0][1],2),"latest_mbl":round(readings[-1][1],2),
        "total_drop_m":round(total_drop,2),"depletion_rate_m_per_yr":round(slope,3),
        "readings_count":n,"year_span":readings[-1][0]-readings[0][0],
        "severity":severity,"source":p.get("sourcedept","GWC"),
    }})

rates = [f["properties"]["depletion_rate_m_per_yr"] for f in out_features]
result = {"type":"FeatureCollection","falcon_meta":{
    "source":"PRSC GeoServer — water_phgw_pb_waterlevels",
    "derived_by":"FALCON compute_groundwater_depletion.py",
    "description":"Punjab groundwater depletion rate (metres/year) per monitoring point. Positive = deepening water table.",
    "engine":"Engine2","methodology":"Linear regression over seasonal readings 2003–2014",
    "summary":{
        "total_monitoring_points":len(src["features"]),"points_computed":len(out_features),
        "points_insufficient_data":len(src["features"])-len(out_features),
        "avg_depletion_rate_m_yr":round(sum(rates)/len(rates),3) if rates else 0,
        "max_depletion_rate_m_yr":round(max(rates),3) if rates else 0,
        "critical_gt_0_5":sum(1 for r in rates if r>=0.5),
        "severe_0_3_to_0_5":sum(1 for r in rates if 0.3<=r<0.5),
        "moderate_0_1_to_0_3":sum(1 for r in rates if 0.1<=r<0.3),
        "stable_or_recovering":sum(1 for r in rates if r<0.1),
    }},"features":out_features}

with open(BASE+"/punjab_groundwater_depletion.geojson","w",encoding="utf-8") as f:
    json.dump(result,f,ensure_ascii=False,separators=(",",":"))
print(f"Done: {len(out_features)} depletion points computed")
