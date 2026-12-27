"""Generate the social, nightlife and religious venues for every settlement."""
from __future__ import annotations
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .capital_facilities import load_paradise_capital_facilities
from .periphery import load_paradise_metropolitan_periphery
from .province import load_pardis_province

class SocialVenueDataError(ValueError):
    """Raised when the world-wide social venue catalogue is inconsistent."""

_CITY_PLANS: dict[str, Any] = {}

def _read(path: Path) -> dict[str, Any]:
    try:
        value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:
        raise SocialVenueDataError(f"Unable to read social venue data: {path}") from exc
    if not isinstance(value,dict):
        raise SocialVenueDataError(f"Expected a JSON object: {path}")
    return value

def _fa_digits(value: int) -> str:
    return str(value).translate(str.maketrans("0123456789","۰۱۲۳۴۵۶۷۸۹"))

def _location(item: dict[str,Any]) -> dict[str,float]:
    centroid=item.get("centroid_km")
    if isinstance(centroid,dict) and "x" in centroid and "y" in centroid:
        return {"x":float(centroid["x"]),"y":float(centroid["y"])}
    if "x" in item and "y" in item:
        return {"x":float(item["x"]),"y":float(item["y"])}
    raise SocialVenueDataError(f"Settlement {item.get('id')} has no planning coordinate")

def _normalise_settlement(item: dict[str,Any], settlement_class: str, source: str,
                          population_fallback: int|None=None) -> dict[str,Any]:
    settlement_id=item.get("id"); name=item.get("name")
    if not isinstance(settlement_id,str) or not settlement_id or not name:
        raise SocialVenueDataError("Settlement entries need non-empty IDs and names")
    explicit=item.get("population_target")
    population=int(explicit) if explicit is not None else population_fallback
    parent_city=item.get("parent_city_id") or item.get("parent_major_city_id")
    if not parent_city and settlement_class in {"capital","major_city"}:
        parent_city=settlement_id
    return {
        "id":settlement_id,"name":str(name),"en":str(item.get("en") or item.get("name_en") or name),
        "settlement_class":settlement_class,
        "settlement_type":item.get("settlement_type") or item.get("type") or settlement_class,
        "population_target":population,
        "population_basis":"settlement_record" if explicit is not None else ("design_tier_proxy" if population_fallback is not None else "not_recorded"),
        "location":_location(item),"source":source,"parent_city_id":parent_city,
        "parent_major_city_id":item.get("parent_major_city_id"),
        "parent_satellite_city_id":item.get("parent_satellite_city_id"),
        "province_id":item.get("province_id") or item.get("province"),
        "geographic_zone":item.get("zone_id") or item.get("geographic_zone"),
        "planning_role":item.get("planning_role"),
    }

def _local_area(settlement: dict[str,Any], category: str, ordinal: int, category_index: int) -> dict[str,Any]:
    city_id=settlement["id"] if settlement["settlement_class"]=="major_city" else None
    plan=_CITY_PLANS.get(city_id,{}) if city_id else {}
    districts=plan.get("districts",[]) if isinstance(plan,dict) else []
    streets=plan.get("streets",[]) if isinstance(plan,dict) else []
    district=None
    if districts:
        value=districts[(ordinal+category_index*3)%len(districts)]
        district=value if isinstance(value,dict) else {"name":str(value)}
    street_name=streets[(ordinal*5+category_index)%len(streets)] if streets else None
    if category in {"bar_and_pub","casino","nightclub"}:
        area="ناحیهٔ شبانه و سرگرمی"
    elif category in {"mosque","church","synagogue","temple_and_shrine","interfaith_center","community_worship_hall","worship_and_community_hall"}:
        area="پهنهٔ نیایش و اجتماع"
    else:
        area="بازار و گذر اجتماعی"
    return {
        "local_area_name":(district or {}).get("name") or area,
        "local_area_id":(district or {}).get("id"),
        "planned_street_name":street_name,
        "placement_cluster":area,
    }

def _build_venue(settlement:dict[str,Any],definition:dict[str,Any],ordinal:int,category_index:int)->dict[str,Any]:
    category=definition["category_id"]
    local=_local_area(settlement,category,ordinal,category_index)
    city_id=settlement.get("parent_city_id") or settlement["id"]
    venue_id=f"social_venue_{settlement['id']}_{category}_{ordinal:03d}"
    fa_name=f"{definition['name_prefix_fa']} {settlement['name']} {_fa_digits(ordinal).zfill(2)}"
    en_name=f"{definition['name_prefix_en']} in {settlement['en']} {ordinal:02d}"
    regulated=bool(definition.get("regulated",False))
    return {
        "id":venue_id,"name":fa_name,"en":en_name,"category":category,
        "venue_group":definition["group"],"settlement_id":settlement["id"],
        "settlement_name":settlement["name"],"settlement_class":settlement["settlement_class"],
        "city_id":city_id,"parent_major_city_id":settlement.get("parent_major_city_id"),
        "parent_satellite_city_id":settlement.get("parent_satellite_city_id"),
        "province_id":settlement.get("province_id"),"geographic_zone":settlement.get("geographic_zone"),
        "population_target":settlement.get("population_target"),"location":settlement["location"],
        "location_quality":"settlement_centroid_planning_anchor",
        "address":{ "settlement_id":settlement["id"],"settlement_name":settlement["name"],**local,
                    "street_address_status":"planned_area_reference_not_a_surveyed_parcel"},
        "operating_profile":definition.get("operating_profile","daytime_and_evening"),
        "public_access":bool(definition.get("public_access",True)),"regulated":regulated,
        "eligibility_profile":definition.get("eligibility_profile") if regulated else None,
        "religious_tradition":definition.get("religious_tradition"),
        "accessibility":{"step_free_entrance":True,"accessible_restroom":True,"tactile_wayfinding":True,
            "audio_wayfinding":True,"audible_announcements":True,"screen_reader_information":True},
        "planning_status":"planned_venue_cluster_no_building_footprint_yet",
    }

def load_paradise_social_venues(repository_root:str|Path)->dict[str,Any]:
    """Load all world settlements and generate their tier-appropriate venue inventories."""
    global _CITY_PLANS
    root=Path(repository_root).expanduser().resolve()
    master=_read(root/"data/world/settlement_social_venues.json")
    atlas=_read(root/"data/world/atlas.json")
    _CITY_PLANS=atlas.get("city_plans",{})
    periphery=load_paradise_metropolitan_periphery(root)
    province=load_pardis_province(root)
    capital_data=load_paradise_capital_facilities(root)

    settlements=[]
    for city in atlas.get("cities",[]):
        if city.get("id")=="city_paradise":
            settlements.append(_normalise_settlement(city,"capital","national_city_atlas",17_000_000))
        else:
            fallback=800_000 if city.get("population_band")=="large" else 450_000
            settlements.append(_normalise_settlement(city,"major_city","national_city_atlas",fallback))
    for row in periphery["satellite_cities"]:
        settlements.append(_normalise_settlement(row,"satellite_city","metropolitan_periphery"))
    for row in periphery["townships"]:
        settlements.append(_normalise_settlement(row,"township","metropolitan_periphery"))
    for row in periphery["villages"]:
        settlements.append(_normalise_settlement(row,"village","metropolitan_periphery"))
    for shard in province["city_shards"]:
        for row in shard["satellite_cities"]:
            settlements.append(_normalise_settlement(row,"satellite_city","pardis_province"))
        for row in shard["townships"]:
            settlements.append(_normalise_settlement(row,"township","pardis_province"))
        for row in shard["villages"]:
            settlements.append(_normalise_settlement(row,"village","pardis_province"))
    for row in atlas.get("villages",[]):
        settlements.append(_normalise_settlement(row,"village","national_village_atlas",650))

    ids=[row["id"] for row in settlements]
    if len(ids)!=len(set(ids)):
        duplicate_ids=[key for key,count in Counter(ids).items() if count>1]
        raise SocialVenueDataError(f"Settlement IDs collide: {duplicate_ids[:5]}")
    class_counts=Counter(row["settlement_class"] for row in settlements)
    expected_classes=master["settlement_totals"]
    for key in ("capital","major_city","satellite_city","township","village"):
        if class_counts.get(key,0)!=expected_classes[key]:
            raise SocialVenueDataError(f"Wrong {key} count: {class_counts.get(key,0)} != {expected_classes[key]}")
    if len(settlements)!=expected_classes["total"]:
        raise SocialVenueDataError("Total settlement count differs from the world catalogue")

    definitions={row["category_id"]:row for row in master["venue_definitions"]}
    definitions.update({row["category_id"]:row for row in master.get("additional_definitions",[])})
    profiles=master["settlement_profiles"]
    capital_social_ids=set(profiles["capital"]["expected_category_counts"])
    capital_social=[
        {**row,"settlement_id":"city_paradise","settlement_name":"پردیس","settlement_class":"capital",
         "venue_group":definitions.get(row["category"],{}).get("group",row.get("category_group")),
         "source":"capital_facility_layer"}
        for row in capital_data["facilities"] if row.get("category") in capital_social_ids
    ]
    if len(capital_social)!=master["generated_inventory"]["expected_capital_social_venue_count"]:
        raise SocialVenueDataError("Capital social venue count does not match its policy")
    venues=list(capital_social)
    category_counts=Counter(row["category"] for row in capital_social)
    per_settlement:dict[str,Counter[str]]=defaultdict(Counter)
    for row in capital_social:
        per_settlement["city_paradise"][row["category"]]+=1
    for settlement in settlements:
        if settlement["settlement_class"]=="capital":
            continue
        profile=profiles[settlement["settlement_class"]]
        for category_index,(category,count) in enumerate(profile.items()):
            definition=definitions.get(category)
            if definition is None:
                raise SocialVenueDataError(f"Missing venue definition: {category}")
            for ordinal in range(1,int(count)+1):
                venue=_build_venue(settlement,definition,ordinal,category_index)
                venues.append(venue)
                category_counts[category]+=1
                per_settlement[settlement["id"]][category]+=1

    venue_ids=[row["id"] for row in venues]
    if len(venue_ids)!=len(set(venue_ids)):
        raise SocialVenueDataError("Generated venue IDs are not unique")
    required_city=set(master["city_guarantees"])
    for settlement in settlements:
        present=set(per_settlement[settlement["id"]])
        tier=settlement["settlement_class"]
        if tier in {"capital","major_city","satellite_city"}:
            if not required_city<=present:
                raise SocialVenueDataError(f"City {settlement['id']} is missing {sorted(required_city-present)}")
        elif tier=="township":
            required={"traditional_coffeehouse","cafe_and_social_cafe","bar_and_pub","mosque","church"}
            if not required<=present:
                raise SocialVenueDataError(f"Township {settlement['id']} lacks social/worship venues")
        elif tier=="village":
            required={"village_tea_house","community_worship_hall"}
            if not required<=present:
                raise SocialVenueDataError(f"Village {settlement['id']} lacks community venues")
    expected_venues=master["generated_inventory"]["expected_total_social_venue_count"]
    if len(venues)!=expected_venues:
        raise SocialVenueDataError(f"Generated {len(venues)} venues, expected {expected_venues}")
    return {
        "master":master,"settlements":settlements,"venues":venues,
        "settlement_class_counts":dict(class_counts),"category_counts":dict(category_counts),
        "per_settlement_category_counts":{key:dict(value) for key,value in per_settlement.items()},
        "legacy_capital_social_places":[row for row in capital_data["legacy_core_places"]
            if row.get("category") in {"cafe","place_of_worship"}],
    }
