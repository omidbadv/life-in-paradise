"""Deterministic, seedable hierarchical map generator for the country of Paradise.

Generates provinces across all 5 climate zones, cities and satellite towns,
districts, neighborhoods, all core facilities, ``METB01``–``METB12`` metrobus
lines, national highways, rail/metro/intercity bus corridors, ferry routes, and
air corridors with full bilingual (``fa``/``en``) accessibility descriptions.
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Tuple

from .models import (
    ClimateZone,
    Coordinates,
    CountryMap,
    District,
    Facility,
    FacilityType,
    LocalizedText,
    MAP_SCHEMA_VERSION,
    MetrobusLine,
    Neighborhood,
    Province,
    RoadClass,
    RouteSegment,
    Settlement,
    SettlementType,
    TransportMode,
)


_PROVINCE_SPECS: List[Dict[str, object]] = [
    {
        "province_id": "prov_capital",
        "name_fa": "استان پایتخت بهشت",
        "name_en": "Paradise Capital Province",
        "desc_fa": "مرکز اداری، اقتصادی و شبکه حمل‌ونقل پرتراکم کشور بهشت",
        "desc_en": "Administrative, economic, and high-density transit heart of Paradise",
        "climate": ClimateZone.URBAN_CORE,
        "center": (0.0, 0.0, 120.0),
        "area_km2": 1850.0,
        "settlements": [
            ("city_paradise", "شهر بهشت", "Paradise City", SettlementType.CAPITAL, 2_450_000, (0.0, 0.0, 120.0), False, True, False),
            ("town_mehr", "شهرک مهرآباد", "Mehrabad Town", SettlementType.SATELLITE_TOWN, 195_000, (24.0, 14.0, 135.0), False, False, False),
            ("town_golshahr", "شهرک گلشهر", "Golshahr Town", SettlementType.SATELLITE_TOWN, 210_000, (-22.0, -16.0, 115.0), False, False, False),
        ],
    },
    {
        "province_id": "prov_coastal",
        "name_fa": "استان ساحلی خلیج آبی",
        "name_en": "Azure Bay Coastal Province",
        "desc_fa": "استان ساحلی مرطوب با بنادر بین‌المللی، بزرگراه ساحلی و هوای معتدل",
        "desc_en": "Humid coastal province with international ports, coastal highway, and mild weather",
        "climate": ClimateZone.COASTAL,
        "center": (-180.0, -110.0, 12.0),
        "area_km2": 4200.0,
        "settlements": [
            ("city_azure_port", "بندر خلیج آبی", "Azure Port City", SettlementType.MAJOR_CITY, 780_000, (-180.0, -110.0, 8.0), True, True, True),
            ("city_marina", "شهر مارینا", "Marina City", SettlementType.CITY, 260_000, (-215.0, -78.0, 10.0), True, False, True),
            ("town_sadaf", "شهرک صدف", "Sadaf Town", SettlementType.SATELLITE_TOWN, 92_000, (-142.0, -138.0, 16.0), True, False, False),
        ],
    },
    {
        "province_id": "prov_mountain_north",
        "name_fa": "استان کوهستانی شمال",
        "name_en": "Northern Alpine Province",
        "desc_fa": "مناطق کوهستانی مرتفع و سردسیر با گردنه‌های برفی و مسیرهای گردشگری",
        "desc_en": "High-elevation alpine region with snowy mountain passes and scenic routes",
        "climate": ClimateZone.MOUNTAIN_NORTH,
        "center": (15.0, 220.0, 1780.0),
        "area_km2": 5100.0,
        "settlements": [
            ("city_alborz_view", "کوهستان‌شهر بهشت", "Alpine View City", SettlementType.MAJOR_CITY, 540_000, (15.0, 220.0, 1780.0), False, True, False),
            ("city_sarab", "شهر سراب شمالی", "North Sarab", SettlementType.CITY, 175_000, (-34.0, 248.0, 2050.0), False, False, False),
            ("town_barf", "شهرک برف‌زار", "Snowfield Town", SettlementType.SATELLITE_TOWN, 68_000, (56.0, 255.0, 2220.0), False, False, False),
        ],
    },
    {
        "province_id": "prov_desert_east",
        "name_fa": "استان کویر شرقی",
        "name_en": "Eastern Desert Province",
        "desc_fa": "دشت‌های گرم و خشک شرقی با واحه‌های تاریخی، مسیرهای خورشیدی و طوفان شن فصلی",
        "desc_en": "Arid eastern plains with historic oases, solar corridors, and seasonal sandstorms",
        "climate": ClimateZone.DESERT_EAST,
        "center": (260.0, -25.0, 540.0),
        "area_km2": 6800.0,
        "settlements": [
            ("city_sun_oasis", "واحه خورشید", "Sun Oasis City", SettlementType.MAJOR_CITY, 490_000, (260.0, -25.0, 540.0), False, True, False),
            ("city_kavir_gate", "دروازه کویر", "Desert Gate", SettlementType.CITY, 160_000, (218.0, 18.0, 590.0), False, False, False),
            ("town_zarrin", "شهرک زرین‌شن", "Golden Sand Town", SettlementType.SATELLITE_TOWN, 74_000, (308.0, -52.0, 480.0), False, False, False),
        ],
    },
    {
        "province_id": "prov_central_plains",
        "name_fa": "استان دشت مرکزی",
        "name_en": "Central Plains Province",
        "desc_fa": "استان معتدل کشاورزی و صنعتی در چهارراه شمال و جنوب کشور",
        "desc_en": "Temperate agricultural and industrial crossroads province linking north and south",
        "climate": ClimateZone.DEFAULT,
        "center": (40.0, -165.0, 310.0),
        "area_km2": 4900.0,
        "settlements": [
            ("city_green_valley", "دره‌سبز", "Green Valley City", SettlementType.MAJOR_CITY, 620_000, (40.0, -165.0, 310.0), False, True, False),
            ("city_industrial_hub", "شهر صنعت‌آباد", "Industry Hub", SettlementType.CITY, 230_000, (92.0, -192.0, 295.0), False, False, False),
            ("town_narges", "شهرک نرگس", "Narges Town", SettlementType.SATELLITE_TOWN, 88_000, (-12.0, -198.0, 325.0), False, False, False),
        ],
    },
]


_DISTRICT_TEMPLATES: List[Tuple[str, str]] = [
    ("مرکز شهر", "Downtown"),
    ("منطقه شمالی", "North District"),
    ("منطقه شرقی", "East District"),
]

_NEIGHBORHOOD_TEMPLATES: List[Tuple[str, str]] = [
    ("محله اصلی", "Main Quarter"),
    ("محله پارک", "Park Quarter"),
]

_METROBUS_NAMES: List[Tuple[str, str]] = [
    ("خط متروباس مرکزی ۱", "Central Metrobus Line 1"),
    ("خط متروباس شمال-جنوب ۲", "North-South Metrobus Line 2"),
    ("خط متروباس شرق-غرب ۳", "East-West Metrobus Line 3"),
    ("خط متروباس فرودگاه ۴", "Airport Express Metrobus Line 4"),
    ("خط متروباس دانشگاه ۵", "University Metrobus Line 5"),
    ("خط متروباس مهرآباد ۶", "Mehrabad Metrobus Line 6"),
    ("خط متروباس گلشهر ۷", "Golshahr Metrobus Line 7"),
    ("خط متروباس کمربندی ۸", "Ring Road Metrobus Line 8"),
    ("خط متروباس بیمارستان‌ها ۹", "Medical Corridor Metrobus Line 9"),
    ("خط متروباس بازار بزرگ ۱۰", "Grand Bazaar Metrobus Line 10"),
    ("خط متروباس فناوری ۱۱", "Tech Park Metrobus Line 11"),
    ("خط متروباس پایانه جنوبی ۱۲", "South Terminal Metrobus Line 12"),
]

_FACILITY_LABELS: Dict[FacilityType, Tuple[str, str]] = {
    FacilityType.AIRPORT: ("فرودگاه بین‌المللی", "International Airport"),
    FacilityType.PORT: ("بندر مسافری و باری", "Passenger & Cargo Port"),
    FacilityType.HOSPITAL: ("بیمارستان", "Hospital"),
    FacilityType.FIRE_STATION: ("ایستگاه آتش‌نشانی", "Fire Station"),
    FacilityType.SCHOOL: ("مدرسه", "School"),
    FacilityType.RESTAURANT: ("رستوران", "Restaurant"),
    FacilityType.SHOP: ("فروشگاه", "Shop"),
    FacilityType.GARAGE: ("تعمیرگاه و گاراژ", "Auto Garage"),
    FacilityType.LANDMARK: ("جاذبه تاریخی", "Landmark"),
    FacilityType.TRANSIT_HUB: ("پایانه حمل‌ونقل", "Transit Hub"),
    FacilityType.METROBUS_STATION: ("ایستگاه متروباس", "Metrobus Station"),
    FacilityType.RAIL_STATION: ("ایستگاه راه‌آهن", "Rail Station"),
}


def _make_segment_id(prefix: str, a: str, b: str, counter: int) -> str:
    return f"{prefix}_{counter:04d}_{a}_to_{b}"


def _climate_road_class(climate: ClimateZone) -> RoadClass:
    if climate == ClimateZone.COASTAL:
        return RoadClass.COASTAL_HIGHWAY
    if climate == ClimateZone.MOUNTAIN_NORTH:
        return RoadClass.MOUNTAIN_PASS
    if climate == ClimateZone.DESERT_EAST:
        return RoadClass.DESERT_CORRIDOR
    return RoadClass.HIGHWAY


def _climate_speed_limit(climate: ClimateZone) -> float:
    if climate == ClimateZone.MOUNTAIN_NORTH:
        return 80.0
    if climate == ClimateZone.URBAN_CORE:
        return 90.0
    if climate == ClimateZone.COASTAL:
        return 100.0
    if climate == ClimateZone.DESERT_EAST:
        return 120.0
    return 110.0


def _accessibility_features(ftype: FacilityType) -> List[str]:
    base = ["screen_reader_signage", "braille_map", "step_free_entrance"]
    if ftype in (
        FacilityType.TRANSIT_HUB,
        FacilityType.METROBUS_STATION,
        FacilityType.RAIL_STATION,
        FacilityType.AIRPORT,
    ):
        base.extend(["audio_announcements", "tactile_paving"])
    elif ftype == FacilityType.HOSPITAL:
        base.extend(["priority_assistance", "audio_queue"])
    return base


def generate_country_map(seed: int = 42) -> CountryMap:
    """Deterministically generate the full hierarchical country map of Paradise.

    Args:
        seed: Integer RNG seed. Same seed always yields identical map topology,
            coordinates, facility IDs, and route segments.

    Returns:
        Populated :class:`CountryMap` with rebuilt node index.
    """
    rng = random.Random(seed)
    country = CountryMap(
        country_name=LocalizedText(fa="جمهوری بهشت", en="Country of Paradise"),
        seed=seed,
        schema_version=MAP_SCHEMA_VERSION,
    )

    seg_counter = 0

    def add_seg(
        prefix: str,
        from_node: str,
        to_node: str,
        name_fa: str,
        name_en: str,
        road_class: RoadClass,
        speed_kmh: float,
        allowed_modes: List[TransportMode],
        line_code: Optional[str] = None,
        toll: float = 0.0,
        scenic: int = 5,
        distance_override: Optional[float] = None,
        note_fa: str = "مسیر استاندارد و قابل دسترسی با صفحه‌خوان",
        note_en: str = "Standard screen-reader accessible route segment",
    ) -> None:
        nonlocal seg_counter
        seg_counter += 1
        c1 = country.get_node(from_node).coords
        c2 = country.get_node(to_node).coords
        dist = distance_override if distance_override is not None else max(0.4, c1.distance_to(c2))
        country.route_segments.append(
            RouteSegment(
                segment_id=_make_segment_id(prefix, from_node, to_node, seg_counter),
                from_node=from_node,
                to_node=to_node,
                name=LocalizedText(fa=name_fa, en=name_en),
                road_class=road_class,
                distance_km=round(dist, 2),
                speed_limit_kmh=speed_kmh,
                allowed_modes=list(allowed_modes),
                bidirectional=True,
                line_code=line_code,
                toll=toll,
                scenic_score=scenic,
                accessibility_note=LocalizedText(fa=note_fa, en=note_en),
            )
        )

    airport_ids: List[str] = []
    port_ids: List[str] = []
    rail_station_ids: List[str] = []
    capital_hub_id: Optional[str] = None
    capital_metrobus_stations: List[str] = []

    # 1. Build Provinces, Settlements, Districts, Neighborhoods, and Facilities
    for p_spec in _PROVINCE_SPECS:
        pid = str(p_spec["province_id"])
        climate = p_spec["climate"]
        assert isinstance(climate, ClimateZone)
        cx, cy, celev = p_spec["center"]  # type: ignore[misc]
        settlements_raw = p_spec["settlements"]  # type: ignore[assignment]
        capital_sid = settlements_raw[0][0]  # type: ignore[index]

        province = Province(
            province_id=pid,
            name=LocalizedText(fa=str(p_spec["name_fa"]), en=str(p_spec["name_en"])),
            description=LocalizedText(fa=str(p_spec["desc_fa"]), en=str(p_spec["desc_en"])),
            climate_zone=climate,
            capital_settlement_id=capital_sid,
            center_coords=Coordinates(float(cx), float(cy), float(celev)),
            area_km2=float(p_spec["area_km2"]),  # type: ignore[arg-type]
        )
        country.provinces[pid] = province

        for s_idx, (sid, s_fa, s_en, s_type, pop, s_coord, is_coastal, has_airport, has_port) in enumerate(
            settlements_raw  # type: ignore[arg-type]
        ):
            jx = rng.uniform(-1.5, 1.5)
            jy = rng.uniform(-1.5, 1.5)
            settlement = Settlement(
                settlement_id=sid,
                name=LocalizedText(fa=s_fa, en=s_en),
                description=LocalizedText(
                    fa=f"{s_fa} در {province.name.fa} با جمعیت تقریبی {pop:,} نفر",
                    en=f"{s_en} in {province.name.en} with population ~{pop:,}",
                ),
                settlement_type=s_type,
                province_id=pid,
                climate_zone=climate,
                population=pop,
                coords=Coordinates(s_coord[0] + jx, s_coord[1] + jy, s_coord[2]),
                is_coastal=is_coastal,
                has_airport=has_airport,
                has_port=has_port,
            )
            country.settlements[sid] = settlement
            province.settlement_ids.append(sid)

            num_districts = 3 if s_type in (SettlementType.CAPITAL, SettlementType.MAJOR_CITY) else 2
            for d_idx in range(num_districts):
                d_fa, d_en = _DISTRICT_TEMPLATES[d_idx]
                angle = (2.0 * math.pi * d_idx) / num_districts
                dx = math.cos(angle) * (4.0 if s_type == SettlementType.CAPITAL else 2.5)
                dy = math.sin(angle) * (4.0 if s_type == SettlementType.CAPITAL else 2.5)
                did = f"{sid}_d{d_idx + 1}"
                district = District(
                    district_id=did,
                    name=LocalizedText(fa=f"{d_fa} {s_fa}", en=f"{s_en} {d_en}"),
                    description=LocalizedText(
                        fa=f"منطقه {d_idx + 1} از {s_fa}",
                        en=f"District {d_idx + 1} of {s_en}",
                    ),
                    settlement_id=sid,
                    province_id=pid,
                    coords=Coordinates(
                        settlement.coords.x_km + dx,
                        settlement.coords.y_km + dy,
                        settlement.coords.elevation_m,
                    ),
                )
                country.districts[did] = district
                settlement.district_ids.append(did)

                for n_idx, (n_fa, n_en) in enumerate(_NEIGHBORHOOD_TEMPLATES):
                    nid = f"{did}_n{n_idx + 1}"
                    nx = district.coords.x_km + (0.9 if n_idx == 0 else -0.9)
                    ny = district.coords.y_km + (0.6 if n_idx == 0 else -0.6)
                    neighborhood = Neighborhood(
                        neighborhood_id=nid,
                        name=LocalizedText(fa=f"{n_fa} {d_fa}", en=f"{d_en} {n_en}"),
                        description=LocalizedText(
                            fa=f"{n_fa} در {district.name.fa}",
                            en=f"{n_en} inside {district.name.en}",
                        ),
                        district_id=did,
                        settlement_id=sid,
                        province_id=pid,
                        coords=Coordinates(nx, ny, settlement.coords.elevation_m),
                    )
                    country.neighborhoods[nid] = neighborhood
                    district.neighborhood_ids.append(nid)

            # Place core facilities inside settlement districts/neighborhoods
            first_did = settlement.district_ids[0]
            first_nid = country.districts[first_did].neighborhood_ids[0]

            def place_facility(
                ftype: FacilityType,
                suffix: str,
                did_target: str,
                nid_target: str,
                offset_x: float,
                offset_y: float,
                extra_lines: Optional[List[str]] = None,
            ) -> str:
                fid = f"fac_{sid}_{suffix}"
                base_fa, base_en = _FACILITY_LABELS[ftype]
                nh = country.neighborhoods[nid_target]
                dist_obj = country.districts[did_target]
                facility = Facility(
                    facility_id=fid,
                    facility_type=ftype,
                    name=LocalizedText(fa=f"{base_fa} {s_fa}", en=f"{s_en} {base_en}"),
                    description=LocalizedText(
                        fa=f"{base_fa} فعال و قابل دسترس برای کاربران صفحه‌خوان در {s_fa}",
                        en=f"Accessible {base_en.lower()} serving {s_en}",
                    ),
                    address=LocalizedText(
                        fa=f"{province.name.fa}، {s_fa}، {dist_obj.name.fa}، {nh.name.fa}",
                        en=f"{nh.name.en}, {dist_obj.name.en}, {s_en}, {province.name.en}",
                    ),
                    province_id=pid,
                    settlement_id=sid,
                    district_id=did_target,
                    neighborhood_id=nid_target,
                    coords=Coordinates(
                        nh.coords.x_km + offset_x,
                        nh.coords.y_km + offset_y,
                        settlement.coords.elevation_m,
                    ),
                    accessible_features=_accessibility_features(ftype),
                    line_codes=list(extra_lines or []),
                )
                country.facilities[fid] = facility
                nh.facility_ids.append(fid)
                return fid

            # Standard facilities in every settlement
            place_facility(FacilityType.HOSPITAL, "hospital", first_did, first_nid, 0.2, 0.2)
            place_facility(FacilityType.FIRE_STATION, "fire", first_did, first_nid, -0.25, 0.15)
            place_facility(FacilityType.SCHOOL, "school", first_did, first_nid, 0.15, -0.25)
            place_facility(FacilityType.RESTAURANT, "restaurant", first_did, first_nid, 0.35, -0.1)
            place_facility(FacilityType.SHOP, "shop", first_did, first_nid, -0.15, -0.3)
            place_facility(FacilityType.GARAGE, "garage", first_did, first_nid, 0.45, 0.35)
            place_facility(FacilityType.LANDMARK, "landmark", first_did, first_nid, -0.4, 0.4)
            hub_id = place_facility(FacilityType.TRANSIT_HUB, "hub", first_did, first_nid, 0.0, 0.0)
            rail_id = place_facility(FacilityType.RAIL_STATION, "rail", first_did, first_nid, 0.3, -0.35)
            rail_station_ids.append(rail_id)

            if sid == "city_paradise":
                capital_hub_id = hub_id

            if has_airport:
                ap_id = place_facility(FacilityType.AIRPORT, "airport", first_did, first_nid, 2.2, 1.8)
                airport_ids.append(ap_id)
            if has_port:
                pt_id = place_facility(FacilityType.PORT, "port", first_did, first_nid, -1.8, -1.5)
                port_ids.append(pt_id)

            # Extra Metrobus stations in the capital metropolitan area
            if sid == "city_paradise":
                for mb_idx in range(1, 13):
                    line_code = f"METB{mb_idx:02d}"
                    target_did = settlement.district_ids[(mb_idx - 1) % len(settlement.district_ids)]
                    target_nid = country.districts[target_did].neighborhood_ids[mb_idx % 2]
                    ox = math.cos(mb_idx * 0.52) * 1.4
                    oy = math.sin(mb_idx * 0.52) * 1.4
                    st_id = place_facility(
                        FacilityType.METROBUS_STATION,
                        f"metb{mb_idx:02d}",
                        target_did,
                        target_nid,
                        ox,
                        oy,
                        extra_lines=[line_code],
                    )
                    capital_metrobus_stations.append(st_id)
                    mb_fa, mb_en = _METROBUS_NAMES[mb_idx - 1]
                    country.metrobus_lines[line_code] = MetrobusLine(
                        line_code=line_code,
                        name=LocalizedText(fa=mb_fa, en=mb_en),
                        description=LocalizedText(
                            fa=f"{mb_fa} با اعلام صوتی ایستگاه و دسترسی کامل صفحه‌خوان",
                            en=f"{mb_en} with audio station announcements and full accessibility",
                        ),
                        station_ids=[hub_id, st_id],
                        headway_minutes=6 if mb_idx <= 4 else 9,
                        accessible=True,
                    )

    # Rebuild node index before linking edges
    country.rebuild_node_index()

    # 2. Local connectors (settlement <-> districts <-> neighborhoods <-> facilities)
    local_modes = [
        TransportMode.CAR,
        TransportMode.MOTORCYCLE,
        TransportMode.BICYCLE,
        TransportMode.WALK,
        TransportMode.METROBUS,
    ]
    for settlement in country.settlements.values():
        sid = settlement.settlement_id
        for did in settlement.district_ids:
            district = country.districts[did]
            add_seg(
                "loc_sd",
                sid,
                did,
                f"بلوار {district.name.fa}",
                f"{district.name.en} Boulevard",
                RoadClass.ARTERIAL,
                60.0,
                local_modes,
                scenic=5,
            )
            for nid in district.neighborhood_ids:
                neighborhood = country.neighborhoods[nid]
                add_seg(
                    "loc_dn",
                    did,
                    nid,
                    f"خیابان {neighborhood.name.fa}",
                    f"{neighborhood.name.en} Street",
                    RoadClass.LOCAL,
                    40.0,
                    [TransportMode.CAR, TransportMode.MOTORCYCLE, TransportMode.BICYCLE, TransportMode.WALK],
                    scenic=6,
                )
                for fid in neighborhood.facility_ids:
                    fac = country.facilities[fid]
                    add_seg(
                        "loc_nf",
                        nid,
                        fid,
                        f"دسترسی {fac.name.fa}",
                        f"Access to {fac.name.en}",
                        RoadClass.LOCAL,
                        35.0,
                        [TransportMode.CAR, TransportMode.MOTORCYCLE, TransportMode.BICYCLE, TransportMode.WALK],
                        scenic=5,
                    )

    # 3. Link all 12 Metrobus lines (METB01 - METB12) in the capital ring & spokes
    assert capital_hub_id is not None
    for idx, st_id in enumerate(capital_metrobus_stations):
        line_code = f"METB{idx + 1:02d}"
        mb_line = country.metrobus_lines[line_code]
        add_seg(
            "metb",
            capital_hub_id,
            st_id,
            mb_line.name.fa,
            mb_line.name.en,
            RoadClass.METROBUS_LINE,
            42.0,
            [TransportMode.METROBUS],
            line_code=line_code,
            scenic=5,
            note_fa=f"خط ویژه {line_code} با رمپ و اعلام صوتی ایستگاه",
            note_en=f"Dedicated bus rapid transit {line_code} with ramp and audio cues",
        )
        # Ring connector between consecutive Metrobus stations
        next_st_id = capital_metrobus_stations[(idx + 1) % len(capital_metrobus_stations)]
        add_seg(
            "metb_ring",
            st_id,
            next_st_id,
            f"اتصال کمربندی {line_code}",
            f"{line_code} Ring Transfer",
            RoadClass.METRO_LINE,
            52.0,
            [TransportMode.METROBUS, TransportMode.METRO],
            line_code=line_code,
            scenic=4,
            note_fa="اتصال بین‌خطی مترو و متروباس با راهنمای لمسی",
            note_en="Metro/Metrobus ring interchange with tactile paving",
        )

    # 4. Intra-provincial roads & intercity bus links (connect capital to its satellite towns)
    road_modes_intercity = [
        TransportMode.CAR,
        TransportMode.MOTORCYCLE,
        TransportMode.BICYCLE,
        TransportMode.INTERCITY_BUS,
    ]
    for province in country.provinces.values():
        cap_sid = province.capital_settlement_id
        r_class = _climate_road_class(province.climate_zone)
        spd = _climate_speed_limit(province.climate_zone)
        for sid in province.settlement_ids:
            if sid == cap_sid:
                continue
            s_a = country.settlements[cap_sid]
            s_b = country.settlements[sid]
            add_seg(
                "intra_hwy",
                cap_sid,
                sid,
                f"جاده {s_a.name.fa} به {s_b.name.fa}",
                f"{s_a.name.en} to {s_b.name.en} Road",
                r_class,
                spd,
                road_modes_intercity,
                scenic=7 if province.climate_zone in (ClimateZone.COASTAL, ClimateZone.MOUNTAIN_NORTH) else 5,
            )

    # 5. National highway & rail backbone connecting all 5 province capitals
    backbone_pairs: List[Tuple[str, str, RoadClass, float, float]] = [
        ("city_paradise", "city_azure_port", RoadClass.COASTAL_HIGHWAY, 105.0, 4.5),
        ("city_paradise", "city_alborz_view", RoadClass.MOUNTAIN_PASS, 85.0, 3.5),
        ("city_paradise", "city_sun_oasis", RoadClass.DESERT_CORRIDOR, 115.0, 4.0),
        ("city_paradise", "city_green_valley", RoadClass.HIGHWAY, 110.0, 3.0),
        ("city_azure_port", "city_green_valley", RoadClass.HIGHWAY, 110.0, 3.5),
        ("city_green_valley", "city_sun_oasis", RoadClass.DESERT_CORRIDOR, 115.0, 4.0),
        ("city_alborz_view", "city_sun_oasis", RoadClass.MOUNTAIN_PASS, 90.0, 5.0),
        ("city_azure_port", "city_alborz_view", RoadClass.HIGHWAY, 100.0, 5.0),
    ]
    for a, b, r_class, spd, toll in backbone_pairs:
        s_a = country.settlements[a]
        s_b = country.settlements[b]
        add_seg(
            "nat_hwy",
            a,
            b,
            f"بزرگراه ملی {s_a.name.fa} - {s_b.name.fa}",
            f"National Highway {s_a.name.en} - {s_b.name.en}",
            r_class,
            spd,
            road_modes_intercity,
            toll=toll,
            scenic=8 if r_class in (RoadClass.COASTAL_HIGHWAY, RoadClass.MOUNTAIN_PASS) else 6,
            note_fa="بزرگراه ملی دوطرفه با امداد جاده‌ای و تابلوهای استاندارد",
            note_en="National divided highway with roadside assistance and clear signage",
        )
        # Parallel national rail corridor between the rail stations of both capitals
        rail_a = f"fac_{a}_rail"
        rail_b = f"fac_{b}_rail"
        add_seg(
            "nat_rail",
            rail_a,
            rail_b,
            f"خط آهن سراسری {s_a.name.fa} - {s_b.name.fa}",
            f"National Rail {s_a.name.en} - {s_b.name.en}",
            RoadClass.RAIL_LINE,
            145.0,
            [TransportMode.RAIL],
            line_code="RAIL-NAT",
            toll=12.0,
            scenic=8,
            note_fa="قطار سراسری سریع‌السیر با واگن ویژه و اعلام صوتی فارسی/انگلیسی",
            note_en="Express national rail with accessible coach and bilingual audio cues",
        )

    # 6. Link all provincial rail stations inside each province
    for province in country.provinces.values():
        cap_rail = f"fac_{province.capital_settlement_id}_rail"
        for sid in province.settlement_ids:
            if sid == province.capital_settlement_id:
                continue
            sub_rail = f"fac_{sid}_rail"
            add_seg(
                "reg_rail",
                cap_rail,
                sub_rail,
                f"قطار منطقه‌ای {country.settlements[sid].name.fa}",
                f"Regional Rail to {country.settlements[sid].name.en}",
                RoadClass.RAIL_LINE,
                110.0,
                [TransportMode.RAIL],
                line_code=f"RAIL-{province.province_id.upper()}",
                toll=4.5,
                scenic=7,
            )

    # 7. Ferry corridor between coastal ports
    for i in range(len(port_ids)):
        for j in range(i + 1, len(port_ids)):
            p_a = country.facilities[port_ids[i]]
            p_b = country.facilities[port_ids[j]]
            add_seg(
                "ferry",
                p_a.facility_id,
                p_b.facility_id,
                f"خط دریایی {p_a.name.fa} - {p_b.name.fa}",
                f"Ferry Line {p_a.name.en} - {p_b.name.en}",
                RoadClass.FERRY_LINE,
                48.0,
                [TransportMode.FERRY],
                line_code="FERRY-01",
                toll=8.0,
                scenic=9,
                note_fa="شناور مسافری دریایی با اسکله هم‌سطح",
                note_en="Accessible coastal ferry with level boarding ramp",
            )

    # 8. Air corridors linking all airports
    for i in range(len(airport_ids)):
        for j in range(i + 1, len(airport_ids)):
            ap_a = country.facilities[airport_ids[i]]
            ap_b = country.facilities[airport_ids[j]]
            add_seg(
                "air",
                ap_a.facility_id,
                ap_b.facility_id,
                f"پرواز {ap_a.name.fa} - {ap_b.name.fa}",
                f"Air Corridor {ap_a.name.en} - {ap_b.name.en}",
                RoadClass.AIR_CORRIDOR,
                680.0,
                [TransportMode.AIR],
                line_code="AIR-NAT",
                toll=45.0,
                scenic=9,
                note_fa="پرواز داخلی با خدمات ویژه همراهی مسافران نابینا و کم‌بینا",
                note_en="Domestic flight corridor with full visual-impairment assistance",
            )

    return country
