"""Load and validate two fully independent national territorial map systems."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any

class NationalAdminMapDataError(ValueError):
    """Raised when the independent 500-province / 500-state map is inconsistent."""

def _read(path:Path)->dict[str,Any]:
    try: value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc: raise NationalAdminMapDataError(f"Cannot read {path}") from exc
    if not isinstance(value,dict): raise NationalAdminMapDataError(f"Expected JSON object in {path}")
    return value

def _inside(x:float,y:float,poly:list[list[float]])->bool:
    hit=False;j=len(poly)-1
    for i,(xi,yi) in enumerate(poly):
        xj,yj=poly[j]
        if (yi>y)!=(yj>y) and x<(xj-xi)*(y-yi)/(yj-yi)+xi:hit=not hit
        j=i
    return hit

def _inside_geometry(point:dict[str,Any],geometry:dict[str,Any])->bool:
    if geometry.get("type")!="Polygon":return False
    return _inside(float(point["x"]),float(point["y"]),geometry["polygon_km"])

def _bbox(poly:list[list[float]])->tuple[float,float,float,float]:
    xs=[p[0] for p in poly];ys=[p[1] for p in poly]
    return min(xs),min(ys),max(xs),max(ys)

def _profile_totals(cities:list[dict[str,Any]])->dict[str,int]:
    out={"small_cities":0,"satellite_townships":0,"villages":0}
    for city in cities:
        p=city.get("locality_profile",{})
        for key in out:out[key]+=int(p.get(key,0))
    return out

def load_national_admin_map_500(repository_root:str|Path)->dict[str,Any]:
    """Return exactly 500 provinces and 500 separate states; no parent-child relation exists."""
    root=Path(repository_root).expanduser().resolve()
    master=_read(root/"data/world/administrative_map_500.json")
    if master.get("id")!="national_administrative_map_500":raise NationalAdminMapDataError("Unexpected map id")
    from .province import load_pardis_province
    pardis=load_pardis_province(root)
    if pardis["id"]!="province_pardis" or pardis["administrative_capital_city_id"]!="city_paradise":
        raise NationalAdminMapDataError("The original Pardis Province reference is invalid")
    atlas=_read(root/"data/world/atlas.json")
    atlas_cities={c["id"]:dict(c) for c in atlas.get("cities",[])}
    provinces=[];states=[];seen_province_ids=set();seen_state_ids=set()
    province_city_records=[];state_city_records=[]
    for entry in master.get("province_shards",[]):
        shard=_read(root/entry["path"]);rows=shard.get("provinces",[])
        if len(rows)!=entry["count"]:raise NationalAdminMapDataError("Province shard count mismatch")
        for p in rows:
            if p["id"] in seen_province_ids:raise NationalAdminMapDataError(f"Duplicate province id {p['id']}")
            seen_province_ids.add(p["id"]);provinces.append(p)
            province_city_records.extend(p.get("major_cities",[]))
    for entry in master.get("state_shards",[]):
        shard=_read(root/entry["path"]);rows=shard.get("states",[])
        if len(rows)!=entry["count"]:raise NationalAdminMapDataError("State shard count mismatch")
        for s in rows:
            if s["id"] in seen_state_ids:raise NationalAdminMapDataError(f"Duplicate state id {s['id']}")
            seen_state_ids.add(s["id"]);states.append(s)
            state_city_records.extend(s.get("major_cities",[]))
    if len(provinces)!=500 or len(states)!=500:raise NationalAdminMapDataError("Expected exactly 500 provinces and 500 states")
    pardis_rows=[p for p in provinces if p["id"]=="province_pardis"]
    if len(pardis_rows)!=1 or pardis_rows[0].get("source_is_read_only") is not True:
        raise NationalAdminMapDataError("Existing Pardis Province must appear once as a read-only reference")
    if len([p for p in provinces if p["id"]!="province_pardis"])!=499:raise NationalAdminMapDataError("Expected 499 new provinces")
    if any("state_id" in p or "state_ids" in p for p in provinces):raise NationalAdminMapDataError("A province must not be nested in a state")
    if any("province_id" in s or "province_ids" in s for s in states):raise NationalAdminMapDataError("A state must not contain a province")

    # State and province territorial systems occupy disjoint map regions.
    pb=master["independent_geographic_regions"]["province_territories"]["bounds"]
    sb=master["independent_geographic_regions"]["state_territories"]["bounds"]
    if float(pb["max_x"])>=float(sb["min_x"]):raise NationalAdminMapDataError("State and province regions overlap")
    if master["independent_geographic_regions"]["overlap"] is not False:raise NationalAdminMapDataError("Map must declare non-overlap")
    if master["administrative_relationships"]!={"province_to_state":None,"state_to_province":None,"independent_sets":True}:
        raise NationalAdminMapDataError("State and province hierarchy is not allowed")

    # Existing cities and Pardis's fifty major-city shards are references, never duplicated or rewritten.
    cities_by_id=dict(atlas_cities)
    for city in pardis["major_cities"]:cities_by_id[city["id"]]=dict(city)
    pids=set();sids=set()
    for p in provinces:
        if p["id"]=="province_pardis":
            if p["capital_city_id"]!="city_paradise" or p["major_city_count"]!=51:raise NationalAdminMapDataError("Pardis capital or city count changed")
            if p["geometry_reference"]["source_file"]!="data/world/provinces/pardis_province.json":raise NationalAdminMapDataError("Pardis geometry must remain a source reference")
            if p["major_city_ids"]!=["city_paradise",*[c["id"] for c in pardis["major_cities"]]]:raise NationalAdminMapDataError("Pardis city references changed")
            continue
        if len(p["major_city_ids"])!=p["major_city_count"] or len(p.get("major_cities",[]))!=p["major_city_count"]:
            raise NationalAdminMapDataError(f"Province city count mismatch: {p['id']}")
        if not 1<=p["major_city_count"]<=12:raise NationalAdminMapDataError(f"New province scale is invalid: {p['id']}")
        if "province_id" not in p.get("major_cities",[{}])[0] and p["major_cities"][0].get("record_kind")!="existing_atlas_city_reference":
            raise NationalAdminMapDataError(f"Missing province city ownership in {p['id']}")
        for city in p["major_cities"]:
            if city["id"] in pids:raise NationalAdminMapDataError(f"Duplicate province metropolis id {city['id']}")
            pids.add(city["id"])
            if not _inside_geometry(city,p["geometry"]):raise NationalAdminMapDataError(f"{city['name']} lies outside {p['id']}")
            if city.get("record_kind")!="existing_atlas_city_reference" and city.get("province_id")!=p["id"]:
                raise NationalAdminMapDataError(f"Wrong province assignment for {city['id']}")
            if city["id"] not in cities_by_id:cities_by_id[city["id"]]=dict(city)
    for s in states:
        n=s["major_city_count"]
        if n<20 or n!=len(s["major_city_ids"]) or n!=len(s.get("major_cities",[])):
            raise NationalAdminMapDataError(f"{s['id']} must have at least twenty major cities")
        if len(s["major_city_ids"])!=len(set(s["major_city_ids"])):raise NationalAdminMapDataError(f"Duplicate city id inside {s['id']}")
        for city in s["major_cities"]:
            if city["id"] in sids or city["id"] in pids:raise NationalAdminMapDataError(f"City shared by the separate systems: {city['id']}")
            sids.add(city["id"])
            if city.get("state_id")!=s["id"] or "province_id" in city:raise NationalAdminMapDataError(f"State city ownership invalid: {city['id']}")
            if not _inside_geometry(city,s["geometry"]):raise NationalAdminMapDataError(f"{city['name']} lies outside {s['id']}")
            cities_by_id[city["id"]]=dict(city)

    all_major_ids={"city_paradise",*[c["id"] for c in pardis["major_cities"]],*pids,*sids}
    city_names=[cities_by_id[cid]["name"] for cid in all_major_ids if cid in cities_by_id]
    if len(city_names)!=len(set(city_names)):raise NationalAdminMapDataError("Duplicate major-city names across the national map")
    province_names=[p["name"] for p in provinces];state_names=[s["name"] for s in states]
    if len(province_names)!=500 or len(set(province_names))!=500:raise NationalAdminMapDataError("Province names are not unique")
    if len(state_names)!=500 or len(set(state_names))!=500:raise NationalAdminMapDataError("State names are not unique")

    # All ten legacy metropolises must head ten provinces; this is independent of the state map.
    capitals=master["legacy_capital_provinces"]
    if len(capitals)!=10 or len({x["capital_city_id"] for x in capitals})!=10:raise NationalAdminMapDataError("Ten unique legacy province capitals are required")
    for item in capitals:
        p=next((v for v in provinces if v["id"]==item["province_id"]),None)
        if p is None or p["capital_city_id"]!=item["capital_city_id"]:raise NationalAdminMapDataError(f"Wrong legacy province capital: {item['name']}")

    expected=master["counts"]
    psmall=_profile_totals(province_city_records);ssmall=_profile_totals(state_city_records)
    totals={"provinces":500,"states":500,"major_cities":51+len(pids)+len(sids),
        "small_cities":psmall["small_cities"]+ssmall["small_cities"],
        "townships":psmall["satellite_townships"]+ssmall["satellite_townships"]+pardis["counts"]["townships"],
        "villages":psmall["villages"]+ssmall["villages"]+pardis["counts"]["villages"]+len(atlas.get("villages",[]))}
    checks={"provinces":500,"states":500,"major_cities":expected["total_major_cities"],
        "small_cities":expected["total_small_cities"],"townships":expected["total_townships"],"villages":expected["total_villages"]}
    for key,value in checks.items():
        if totals[key]!=value:raise NationalAdminMapDataError(f"National count mismatch for {key}: {totals[key]} != {value}")
    return {"master":master,"provinces":provinces,"states":states,"pardis_province":pardis,
        "metropolitan_cities":[cities_by_id[k] for k in sorted(cities_by_id) if k in all_major_ids],"totals":totals}

def expand_metropolitan_localities(city:dict[str,Any])->dict[str,list[dict[str,Any]]]:
    """Deterministically generate uniquely named small cities, townships and villages."""
    profile=city.get("locality_profile")
    if not profile:return {"small_cities":[],"satellite_townships":[],"villages":[]}
    seed=int.from_bytes(hashlib.sha256(city["id"].encode()).digest()[:4],"big")
    radius=float(city.get("locality_radius_km",2.5))
    def build(kind:str,count:int,prefix:str)->list[dict[str,Any]]:
        rows=[]
        for i in range(1,int(count)+1):
            angle=i*2.399963229728653+(seed%10000)/10000
            distance=radius*math.sqrt(i/(count+1))
            rows.append({"id":f"{city['id']}:{kind}:{i:02d}","name":f"{prefix}{city['name']} {i:02d}","type":kind,
                "parent_city_id":city["id"],"parent_territory_id":city.get("state_id") or city.get("province_id"),
                "x":round(float(city["x"])+math.cos(angle)*distance,3),"y":round(float(city["y"])+math.sin(angle)*distance,3)})
        return rows
    return {"small_cities":build("small_city",profile.get("small_cities",0),"شهر کوچک "),
        "satellite_townships":build("satellite_township",profile.get("satellite_townships",0),"شهرک اقماری "),
        "villages":build("village",profile.get("villages",0),"روستای ")}
