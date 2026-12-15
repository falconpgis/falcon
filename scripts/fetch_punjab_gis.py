"""
fetch_punjab_gis.py — Punjab GIS Portal (PRSC GeoServer) layer fetcher
Source: punjabgis.punjab.gov.in:8085/geoserver/GOP/wfs
Access: Open WFS, no authentication, GeoJSON output supported
Layers: 4,975 total (confirmed Dec 2026). Priority set fetched here.
Run: weekly (weekly.yml)
"""

import json
import ssl
import urllib.request
from datetime import datetime, timezone

BASE_WFS = "https://punjabgis.punjab.gov.in:8085/geoserver/GOP/wfs"
OUTPUT_DIR = "public/data"

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

# FALCON PRIORITY LAYERS — confirmed accessible Dec 2026
# (layer_name, output_file, description, engine, falcon_priority)
LAYERS = [
    # BASE ADMIN — Engine 2
    ("GOP:pb_district",                       "punjab_gis_districts.geojson",           "Punjab district boundaries (23 districts)",             "Engine2", "critical"),
    ("GOP:pb_village",                        "punjab_gis_villages.geojson",            "All Punjab villages",                                   "Engine2", "high"),
    ("GOP:pb_block",                          "punjab_gis_blocks.geojson",              "Punjab blocks (sub-district admin units)",               "Engine2", "high"),

    # WATER — Engine 2
    ("GOP:water_phgw_pb_canal",               "punjab_gis_canals.geojson",              "Punjab canal network (2718 canals with names)",          "Engine2", "critical"),
    ("GOP:water_phgw_pb_drains",              "punjab_gis_drains.geojson",              "Punjab drainage network",                                "Engine2", "high"),
    ("GOP:water_phgw_pb_dam_reservoir",       "punjab_gis_reservoirs.geojson",          "Punjab dams and reservoirs (18)",                       "Engine2", "high"),
    ("GOP:water_phgw_pb_waterlevels",         "punjab_gis_groundwater_levels.geojson",  "Punjab groundwater level monitoring points",             "Engine2", "critical"),
    ("GOP:water_phgw_pb_wells",               "punjab_gis_wells.geojson",              "Punjab well locations (groundwater extraction)",          "Engine2", "critical"),
    ("GOP:water_phgw_pb_watershed",           "punjab_gis_watershed.geojson",           "Punjab watershed boundaries",                            "Engine2", "high"),

    # WATER CONTAMINATION — Cancer Belt — Engine 2 + Engine 5
    ("GOP:dwss_arsenic",                      "punjab_gis_arsenic.geojson",             "Arsenic contamination by Punjab block (cancer belt)",    "Engine2", "critical"),
    ("GOP:dwss_cadmium",                      "punjab_gis_cadmium.geojson",             "Cadmium contamination by Punjab block",                  "Engine2", "critical"),
    ("GOP:dwss_chromium",                     "punjab_gis_chromium.geojson",            "Chromium contamination by Punjab block",                 "Engine2", "critical"),
    ("GOP:dwss_lead",                         "punjab_gis_lead.geojson",                "Lead contamination by Punjab block",                     "Engine2", "critical"),
    ("GOP:dwss_mercury",                      "punjab_gis_mercury.geojson",             "Mercury contamination by Punjab block",                  "Engine2", "critical"),
    ("GOP:dwss_nitrate_category",             "punjab_gis_nitrate.geojson",             "Nitrate levels by block (pesticide runoff indicator)",   "Engine2", "critical"),
    ("GOP:dwss_fluoride_category",            "punjab_gis_fluoride.geojson",            "Fluoride levels by block",                               "Engine2", "high"),

    # ELECTION — Engine 3 + 4
    ("GOP:election_admn_pb_assembly_bound",   "punjab_gis_assembly.geojson",            "Punjab 117 assembly constituencies",                    "Engine3", "critical"),
    ("GOP:election_admn_pb_parliamnt_bound",  "punjab_gis_parliament.geojson",          "Punjab 13 parliamentary constituencies",                 "Engine3", "high"),
    ("GOP:election_admn_pb_polling_statn",    "punjab_gis_polling_stations.geojson",    "All Punjab polling stations",                           "Engine3", "high"),
    ("GOP:election_pb_vulnerable_polling_station", "punjab_gis_vulnerable_booths.geojson", "Vulnerable/sensitive polling booths",                "Engine3", "critical"),

    # HEALTH — Engine 2 + Engine 5
    ("GOP:hlth_ooat_centres",                 "punjab_gis_deaddiction.geojson",         "Opioid de-addiction (OOAT) centres — drug crisis map",  "Engine2", "critical"),
    ("GOP:hlth_pb_phc",                       "punjab_gis_phc.geojson",                 "Primary Health Centres (PHCs) Punjab",                  "Engine2", "high"),

    # INDUSTRY — Engine 2 + Engine 3
    ("GOP:industry_admn_pb_industry",         "punjab_gis_industry.geojson",            "Industrial units Punjab (pollution sources)",            "Engine2", "high"),
]


def wfs_fetch(type_name: str, max_features: int = 500000) -> dict | None:
    url = (
        f"{BASE_WFS}?service=WFS&version=1.0.0&request=GetFeature"
        f"&typeName={type_name}&outputFormat=application/json"
        f"&maxFeatures={max_features}"
    )
    try:
        with urllib.request.urlopen(url, context=CTX, timeout=120) as r:
            data = json.loads(r.read())
        if data.get("type") == "FeatureCollection":
            return data
        return None
    except Exception as e:
        print(f"  FAIL {type_name}: {e}")
        return None


def save(data: dict, filename: str, description: str, engine: str, priority: str) -> None:
    data["falcon_meta"] = {
        "source": "Punjab Remote Sensing Centre (PRSC) GeoServer",
        "portal": "https://punjabgis.punjab.gov.in:8085/GOP/index.jsp",
        "wfs": BASE_WFS,
        "description": description,
        "engine": engine,
        "falcon_priority": priority,
        "fetched": datetime.now(timezone.utc).isoformat(),
        "feature_count": len(data.get("features", [])),
    }
    path = f"{OUTPUT_DIR}/{filename}"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    size_kb = len(json.dumps(data)) // 1024
    print(f"  OK  {filename} — {data['falcon_meta']['feature_count']} features, {size_kb} KB")


def main():
    fetched, failed = [], []
    for layer_name, output_file, description, engine, priority in LAYERS:
        print(f"Fetching {layer_name}...")
        data = wfs_fetch(layer_name)
        if data:
            save(data, output_file, description, engine, priority)
            fetched.append(layer_name)
        else:
            failed.append(layer_name)

    manifest = {
        "source": "Punjab GIS Portal — PRSC GeoServer",
        "total_available_layers": 4975,
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "layers_fetched": fetched,
        "layers_failed": failed,
        "total_fetched": len(fetched),
        "total_failed": len(failed),
    }
    with open(f"{OUTPUT_DIR}/punjab_gis_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"\nDone: {len(fetched)}/{len(LAYERS)} fetched")
    if failed:
        print(f"Failed: {failed}")


if __name__ == "__main__":
    main()
