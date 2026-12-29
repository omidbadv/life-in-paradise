"""Deterministic nationwide utility & telecom topology for all 500 provinces + 500 states."""

from __future__ import annotations

import random
from typing import List, Optional, Tuple

from nation_registry import (
    REGION_COUNT_PROVINCES,
    REGION_COUNT_STATES,
    TOTAL_REGIONS,
    RegionRecord,
    build_nation_registry,
)

from .models import (
    DistributionLink,
    DistrictState,
    FacilityType,
    MaintenanceCrew,
    UtilityFacility,
    UtilityType,
)

_PLANT_BY_CLIMATE = {
    "temperate": FacilityType.POWER_NUCLEAR,
    "humid_coastal": FacilityType.POWER_HYDRO,
    "alpine_snow": FacilityType.POWER_WIND,
    "arid_desert": FacilityType.POWER_SOLAR,
    "semi_arid": FacilityType.POWER_GAS,
}

_CREW_LABELS = (
    (UtilityType.POWER, "برق", "Power"),
    (UtilityType.WATER, "آب", "Water"),
    (UtilityType.GAS, "گاز", "Gas"),
    (UtilityType.TELECOM, "مخابرات", "Telecom"),
)


def build_default_topology(
    seed: int = 42,
    regions: Optional[List[RegionRecord]] = None,
) -> Tuple[List[DistrictState], List[UtilityFacility], List[DistributionLink], List[MaintenanceCrew]]:
    """Build deterministic nationwide topology across all 500 provinces + 500 states (1,000 regions)."""
    rng = random.Random(seed)
    reg_list = regions if regions is not None else build_nation_registry(seed=seed)

    districts: List[DistrictState] = []
    facilities: List[UtilityFacility] = []
    links: List[DistributionLink] = []
    crews: List[MaintenanceCrew] = []

    d_app = districts.append
    f_app = facilities.append
    l_app = links.append
    c_app = crews.append

    for reg in reg_list:
        rid = reg.region_id
        cid = reg.capital_id
        did = f"dist_{rid}"
        c_fa = reg.capital_name_fa
        c_en = reg.capital_name_en
        pop = reg.population
        plant_type = _PLANT_BY_CLIMATE.get(reg.climate_zone, FacilityType.POWER_GAS)
        plant_cap = round(max(45.0, pop * 0.00145), 2)
        water_cap = round(max(80.0, pop * 0.0032), 2)
        gas_cap = round(max(70.0, pop * 0.0028), 2)

        d_app(
            DistrictState(
                province_id=rid,
                province_name_fa=reg.name_fa,
                province_name_en=reg.name_en,
                city_id=cid,
                city_name_fa=c_fa,
                city_name_en=c_en,
                district_id=did,
                climate_zone=reg.climate_zone,
                population=pop,
                region_kind=reg.region_kind,
                corridor_id=reg.corridor_id,
                power_demand_mw=round(pop * 0.00055, 2),
                power_supply_mw=plant_cap,
                water_demand_m3h=round(pop * 0.0018, 2),
                gas_demand_m3h=round(pop * 0.0012, 2),
            )
        )

        # Electricity: primary plant + backup generator + transmission line
        pwr_id = f"pwr_plant_{rid}"
        f_app(
            UtilityFacility(
                facility_id=pwr_id,
                name_fa=f"نیروگاه {c_fa}",
                name_en=f"{c_en} Power Plant",
                utility=UtilityType.POWER,
                facility_type=plant_type,
                province_id=rid,
                city_id=cid,
                district_id=did,
                capacity=plant_cap,
                current_output=round(plant_cap * 0.70, 2),
            )
        )
        f_app(
            UtilityFacility(
                facility_id=f"gen_{rid}",
                name_fa=f"ژنراتور اضطراری {c_fa}",
                name_en=f"{c_en} Backup Generator",
                utility=UtilityType.POWER,
                facility_type=FacilityType.BACKUP_GENERATOR,
                province_id=rid,
                city_id=cid,
                district_id=did,
                capacity=round(plant_cap * 0.35, 2),
                current_output=0.0,
            )
        )
        l_app(
            DistributionLink(
                link_id=f"line_pwr_{rid}",
                utility=UtilityType.POWER,
                link_kind="transmission_line",
                source_id=pwr_id,
                province_id=rid,
                city_id=cid,
                district_id=did,
                capacity=plant_cap,
            )
        )

        # Water: reservoir/pumping station + distribution pipe
        wtr_id = f"wtr_pump_{rid}"
        f_app(
            UtilityFacility(
                facility_id=wtr_id,
                name_fa=f"سد و پمپاژ آب {c_fa}",
                name_en=f"{c_en} Water Reservoir & Pumping Station",
                utility=UtilityType.WATER,
                facility_type=FacilityType.PUMPING_STATION,
                province_id=rid,
                city_id=cid,
                district_id=did,
                capacity=water_cap,
                current_output=round(water_cap * 0.65, 2),
                quality_index=round(rng.uniform(91.0, 99.0), 1),
            )
        )
        l_app(
            DistributionLink(
                link_id=f"pipe_wtr_{rid}",
                utility=UtilityType.WATER,
                link_kind="water_pipe",
                source_id=wtr_id,
                province_id=rid,
                city_id=cid,
                district_id=did,
                capacity=water_cap,
            )
        )

        # Gas: storage/pressure station + pipeline
        gas_id = f"gas_prs_{rid}"
        f_app(
            UtilityFacility(
                facility_id=gas_id,
                name_fa=f"ایستگاه و مخزن گاز {c_fa}",
                name_en=f"{c_en} Gas Storage & Pressure Station",
                utility=UtilityType.GAS,
                facility_type=FacilityType.GAS_PRESSURE_STATION,
                province_id=rid,
                city_id=cid,
                district_id=did,
                capacity=gas_cap,
                current_output=round(gas_cap * 0.50, 2),
            )
        )
        l_app(
            DistributionLink(
                link_id=f"pipe_gas_{rid}",
                utility=UtilityType.GAS,
                link_kind="gas_pipeline",
                source_id=gas_id,
                province_id=rid,
                city_id=cid,
                district_id=did,
                capacity=gas_cap,
            )
        )

        # Telecom: cell tower / exchange node + fiber backhaul
        tel_id = f"cell_{rid}"
        f_app(
            UtilityFacility(
                facility_id=tel_id,
                name_fa=f"دکل و مرکز مخابرات {c_fa}",
                name_en=f"{c_en} Telecom Exchange & Cell Tower",
                utility=UtilityType.TELECOM,
                facility_type=FacilityType.CELL_TOWER,
                province_id=rid,
                city_id=cid,
                district_id=did,
                capacity=1000.0,
                current_output=380.0,
                quality_index=round(rng.uniform(86.0, 98.0), 1),
            )
        )
        l_app(
            DistributionLink(
                link_id=f"backhaul_tel_{rid}",
                utility=UtilityType.TELECOM,
                link_kind="fiber_backhaul",
                source_id=tel_id,
                province_id=rid,
                city_id=cid,
                district_id=did,
                capacity=1200.0,
            )
        )

        # One local crew per utility per region
        for util, label_fa, label_en in _CREW_LABELS:
            c_app(
                MaintenanceCrew(
                    crew_id=f"crew_{util.value}_{rid}",
                    name_fa=f"تیم امداد {label_fa} {c_fa}",
                    name_en=f"{c_en} {label_en} Crew",
                    specialty=util,
                    province_id=rid,
                )
            )

    return districts, facilities, links, crews


__all__ = [
    "REGION_COUNT_PROVINCES",
    "REGION_COUNT_STATES",
    "TOTAL_REGIONS",
    "build_default_topology",
]
