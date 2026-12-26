"""Procedurally generate and validate the complete facilities layer for Paradise."""
from __future__ import annotations
import json, math
from pathlib import Path
from typing import Any

class CapitalFacilitiesDataError(ValueError):
    """Raised when the capital facilities registry is inconsistent."""

def _read(path: Path) -> dict[str, Any]:
    try:
        value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:
        raise CapitalFacilitiesDataError(f"Cannot read {path}") from exc
    if not isinstance(value,dict):
        raise CapitalFacilitiesDataError(f"Expected JSON object: {path}")
    return value

def _inside(x: float, y: float, polygon: list[list[float]]) -> bool:
    hit=False
    j=len(polygon)-1
    for i,(xi,yi) in enumerate(polygon):
        xj,yj=polygon[j]
        if (yi>y)!=(yj>y) and x<(xj-xi)*(y-yi)/(yj-yi)+xi:
            hit=not hit
        j=i
    return hit

def _profile_weight(spec: dict[str,Any], district: dict[str,Any]) -> float:
    weight=1.0
    kind=district.get("kind")
    density=district.get("density_profile")
    if density in {"high_density_mixed","mixed_urban","waterfront_mixed"}: weight*=1.18
    if density=="low_density": weight*=0.82
    if density=="employment_and_logistics": weight*=0.90
    if kind in spec.get("preferred_district_kinds",[]): weight*=3.8
    if int(district["id"][-2:]) in spec.get("preferred_district_numbers",[]): weight*=9.0
    group=spec["group"]
    if group=="education_research" and kind in {"industrial","logistics"}: weight*=0.65
    if group=="sport_and_open_space" and kind in {"green_residential","recreation","waterfront","waterfront_residential","low_density_residential"}: weight*=2.1
    if group=="commerce_finance" and kind in {"financial","commercial","commercial_financial","historic_commercial"}: weight*=2.2
    return max(weight,0.08)

def _allocate(spec: dict[str,Any], districts: list[dict[str,Any]]) -> list[str]:
    count=int(spec.get("target_count",spec.get("count",0)))
    if count<=0:
        raise CapitalFacilitiesDataError(f"{spec.get('category_id')} has no positive target_count")
    if spec.get("one_per_district"):
        if count!=len(districts):
            raise CapitalFacilitiesDataError(f"{spec['category_id']} must have one item per district")
        return [d["id"] for d in districts]
    fixed=spec.get("fixed_district_numbers")
    if fixed:
        if len(fixed)!=count:
            raise CapitalFacilitiesDataError(f"{spec['category_id']} fixed district count does not match target_count")
        return [f"paradise_municipal_district_{int(n):02d}" for n in fixed]
    weights=[_profile_weight(spec,d) for d in districts]
    total=sum(weights)
    quotas=[count*v/total for v in weights]
    counts=[math.floor(v) for v in quotas]
    remainder=count-sum(counts)
    order=sorted(range(len(districts)),key=lambda i:(-(quotas[i]-counts[i]),(i*37+len(spec["category_id"])*11)%59))
    for index in order[:remainder]:
        counts[index]+=1
    return [d["id"] for d,n in zip(districts,counts) for _ in range(n)]

def _name(spec: dict[str,Any], district: dict[str,Any], ordinal: int, sequence: int) -> tuple[str,str]:
    names=spec.get("explicit_names")
    if names and sequence<=len(names):
        fa_name=names[sequence-1]
        en_name=f"Ministry of {fa_name.removeprefix('وزارت').strip()}"
        return fa_name,en_name
    fixed={
        "presidential_complex":("کاخ سپهر ـ مجموعهٔ ریاست‌جمهوری پردیس","Sepehr Presidential Palace"),
        "parliament_complex":("مجموعهٔ مجلس همبستگی ـ پارلمان ملی پردیس","National Parliament of Pardis"),
        "cabinet_headquarters":("دبیرخانهٔ هیئت دولت پردیس","Cabinet Secretariat of Pardis"),
        "supreme_court":("دیوان عالی پردیس","Supreme Court of Pardis"),
        "constitutional_court":("دادگاه قانون اساسی پردیس","Constitutional Court of Pardis"),
        "central_bank":("بانک مرکزی پردیس","Central Bank of Pardis"),
        "international_airport":("فرودگاه بین‌المللی سپیده","Sepideh International Airport"),
        "regional_airport":("فرودگاه منطقه‌ای کرانهٔ غربی","Western Shore Regional Airport"),
        "cargo_airport":("فرودگاه باربری و لجستیک جنوب","Southern Cargo Airport"),
    }
    if spec["category_id"] in fixed:
        return fixed[spec["category_id"]]
    fa_name=f"{spec['name_prefix_fa']} {district['name']} {ordinal:03d}"
    en_name=f"{spec['name_prefix_en']} — {district.get('name_en',district['name'])} {ordinal:03d}"
    return fa_name,en_name

def _normalise_local_block(block: dict[str,Any], street_by_id: dict[str,Any], road_by_id: dict[str,Any]) -> dict[str,Any]:
    centroid=block.get("centroid",{})
    x=block.get("centroid_x",centroid.get("x"))
    y=block.get("centroid_y",centroid.get("y"))
    if x is None or y is None:
        raise CapitalFacilitiesDataError(f"Block {block.get('id')} has no centroid")
    frontage=(block.get("frontages") or [None])[0]
    road_id=None
    street_id=None
    if isinstance(frontage,dict):
        road_id=frontage.get("road_segment_id") or frontage.get("segment_id")
        street_id=frontage.get("street_id")
    elif isinstance(frontage,str):
        if frontage in road_by_id:
            road_id=frontage
            street_id=road_by_id[frontage].get("street_id")
        elif frontage in street_by_id:
            street_id=frontage
    if street_id is None and road_id in road_by_id:
        street_id=road_by_id[road_id].get("street_id")
    if street_id not in street_by_id:
        raise CapitalFacilitiesDataError(f"Block {block.get('id')} has no resolvable frontage street")
    return {"id":block["id"],"district_id":block["district_id"],"location":{"x":float(x),"y":float(y)},
            "location_source":"local_block","street_id":street_id,"street_name":street_by_id[street_id].get("name",street_id),
            "road_segment_id":road_id}

def _central_blocks(plan: dict[str,Any], core: dict[str,Any], districts: dict[str,Any]) -> dict[str,list[dict[str,Any]]]:
    mapping={row["neighborhood_id"]:row["municipal_district_id"] for row in plan["central_core"]["mapping"]}
    transform=plan["central_core"]["frame_transform"]["transform"]
    sx=float(transform.get("scale_x",1.0)); sy=float(transform.get("scale_y",1.0))
    tx=float(transform.get("translate_x_km",0.0)); ty=float(transform.get("translate_y_km",0.0))
    streets={row["id"]:row for row in core["street_registry"]}
    result={f"paradise_municipal_district_{n:02d}":[] for n in (15,16)}
    for block in core["blocks"]:
        did=mapping.get(block["district_id"])
        if did not in result:
            continue
        x=float(block["centroid"]["x"])*sx+tx
        y=float(block["centroid"]["y"])*sy+ty
        district=districts[did]
        if not _inside(x,y,district["polygon_km"]):
            continue
        front=(block.get("frontages") or [None])[0]
        street_id=front.get("street_id") if isinstance(front,dict) else (front if isinstance(front,str) else None)
        if street_id not in streets:
            continue
        result[did].append({"id":block["id"],"district_id":did,"location":{"x":x,"y":y},
            "location_source":"central_core_block_frame_transform","core_block_id":block["id"],
            "core_neighborhood_id":block["district_id"],"street_id":street_id,
            "street_name":streets[street_id].get("name",street_id),"road_segment_id":None})
    for did,blocks in result.items():
        if not blocks:
            raise CapitalFacilitiesDataError(f"No central-core blocks could be placed in {did}")
    return result

def _nearest_station(point: dict[str,float], stations: list[dict[str,Any]]) -> tuple[dict[str,Any],float]:
    best=None; best_sq=float("inf")
    for station in stations:
        dx=float(station["x"])-point["x"]; dy=float(station["y"])-point["y"]
        squared=dx*dx+dy*dy
        if squared<best_sq:
            best=station; best_sq=squared
    if best is None:
        raise CapitalFacilitiesDataError("Transit station registry is empty")
    return best,math.sqrt(best_sq)

def load_paradise_capital_facilities(repository_root: str|Path) -> dict[str,Any]:
    """Build 15,643 deterministic facilities using existing district blocks and transit links."""
    root=Path(repository_root).expanduser().resolve()
    master=_read(root/"data/world/cities/paradise_capital_facilities.json")
    plan=_read(root/"data/world/cities/paradise_metropolis_masterplan.json")
    legacy=_read(root/"data/world/cities/paradise_places.json")
    core=_read(root/"data/world/cities/paradise_street_graph.json")
    transit=_read(root/"data/world/cities/paradise_transit_network.json")
    if len(legacy.get("facilities",[]))!=1000:
        raise CapitalFacilitiesDataError("The existing 1,000-place central catalogue is not intact")
    districts={d["id"]:d for d in plan["municipal_districts"]}
    if len(districts)!=48:
        raise CapitalFacilitiesDataError("Expected 48 existing municipal districts")
    from .local_streets import load_paradise_local_street_network
    local=load_paradise_local_street_network(root)
    street_by_id={s["id"]:s for s in local["street_registry"]}
    road_by_id={r["id"]:r for r in local["road_segments"]}
    local_candidates={did:[] for did in districts}
    for block in local["blocks"]:
        did=block["district_id"]
        if did in local_candidates:
            normalised=_normalise_local_block(block,street_by_id,road_by_id)
            if _inside(normalised["location"]["x"],normalised["location"]["y"],districts[did]["polygon_km"]):
                local_candidates[did].append(normalised)
    core_candidates=_central_blocks(plan,core,districts)
    candidates={}
    for did in districts:
        if did.endswith(("15","16")):
            candidates[did]=core_candidates[did]
        else:
            candidates[did]=local_candidates[did]
        if not candidates[did]:
            raise CapitalFacilitiesDataError(f"No existing street blocks are available in {did}")

    stations=transit["station_registry"]
    interchanges={x["district_id"]:x for x in transit["bus_district_interchanges"]}
    specs=master["facility_catalog"]
    required_spec_fields=("category_id","group","target_count","name_prefix_fa","name_prefix_en",
        "capacity_unit","capacity_range","operating_profile","public_access","service_radius_km")
    for spec in specs:
        if any(spec.get(field) is None for field in required_spec_fields):
            raise CapitalFacilitiesDataError(f"Incomplete facility category specification: {spec.get('category_id')}")
        capacity_range=spec["capacity_range"]
        if (not isinstance(capacity_range,list) or len(capacity_range)!=2
                or any(not isinstance(value,(int,float)) or value<=0 for value in capacity_range)
                or capacity_range[1]<capacity_range[0]):
            raise CapitalFacilitiesDataError(f"Invalid capacity range for {spec['category_id']}")
        if spec.get("explicit_names") and len(spec["explicit_names"])!=int(spec["target_count"]):
            raise CapitalFacilitiesDataError(f"Explicit names do not cover {spec['category_id']}")
    category_targets={s["category_id"]:int(s["target_count"]) for s in specs}
    if sum(category_targets.values())!=master["totals"]["new_facilities"]:
        raise CapitalFacilitiesDataError("Facility category counts do not sum to the master total")

    # Distribute facilities by district role rather than placing everything in the centre.
    district_assignments={did:[] for did in districts}
    for cat_index,spec in enumerate(specs):
        target_ids=_allocate(spec,list(districts.values()))
        per_district={}
        for sequence,did in enumerate(target_ids,1):
            per_district[did]=per_district.get(did,0)+1
            district_assignments[did].append((spec,cat_index,per_district[did],sequence))
    results=[]
    category_counts={key:0 for key in category_targets}
    district_counts={did:0 for did in districts}
    used_names={str(f.get("name")) for f in legacy["facilities"]}
    used_postals=set()
    nearest_cache={}
    serial=0
    for did,district in districts.items():
        blocks=candidates[did]
        rows=district_assignments[did]
        for index,(spec,cat_index,ordinal,sequence) in enumerate(rows):
            block=blocks[(index*73+cat_index*19+int(did[-2:])*11)%len(blocks)]
            fa_name,en_name=_name(spec,district,ordinal,sequence)
            if fa_name in used_names:
                fa_name=f"{fa_name} ـ شناسهٔ {serial+1:06d}"
            used_names.add(fa_name)
            serial+=1
            facility_id=f"paradise_capital_facility_{serial:06d}"
            postal=f"P-CF-{serial:06d}"
            if postal in used_postals:
                raise CapitalFacilitiesDataError(f"Duplicate postal code {postal}")
            used_postals.add(postal)
            block_id=block["id"]
            if block_id not in nearest_cache:
                station,distance=_nearest_station(block["location"],stations)
                nearest_cache[block_id]=(station,distance)
            station,distance=nearest_cache[block_id]
            interchange=interchanges.get(did)
            if interchange is None:
                raise CapitalFacilitiesDataError(f"No bus interchange exists for district {did}")
            interchange_id=interchange.get("id") or interchange.get("hub_node_id")
            capacity_range=spec["capacity_range"]
            capacity=capacity_range[0]+((serial*7919+len(spec["category_id"])*97)%(capacity_range[1]-capacity_range[0]+1))
            facility={
                "id":facility_id,"name":fa_name,"en":en_name,
                "category":spec["category_id"],"category_group":spec["group"],
                "municipal_district_id":did,"municipal_district_name":district["name"],
                "urban_side":district["side"],"district_role":district.get("kind"),
                "planning_band":district.get("planning_band"),"block_id":block_id,
                "location":block["location"],"location_source":block["location_source"],
                "address":{"city_id":"city_paradise","municipal_district_id":did,"district_name":district["name"],
                    "street_id":block["street_id"],"street_name":block["street_name"],
                    "building_number":10000+serial,"postal_code":postal},
                "access":{"road_segment_id":block.get("road_segment_id"),
                    "nearest_transit_station_id":station["id"],"nearest_transit_service":station.get("service"),
                    "nearest_transit_distance_km":round(distance,3),
                    "district_bus_interchange_id":interchange_id,"step_free_route":True},
                "accessibility":{"step_free_entrance":True,"accessible_restroom":True,"tactile_wayfinding":True,
                    "audio_wayfinding":True,"audible_public_announcements":True,
                    "screen_reader_information":True,"emergency_audio_alerts":True},
                "operating_profile":spec["operating_profile"],"public_access":spec["public_access"],
                "service_capacity":{"value":capacity,"unit":spec["capacity_unit"]},
                "service_radius_km":spec["service_radius_km"],
                "landmark_status":spec["category_id"] in {"presidential_complex","parliament_complex","cabinet_headquarters",
                    "supreme_court","constitutional_court","central_bank","international_airport","regional_airport","cargo_airport"}
            }
            results.append(facility)
            category_counts[spec["category_id"]]+=1
            district_counts[did]+=1
    if serial!=master["totals"]["new_facilities"]:
        raise CapitalFacilitiesDataError(f"Generated {serial} facilities, expected {master['totals']['new_facilities']}")
    if category_counts!=category_targets:
        raise CapitalFacilitiesDataError("Generated category counts differ from the master catalogue")
    if any(count<100 for count in district_counts.values()):
        raise CapitalFacilitiesDataError("At least one of the 48 municipal districts has fewer than 100 new facilities")
    if len({f["id"] for f in results})!=len(results):
        raise CapitalFacilitiesDataError("Facility IDs are not unique")
    if len({f["name"] for f in results})!=len(results):
        raise CapitalFacilitiesDataError("Facility names are not unique")
    if len({f["address"]["postal_code"] for f in results})!=len(results):
        raise CapitalFacilitiesDataError("Postal codes are not unique")

    bus_routes=[]
    for i in range(300):
        start=list(districts.values())[(i*7)%48]
        end=list(districts.values())[(i*13+17+(i%5)*3)%48]
        start_ix=interchanges[start["id"]]; end_ix=interchanges[end["id"]]
        bus_routes.append({"id":f"PB{i+1:03d}","name":f"خط اتوبوس شهری {i+1:03d}",
            "en":f"Paradise City Bus Route {i+1:03d}",
            "service_class":["trunk","cross_shore","feeder","express","night"][i%5],
            "origin_district_id":start["id"],"destination_district_id":end["id"],
            "origin_interchange_id":start_ix.get("id") or start_ix.get("hub_node_id"),
            "destination_interchange_id":end_ix.get("id") or end_ix.get("hub_node_id"),
            "planned_stop_count":8+(i*7)%18,"geometry_status":"planned_corridor_not_engineered_path"})
    return {"master":master,"facilities":results,"legacy_core_places":legacy["facilities"],
        "district_counts":district_counts,"category_counts":category_counts,
        "bus_routes":bus_routes,"transit_reference":{"high_capacity_stations":len(stations),
            "vapur_routes":len(transit["vapur_routes"]),"vapur_piers":20,
            "district_interchanges":len(interchanges),"bus_stops":2600,"taxi_stands":450}}
