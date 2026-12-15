"""
fetch_puda.py — PUDA portal data fetcher (server-side, no CORS restriction)
Source: puda.gov.in/puda-Gateway/api/
7 regional urban authorities: PUDA=2, GMADA=3, GLADA=1, BDA=4, JDA=5, ADA=6, PDA=7
Run: weekly (weekly.yml)
"""

import json
import urllib.request
import urllib.error
from datetime import datetime, timezone

GATEWAY = "https://www.puda.gov.in/puda-Gateway/api/"
OUTPUT  = "public/data/punjab_urban_schemes.json"

AUTHORITIES = [
    {"id": 2, "code": "PUDA",  "name": "Punjab Urban Planning & Development Authority", "city": "Mohali"},
    {"id": 3, "code": "GMADA", "name": "Greater Mohali Area Development Authority",     "city": "Mohali"},
    {"id": 1, "code": "GLADA", "name": "Greater Ludhiana Area Development Authority",   "city": "Ludhiana"},
    {"id": 4, "code": "BDA",   "name": "Bathinda Development Authority",                "city": "Bathinda"},
    {"id": 5, "code": "JDA",   "name": "Jalandhar Development Authority",               "city": "Jalandhar"},
    {"id": 6, "code": "ADA",   "name": "Amritsar Development Authority",                "city": "Amritsar"},
    {"id": 7, "code": "PDA",   "name": "Patiala Development Authority",                 "city": "Patiala"},
]

ENDPOINTS = [
    ("NewSchemes",      {"ApiParams": {"Search": "", "PageNo": 1, "PageSize": 500}}),
    ("Tenders",         {"ApiParams": {"Search": "", "PageNo": 1, "PageSize": 500}}),
    ("Notices",         {"ApiParams": {"Search": "", "PageNo": 1, "PageSize": 500}}),
    ("MasterPlanList",  {"ApiParams": {"Search": "", "PageNo": 1, "PageSize": 100}}),
]

HEADERS = {
    "Content-Type": "application/json",
    "Accept":       "application/json",
    "Origin":       "https://www.puda.gov.in",
    "Referer":      "https://www.puda.gov.in/",
    "User-Agent":   "Mozilla/5.0 (compatible; FALCON-bot/1.0)",
}


def post(endpoint: str, payload: dict) -> dict | None:
    url  = GATEWAY + endpoint
    body = json.dumps(payload).encode()
    req  = urllib.request.Request(url, data=body, headers=HEADERS, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        print(f"    HTTP {e.code} on {endpoint}")
        return None
    except Exception as e:
        print(f"    ERR {endpoint}: {e}")
        return None


def main():
    result = {
        "source":     "PUDA portal — puda.gov.in/puda-Gateway/api/",
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "authorities": []
    }

    for auth in AUTHORITIES:
        print(f"Fetching {auth['code']} (OrgId={auth['id']})...")
        auth_data = {
            "org_id":   auth["id"],
            "code":     auth["code"],
            "name":     auth["name"],
            "city":     auth["city"],
            "endpoints": {}
        }

        for ep_name, ep_params in ENDPOINTS:
            payload = {"OrgId": auth["id"], **ep_params}
            data = post(ep_name, payload)
            if data:
                # Normalise — PUDA API wraps results differently per endpoint
                items = (data.get("Data") or data.get("data") or
                         data.get("Result") or data.get("result") or
                         data if isinstance(data, list) else [])
                auth_data["endpoints"][ep_name] = {
                    "count": len(items),
                    "items": items[:200]   # cap at 200 per endpoint per authority
                }
                print(f"    {ep_name}: {len(items)} items")
            else:
                auth_data["endpoints"][ep_name] = {"count": 0, "items": [], "error": True}

        result["authorities"].append(auth_data)

    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    total = sum(
        ep["count"]
        for auth in result["authorities"]
        for ep in auth["endpoints"].values()
    )
    print(f"\nSaved {OUTPUT} — {total} total records across 7 authorities")


if __name__ == "__main__":
    main()
