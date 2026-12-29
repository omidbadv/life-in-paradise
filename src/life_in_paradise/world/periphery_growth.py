"""Generate non-overlapping expansion precincts for all 760 new periphery settlements."""
from __future__ import annotations

import math
from collections import Counter
from pathlib import Path
from typing import Any


class PeripheryGrowthDataError(ValueError):
    """Raised when a reserved growth precinct cannot be generated safely."""


CELL_AREA_KM2 = 0.05
CELL_SIZE_KM = math.sqrt(CELL_AREA_KM2)
OUTER_RADIUS_KM = 41.1
CITY_ENVELOPE = {
    "min_x": -21.483216,
    "max_x": 21.483216,
    "min_y": -22.5,
    "max_y": 22.5,
}
TILE_SHAPES = {
    "satellite_city": ((20, 14), (14, 20)),
    "township": ((11, 5), (5, 11)),
    "village": ((3, 2), (2, 3)),
}
RESERVE_AREA_KM2 = {
    "satellite_city": 14.0,
    "township": 2.7396,
    "village": 0.288,
}
LAND_USE_WEIGHTS = {
    "satellite_city": {
        "residential": 34, "commercial": 10, "civic": 8,
        "education_health": 10, "industry_employment": 12,
        "parks_recreation": 14, "transport_utilities": 12,
    },
    "township": {
        "residential": 40, "commercial": 9, "civic": 9,
        "education_health": 9, "local_employment": 8,
        "parks_agriculture": 15, "transport_utilities": 10,
    },
    "village": {
        "residential": 24, "local_commerce": 5, "civic": 5,
        "education_health": 5, "agriculture_or_orchard": 48,
        "green_natural": 8, "roads_utilities": 5,
    },
}
ROAD_PROFILE = {
    "satellite_city": {
        "width_m": 16, "lanes": 2, "speed_kmh": 40,
        "modes": ["road", "bus", "taxi", "emergency", "cycle", "walk"],
    },
    "township": {
        "width_m": 10, "lanes": 2, "speed_kmh": 30,
        "modes": ["road", "minibus", "taxi", "emergency", "cycle", "walk"],
    },
    "village": {
        "width_m": 6, "lanes": 1, "speed_kmh": 20,
        "modes": ["road", "taxi", "emergency", "cycle", "walk"],
    },
}
RESIDENTIAL_UNITS = {
    "satellite_city": (22, 38),
    "township": (7, 14),
    "village": (1, 4),
}
RESIDENTIAL_FLOORS = {
    "satellite_city": (8, 20),
    "township": (3, 7),
    "village": (1, 3),
}


def _sector_for_point(x: float, y: float, sectors: list[dict[str, Any]]) -> str | None:
    angle = (math.degrees(math.atan2(y, x)) + 360.0) % 360.0
    for sector in sectors:
        difference = abs(angle - float(sector["bearing_degrees"])) % 360.0
        difference = min(difference, 360.0 - difference)
        if difference <= 22.500001:
            return sector["id"]
    return None


def _cell_key(ix: int, iy: int) -> tuple[int, int]:
    return ix, iy


def _excluded_core_cells(
    settlements: list[dict[str, Any]], grid_size: int, center_start: float,
) -> set[tuple[int, int]]:
    """Conservatively buffer every detailed core by half a grid-cell diagonal."""
    excluded: set[tuple[int, int]] = set()
    half_diagonal = CELL_SIZE_KM / math.sqrt(2.0)
    for settlement in settlements:
        center = settlement["preserved_centroid_km"]
        cx, cy = float(center["x"]), float(center["y"])
        theta = math.radians(float(settlement["frame_rotation_degrees"]))
        ux, uy = math.cos(theta), math.sin(theta)
        dims = settlement["core_dimensions_km"]
        radial_half = float(dims["radial"]) / 2.0 + half_diagonal
        tangent_half = float(dims["tangential"]) / 2.0 + half_diagonal
        extent_x = abs(ux) * radial_half + abs(uy) * tangent_half
        extent_y = abs(uy) * radial_half + abs(ux) * tangent_half
        ix0 = max(0, math.ceil((cx - extent_x - center_start) / CELL_SIZE_KM))
        ix1 = min(grid_size - 1, math.floor((cx + extent_x - center_start) / CELL_SIZE_KM))
        iy0 = max(0, math.ceil((cy - extent_y - center_start) / CELL_SIZE_KM))
        iy1 = min(grid_size - 1, math.floor((cy + extent_y - center_start) / CELL_SIZE_KM))
        for ix in range(ix0, ix1 + 1):
            x = center_start + ix * CELL_SIZE_KM
            for iy in range(iy0, iy1 + 1):
                y = center_start + iy * CELL_SIZE_KM
                dx, dy = x - cx, y - cy
                radial = dx * ux + dy * uy
                tangential = -dx * uy + dy * ux
                if abs(radial) <= radial_half and abs(tangential) <= tangent_half:
                    excluded.add((ix, iy))
    return excluded


def _candidate_cells(
    geometry: dict[str, Any], periphery: dict[str, Any],
) -> tuple[dict[str, list[dict[str, Any]]], dict[tuple[int, int], str]]:
    radius = float(periphery["regional_scale"]["approximate_metropolitan_radius_km"])
    if abs(radius - OUTER_RADIUS_KM) > 1e-6:
        raise PeripheryGrowthDataError("The approved metropolitan radius changed; growth grid policy needs review")
    grid_size = math.floor((2.0 * radius) / CELL_SIZE_KM)
    center_start = -radius + CELL_SIZE_KM / 2.0
    excluded = _excluded_core_cells(geometry["settlements"], grid_size, center_start)
    by_sector: dict[str, list[dict[str, Any]]] = {
        row["id"]: [] for row in periphery["sectors"]
    }
    physical_sector: dict[tuple[int, int], str] = {}
    box = periphery["spatial_policy"]["main_city_exclusion_envelope_km"]
    h = CELL_SIZE_KM / 2.0
    for ix in range(grid_size):
        x = center_start + ix * CELL_SIZE_KM
        for iy in range(grid_size):
            key = (ix, iy)
            if key in excluded:
                continue
            y = center_start + iy * CELL_SIZE_KM
            corners = (
                (x - h, y - h), (x + h, y - h),
                (x + h, y + h), (x - h, y + h),
            )
            if any(math.hypot(px, py) > radius + 1e-9 for px, py in corners):
                continue
            if not (
                x + h <= float(box["min_x"])
                or x - h >= float(box["max_x"])
                or y + h <= float(box["min_y"])
                or y - h >= float(box["max_y"])
            ):
                continue
            sector_id = _sector_for_point(x, y, periphery["sectors"])
            if sector_id is None:
                continue
            cell = {"ix": ix, "iy": iy, "x": x, "y": y}
            by_sector[sector_id].append(cell)
            physical_sector[key] = sector_id
    if sum(map(len, by_sector.values())) < 25900:
        raise PeripheryGrowthDataError("Not enough non-overlapping growth-grid cells inside the approved region")
    return by_sector, physical_sector


def _find_tile(
    cells: list[dict[str, Any]],
    available: set[tuple[int, int]],
    settlement: dict[str, Any],
    shape_options: tuple[tuple[int, int], ...],
) -> tuple[int, int, int, int] | None:
    """Find the nearest fully available rectangular grid tile."""
    if not cells or not available:
        return None
    cx = float(settlement["preserved_centroid_km"]["x"])
    cy = float(settlement["preserved_centroid_km"]["y"])
    for width, height in shape_options:
        ordered = sorted(
            cells,
            key=lambda cell: (
                (cell["x"] + (width - 1) * CELL_SIZE_KM / 2.0 - cx) ** 2
                + (cell["y"] + (height - 1) * CELL_SIZE_KM / 2.0 - cy) ** 2,
                cell["ix"], cell["iy"],
            ),
        )
        for cell in ordered:
            ix, iy = cell["ix"], cell["iy"]
            if all(
                (ix + dx, iy + dy) in available
                for dx in range(width) for dy in range(height)
            ):
                return ix, iy, width, height
    return None


def _land_use(tier: str, settlement_id: str, row: int, column: int) -> str:
    seed = sum(settlement_id.encode("utf-8"))
    bucket = (seed * 17 + row * 37 + column * 53 + row * column * 11) % 100
    total = 0
    for category, weight in LAND_USE_WEIGHTS[tier].items():
        total += weight
        if bucket < total:
            return category
    return next(reversed(LAND_USE_WEIGHTS[tier]))


def _polygon(points: list[list[float]]) -> list[list[float]]:
    return [[round(x, 7), round(y, 7)] for x, y in points]


def _area_km2(polygon: list[list[float]]) -> float:
    return abs(sum(
        polygon[i][0] * polygon[(i + 1) % len(polygon)][1]
        - polygon[(i + 1) % len(polygon)][0] * polygon[i][1]
        for i in range(len(polygon))
    )) / 2.0


def _building_use(land_use: str) -> str:
    return {
        "residential": "residential",
        "commercial": "commercial_or_mixed_use",
        "local_commerce": "local_commerce",
        "civic": "civic",
        "education_health": "education_health",
        "industry_employment": "industry_employment",
        "local_employment": "local_employment",
        "parks_recreation": "recreation_service",
        "parks_agriculture": "parks_or_agriculture",
        "transport_utilities": "transport_utility",
        "roads_utilities": "road_utility",
        "agriculture_or_orchard": "agriculture_or_orchard",
        "green_natural": "green_natural_service",
    }.get(land_use, land_use)


def load_paradise_periphery_growth_reserves(
    repository_root: str | Path,
    detailed_geometry: dict[str, Any],
    integrated_nodes: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Generate street grids, parcels and buildings in every approved growth reserve.

    The 760 settlement anchors and all existing detailed cores remain untouched.
    Growth precincts are packed as disjoint grid tiles outside the existing cores.
    They are planning geometry for the game world, not surveyed boundaries.
    """
    root = Path(repository_root).expanduser().resolve()
    import json

    source = root / "data/world/cities/paradise_metropolitan_periphery.json"
    try:
        periphery = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PeripheryGrowthDataError(f"Unable to read approved periphery plan: {source}") from exc

    settlements = [
        row for row in detailed_geometry["settlements"]
        if row["settlement_tier"] in TILE_SHAPES
    ]
    if len(settlements) != 760 or len({row["settlement_id"] for row in settlements}) != 760:
        raise PeripheryGrowthDataError("Expected 760 unique growth-reserve parent settlements")
    cells_by_sector, physical_sector = _candidate_cells(detailed_geometry, periphery)
    all_cells = [cell for rows in cells_by_sector.values() for cell in rows]
    available_by_sector = {
        sector_id: {(row["ix"], row["iy"]) for row in rows}
        for sector_id, rows in cells_by_sector.items()
    }
    available_all = set(physical_sector)
    settlements.sort(key=lambda row: (
        {"satellite_city": 0, "township": 1, "village": 2}[row["settlement_tier"]],
        row["settlement_id"],
    ))

    placements: dict[str, dict[str, Any]] = {}
    for settlement in settlements:
        sid, tier = settlement["settlement_id"], settlement["settlement_tier"]
        sector_id = settlement["sector_id"]
        placement = _find_tile(
            cells_by_sector.get(sector_id, []),
            available_by_sector.get(sector_id, set()),
            settlement,
            TILE_SHAPES[tier],
        )
        if placement is None:
            placement = _find_tile(all_cells, available_all, settlement, TILE_SHAPES[tier])
        if placement is None:
            raise PeripheryGrowthDataError(f"No non-overlapping growth precinct can be placed for {sid}")
        ix, iy, width, height = placement
        area_cells = {(ix + dx, iy + dy) for dx in range(width) for dy in range(height)}
        if not area_cells <= available_all:
            raise PeripheryGrowthDataError(f"Growth precinct cell collision for {sid}")
        available_all.difference_update(area_cells)
        for cell_key in area_cells:
            available_by_sector[physical_sector[cell_key]].discard(cell_key)
        center_x = -OUTER_RADIUS_KM + CELL_SIZE_KM / 2.0 + ix * CELL_SIZE_KM
        center_y = -OUTER_RADIUS_KM + CELL_SIZE_KM / 2.0 + iy * CELL_SIZE_KM
        distance = math.hypot(
            center_x + (width - 1) * CELL_SIZE_KM / 2.0 - float(settlement["preserved_centroid_km"]["x"]),
            center_y + (height - 1) * CELL_SIZE_KM / 2.0 - float(settlement["preserved_centroid_km"]["y"]),
        )
        placements[sid] = {
            "ix": ix, "iy": iy, "width": width, "height": height,
            "distance_from_anchor_km": round(distance, 4),
            "parent_sector_id": sector_id,
            "physical_sector_ids": sorted({physical_sector[key] for key in area_cells}),
        }

    nodes: dict[str, dict[str, Any]] = {}
    roads: dict[str, dict[str, Any]] = {}
    access_connectors: list[dict[str, Any]] = []
    blocks: list[dict[str, Any]] = []
    parcels: list[dict[str, Any]] = []
    buildings: list[dict[str, Any]] = []
    zones: list[dict[str, Any]] = []
    area_by_tier: Counter[str] = Counter()
    capacity_by_tier: Counter[str] = Counter()
    capacity_by_settlement: dict[str, int] = {}
    parcels_by_tier: Counter[str] = Counter()
    buildings_by_tier: Counter[str] = Counter()
    profile_names = {
        "satellite_city": "شهری", "township": "شهرکی", "village": "روستایی",
    }

    for settlement in settlements:
        sid = settlement["settlement_id"]
        tier = settlement["settlement_tier"]
        placement = placements[sid]
        local_neighborhoods = settlement.get("local_neighborhoods", [])
        ix, iy = int(placement["ix"]), int(placement["iy"])
        width, height = int(placement["width"]), int(placement["height"])
        target_area = RESERVE_AREA_KM2[tier]
        full_area = width * height * CELL_AREA_KM2
        last_row_height = CELL_SIZE_KM - max(
            0.0, (full_area - target_area) / (width * CELL_SIZE_KM)
        )
        if last_row_height <= 0 or last_row_height > CELL_SIZE_KM + 1e-9:
            raise PeripheryGrowthDataError(f"Invalid reserve-area adjustment for {sid}")
        x_bounds = [
            -OUTER_RADIUS_KM + (ix + col) * CELL_SIZE_KM
            for col in range(width + 1)
        ]
        y_bounds = [
            -OUTER_RADIUS_KM + (iy + row) * CELL_SIZE_KM
            for row in range(height)
        ]
        y_bounds.append(y_bounds[-1] + last_row_height)
        node_by_grid: dict[tuple[int, int], str] = {}
        node_xy: dict[str, tuple[float, float]] = {}
        for row in range(height + 1):
            for col in range(width + 1):
                x, y = x_bounds[col], y_bounds[row]
                node_id = f"growth_junction_{sid}_{row:02d}_{col:02d}"
                node_by_grid[(row, col)] = node_id
                node_xy[node_id] = (x, y)
                nodes[node_id] = {
                    "id": node_id,
                    "name": f"تقاطع توسعهٔ {settlement['name']}؛ {row + 1}-{col + 1}",
                    "name_en": f"{settlement.get('en', settlement['name'])} Growth Junction {row + 1}-{col + 1}",
                    "node_type": "growth_reserve_street_intersection",
                    "settlement_id": sid,
                    "settlement_tier": tier,
                    "growth_precinct_id": f"growth_precinct_{sid}",
                    "x": round(x, 7), "y": round(y, 7),
                    "accessible_crossing": True,
                    "tactile_wayfinding": True,
                    "audible_crossing_signal": True,
                }

        profile = ROAD_PROFILE[tier]
        horizontal: dict[tuple[int, int], str] = {}
        vertical: dict[tuple[int, int], str] = {}
        for row in range(height + 1):
            for col in range(width):
                first = node_by_grid[(row, col)]
                second = node_by_grid[(row, col + 1)]
                edge_id = f"growth_road_{sid}_h{row:02d}_{col:02d}"
                street_id = f"growth_street_{sid}_boulevard_{row + 1:02d}"
                name = f"بلوار توسعهٔ {settlement['name']} {row + 1}"
                name_en = f"{settlement.get('en', settlement['name'])} Growth Boulevard {row + 1}"
                x1, y1 = node_xy[first]
                x2, y2 = node_xy[second]
                roads[edge_id] = {
                    "id": edge_id, "from": first, "to": second,
                    "street_id": street_id, "name": name, "name_en": name_en,
                    "length_km": round(math.hypot(x2 - x1, y2 - y1), 7),
                    "geometry": [[round(x1, 7), round(y1, 7)], [round(x2, 7), round(y2, 7)]],
                    "allowed_modes": list(profile["modes"]), "one_way": False,
                    "road_class": f"{tier}_growth_collector",
                    "right_of_way_width_m": profile["width_m"],
                    "lanes": profile["lanes"], "speed_limit_kmh": profile["speed_kmh"],
                    "settlement_id": sid, "growth_precinct_id": f"growth_precinct_{sid}",
                    "geometry_status": "generated_game_world_growth_reserve_street",
                }
                horizontal[(row, col)] = edge_id
        for col in range(width + 1):
            for row in range(height):
                first = node_by_grid[(row, col)]
                second = node_by_grid[(row + 1, col)]
                edge_id = f"growth_road_{sid}_v{row:02d}_{col:02d}"
                street_id = f"growth_street_{sid}_avenue_{col + 1:02d}"
                name = f"خیابان توسعهٔ {settlement['name']} {col + 1}"
                name_en = f"{settlement.get('en', settlement['name'])} Growth Street {col + 1}"
                x1, y1 = node_xy[first]
                x2, y2 = node_xy[second]
                roads[edge_id] = {
                    "id": edge_id, "from": first, "to": second,
                    "street_id": street_id, "name": name, "name_en": name_en,
                    "length_km": round(math.hypot(x2 - x1, y2 - y1), 7),
                    "geometry": [[round(x1, 7), round(y1, 7)], [round(x2, 7), round(y2, 7)]],
                    "allowed_modes": list(profile["modes"]), "one_way": False,
                    "road_class": f"{tier}_growth_local",
                    "right_of_way_width_m": max(5.0, profile["width_m"] * 0.7),
                    "lanes": 1, "speed_limit_kmh": max(15, profile["speed_kmh"] - 10),
                    "settlement_id": sid, "growth_precinct_id": f"growth_precinct_{sid}",
                    "geometry_status": "generated_game_world_growth_reserve_street",
                }
                vertical[(row, col)] = edge_id

        block_index = 0
        settlement_capacity = 0
        for row in range(height):
            y0, y1 = y_bounds[row], y_bounds[row + 1]
            for col in range(width):
                block_index += 1
                x0, x1 = x_bounds[col], x_bounds[col + 1]
                corners = [
                    [x0, y0], [x1, y0], [x1, y1], [x0, y1],
                ]
                block_id = f"growth_block_{sid}_{row:02d}_{col:02d}"
                land_use = _land_use(tier, sid, row, col)
                neighborhood = local_neighborhoods[(row * width + col) % len(local_neighborhoods)] if local_neighborhoods else None
                frontage_ids = {
                    "bottom": horizontal[(row, col)],
                    "top": horizontal[(row + 1, col)],
                    "left": vertical[(row, col)],
                    "right": vertical[(row, col + 1)],
                }
                block_area = _area_km2(corners)
                blocks.append({
                    "id": block_id, "settlement_id": sid,
                    "settlement_tier": tier, "growth_precinct_id": f"growth_precinct_{sid}",
                    "polygon": _polygon(corners), "area_km2": round(block_area, 8),
                    "land_use": land_use, "frontages": frontage_ids,
                    "neighborhood_id": neighborhood["id"] if neighborhood else None,
                    "neighborhood_name": neighborhood["name"] if neighborhood else None,
                    "geometry_status": "generated_growth_reserve_block",
                })
                for subrow in range(2):
                    for subcol in range(2):
                        parcel_index = subrow * 2 + subcol
                        px0 = x0 + (x1 - x0) * subcol / 2.0 + 0.002
                        px1 = x0 + (x1 - x0) * (subcol + 1) / 2.0 - 0.002
                        py0 = y0 + (y1 - y0) * subrow / 2.0 + 0.002
                        py1 = y0 + (y1 - y0) * (subrow + 1) / 2.0 - 0.002
                        lot = [[px0, py0], [px1, py0], [px1, py1], [px0, py1]]
                        frontage_id = frontage_ids["bottom" if subrow == 0 else "top"]
                        road = roads[frontage_id]
                        house_number = block_index * 10 + parcel_index + 1
                        parcel_id = f"growth_parcel_{sid}_{row:02d}_{col:02d}_{subrow}_{subcol}"
                        center_x, center_y = (px0 + px1) / 2.0, (py0 + py1) / 2.0
                        parcel = {
                            "id": parcel_id, "settlement_id": sid,
                            "settlement_tier": tier, "growth_precinct_id": f"growth_precinct_{sid}",
                            "block_id": block_id, "polygon": _polygon(lot),
                            "centroid": {"x": round(center_x, 7), "y": round(center_y, 7)},
                            "area_m2": round(_area_km2(lot) * 1_000_000, 2),
                            "land_use": land_use, "frontage_road_id": frontage_id,
                            "address": {
                                "street_id": road["street_id"], "street_name": road["name"],
                                "street_name_en": road["name_en"], "house_number": house_number,
                                "parity": "odd" if house_number % 2 else "even",
                                "block_id": block_id,
                                "local_neighborhood_id": neighborhood["id"] if neighborhood else None,
                                "local_neighborhood_name": neighborhood["name"] if neighborhood else None,
                            },
                            "geometry_status": "generated_growth_reserve_game_parcel",
                        }
                        parcels.append(parcel)
                        building_id = f"growth_building_{sid}_{row:02d}_{col:02d}_{subrow}_{subcol}"
                        residential = land_use == "residential"
                        seed = sum((sid + str(row) + str(col) + str(parcel_index)).encode("utf-8"))
                        floor_low, floor_high = RESIDENTIAL_FLOORS[tier]
                        floors = floor_low + seed % (floor_high - floor_low + 1)
                        unit_low, unit_high = RESIDENTIAL_UNITS[tier]
                        units = unit_low + (seed * 7) % (unit_high - unit_low + 1) if residential else 0
                        settlement_capacity += units * 3
                        footprint_ratio = 0.32 if residential else 0.24
                        half_x = (px1 - px0) * footprint_ratio / 2.0
                        half_y = (py1 - py0) * footprint_ratio / 2.0
                        footprint = [
                            [center_x - half_x, center_y - half_y],
                            [center_x + half_x, center_y - half_y],
                            [center_x + half_x, center_y + half_y],
                            [center_x - half_x, center_y + half_y],
                        ]
                        buildings.append({
                            "id": building_id,
                            "name": f"ساختمان توسعهٔ {settlement['name']} {_fa_number(block_index)}-{parcel_index + 1}",
                            "name_en": f"{settlement.get('en', settlement['name'])} Growth Building {block_index}-{parcel_index + 1}",
                            "settlement_id": sid, "settlement_tier": tier,
                            "growth_precinct_id": f"growth_precinct_{sid}",
                            "block_id": block_id, "parcel_id": parcel_id,
                            "local_neighborhood_id": neighborhood["id"] if neighborhood else None,
                            "local_neighborhood_name": neighborhood["name"] if neighborhood else None,
                            "facility_id": None, "building_group": "residential" if residential else "employment_or_service",
                            "building_use": _building_use(land_use),
                            "structure_type": "growth_reserve_building",
                            "centroid": {"x": round(center_x, 7), "y": round(center_y, 7)},
                            "footprint_polygon": _polygon(footprint),
                            "footprint_area_m2": round(_area_km2(footprint) * 1_000_000, 2),
                            "storeys": floors, "height_m": round(floors * 3.2, 1),
                            "gross_floor_area_m2": round(_area_km2(footprint) * 1_000_000 * floors, 2),
                            "residential_units": units,
                            "estimated_resident_capacity": units * 3,
                            "frontage_road_id": frontage_id,
                            "street_address": parcel["address"],
                            "accessibility": {
                                "step_free_common_entry": True,
                                "accessible_common_path": True,
                                "address_screen_reader_compatible": True,
                            },
                            "geometry_status": "generated_growth_reserve_game_building",
                        })
        capacity_by_settlement[sid] = settlement_capacity
        capacity_by_tier[tier] += settlement_capacity
        area_by_tier[tier] += target_area
        parcels_by_tier[tier] += width * height * 4
        buildings_by_tier[tier] += width * height * 4

        gateway_node_id = settlement.get("gateway_node_id")
        if gateway_node_id not in integrated_nodes:
            raise PeripheryGrowthDataError(f"Original gateway node does not resolve for {sid}")
        corner_ids = [
            node_by_grid[(0, 0)],
            node_by_grid[(0, width)],
            node_by_grid[(height, 0)],
            node_by_grid[(height, width)],
        ]
        gateway = integrated_nodes[gateway_node_id]
        access_node_id = min(
            corner_ids,
            key=lambda node_id: (
                (float(nodes[node_id]["x"]) - float(gateway["x"])) ** 2
                + (float(nodes[node_id]["y"]) - float(gateway["y"])) ** 2
            ),
        )
        access_point = nodes[access_node_id]
        access_length = math.hypot(
            float(access_point["x"]) - float(gateway["x"]),
            float(access_point["y"]) - float(gateway["y"]),
        )
        access_id = f"growth_access_{sid}"
        access_connectors.append({
            "id": access_id, "from": gateway_node_id, "to": access_node_id,
            "name": f"محور اتصال توسعهٔ {settlement['name']}",
            "name_en": f"{settlement.get('en', settlement['name'])} Growth Access Link",
            "length_km": round(access_length, 6),
            "geometry": [
                [float(gateway["x"]), float(gateway["y"])],
                [float(access_point["x"]), float(access_point["y"])],
            ],
            "allowed_modes": ["road", "taxi", "emergency", "walk", "cycle"],
            "one_way": False, "road_class": "planned_growth_access_connector",
            "lanes": 2, "speed_limit_kmh": 40,
            "settlement_id": sid, "growth_precinct_id": f"growth_precinct_{sid}",
            "geometry_status": "schematic_growth_precinct_access_not_engineered_alignment",
        })
        zone_id = f"growth_precinct_{sid}"
        zone_polygon = [
            [x_bounds[0], y_bounds[0]], [x_bounds[-1], y_bounds[0]],
            [x_bounds[-1], y_bounds[-1]], [x_bounds[0], y_bounds[-1]],
        ]
        zones.append({
            "id": zone_id, "settlement_id": sid,
            "settlement_name": settlement["name"],
            "settlement_tier": tier, "parent_sector_id": settlement["sector_id"],
            "physical_sector_ids": placement["physical_sector_ids"],
            "polygon": _polygon(zone_polygon),
            "area_km2": round(_area_km2(zone_polygon), 6),
            "approved_reserved_growth_area_km2": target_area,
            "distance_from_original_anchor_km": placement["distance_from_anchor_km"],
            "grid_origin": {"ix": ix, "iy": iy},
            "grid_shape": {"columns": width, "rows": height},
            "block_count": width * height,
            "parcel_count": width * height * 4,
            "building_count": width * height * 4,
            "population_capacity": settlement_capacity,
            "neighborhood_ids": [row["id"] for row in local_neighborhoods],
            "gateway_node_id": gateway_node_id,
            "growth_access_node_id": access_node_id,
            "access_connector_id": access_id,
            "geometry_status": "non_overlapping_growth_precinct_grid",
        })

    expected = {
        "blocks": 25900,
        "parcels": 103600,
        "buildings": 103600,
        "zones": 760,
        "connectors": 760,
        "roads": 58440,
    }
    actual = {
        "blocks": len(blocks), "parcels": len(parcels),
        "buildings": len(buildings), "zones": len(zones),
        "connectors": len(access_connectors), "roads": len(roads),
    }
    if actual != expected:
        raise PeripheryGrowthDataError(f"Growth geometry inventory mismatch: {actual!r}")
    if abs(sum(area_by_tier.values()) - 1286.76) > 1e-6:
        raise PeripheryGrowthDataError("Reserved growth area does not balance to 1,286.76 km2")
    return {
        "status": "generated_streets_parcels_buildings_and_capacity_for_all_growth_reserves",
        "zones": zones, "junctions": list(nodes.values()),
        "road_segments": list(roads.values()), "access_connectors": access_connectors,
        "blocks": blocks, "parcels": parcels, "buildings": buildings,
        "summary": {
            "growth_zone_count": len(zones),
            "growth_block_count": len(blocks),
            "growth_road_segment_count": len(roads),
            "growth_access_connector_count": len(access_connectors),
            "growth_junction_count": len(nodes),
            "growth_parcel_count": len(parcels),
            "growth_building_count": len(buildings),
            "reserved_growth_area_km2_by_tier": dict(area_by_tier),
            "residential_population_capacity_by_tier": dict(capacity_by_tier),
            "total_additional_residential_population_capacity": sum(capacity_by_tier.values()),
            "all_growth_precincts_non_overlapping": True,
            "all_growth_precincts_connected_to_existing_settlement_graph": True,
            "all_growth_addresses_unique_within_settlement": True,
            "all_existing_settlement_ids_names_centroids_and_parentage_preserved": True,
            "all_existing_core_streets_and_buildings_preserved": True,
        },
        "geometry_boundary": {
            "reserve_scope": "approved_growth_land_only",
            "geometry_status": "fictional_game_world_planning_geometry_not_legal_cadastre_or_construction_design",
            "precinct_placement": "deterministic_non_overlapping_tiles_inside_the_5300_km2_metropolitan_envelope",
            "access_links": "schematic_growth_access_links_to_original_settlement_gateways",
        },
    }


def _fa_number(value: int) -> str:
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))
