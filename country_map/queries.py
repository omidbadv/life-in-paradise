"""Spatial query helpers and summary/GeoJSON-like exporters for Paradise."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from .models import (
    ClimateZone,
    Coordinates,
    CountryMap,
    Facility,
    FacilityType,
    Province,
    RouteSegment,
    Settlement,
    TransportMode,
)


def list_provinces(country_map: CountryMap, lang: str = "fa") -> List[Dict[str, Any]]:
    """Return a clean list of all provinces with summary metadata."""
    out: List[Dict[str, Any]] = []
    for p in country_map.provinces.values():
        out.append(
            {
                "province_id": p.province_id,
                "name": p.name.get(lang),
                "name_fa": p.name.fa,
                "name_en": p.name.en,
                "climate_zone": p.climate_zone.value,
                "capital_settlement_id": p.capital_settlement_id,
                "settlement_count": len(p.settlement_ids),
                "area_km2": p.area_km2,
            }
        )
    return out


def list_cities(
    country_map: CountryMap,
    province_id: Optional[str] = None,
    climate_zone: Optional[ClimateZone] = None,
    lang: str = "fa",
) -> List[Dict[str, Any]]:
    """List cities and satellite towns with optional province or climate filter."""
    out: List[Dict[str, Any]] = []
    for s in country_map.settlements.values():
        if province_id and s.province_id != province_id:
            continue
        if climate_zone and s.climate_zone != climate_zone:
            continue
        out.append(
            {
                "settlement_id": s.settlement_id,
                "name": s.name.get(lang),
                "name_fa": s.name.fa,
                "name_en": s.name.en,
                "province_id": s.province_id,
                "settlement_type": s.settlement_type.value,
                "climate_zone": s.climate_zone.value,
                "population": s.population,
                "has_airport": s.has_airport,
                "has_port": s.has_port,
                "coords": s.coords.to_dict(),
            }
        )
    return out


def list_routes(
    country_map: CountryMap,
    mode: Optional[TransportMode] = None,
    line_code: Optional[str] = None,
    lang: str = "fa",
) -> List[Dict[str, Any]]:
    """List route segments filtered by transport mode or line code."""
    out: List[Dict[str, Any]] = []
    for seg in country_map.route_segments:
        if mode and mode not in seg.allowed_modes:
            continue
        if line_code and seg.line_code != line_code:
            continue
        out.append(
            {
                "segment_id": seg.segment_id,
                "name": seg.name.get(lang),
                "from_node": seg.from_node,
                "to_node": seg.to_node,
                "road_class": seg.road_class.value,
                "distance_km": seg.distance_km,
                "speed_limit_kmh": seg.speed_limit_kmh,
                "line_code": seg.line_code,
                "allowed_modes": [m.value for m in seg.allowed_modes],
            }
        )
    return out


def nearest_facilities(
    country_map: CountryMap,
    x_km: float,
    y_km: float,
    facility_type: Optional[FacilityType] = None,
    limit: int = 5,
    province_id: Optional[str] = None,
) -> List[Tuple[Facility, float]]:
    """Return up to ``limit`` nearest facilities and their distance in km."""
    origin = Coordinates(x_km=x_km, y_km=y_km)
    candidates: List[Tuple[Facility, float]] = []
    for fac in country_map.facilities.values():
        if facility_type and fac.facility_type != facility_type:
            continue
        if province_id and fac.province_id != province_id:
            continue
        dist = origin.distance_to(fac.coords)
        candidates.append((fac, dist))
    candidates.sort(key=lambda item: (item[1], item[0].facility_id))
    return candidates[: max(0, limit)]


def nearest_facility_from_node(
    country_map: CountryMap,
    node_id: str,
    facility_type: Optional[FacilityType] = None,
    limit: int = 5,
) -> List[Tuple[Facility, float]]:
    """Return nearest facilities relative to an existing map node."""
    node = country_map.get_node(node_id)
    return nearest_facilities(
        country_map,
        node.coords.x_km,
        node.coords.y_km,
        facility_type=facility_type,
        limit=limit,
    )


def search_by_name_or_address(
    country_map: CountryMap,
    query: str,
    lang: Optional[str] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    """Case-insensitive bilingual search across provinces, settlements, districts,
    neighborhoods, facilities, and Metrobus lines.
    """
    q = query.strip().lower()
    if not q:
        return []

    results: List[Dict[str, Any]] = []

    def matches(fa: str, en: str, extra: str = "") -> bool:
        if lang == "fa":
            return q in fa.lower() or q in extra.lower()
        if lang == "en":
            return q in en.lower() or q in extra.lower()
        return q in fa.lower() or q in en.lower() or q in extra.lower()

    for p in country_map.provinces.values():
        if matches(p.name.fa, p.name.en, p.province_id):
            results.append(
                {
                    "kind": "province",
                    "id": p.province_id,
                    "name_fa": p.name.fa,
                    "name_en": p.name.en,
                    "detail": p.climate_zone.value,
                }
            )
    for s in country_map.settlements.values():
        if matches(s.name.fa, s.name.en, s.settlement_id):
            results.append(
                {
                    "kind": "settlement",
                    "id": s.settlement_id,
                    "name_fa": s.name.fa,
                    "name_en": s.name.en,
                    "province_id": s.province_id,
                    "detail": s.settlement_type.value,
                }
            )
    for d in country_map.districts.values():
        if matches(d.name.fa, d.name.en, d.district_id):
            results.append(
                {
                    "kind": "district",
                    "id": d.district_id,
                    "name_fa": d.name.fa,
                    "name_en": d.name.en,
                    "settlement_id": d.settlement_id,
                }
            )
    for n in country_map.neighborhoods.values():
        if matches(n.name.fa, n.name.en, n.neighborhood_id):
            results.append(
                {
                    "kind": "neighborhood",
                    "id": n.neighborhood_id,
                    "name_fa": n.name.fa,
                    "name_en": n.name.en,
                    "district_id": n.district_id,
                }
            )
    for f in country_map.facilities.values():
        extra = " ".join([f.facility_id, f.address.fa, f.address.en, " ".join(f.line_codes)])
        if matches(f.name.fa, f.name.en, extra):
            results.append(
                {
                    "kind": "facility",
                    "id": f.facility_id,
                    "facility_type": f.facility_type.value,
                    "name_fa": f.name.fa,
                    "name_en": f.name.en,
                    "address_fa": f.address.fa,
                    "address_en": f.address.en,
                    "settlement_id": f.settlement_id,
                }
            )
    for mb in country_map.metrobus_lines.values():
        if matches(mb.name.fa, mb.name.en, mb.line_code):
            results.append(
                {
                    "kind": "metrobus_line",
                    "id": mb.line_code,
                    "name_fa": mb.name.fa,
                    "name_en": mb.name.en,
                    "station_ids": list(mb.station_ids),
                }
            )

    return results[: max(0, limit)]


def export_summary_dict(country_map: CountryMap) -> Dict[str, Any]:
    """Export a compact JSON-serializable summary of the entire country map."""
    facility_counts: Dict[str, int] = {}
    for f in country_map.facilities.values():
        key = f.facility_type.value
        facility_counts[key] = facility_counts.get(key, 0) + 1

    climate_counts: Dict[str, int] = {}
    for p in country_map.provinces.values():
        key = p.climate_zone.value
        climate_counts[key] = climate_counts.get(key, 0) + 1

    total_pop = sum(s.population for s in country_map.settlements.values())
    total_route_km = round(sum(seg.distance_km for seg in country_map.route_segments), 2)

    return {
        "schema_version": country_map.schema_version,
        "seed": country_map.seed,
        "country_name": country_map.country_name.to_dict(),
        "counts": {
            "provinces": len(country_map.provinces),
            "settlements": len(country_map.settlements),
            "districts": len(country_map.districts),
            "neighborhoods": len(country_map.neighborhoods),
            "facilities": len(country_map.facilities),
            "metrobus_lines": len(country_map.metrobus_lines),
            "route_segments": len(country_map.route_segments),
        },
        "total_population": total_pop,
        "total_route_km": total_route_km,
        "climate_zone_counts": climate_counts,
        "facility_type_counts": facility_counts,
        "metrobus_line_codes": sorted(country_map.metrobus_lines.keys()),
    }


def export_geojson_dict(country_map: CountryMap) -> Dict[str, Any]:
    """Export a GeoJSON-like ``FeatureCollection`` dictionary in km coordinates."""
    features: List[Dict[str, Any]] = []

    for s in country_map.settlements.values():
        features.append(
            {
                "type": "Feature",
                "id": s.settlement_id,
                "geometry": {
                    "type": "Point",
                    "coordinates": [round(s.coords.x_km, 2), round(s.coords.y_km, 2)],
                },
                "properties": {
                    "kind": "settlement",
                    "name_fa": s.name.fa,
                    "name_en": s.name.en,
                    "province_id": s.province_id,
                    "climate_zone": s.climate_zone.value,
                    "population": s.population,
                    "settlement_type": s.settlement_type.value,
                },
            }
        )

    for f in country_map.facilities.values():
        features.append(
            {
                "type": "Feature",
                "id": f.facility_id,
                "geometry": {
                    "type": "Point",
                    "coordinates": [round(f.coords.x_km, 2), round(f.coords.y_km, 2)],
                },
                "properties": {
                    "kind": "facility",
                    "facility_type": f.facility_type.value,
                    "name_fa": f.name.fa,
                    "name_en": f.name.en,
                    "province_id": f.province_id,
                    "settlement_id": f.settlement_id,
                    "line_codes": list(f.line_codes),
                },
            }
        )

    for seg in country_map.route_segments:
        u = country_map.get_node(seg.from_node)
        v = country_map.get_node(seg.to_node)
        features.append(
            {
                "type": "Feature",
                "id": seg.segment_id,
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [round(u.coords.x_km, 2), round(u.coords.y_km, 2)],
                        [round(v.coords.x_km, 2), round(v.coords.y_km, 2)],
                    ],
                },
                "properties": {
                    "kind": "route_segment",
                    "name_fa": seg.name.fa,
                    "name_en": seg.name.en,
                    "road_class": seg.road_class.value,
                    "distance_km": seg.distance_km,
                    "line_code": seg.line_code,
                    "allowed_modes": [m.value for m in seg.allowed_modes],
                },
            }
        )

    return {
        "type": "FeatureCollection",
        "name": country_map.country_name.en,
        "crs_note": "Planar kilometers (x_km, y_km)",
        "features": features,
    }
