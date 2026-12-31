"""Section H: Complete sample district — Paradise District 01 (Central Harbor)."""

from __future__ import annotations

from decimal import Decimal

from .geography import GeoHierarchyRef, GeographyRegistry, PARADISE_PROVINCE_ID
from .models import to_decimal
from .neighborhoods import Neighborhood, NeighborhoodManager
from .parcels import OwnershipStatus, Parcel, rect_polygon
from .permits import PermitOffice, PermitType
from .regulations import BuildingPlan, RegulationsEngine
from .state import UrbanDistrictState
from .street_network import CityBlock, RoadNode, RoadSegment, RoadType, StreetNetwork
from .zoning import ZoneType, ZoningSystem


def build_central_harbor_district() -> UrbanDistrictState:
    """Create the runnable sample district: Paradise District 01 — Central Harbor."""
    district_id = "PARADISE-P01-D01"
    geo_reg = GeographyRegistry()
    geo_reg.register_city("CITY-PARADISE", "Paradise City")
    geo_reg.register_neighborhood("NB-HARBOR-WEST", "Harbor West")
    geo_reg.register_neighborhood("NB-HARBOR-EAST", "Harbor East")

    zoning = ZoningSystem()
    regs = RegulationsEngine()
    net = StreetNetwork()

    # Nodes: intersections, boulevard gateway, and central square/roundabout
    nodes = [
        RoadNode("N-GATE", "Harbor Gateway", "دروازه بندر", "gateway", to_decimal("0"), to_decimal("0")),
        RoadNode("N-ROUND", "Central Harbor Square", "میدان بندر مرکزی", "square_roundabout", to_decimal("100"), to_decimal("0")),
        RoadNode("N-EAST", "East Pier Intersection", "تقاطع اسکله شرقی", "intersection", to_decimal("220"), to_decimal("0")),
        RoadNode("N-NORTH-W", "North Promenade West", "تقاطع شمالی غربی", "intersection", to_decimal("0"), to_decimal("100")),
        RoadNode("N-NORTH-C", "North Plaza", "میدان شمالی", "intersection", to_decimal("100"), to_decimal("100")),
        RoadNode("N-NORTH-E", "North Pier Junction", "تقاطع اسکله شمالی", "intersection", to_decimal("220"), to_decimal("100")),
    ]
    for n in nodes:
        net.add_node(n)

    # Segments: boulevard, main_street, secondary_street, alley, square_roundabout, sidewalk, bike_lane
    segments = [
        RoadSegment("S-BLVD-01", "Paradise Harbor Boulevard", "بلوار بندر پردیس", RoadType.BOULEVARD, "N-GATE", "N-ROUND", to_decimal("32"), has_sidewalk=True, has_bike_lane=True),
        RoadSegment("S-MAIN-01", "Central Harbor Main Street", "خیابان اصلی بندر مرکزی", RoadType.MAIN_STREET, "N-ROUND", "N-EAST", to_decimal("20"), has_sidewalk=True, has_bike_lane=True),
        RoadSegment("S-SEC-01", "West Dock Street", "خیابان اسکله غربی", RoadType.SECONDARY_STREET, "N-GATE", "N-NORTH-W", to_decimal("12"), has_sidewalk=True, has_bike_lane=False),
        RoadSegment("S-SEC-02", "Market Cross Street", "خیابان بازار", RoadType.SECONDARY_STREET, "N-ROUND", "N-NORTH-C", to_decimal("12"), has_sidewalk=True, has_bike_lane=False),
        RoadSegment("S-SEC-03", "East Marina Street", "خیابان مارینای شرقی", RoadType.SECONDARY_STREET, "N-EAST", "N-NORTH-E", to_decimal("12"), has_sidewalk=True, has_bike_lane=True),
        RoadSegment("S-MAIN-02", "North Harbor Street", "خیابان بندر شمالی", RoadType.MAIN_STREET, "N-NORTH-W", "N-NORTH-C", to_decimal("20"), has_sidewalk=True, has_bike_lane=True),
        RoadSegment("S-ALLEY-01", "Sailor Alley", "کوچه دریانورد", RoadType.ALLEY, "N-NORTH-C", "N-NORTH-E", to_decimal("6"), has_sidewalk=False, has_bike_lane=False),
        RoadSegment("S-WALK-01", "Harbor Sidewalk Promenade", "پیاده‌راه ساحلی بندر", RoadType.SIDEWALK, "N-GATE", "N-ROUND", to_decimal("4"), has_sidewalk=True, has_bike_lane=False),
        RoadSegment("S-BIKE-01", "Waterfront Bike Lane", "مسیر دوچرخه‌سواری ساحلی", RoadType.BIKE_LANE, "N-ROUND", "N-EAST", to_decimal("3"), has_sidewalk=False, has_bike_lane=True),
    ]
    for s in segments:
        net.add_segment(s)

    # Blocks
    block_w = CityBlock(
        block_id="BLK-01",
        name_en="West Harbor Block",
        name_fa="بلوک بندر غربی",
        neighborhood_id="NB-HARBOR-WEST",
        parcel_ids=["P-0101", "P-0102", "P-0103", "P-0104"],
        surrounding_segment_ids=["S-BLVD-01", "S-SEC-01", "S-SEC-02", "S-MAIN-02"],
    )
    block_e = CityBlock(
        block_id="BLK-02",
        name_en="East Harbor Block",
        name_fa="بلوک بندر شرقی",
        neighborhood_id="NB-HARBOR-EAST",
        parcel_ids=["P-0201", "P-0202", "P-0203", "P-0204"],
        surrounding_segment_ids=["S-MAIN-01", "S-SEC-02", "S-SEC-03", "S-ALLEY-01"],
    )
    net.add_block(block_w)
    net.add_block(block_e)

    geo_w = GeoHierarchyRef(
        country_id="PARADISE",
        state_id="STATE-001",
        province_id=PARADISE_PROVINCE_ID,
        city_id="CITY-PARADISE",
        district_id=district_id,
        neighborhood_id="NB-HARBOR-WEST",
    )
    geo_e = GeoHierarchyRef(
        country_id="PARADISE",
        state_id="STATE-001",
        province_id=PARADISE_PROVINCE_ID,
        city_id="CITY-PARADISE",
        district_id=district_id,
        neighborhood_id="NB-HARBOR-EAST",
    )

    def make_parcel(
        pid: str,
        geo: GeoHierarchyRef,
        bbox: tuple[str, str, str, str],
        owner: str,
        status: OwnershipStatus,
        base_val: str,
        zone: ZoneType,
        block_id: str,
        roads: list[str],
        desc_en: str,
        desc_fa: str,
        asking: str | None = None,
        overlay: str | None = None,
        services: dict[str, str] | None = None,
    ) -> Parcel:
        svc = services or {"transit": "82", "utilities": "90", "school": "75", "clinic": "78"}
        spec = zoning.get_zone_spec(zone.value)
        return Parcel(
            parcel_id=pid,
            geo=geo,
            polygon=rect_polygon(*bbox),
            owner_id=owner,
            ownership_status=status,
            base_value=to_decimal(base_val),
            asking_price=to_decimal(asking) if asking else None,
            zone_type=zone.value,
            overlay_id=overlay,
            block_id=block_id,
            road_connections=roads,
            service_access_scores={k: to_decimal(v) for k, v in svc.items()},
            buildable=bool(spec.get("buildable", True)),
            restrictions=list(spec.get("restrictions", [])),
            description_en=desc_en,
            description_fa=desc_fa,
        )

    parcels_list = [
        make_parcel(
            "P-0101", geo_w, ("5", "5", "45", "45"), "CITY-TRUST", OwnershipStatus.FOR_SALE,
            "180000.00", ZoneType.MIXED_USE, "BLK-01", ["S-BLVD-01", "S-SEC-01"],
            "Corner mixed-use harborfront lot ready for development.",
            "پلاک نبش بلوار بندر با کاربری مختلط آماده ساخت‌وساز.",
            asking="195000.00", overlay="harbor_promenade",
        ),
        make_parcel(
            "P-0102", geo_w, ("45", "5", "85", "45"), "OWNER-SARA", OwnershipStatus.PRIVATE,
            "145000.00", ZoneType.RESIDENTIAL_MEDIUM, "BLK-01", ["S-BLVD-01"],
            "Medium-density residential courtyard plot.",
            "پلاک مسکونی تراکم متوسط با حیاط مرکزی.",
        ),
        make_parcel(
            "P-0103", geo_w, ("5", "45", "45", "85"), "CITY-PARADISE", OwnershipStatus.PUBLIC,
            "95000.00", ZoneType.PUBLIC_PARK, "BLK-01", ["S-SEC-01", "S-MAIN-02"],
            "Harbor West Pocket Park.",
            "پارک محله‌ای بندر غربی.",
        ),
        make_parcel(
            "P-0104", geo_w, ("45", "45", "85", "85"), "OWNER-REZA", OwnershipStatus.FOR_SALE,
            "120000.00", ZoneType.COMMERCIAL, "BLK-01", ["S-SEC-02", "S-MAIN-02"],
            "Retail lot near North Plaza.",
            "پلاک تجاری نزدیک میدان شمالی.",
            asking="132000.00",
        ),
        make_parcel(
            "P-0201", geo_e, ("110", "5", "155", "45"), "HARBOR-HOLDINGS", OwnershipStatus.LEASED,
            "260000.00", ZoneType.TOURISM, "BLK-02", ["S-MAIN-01", "S-SEC-02"],
            "Waterfront boutique hotel site.",
            "زمین هتل بوتیک ساحلی.",
            overlay="harbor_promenade",
        ),
        make_parcel(
            "P-0202", geo_e, ("155", "5", "205", "45"), "OWNER-MINA", OwnershipStatus.MORTGAGED,
            "175000.00", ZoneType.OFFICE, "BLK-02", ["S-MAIN-01", "S-SEC-03"],
            "Maritime offices building plot.",
            "پلاک اداری امور دریایی.",
        ),
        make_parcel(
            "P-0203", geo_e, ("110", "45", "155", "85"), "CITY-PARADISE", OwnershipStatus.PUBLIC,
            "110000.00", ZoneType.CULTURAL, "BLK-02", ["S-SEC-02", "S-ALLEY-01"],
            "Central Harbor Maritime Museum.",
            "موزه دریانوردی بندر مرکزی.",
        ),
        make_parcel(
            "P-0204", geo_e, ("155", "45", "205", "85"), "STATE-001", OwnershipStatus.PROTECTED,
            "80000.00", ZoneType.PROTECTED, "BLK-02", ["S-SEC-03"],
            "Protected coastal dune habitat.",
            "زیستگاه حفاظت‌شده تپه‌های ساحلی.",
        ),
    ]

    parcels = {p.parcel_id: p for p in parcels_list}

    # Compatible adjacency links (no heavy industrial conflict in the valid sample district)
    parcels["P-0101"].adjacent_parcel_ids = ["P-0102", "P-0103"]
    parcels["P-0102"].adjacent_parcel_ids = ["P-0101", "P-0104"]
    parcels["P-0103"].adjacent_parcel_ids = ["P-0101", "P-0104"]
    parcels["P-0104"].adjacent_parcel_ids = ["P-0102", "P-0103"]
    parcels["P-0201"].adjacent_parcel_ids = ["P-0202", "P-0203"]
    parcels["P-0202"].adjacent_parcel_ids = ["P-0201", "P-0204"]
    parcels["P-0203"].adjacent_parcel_ids = ["P-0201", "P-0204"]
    parcels["P-0204"].adjacent_parcel_ids = ["P-0202", "P-0203"]

    buildings = {
        "BLD-102": "P-0102",
        "BLD-201": "P-0201",
        "BLD-203": "P-0203",
    }
    net.link_building_entrance("BLD-102", "S-BLVD-01")
    net.link_building_entrance("BLD-201", "S-MAIN-01")
    net.link_building_entrance("BLD-203", "S-ALLEY-01")

    nb_mgr = NeighborhoodManager()
    nb_west = Neighborhood(
        neighborhood_id="NB-HARBOR-WEST",
        district_id=district_id,
        name_en="Harbor West",
        name_fa="بندر غربی",
        population_density_per_ha=to_decimal("210.00"),
        parcel_count=0,
        construction_rate=to_decimal("14.50"),
        avg_property_value=to_decimal("0.00"),
        public_amenities_score=to_decimal("74.00"),
        commercial_status_score=to_decimal("68.00"),
        service_level_score=to_decimal("0.00"),
        green_access_score=to_decimal("72.00"),
    )
    nb_east = Neighborhood(
        neighborhood_id="NB-HARBOR-EAST",
        district_id=district_id,
        name_en="Harbor East",
        name_fa="بندر شرقی",
        population_density_per_ha=to_decimal("295.00"),
        parcel_count=0,
        construction_rate=to_decimal("22.00"),
        avg_property_value=to_decimal("0.00"),
        public_amenities_score=to_decimal("82.00"),
        commercial_status_score=to_decimal("85.00"),
        service_level_score=to_decimal("0.00"),
        green_access_score=to_decimal("78.00"),
    )
    nb_mgr.refresh_from_parcels(nb_west, list(parcels.values()))
    nb_mgr.refresh_from_parcels(nb_east, list(parcels.values()))

    office = PermitOffice(regulations=regs)
    sample_plan = BuildingPlan(
        plan_id="PLAN-0102-A",
        parcel_id="P-0102",
        height_m=to_decimal("15.00"),
        floors=5,
        footprint_sqm=to_decimal("800.00"),
        total_floor_area_sqm=to_decimal("3200.00"),
        setbacks_m={
            "front": to_decimal("3.50"),
            "back": to_decimal("3.50"),
            "left": to_decimal("2.00"),
            "right": to_decimal("2.00"),
        },
        open_space_ratio=to_decimal("0.30"),
        parking_spaces=30,
        units=6,
    )
    office.submit(
        permit_id="PRM-2026-001",
        permit_type=PermitType.BUILDING,
        parcel=parcels["P-0102"],
        applicant_id="OWNER-SARA",
        submitted_documents=["title_deed", "architectural_plan", "structural_calc", "utility_clearance"],
        building_plan=sample_plan,
    )
    office.review("PRM-2026-001", parcels["P-0102"])

    return UrbanDistrictState(
        district_id=district_id,
        geography=geo_reg,
        parcels=parcels,
        buildings=buildings,
        street_network=net,
        neighborhoods={"NB-HARBOR-WEST": nb_west, "NB-HARBOR-EAST": nb_east},
        permit_office=office,
        zoning=zoning,
        regulations=regs,
    )
