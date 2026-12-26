"""Procedural generator and loader for the 500-state national map."""
from __future__ import annotations
import hashlib, json, math, random
from pathlib import Path
from typing import Any

class NationalAdminMapDataError(ValueError):
    """Raised when the nationwide 500-state map cannot be generated consistently."""

def _read(path:Path)->dict[str,Any]:
    try: value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc: raise NationalAdminMapDataError(f"Cannot read {path}") from exc
    if not isinstance(value,dict): raise NationalAdminMapDataError(f"Expected JSON object: {path}")
    return value

def _area(poly:list[list[float]])->float:
    return abs(sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly))))/2

def _inside(point:dict[str,float],poly:list[list[float]])->bool:
    x,y=float(point["x"]),float(point["y"]); hit=False; j=len(poly)-1
    for i,(xi,yi) in enumerate(poly):
        xj,yj=poly[j]
        if (yi>y)!=(yj>y) and x<(xj-xi)*(y-yi)/(yj-yi)+xi: hit=not hit
        j=i
    return hit

def _inside_geometry(point:dict[str,float],geometry:dict[str,Any])->bool:
    if geometry["type"]=="Polygon": return _inside(point,geometry["polygon_km"])
    if geometry["type"]=="MultiPolygon": return any(_inside(point,p) for p in geometry["polygons"])
    return False

def _clip(poly:list[list[float]],a:float,b:float,c:float)->list[list[float]]:
    out=[]
    for i,p in enumerate(poly):
        q=poly[(i+1)%len(poly)]
        dp=a*p[0]+b*p[1]-c; dq=a*q[0]+b*q[1]-c
        pin=dp<=1e-8; qin=dq<=1e-8
        if pin and qin: out.append(q)
        elif pin and not qin:
            t=dp/(dp-dq); out.append([p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])])
        elif not pin and qin:
            t=dp/(dp-dq); out.append([p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])]); out.append(q)
    return out

def _voronoi(index:int,sites:list[dict[str,Any]],bounds:dict[str,float])->list[list[float]]:
    poly=[[bounds["min_x"],bounds["min_y"]],[bounds["max_x"],bounds["min_y"]],[bounds["max_x"],bounds["max_y"]],[bounds["min_x"],bounds["max_y"]]]
    s=sites[index]
    for j,o in enumerate(sites):
        if j==index: continue
        a=2*(o["x"]-s["x"]); b=2*(o["y"]-s["y"]); c=o["x"]**2+o["y"]**2-s["x"]**2-s["y"]**2
        poly=_clip(poly,a,b,c)
    return poly

def _bbox(poly:list[list[float]])->tuple[float,float,float,float]:
    xs=[p[0] for p in poly]; ys=[p[1] for p in poly]
    return min(xs),min(ys),max(xs),max(ys)

def _sample(poly:list[list[float]],seed:int,count:int,capital:dict[str,float]|None=None)->list[dict[str,float]]:
    lo_x,lo_y,hi_x,hi_y=_bbox(poly); rng=random.Random(seed); points=[]
    if capital is not None: points.append({"x":float(capital["x"]),"y":float(capital["y"])})
    attempts=0
    while len(points)<count and attempts<50000:
        attempts+=1; x=lo_x+(0.05+0.9*rng.random())*(hi_x-lo_x); y=lo_y+(0.05+0.9*rng.random())*(hi_y-lo_y)
        if _inside({"x":x,"y":y},poly) and all(math.hypot(x-p["x"],y-p["y"])>5 for p in points):
            points.append({"x":x,"y":y})
    if len(points)<count:
        cols=6; rows=math.ceil(count/cols)
        for r in range(rows):
            for c in range(cols):
                if len(points)>=count: break
                x=lo_x+(c+0.5)*(hi_x-lo_x)/cols; y=lo_y+(r+0.5)*(hi_y-lo_y)/rows
                if _inside({"x":x,"y":y},poly) and all(math.hypot(x-p["x"],y-p["y"])>1 for p in points):
                    points.append({"x":x,"y":y})
    if len(points)<count: raise NationalAdminMapDataError(f"Cannot place metropolitan anchors inside a province cell: {len(points)}/{count}")
    return points[:count]

def _scale(a:float)->str:
    if a<25000:return "very_small"
    if a<45000:return "small"
    if a<70000:return "medium"
    if a<100000:return "large"
    return "very_large"

_STATE_A=["آذر","مهر","سپهر","باران","دریا","کوه","دشت","رود","چشمه","بهار","تابان","فرزان","آرمان","نیلوفر","ارغوان","سرو","نگین","پارس","سروش","هامون","آسمان","روشن","آفتاب","زاگرس","البرز"]
_STATE_B=["پهنه","بوم","فام","دیس","گستر","پیوند","دژ","کرانه","رود","ستان","مهر","نگار","دشت","کوه","آیین","آسا","بار","سپهر","آباد","یاد"]
_PROV_A=["هور","زال","مانا","ویستا","هیراد","کیان","کاویان","ماه","سور","روشا","توس","آرکا","پویان","فرهمند","مهرآسا","گلبانگ","نوشین","پرند","چکاد","سروناز","آوید","فراز","آبتین","آروند","مهتاب","بامداد","آوای","نیکان","درفش","راشین"]
_PROV_B=["گام","بخت","نگین","فروز","دریس","آباد","رود","کوه","مهر","دیس","آیین","سپهر","گستر","دشت","بوم","دژ","آرا","نو","شاد","گان"]
_CITY_A=["آذر","مهر","سپهر","باران","دریا","کوه","دشت","رود","چشمه","بهار","تابان","فرزان","آرمان","نیلوفر","ارغوان","سرو","نگین","پارس","سروش","هامون","آسمان","روشن","آفتاب","زاگرس","البرز","گلسار","بهین","ماهان","هیراد","کاویان","مهتاب","سورنا","پویان","پرند","فراز","آوید","راشین","نوشین","ویستا","آروند"]
_CITY_B=["مهر","دیس","آیین","سپهر","بار","نگار","رود","چشمه","فام","پیوند","آسا","دژ","بوم","آرا","گستر","نوش","تاب","کوه","دشت","آوا"]
_CITY_C=["آباد","دیس","شهر","گان","ستان","دژ","فام","رود","کوه","دشت","پیوند","مهر","آیین","نگار","بوم","ساز","آرا","نو","سپهر","سرا","آسا","پارس","بار","چین","فروز","نگین","یار","آور","مهران","دیسگان"]
_CAPITAL_IDS=["city_paradise","city_mehrgan","city_azarkuh","city_nobahar","city_sepidrud","city_bandare_nilgun","city_kuhsar","city_dashtan","city_sarvestan","city_barandash"]
_CAPITAL_POP={"city_paradise":17000000,"city_mehrgan":10800000,"city_azarkuh":6400000,"city_nobahar":13700000,"city_sepidrud":9200000,"city_bandare_nilgun":21300000,"city_kuhsar":4900000,"city_dashtan":18500000,"city_sarvestan":7100000,"city_barandash":12400000}

class _Names:
    def __init__(self,atlas:dict[str,Any],pardis:dict[str,Any]):
        self.states=set(); self.provinces={p["name"] for p in atlas.get("provinces",[])}|{pardis["name"]}
        self.cities={c["name"] for c in atlas.get("cities",[])}|{c["name"] for c in pardis["major_cities"]}
        self.city_index=0
    def state(self,n:int)->str:
        if n==1: value="ایالت ویژهٔ پردیس"
        else:
            i=n-2; value="ایالت "+_STATE_A[i%len(_STATE_A)]+_STATE_B[(i//len(_STATE_A))%len(_STATE_B)]
        if value in self.states: raise NationalAdminMapDataError(f"Duplicate state name: {value}")
        self.states.add(value); return value
    def province(self,n:int)->str:
        i=n-2; value="استان "+_PROV_A[i%len(_PROV_A)]+_PROV_B[(i//len(_PROV_A))%len(_PROV_B)]
        if value in self.provinces: raise NationalAdminMapDataError(f"Duplicate province name: {value}")
        self.provinces.add(value); return value
    def city(self)->str:
        while self.city_index<len(_CITY_A)*len(_CITY_B)*len(_CITY_C):
            i=self.city_index; self.city_index+=1
            value=_CITY_A[i%len(_CITY_A)]+_CITY_B[(i//len(_CITY_A))%len(_CITY_B)]+_CITY_C[(i//(len(_CITY_A)*len(_CITY_B)))%len(_CITY_C)]
            if value not in self.cities: self.cities.add(value); return value
        raise NationalAdminMapDataError("Metropolitan name combinations exhausted")

def _profile(seed:int)->dict[str,int]:
    return {"small_cities":2+(seed*3)%5,"satellite_townships":1+(seed*5)%7,"villages":4+(seed*11)%15}

def _locality_population(p:dict[str,int])->int:
    return p["small_cities"]*18000+p["satellite_townships"]*5000+p["villages"]*900

def _rect(x0:float,y0:float,x1:float,y1:float)->list[list[float]]:
    return [[x0,y0],[x1,y0],[x1,y1],[x0,y1]]

def _grid_points(poly:list[list[float]],count:int,province_ids:list[str])->list[dict[str,Any]]:
    x0,y0=poly[0]; x1,y1=poly[2]; width=x1-x0; height=y1-y0
    dual=len(province_ids)==2; left_count=count//2 if dual else count; right_count=count-left_count if dual else 0
    points=[]
    for j in range(count):
        side=(0 if j<left_count else 1) if dual else 0
        k=j if side==0 else j-left_count; n=left_count if side==0 else right_count
        col=k%4; row=k//4; rows=math.ceil(n/4)
        sx0=x0+(width/2 if dual and side==1 else 0); sx1=x0+(width if not dual or side==1 else width/2)
        fx=(col+0.5)/4+(((j*17)%7)-3)*0.012
        fy=(row+0.5)/rows+(((j*13)%9)-4)*0.009
        points.append({"x":sx0+max(.12,min(.88,fx))*(sx1-sx0),"y":y0+max(.12,min(.88,fy))*height,
            "province_id":province_ids[side] if dual else (province_ids[0] if province_ids else None)})
    return points

def load_national_admin_map_500(repository_root:str|Path)->dict[str,Any]:
    """Generate 500 federal states, 500 provinces and their metropolitan anchors."""
    root=Path(repository_root).expanduser().resolve()
    master=_read(root/"data/world/administrative_map_500.json")
    if master.get("id")!="national_administrative_map_500": raise NationalAdminMapDataError("Unexpected map id")
    from .province import load_pardis_province
    pardis=load_pardis_province(root)
    if pardis["id"]!="province_pardis" or pardis["administrative_capital_city_id"]!="city_paradise":
        raise NationalAdminMapDataError("Existing Pardis Province reference is invalid")
    atlas=_read(root/"data/world/atlas.json"); atlas_cities={c["id"]:c for c in atlas.get("cities",[])}
    if any(cid not in atlas_cities for cid in _CAPITAL_IDS): raise NationalAdminMapDataError("A legacy metropolis capital is missing")
    names=_Names(atlas,pardis)
    sites=[{"id":cid,"x":atlas_cities[cid]["x"],"y":atlas_cities[cid]["y"]} for cid in _CAPITAL_IDS]
    core={"min_x":-500,"max_x":500,"min_y":-350,"max_y":350}
    cells=[_voronoi(i,sites,core) for i in range(10)]
    states=[]; provinces=[]; metro_records=[]; all_city_by_id={}
    for cid,c in atlas_cities.items(): all_city_by_id[cid]=dict(c)
    for c in pardis["major_cities"]: all_city_by_id[c["id"]]=dict(c)
    for cid in _CAPITAL_IDS: all_city_by_id[cid]["state_id"]=None
    serial=0

    def make_metro(state_no:int,province_id:str|None,point:dict[str,float],capital:bool=False,existing:dict[str,Any]|None=None)->dict[str,Any]:
        nonlocal serial
        sid=f"state_{state_no:03d}"
        if existing:
            profile=_profile(state_no*101+serial+1)
            rec={"id":existing["id"],"name":existing["name"],"en":existing.get("en",existing["name"]),
                "type":"metropolitan_city","record_kind":"existing_city_reference","reference_existing_city_id":existing["id"],
                "state_id":sid,"province_id":province_id,"x":existing["x"],"y":existing["y"],
                "population_target":_CAPITAL_POP[existing["id"]],"urban_area_km2":existing.get("area_km2",300),
                "role":"provincial_capital_metropolitan_city" if capital else "regional_metropolitan_center",
                "locality_profile":profile,"locality_radius_km":2.5}
            return rec
        serial+=1
        profile=_profile(serial); name=names.city(); ident=f"metro_{serial:06d}"
        rec={"id":ident,"name":name,"en":f"Metro {serial:06d}","type":"metropolitan_city","record_kind":"generated",
            "state_id":sid,"province_id":province_id,"x":round(float(point["x"]),3),"y":round(float(point["y"]),3),
            "population_target":500000+(serial*7919)%1750000,"urban_area_km2":120+(serial*17)%380,
            "role":"provincial_capital_metropolitan_city" if capital else "regional_metropolitan_center",
            "locality_profile":profile,"locality_radius_km":2.5}
        return rec

    # State 001 references the existing Pardis Province and its fifty untouched major-city shards.
    capital_cell=cells[0]; pardis_polygon=pardis["boundary"]["polygon_km"]
    geometry={"type":"MultiPolygon","polygons":[capital_cell,pardis_polygon],"parts_roles":["capital_city_enclave","existing_province_boundary"]}
    pardis_ids=["city_paradise",*[c["id"] for c in pardis["major_cities"]]]
    p_area=pardis["region_area_km2"]+_area(capital_cell)
    p_state={"id":"state_001","name":names.state(1),"en":"Pardis Special State","type":"federal_state","zone_id":"belt_01",
        "administrative_mode":"legacy_capital","province_ids":["province_pardis"],"capital_city_id":"city_paradise",
        "metropolitan_city_ids":pardis_ids,"metropolitan_city_count":len(pardis_ids),"geometry":geometry,
        "area_km2":round(p_area,3),"scale_class":_scale(p_area),
        "population_target":_CAPITAL_POP["city_paradise"]+pardis["population_target"]["total"],
        "counts":{"major_cities":51,"small_cities":0,"satellite_cities":pardis["counts"]["satellite_cities"],
            "townships":pardis["counts"]["townships"],"villages":pardis["counts"]["villages"]},
        "source_reference":"data/world/provinces/pardis_province.json",
        "geometry_note":"A capital enclave around Pardis plus the unchanged existing Pardis Province polygon."}
    states.append(p_state)
    all_city_by_id["city_paradise"]["state_id"]="state_001"; all_city_by_id["city_paradise"]["province_id"]="province_pardis"
    for c in pardis["major_cities"]:
        all_city_by_id[c["id"]]["state_id"]="state_001"; all_city_by_id[c["id"]]["province_id"]="province_pardis"

    # The other nine historical metropolitan cities anchor nine new provinces.
    for idx in range(1,10):
        state_no=idx+1; city=atlas_cities[_CAPITAL_IDS[state_no-1]]
        poly=cells[idx]; province_id=f"map_province_{state_no:03d}"
        count=20+(state_no%9); points=_sample(poly,7000+state_no,count,city)
        metros=[]
        for j,pt in enumerate(points):
            rec=make_metro(state_no,province_id,pt,j==0,city if j==0 else None)
            metros.append(rec); all_city_by_id[rec["id"]]=dict(rec); metro_records.append(rec)
        prof=_profile_sum(metros); pop=sum(c["population_target"]+_locality_population(c["locality_profile"]) for c in metros); a=_area(poly)
        prov={"id":province_id,"name":names.province(state_no),"en":f"Province {state_no:03d}","type":"province",
            "state_id":f"state_{state_no:03d}","capital_city_id":city["id"],"capital_city_name":city["name"],
            "metropolitan_city_ids":[c["id"] for c in metros],"metropolitan_city_count":len(metros),
            "geometry":{"type":"Polygon","polygon_km":poly},"area_km2":round(a,3),"scale_class":_scale(a),
            "population_target":pop,"counts":{"major_cities":len(metros),**prof}}
        provinces.append(prov)
        state={"id":f"state_{state_no:03d}","name":names.state(state_no),"en":f"State {state_no:03d}","type":"federal_state",
            "zone_id":f"belt_{(state_no-1)//50+1:02d}","administrative_mode":"legacy_capital",
            "province_ids":[province_id],"capital_city_id":city["id"],"metropolitan_city_ids":[c["id"] for c in metros],
            "metropolitan_city_count":len(metros),"geometry":{"type":"Polygon","polygon_km":poly},
            "area_km2":round(a,3),"scale_class":_scale(a),"population_target":pop,
            "counts":{"major_cities":len(metros),**prof,"satellite_cities":0}}
        states.append(state)

    # Variable-size 490-cell national region.
    x0,x1,y0,y1=1900.0,7900.0,-3000.0,3000.0
    row_counts=[24 if r%2==0 else 25 for r in range(20)]
    row_weights=[.78+.44*(.5+.5*math.sin((r+1)*1.17)) for r in range(20)]
    total_weight=sum(row_weights); y=y0; province_no=11
    mode_counts={"direct_state_administration":0,"one_province":0,"two_provinces":0}
    regular=0
    for r,ncols in enumerate(row_counts):
        height=(y1-y0)*row_weights[r]/total_weight
        col_weights=[.82+.36*(.5+.5*math.cos((c+1)*1.31+(r+1)*.63)) for c in range(ncols)]
        col_sum=sum(col_weights); x=x0
        for c,wgt in enumerate(col_weights):
            regular+=1; state_no=10+regular; width=(x1-x0)*wgt/col_sum
            left,right=x,x+width; bottom,top=y,y+height; poly=_rect(left,bottom,right,top); x=right
            perm=((regular-1)*197)%490
            mode="direct_state_administration" if perm<100 else ("two_provinces" if perm<200 else "one_province")
            if mode=="direct_state_administration": pids=[]; mode_counts[mode]+=1
            elif mode=="two_provinces":
                pids=[f"map_province_{province_no:03d}",f"map_province_{province_no+1:03d}"];province_no+=2;mode_counts[mode]+=1
            else:
                pids=[f"map_province_{province_no:03d}"];province_no+=1;mode_counts[mode]+=1
            n=20+(state_no*7)%9
            # Each metro is placed well inside its parent state; two-province states split the points evenly.
            left_n=n//2 if len(pids)==2 else n; right_n=n-left_n if len(pids)==2 else 0
            metros=[]
            for j in range(n):
                side=0 if (len(pids)!=2 or j<left_n) else 1
                k=j if side==0 else j-left_n; local_n=left_n if side==0 else right_n
                col=k%4; row=k//4; rows=math.ceil(local_n/4)
                sx0=left+(width/2 if len(pids)==2 and side==1 else 0)
                sx1=left+(width if len(pids)!=2 or side==1 else width/2)
                fx=(col+.5)/4+(((j*17)%7)-3)*.012; fy=(row+.5)/rows+(((j*13)%9)-4)*.009
                point={"x":sx0+max(.12,min(.88,fx))*(sx1-sx0),"y":bottom+max(.12,min(.88,fy))*height}
                pid=pids[side] if len(pids)==2 else (pids[0] if pids else None)
                capital=(pid is not None and not any(m["province_id"]==pid for m in metros))
                rec=make_metro(state_no,pid,point,capital)
                metros.append(rec);all_city_by_id[rec["id"]]=dict(rec);metro_records.append(rec)
            state_provinces=[]
            if len(pids)==1:
                groups=[(pids[0],metros,poly)]
            elif len(pids)==2:
                mid=(left+right)/2
                groups=[(pids[0],[m for m in metros if m["province_id"]==pids[0]],_rect(left,bottom,mid,top)),
                    (pids[1],[m for m in metros if m["province_id"]==pids[1]],_rect(mid,bottom,right,top))]
            else: groups=[]
            for pid,group,gpoly in groups:
                prof=_profile_sum(group); pop=sum(m["population_target"]+_locality_population(m["locality_profile"]) for m in group); a=_area(gpoly); first=group[0]
                prov={"id":pid,"name":names.province(int(pid[-3:])),"en":f"Province {pid[-3:]}","type":"province",
                    "state_id":f"state_{state_no:03d}","capital_city_id":first["id"],"capital_city_name":first["name"],
                    "metropolitan_city_ids":[m["id"] for m in group],"metropolitan_city_count":len(group),
                    "geometry":{"type":"Polygon","polygon_km":gpoly},"area_km2":round(a,3),"scale_class":_scale(a),
                    "population_target":pop,"counts":{"major_cities":len(group),**prof}}
                provinces.append(prov);state_provinces.append(prov)
            prof=_profile_sum(metros);pop=sum(m["population_target"]+_locality_population(m["locality_profile"]) for m in metros);a=_area(poly)
            state={"id":f"state_{state_no:03d}","name":names.state(state_no),"en":f"State {state_no:03d}","type":"federal_state",
                "zone_id":f"belt_{(state_no-1)//50+1:02d}","administrative_mode":mode,
                "province_ids":pids,"capital_city_id":state_provinces[0]["capital_city_id"] if state_provinces else metros[0]["id"],
                "metropolitan_city_ids":[m["id"] for m in metros],"metropolitan_city_count":len(metros),
                "geometry":{"type":"Polygon","polygon_km":poly},"area_km2":round(a,3),"scale_class":_scale(a),
                "population_target":pop,"counts":{"major_cities":len(metros),**prof,"satellite_cities":0}}
            states.append(state)
        y+=height

    if len(states)!=500 or len(provinces)!=499 or province_no!=501 or regular!=490:
        raise NationalAdminMapDataError(f"Wrong generated totals: {len(states)} states, {len(provinces)+1} provinces")
    if mode_counts!={"direct_state_administration":100,"one_province":290,"two_provinces":100}:
        raise NationalAdminMapDataError(f"Wrong state distribution: {mode_counts}")

    # Attach reference city records and check every map anchor against the polygon hierarchy.
    for c in metro_records:
        if c.get("record_kind")=="existing_city_reference":
            src=atlas_cities[c["reference_existing_city_id"]]; obj=dict(src);obj.update(c);all_city_by_id[c["id"]]=obj
    all_city_ids=set()
    for state in states:
        ids=state["metropolitan_city_ids"]
        if len(ids)<20 or len(ids)!=state["metropolitan_city_count"]: raise NationalAdminMapDataError(f"{state['id']} has fewer than 20 metropolises")
        if state["capital_city_id"] not in all_city_by_id or not _inside_geometry(all_city_by_id[state["capital_city_id"]],state["geometry"]):
            raise NationalAdminMapDataError(f"Capital outside {state['id']}")
        for cid in ids:
            if cid in all_city_ids: raise NationalAdminMapDataError(f"Metropolis assigned to multiple states: {cid}")
            all_city_ids.add(cid);city=all_city_by_id[cid]
            if not _inside_geometry(city,state["geometry"]): raise NationalAdminMapDataError(f"{cid} outside {state['id']}")
    province_by_id={p["id"]:p for p in provinces}
    for province in provinces:
        if province["state_id"] not in {s["id"] for s in states}: raise NationalAdminMapDataError("Province has unknown parent state")
        for cid in province["metropolitan_city_ids"]:
            if all_city_by_id[cid].get("province_id")!=province["id"] or not _inside_geometry(all_city_by_id[cid],province["geometry"]):
                raise NationalAdminMapDataError(f"Invalid city-to-province relation for {cid}")
    cap_assign=master["ten_legacy_metropolitan_province_capitals"]
    if len(cap_assign)!=10 or len({x["capital_city_id"] for x in cap_assign})!=10: raise NationalAdminMapDataError("Ten unique legacy capitals are required")
    for item in cap_assign:
        cid,pid=item["capital_city_id"],item["province_id"]
        if cid not in atlas_cities: raise NationalAdminMapDataError(f"Missing old capital {cid}")
        if pid=="province_pardis":
            if pardis["administrative_capital_city_id"]!=cid: raise NationalAdminMapDataError("Pardis capital mismatch")
        elif pid not in province_by_id or province_by_id[pid]["capital_city_id"]!=cid:
            raise NationalAdminMapDataError(f"Wrong province capital {cid} / {pid}")

    state_names=[s["name"] for s in states];province_names=[pardis["name"],*[p["name"] for p in provinces]]
    metro_names=[all_city_by_id[cid]["name"] for cid in all_city_ids]
    if len(state_names)!=len(set(state_names)): raise NationalAdminMapDataError("Duplicate state names")
    if len(province_names)!=len(set(province_names)): raise NationalAdminMapDataError("Duplicate province names")
    if len(metro_names)!=len(set(metro_names)): raise NationalAdminMapDataError("Duplicate metropolitan names")

    city_list=[all_city_by_id[cid] for cid in sorted(all_city_ids)]
    prof=_profile_sum([c for c in city_list if c.get("locality_profile")])
    pc=pardis["counts"]
    totals={"states":500,"provinces":500,"major_cities":len(all_city_ids),"small_cities":prof["small_cities"],
        "satellite_cities":pc["satellite_cities"],"townships":prof["satellite_townships"]+pc["townships"],
        "villages":prof["villages"]+pc["villages"]}
    return {"master":master,"states":states,"provinces":provinces,"metropolitan_cities":city_list,
        "pardis_province":pardis,"totals":totals,"state_distribution":mode_counts}

def _profile_sum(records:list[dict[str,Any]])->dict[str,int]:
    out={"small_cities":0,"satellite_townships":0,"villages":0}
    for c in records:
        p=c.get("locality_profile",{})
        for key in out: out[key]+=int(p.get(key,0))
    return out

def expand_metropolitan_localities(city:dict[str,Any])->dict[str,list[dict[str,Any]]]:
    """Generate unique named small cities, satellite townships and villages for one metropolis."""
    profile=city.get("locality_profile")
    if not profile:return{"small_cities":[],"satellite_townships":[],"villages":[]}
    seed=int.from_bytes(hashlib.sha256(city["id"].encode("utf-8")).digest()[:4],"big")
    radius=float(city.get("locality_radius_km",2.5))
    def build(kind:str,count:int,prefix:str)->list[dict[str,Any]]:
        out=[]
        for i in range(1,int(count)+1):
            angle=i*2.399963229728653+(seed%10000)/10000.0;distance=radius*math.sqrt(i/(count+1))
            out.append({"id":f"{city['id']}:{kind}:{i:02d}","name":f"{prefix}{city['name']} {i:02d}","type":kind,
                "parent_city_id":city["id"],"parent_state_id":city.get("state_id"),"parent_province_id":city.get("province_id"),
                "x":round(float(city["x"])+math.cos(angle)*distance,3),"y":round(float(city["y"])+math.sin(angle)*distance,3)})
        return out
    return{"small_cities":build("small_city",profile.get("small_cities",0),"نو"),
        "satellite_townships":build("satellite_township",profile.get("satellite_townships",0),"شهرک "),
        "villages":build("village",profile.get("villages",0),"روستای ")}
