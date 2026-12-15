"""
compute_cancer_belt.py
Composite heavy metal contamination score per village water source.
Reads:  public/data/punjab_gis_{arsenic,cadmium,chromium,lead,mercury,nitrate,fluoride}.geojson
Writes: public/data/punjab_cancer_belt.geojson
Run:    weekly (after fetch_punjab_gis.py)
"""
import json, math

BASE = "public/data"

LIMITS = {"arsenic":0.01,"cadmium":0.003,"chromium":0.05,"lead":0.01,"mercury":0.001,"nitrate":45.0,"fluoride":1.5}
FILES  = {c: f"punjab_gis_{c}.geojson" for c in LIMITS}
VFIELD = {"arsenic":"arsenic","cadmium":"cadmium","chromium":"chromium","lead":"lead","mercury":"mercury","nitrate":"nitrate","fluoride":"fluoride"}

def parse_val(v):
    if v is None: return None
    if isinstance(v,(int,float)): return float(v) if v>=0 else None
    s=str(v).strip()
    if not s or s in ("Not Diagnosed","N.R","NA","-","0","0.0"): return None
    try: return float(s)
    except: return None

village_data = {}
for contam, fname in FILES.items():
    with open(BASE+"/"+fname, encoding="utf-8") as f: d=json.load(f)
    for ft in d["features"]:
        g=ft.get("geometry")
        if not g or g["type"]!="Point": continue
        lon,lat=g["coordinates"]; key=(round(lat,5),round(lon,5))
        p=ft["properties"]
        if key not in village_data:
            village_data[key]={"lat":lat,"lon":lon,"district":p.get("district",""),"block":p.get("block",""),
                               "village":p.get("vil_name",p.get("village","")),"source":p.get("source",""),"contaminants":{}}
        val=parse_val(p.get(VFIELD[contam]))
        village_data[key]["contaminants"][contam]={"value":val,"category":p.get("cat_"+contam[:2],"") or p.get("cat_as","") or ""}

out_features=[]
for key,vd in village_data.items():
    score=0; exceedances=[]; measured=0
    for contam,info in vd["contaminants"].items():
        val=info["value"]
        if val is None: continue
        measured+=1; limit=LIMITS[contam]
        if val>limit:
            ratio=val/limit; pts=min(14,7*math.log2(ratio+1)); score+=pts
            exceedances.append({"contaminant":contam,"value":round(val,5),"limit":limit,"ratio":round(ratio,2),"points":round(pts,1)})
    score=min(100,round(score,1))
    risk="Extreme" if score>=70 else "High" if score>=40 else "Moderate" if score>=20 else "Low" if score>=5 else "Safe"
    out_features.append({"type":"Feature","geometry":{"type":"Point","coordinates":[vd["lon"],vd["lat"]]},"properties":{
        "district":vd["district"],"block":vd["block"],"village":vd["village"],"water_source":vd["source"],
        "composite_score":score,"risk_level":risk,"contaminants_measured":measured,
        "exceedances_count":len(exceedances),"exceedances":exceedances,
        "arsenic_mgl":vd["contaminants"].get("arsenic",{}).get("value"),
        "lead_mgl":vd["contaminants"].get("lead",{}).get("value"),
        "cadmium_mgl":vd["contaminants"].get("cadmium",{}).get("value"),
        "chromium_mgl":vd["contaminants"].get("chromium",{}).get("value"),
        "nitrate_mgl":vd["contaminants"].get("nitrate",{}).get("value"),
        "fluoride_mgl":vd["contaminants"].get("fluoride",{}).get("value"),
        "mercury_mgl":vd["contaminants"].get("mercury",{}).get("value"),
    }})

out_features.sort(key=lambda f: -f["properties"]["composite_score"])
by_risk={}
for f in out_features:
    r=f["properties"]["risk_level"]; by_risk[r]=by_risk.get(r,0)+1
scores=[f["properties"]["composite_score"] for f in out_features if f["properties"]["composite_score"]>0]

result={"type":"FeatureCollection","falcon_meta":{
    "source":"PRSC GeoServer — DWSS contamination layers (7 heavy metals)",
    "derived_by":"FALCON compute_cancer_belt.py",
    "description":"Punjab village-level water contamination composite score (0-100). WHO/BIS limits.",
    "engine":"Engine2",
    "methodology":"Logarithmic exceedance scoring summed across 7 contaminants",
    "risk_bands":{"Extreme":">=70","High":"40-70","Moderate":"20-40","Low":"5-20","Safe":"<5"},
    "summary":{"total_sources":len(out_features),"risk_distribution":by_risk,
                "avg_score_nonzero":round(sum(scores)/len(scores),1) if scores else 0}},"features":out_features}

with open(BASE+"/punjab_cancer_belt.geojson","w",encoding="utf-8") as f:
    json.dump(result,f,ensure_ascii=False,separators=(",",":"))
print(f"Done: {len(out_features)} village sources scored. Risk: {by_risk}")
