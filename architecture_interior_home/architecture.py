"""Section A: Building Architecture System — 6 styles, templates, floor plans, and nav graph."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from .spaces import ROOM_TYPE_SPECS, Room, RoomType


class ArchitecturalStyle(str, Enum):
    """Six core residential & mixed-use architectural styles."""

    MODERN = "modern"
    CLASSIC = "classic"
    MINIMAL = "minimal"
    TRADITIONAL = "traditional"
    INDUSTRIAL = "industrial"
    MIXED_USE = "mixed_use"


@dataclass
class ArchitecturalTemplate:
    """Reusable blueprint metadata for each architectural style."""

    style: ArchitecturalStyle
    name_en: str
    name_fa: str
    facade_en: str
    facade_fa: str
    default_floors: int
    floor_height_m: float
    common_areas: List[str]
    accessibility_features: List[str]
    acoustic_character_en: str
    acoustic_character_fa: str
    recommended_zoning: List[str]
    has_elevator_default: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "style": self.style.value,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "facade_en": self.facade_en,
            "facade_fa": self.facade_fa,
            "default_floors": self.default_floors,
            "floor_height_m": self.floor_height_m,
            "common_areas": list(self.common_areas),
            "accessibility_features": list(self.accessibility_features),
            "acoustic_character_en": self.acoustic_character_en,
            "acoustic_character_fa": self.acoustic_character_fa,
            "recommended_zoning": list(self.recommended_zoning),
            "has_elevator_default": self.has_elevator_default,
        }


ARCHITECTURAL_TEMPLATES: Dict[ArchitecturalStyle, ArchitecturalTemplate] = {
    ArchitecturalStyle.MODERN: ArchitecturalTemplate(
        style=ArchitecturalStyle.MODERN,
        name_en="Modern Glass & Concrete",
        name_fa="مدرن شیشه و بتن",
        facade_en="floor-to-ceiling low-E glass with smooth composite cladding",
        facade_fa="نمای شیشه‌ای قدی با کامپوزیت صاف",
        default_floors=4,
        floor_height_m=3.0,
        common_areas=["lobby", "rooftop_terrace", "shared_parking", "gym_lounge"],
        accessibility_features=["step_free_entrance", "wide_elevator", "tactile_hallway_strips", "ramp_to_parking"],
        acoustic_character_en="crisp modern surfaces with subtle glass reflection",
        acoustic_character_fa="سطوح شفاف مدرن با بازتاب ملایم شیشه",
        recommended_zoning=["R-2", "R-3", "MU-1"],
        has_elevator_default=True,
    ),
    ArchitecturalStyle.CLASSIC: ArchitecturalTemplate(
        style=ArchitecturalStyle.CLASSIC,
        name_en="Classic Neoclassical Stone",
        name_fa="کلاسیک نئوکلاسیک سنگی",
        facade_en="carved limestone columns, arched windows, and stone cornice",
        facade_fa="نمای سنگ تراش‌خورده با ستون و پنجره‌های قوسی",
        default_floors=5,
        floor_height_m=3.4,
        common_areas=["grand_lobby", "assembly_hall", "courtyard_garden", "shared_parking"],
        accessibility_features=["step_free_side_ramp", "brass_handrails", "elevator_voice_floor_announce"],
        acoustic_character_en="tall ceilings with warm stone resonance",
        acoustic_character_fa="سقف‌های بلند با طنین گرم سنگ",
        recommended_zoning=["R-2", "R-3"],
        has_elevator_default=True,
    ),
    ArchitecturalStyle.MINIMAL: ArchitecturalTemplate(
        style=ArchitecturalStyle.MINIMAL,
        name_en="Minimalist Clean Line",
        name_fa="مینیمال خطوط ساده",
        facade_en="matte white stucco with recessed frames and hidden drainage",
        facade_fa="نمای سیمان سفید مات با قاب‌های توکار",
        default_floors=2,
        floor_height_m=2.9,
        common_areas=["minimal_foyer", "inner_patio", "bicycle_nook"],
        accessibility_features=["zero_threshold_doors", "wide_corridors", "lever_handles"],
        acoustic_character_en="quiet clean acoustics with low clutter reflection",
        acoustic_character_fa="آکوستیک آرام و خلوت با بازتاب کم",
        recommended_zoning=["R-1", "R-2"],
        has_elevator_default=False,
    ),
    ArchitecturalStyle.TRADITIONAL: ArchitecturalTemplate(
        style=ArchitecturalStyle.TRADITIONAL,
        name_en="Traditional Courtyard Brick",
        name_fa="سنتی حیاط‌دار آجری",
        facade_en="handmade warm brick with wooden lattice screens and shaded entry",
        facade_fa="نمای آجر سنتی گرم با مشبک چوبی و ورودی سایه‌دار",
        default_floors=2,
        floor_height_m=3.2,
        common_areas=["central_courtyard", "fountain_axis", "covered_porch", "storage_cellar"],
        accessibility_features=["courtyard_level_path", "covered_entry_ramp", "wide_wooden_double_door"],
        acoustic_character_en="intimate enclosed brick warmth opening to birdsong in courtyard",
        acoustic_character_fa="طنین گرم آجر که به صدای پرندگان حیاط باز می‌شود",
        recommended_zoning=["R-1", "R-2", "H-1"],
        has_elevator_default=False,
    ),
    ArchitecturalStyle.INDUSTRIAL: ArchitecturalTemplate(
        style=ArchitecturalStyle.INDUSTRIAL,
        name_en="Industrial Loft",
        name_fa="صنعتی لافت",
        facade_en="exposed red brick, matte black steel beams, and factory windows",
        facade_fa="آجر نما، تیرآهن مشکی مات و پنجره‌های کارخانه‌ای",
        default_floors=3,
        floor_height_m=3.8,
        common_areas=["cargo_lobby", "workshop_bay", "rooftop_deck"],
        accessibility_features=["freight_grade_elevator", "wide_steel_ramp", "open_turning_radius"],
        acoustic_character_en="tall lively loft echo with subtle steel beam decay",
        acoustic_character_fa="پژواک بلند فضای لافت با افت صوتی تیرآهن",
        recommended_zoning=["MU-1", "I-L", "R-3"],
        has_elevator_default=True,
    ),
    ArchitecturalStyle.MIXED_USE: ArchitecturalTemplate(
        style=ArchitecturalStyle.MIXED_USE,
        name_en="Mixed-Use Urban Residence",
        name_fa="مسکونی-تجاری مختلط شهری",
        facade_en="ground-floor retail arcade with glazed upper residential tiers",
        facade_fa="طبقه همکف تجاری با طبقات مسکونی شیشه‌ای",
        default_floors=6,
        floor_height_m=3.1,
        common_areas=["retail_arcade", "residential_lobby", "assembly_hall", "underground_parking", "security_booth"],
        accessibility_features=["dual_accessible_entrances", "braille_elevator_panel", "step_free_arcade", "accessible_wc"],
        acoustic_character_en="buffered lower street hum fading into quiet upper corridors",
        acoustic_character_fa="همهمه فیلترشده خیابان در پایین و آرامش راهروهای بالایی",
        recommended_zoning=["MU-1", "MU-2", "C-1"],
        has_elevator_default=True,
    ),
}


@dataclass
class NavigationEdge:
    """Directed or bidirectional spatial navigation link between two spaces."""

    from_room_id: str
    to_room_id: str
    distance_m: float
    edge_type: str = "door"  # door, corridor, stairs, elevator, entrance, exit, ramp
    accessible: bool = True
    audio_cue_tag: str = "nav.door.standard"
    description_en: str = ""
    description_fa: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "from_room_id": self.from_room_id,
            "to_room_id": self.to_room_id,
            "distance_m": self.distance_m,
            "edge_type": self.edge_type,
            "accessible": self.accessible,
            "audio_cue_tag": self.audio_cue_tag,
            "description_en": self.description_en,
            "description_fa": self.description_fa,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NavigationEdge":
        return cls(
            from_room_id=data["from_room_id"],
            to_room_id=data["to_room_id"],
            distance_m=float(data["distance_m"]),
            edge_type=data.get("edge_type", "door"),
            accessible=bool(data.get("accessible", True)),
            audio_cue_tag=data.get("audio_cue_tag", "nav.door.standard"),
            description_en=data.get("description_en", ""),
            description_fa=data.get("description_fa", ""),
        )


@dataclass
class BuildingPlan:
    """Graph-based architectural data model (zero graphics/image dependency)."""

    building_id: str
    name_en: str
    name_fa: str
    style: ArchitecturalStyle
    facade_en: str
    facade_fa: str
    floor_count: int
    floor_height_m: float
    rooms: Dict[str, Room] = field(default_factory=dict)
    corridors: List[str] = field(default_factory=list)
    stairs_ids: List[str] = field(default_factory=list)
    elevator_ids: List[str] = field(default_factory=list)
    entrance_room_id: Optional[str] = None
    exit_room_id: Optional[str] = None
    common_areas: List[str] = field(default_factory=list)
    accessibility_routes: List[Dict[str, Any]] = field(default_factory=list)
    edges: List[NavigationEdge] = field(default_factory=list)
    property_id: Optional[str] = None  # link to real_estate_market/
    zoning_zone_id: Optional[str] = None  # link to urban_planning_zoning/

    def __post_init__(self) -> None:
        if isinstance(self.style, str):
            self.style = ArchitecturalStyle(self.style)

    def add_room(self, room: Room) -> None:
        self.rooms[room.room_id] = room

    def connect(
        self,
        room_a: str,
        room_b: str,
        distance_m: float,
        edge_type: str = "door",
        accessible: bool = True,
        audio_cue_tag: str = "nav.door.standard",
        bidirectional: bool = True,
    ) -> None:
        """Add spatial navigation link(s) between rooms."""
        if room_a not in self.rooms or room_b not in self.rooms:
            raise KeyError(f"Cannot connect unknown rooms: {room_a}, {room_b}")
        self.edges.append(
            NavigationEdge(
                from_room_id=room_a,
                to_room_id=room_b,
                distance_m=round(float(distance_m), 2),
                edge_type=edge_type,
                accessible=accessible,
                audio_cue_tag=audio_cue_tag,
            )
        )
        if bidirectional:
            self.edges.append(
                NavigationEdge(
                    from_room_id=room_b,
                    to_room_id=room_a,
                    distance_m=round(float(distance_m), 2),
                    edge_type=edge_type,
                    accessible=accessible,
                    audio_cue_tag=audio_cue_tag,
                )
            )

    def get_neighbors(
        self, room_id: str, accessible_only: bool = False
    ) -> List[NavigationEdge]:
        return [
            e
            for e in self.edges
            if e.from_room_id == room_id and (not accessible_only or e.accessible)
        ]

    def total_area_sqm(self) -> float:
        return round(sum(r.area_sqm for r in self.rooms.values()), 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "building_id": self.building_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "style": self.style.value,
            "facade_en": self.facade_en,
            "facade_fa": self.facade_fa,
            "floor_count": self.floor_count,
            "floor_height_m": self.floor_height_m,
            "rooms": {rid: r.to_dict() for rid, r in self.rooms.items()},
            "corridors": list(self.corridors),
            "stairs_ids": list(self.stairs_ids),
            "elevator_ids": list(self.elevator_ids),
            "entrance_room_id": self.entrance_room_id,
            "exit_room_id": self.exit_room_id,
            "common_areas": list(self.common_areas),
            "accessibility_routes": list(self.accessibility_routes),
            "edges": [e.to_dict() for e in self.edges],
            "property_id": self.property_id,
            "zoning_zone_id": self.zoning_zone_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BuildingPlan":
        rooms = {
            rid: Room.from_dict(rdata) for rid, rdata in data.get("rooms", {}).items()
        }
        edges = [NavigationEdge.from_dict(e) for e in data.get("edges", [])]
        return cls(
            building_id=data["building_id"],
            name_en=data["name_en"],
            name_fa=data.get("name_fa", data["name_en"]),
            style=ArchitecturalStyle(data["style"]),
            facade_en=data.get("facade_en", ""),
            facade_fa=data.get("facade_fa", ""),
            floor_count=int(data.get("floor_count", 1)),
            floor_height_m=float(data.get("floor_height_m", 3.0)),
            rooms=rooms,
            corridors=list(data.get("corridors", [])),
            stairs_ids=list(data.get("stairs_ids", [])),
            elevator_ids=list(data.get("elevator_ids", [])),
            entrance_room_id=data.get("entrance_room_id"),
            exit_room_id=data.get("exit_room_id"),
            common_areas=list(data.get("common_areas", [])),
            accessibility_routes=list(data.get("accessibility_routes", [])),
            edges=edges,
            property_id=data.get("property_id"),
            zoning_zone_id=data.get("zoning_zone_id"),
        )


def build_building_from_template(
    building_id: str,
    style: ArchitecturalStyle,
    name_en: str = "Paradise Residence",
    name_fa: str = "اقامتگاه پردیس",
    room_types: Optional[List[RoomType]] = None,
    property_id: Optional[str] = "PROP-0001",
    zoning_zone_id: Optional[str] = "ZONE-R2",
    floor_count: Optional[int] = None,
) -> BuildingPlan:
    """Build a connected BuildingPlan from one of the 6 ArchitecturalTemplates."""
    tpl = ARCHITECTURAL_TEMPLATES[style]
    floors = floor_count if floor_count is not None else tpl.default_floors
    plan = BuildingPlan(
        building_id=building_id,
        name_en=name_en,
        name_fa=name_fa,
        style=style,
        facade_en=tpl.facade_en,
        facade_fa=tpl.facade_fa,
        floor_count=floors,
        floor_height_m=tpl.floor_height_m,
        corridors=["main_corridor"],
        stairs_ids=["stairwell_main"],
        elevator_ids=["elevator_main"] if tpl.has_elevator_default else [],
        common_areas=list(tpl.common_areas),
        accessibility_routes=[
            {"route_name": feat, "step_free": True, "audio_beacon": f"nav.beacon.{feat}"}
            for feat in tpl.accessibility_features
        ],
        property_id=property_id,
        zoning_zone_id=zoning_zone_id,
    )

    chosen = room_types or [
        RoomType.LIVING_ROOM,
        RoomType.KITCHEN,
        RoomType.BEDROOM,
        RoomType.BATHROOM,
        RoomType.WC,
        RoomType.BALCONY,
    ]
    created_ids: List[str] = []
    for idx, rt in enumerate(chosen):
        spec = ROOM_TYPE_SPECS[rt]
        rid = f"room_{rt.value}_{idx + 1}"
        floor = 1 if idx < 5 else min(floors, 2)
        room = Room(
            room_id=rid,
            room_type=rt,
            floor=floor,
            area_sqm=spec.default_area_sqm,
            height_m=tpl.floor_height_m,
        )
        plan.add_room(room)
        created_ids.append(rid)

    if created_ids:
        plan.entrance_room_id = created_ids[0]
        plan.exit_room_id = created_ids[0]
        hub = created_ids[0]
        for other in created_ids[1:]:
            edge_type = "door"
            cue = "nav.door.standard"
            if plan.rooms[other].floor != plan.rooms[hub].floor:
                edge_type = "elevator" if plan.elevator_ids else "stairs"
                cue = "nav.elevator.ding" if plan.elevator_ids else "nav.stairs.steps"
            plan.connect(
                hub,
                other,
                distance_m=4.5,
                edge_type=edge_type,
                accessible=(edge_type != "stairs"),
                audio_cue_tag=cue,
            )
    return plan


def create_sample_home(
    property_id: str = "PROP-PARADISE-101",
    zoning_zone_id: str = "ZONE-MU1",
    style: ArchitecturalStyle = ArchitecturalStyle.MODERN,
) -> BuildingPlan:
    """Create a richly connected sample home covering practical everyday spaces."""
    tpl = ARCHITECTURAL_TEMPLATES[style]
    plan = BuildingPlan(
        building_id="BLDG-PARADISE-04",
        name_en="Paradise Terrace Residence",
        name_fa="اقامتگاه تراس پردیس",
        style=style,
        facade_en=tpl.facade_en,
        facade_fa=tpl.facade_fa,
        floor_count=2,
        floor_height_m=tpl.floor_height_m,
        corridors=["hallway_f1", "hallway_f2"],
        stairs_ids=["stairs_main"],
        elevator_ids=["elevator_a"],
        entrance_room_id="living_room",
        exit_room_id="courtyard",
        common_areas=list(tpl.common_areas),
        accessibility_routes=[
            {"route_name": "main_entry_to_living", "step_free": True, "audio_beacon": "nav.beacon.entry"},
            {"route_name": "living_to_elevator", "step_free": True, "audio_beacon": "nav.beacon.elevator"},
        ],
        property_id=property_id,
        zoning_zone_id=zoning_zone_id,
    )

    rooms = [
        Room("living_room", RoomType.LIVING_ROOM, floor=1, area_sqm=30.0, length_m=6.0, width_m=5.0),
        Room("reception", RoomType.RECEPTION, floor=1, area_sqm=32.0, length_m=8.0, width_m=4.0),
        Room("kitchen", RoomType.KITCHEN, floor=1, area_sqm=15.0, length_m=5.0, width_m=3.0),
        Room("wc", RoomType.WC, floor=1, area_sqm=4.0, length_m=2.0, width_m=2.0),
        Room("courtyard", RoomType.COURTYARD, floor=1, area_sqm=42.0, length_m=7.0, width_m=6.0),
        Room("parking", RoomType.PARKING, floor=1, area_sqm=24.0, length_m=6.0, width_m=4.0),
        Room("utility_room", RoomType.UTILITY_ROOM, floor=1, area_sqm=7.5, length_m=3.0, width_m=2.5),
        Room("bedroom", RoomType.BEDROOM, floor=2, area_sqm=18.0, length_m=4.5, width_m=4.0),
        Room("wardrobe", RoomType.WARDROBE, floor=2, area_sqm=7.5, length_m=3.0, width_m=2.5),
        Room("bathroom", RoomType.BATHROOM, floor=2, area_sqm=8.0, length_m=4.0, width_m=2.0),
        Room("home_office", RoomType.HOME_OFFICE, floor=2, area_sqm=14.0, length_m=4.0, width_m=3.5),
        Room("guest_room", RoomType.GUEST_ROOM, floor=2, area_sqm=15.0, length_m=5.0, width_m=3.0),
        Room("balcony", RoomType.BALCONY, floor=2, area_sqm=8.0, length_m=4.0, width_m=2.0),
        Room("storage_room", RoomType.STORAGE_ROOM, floor=2, area_sqm=8.0, length_m=4.0, width_m=2.0),
    ]
    for r in rooms:
        plan.add_room(r)

    # Floor 1 connections
    plan.connect("living_room", "reception", 4.0, "corridor", True, "nav.corridor.wood")
    plan.connect("living_room", "kitchen", 3.5, "door", True, "nav.door.open_arch")
    plan.connect("living_room", "wc", 3.0, "door", True, "nav.door.standard")
    plan.connect("living_room", "courtyard", 5.0, "exit", True, "nav.door.glass_slide")
    plan.connect("courtyard", "parking", 6.5, "ramp", True, "nav.ramp.concrete")
    plan.connect("kitchen", "utility_room", 2.8, "door", True, "nav.door.metal_latch")

    # Vertical connections (accessible elevator + stairs)
    plan.connect("living_room", "bedroom", 5.5, "elevator", True, "nav.elevator.ding")
    plan.connect("reception", "home_office", 6.0, "stairs", False, "nav.stairs.steps")

    # Floor 2 connections
    plan.connect("bedroom", "wardrobe", 2.2, "door", True, "nav.door.sliding")
    plan.connect("bedroom", "bathroom", 2.5, "door", True, "nav.door.tile_step")
    plan.connect("bedroom", "balcony", 3.0, "door", True, "nav.door.glass_slide")
    plan.connect("bedroom", "home_office", 4.2, "corridor", True, "nav.corridor.carpet")
    plan.connect("home_office", "guest_room", 3.8, "corridor", True, "nav.corridor.carpet")
    plan.connect("guest_room", "storage_room", 2.6, "door", True, "nav.door.wood_creak")

    return plan
