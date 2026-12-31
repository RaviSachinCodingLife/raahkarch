"""RaahKharch API: free OpenStreetMap services only. Run: uvicorn backend:app --reload"""
import sqlite3, time, math
from functools import lru_cache
import numpy as np, requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

UA = {"User-Agent": "RaahKharch/1.0 (student project)"}
DB = "raahkharch.db"
# Multipliers follow NH Fee Rules 2008 base rates (car 0.65, LCV 1.05, 2-axle 2.20 Rs/km ...)
VEHICLES = {
    "Car / Jeep / Van / SUV": 1.0,
    "LCV / Mini bus": 1.05 / .65,
    "Bus / Truck (2 axle)": 2.20 / .65,
    "3 axle commercial": 2.40 / .65,
    "Multi axle (4 to 6)": 3.45 / .65,
    "Oversized (7+ axle)": 4.20 / .65,
    "Two wheeler (exempt on NH)": 0.0,
    "Three wheeler (exempt on NH)": 0.0,
    "Tractor (exempt on NH)": 0.0,
}

app = FastAPI(title="RaahKharch API")

def db():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS trips(ts TEXT DEFAULT CURRENT_TIMESTAMP, src TEXT, dst TEXT, "
              "vehicle TEXT, km REAL, plazas INT, fastag REAL, nofastag REAL)")
    return c

def get(url, **params):
    try:
        r = requests.get(url, params=params, headers=UA, timeout=60)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        raise HTTPException(502, f"Free map service is busy, try again shortly ({e.__class__.__name__})")

@lru_cache(512)
def geocode(place: str):
    time.sleep(1)  # Nominatim allows 1 request per second
    hit = get("https://nominatim.openstreetmap.org/search", q=place, format="json", countrycodes="in", limit=1)
    if not hit:
        raise HTTPException(404, f"Could not find '{place}' in India. Add the district or state.")
    return float(hit[0]["lat"]), float(hit[0]["lon"])

def km_between(lat, lon, pts):
    dy = (pts[:, 0] - lat) * 111.2
    dx = (pts[:, 1] - lon) * 111.2 * math.cos(math.radians(lat))
    return np.hypot(dx, dy)

@lru_cache(128)
def route(src: str, dst: str):
    a, b = geocode(src), geocode(dst)
    j = get(f"https://router.project-osrm.org/route/v1/driving/{a[1]},{a[0]};{b[1]},{b[0]}",
            overview="full", geometries="geojson")
    if j.get("code") != "Ok":
        raise HTTPException(404, "No road route found")
    r = j["routes"][0]
    pts = np.array([[y, x] for x, y in r["geometry"]["coordinates"]])
    return r["distance"] / 1000, r["duration"] / 3600, pts

@lru_cache(128)
def plazas(src: str, dst: str):
    pts = route(src, dst)[2]
    (s, w), (n, e) = pts.min(0), pts.max(0)
    q = f'[out:json][timeout:50];node["barrier"="toll_booth"]({s},{w},{n},{e});out;'
    found = []
    for el in get("https://overpass-api.de/api/interpreter", data=q)["elements"]:
        d = km_between(el["lat"], el["lon"], pts)
        i = int(d.argmin())
        if d[i] < 0.2:
            found.append((i, el["lat"], el["lon"], el.get("tags", {}).get("name", "")))
    out = []
    for _, lat, lon, name in sorted(found):
        # many booths belong to one plaza: merge those within 2 km
        near = [p for p in out if km_between(lat, lon, np.array([[p["lat"], p["lon"]]]))[0] < 2]
        if near:
            if name and near[0]["name"].startswith("Plaza "):
                near[0]["name"] = name
            continue
        out.append({"name": name or f"Plaza {len(out)+1}", "lat": lat, "lon": lon})
    return out

class Trip(BaseModel):
    src: str = Field(min_length=2)
    dst: str = Field(min_length=2)

@app.post("/route")
def route_api(t: Trip):
    km, hrs, pts = route(t.src, t.dst)
    try:
        pz, warn = plazas(t.src, t.dst), None
    except HTTPException:
        pz, warn = None, "Plaza lookup failed, so the fee uses distance only."
    step = max(1, len(pts) // 800)
    return {"km": km, "hours": hrs, "path": pts[::step].tolist(), "plazas": pz, "warning": warn}

@app.get("/vehicles")
def vehicles():
    return VEHICLES

class Save(Trip):
    vehicle: str
    km: float
    plazas: int
    fastag: float
    nofastag: float

@app.post("/history")
def save(s: Save):
    with db() as c:
        c.execute("INSERT INTO trips(src,dst,vehicle,km,plazas,fastag,nofastag) VALUES(?,?,?,?,?,?,?)",
                  (s.src, s.dst, s.vehicle, s.km, s.plazas, s.fastag, s.nofastag))
    return {"ok": True}

@app.get("/history")
def history():
    with db() as c:
        cur = c.execute("SELECT * FROM trips ORDER BY ts DESC LIMIT 500")
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur]
