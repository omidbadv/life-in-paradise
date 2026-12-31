"""Section F: Economy & Jobs Integration Bridge.

Connects all 11 required cross-system urban links:
1. construction -> hiring
2. materials -> goods market
3. projects -> banking
4. ownership -> asset ledger
5. rentals -> cashflow
6. construction -> labor market
7. renewal -> property value
8. hotels -> tourism
9. malls -> retail shops
10. buildings -> utility grids
11. complexes -> population & transit
Plus generates the city urban economic report.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .adapters import UrbanPlatformAdapters
from .persistence import SCHEMA_VERSION, quantize_money, to_decimal


@dataclass
class EcosystemBridge:
    """Propagates real economic & employment effects across Packages 01–05."""

    hired_jobs_count: int = 0
    labor_market_demand_index: Decimal = Decimal("1.00")
    goods_market_volume: Decimal = Decimal("0.00")
    banking_project_credit: Decimal = Decimal("0.00")
    asset_ledger_entries: int = 0
    rental_cashflow_total: Decimal = Decimal("0.00")
    tourism_visitors: int = 0
    retail_shops_opened: int = 0
    utility_power_kw: Decimal = Decimal("0.00")
    utility_water_m3: Decimal = Decimal("0.00")
    population_added: int = 0
    transit_riders_added: int = 0
    event_log: List[str] = field(default_factory=list)
    _log_cap: int = 250

    def _record(self, event: str) -> None:
        self.event_log.append(event)
        if len(self.event_log) > self._log_cap:
            self.event_log = self.event_log[-self._log_cap:]

    def link_construction_to_hiring(self, project_id: str, workers: int) -> None:
        self.hired_jobs_count += int(workers)
        self.labor_market_demand_index = to_decimal(
            self.labor_market_demand_index + to_decimal(workers) * Decimal("0.01"), "0.01"
        )
        self._record(f"construction_hiring:{project_id}:{workers}")

    def link_materials_to_goods_market(self, spend: Decimal) -> None:
        self.goods_market_volume = quantize_money(self.goods_market_volume + quantize_money(spend))
        self._record(f"materials_market:{quantize_money(spend)}")

    def link_project_to_banking(self, project_id: str, financing_amount: Decimal) -> None:
        amt = quantize_money(financing_amount)
        self.banking_project_credit = quantize_money(self.banking_project_credit + amt)
        self._record(f"project_banking:{project_id}:{amt}")

    def link_ownership_to_asset_ledger(self, asset_id: str) -> None:
        self.asset_ledger_entries += 1
        self._record(f"ownership_ledger:{asset_id}")

    def link_rental_to_cashflow(self, monthly_rent: Decimal) -> None:
        amt = quantize_money(monthly_rent)
        self.rental_cashflow_total = quantize_money(self.rental_cashflow_total + amt)
        self._record(f"rental_cashflow:{amt}")

    def link_renewal_to_property_value(
        self,
        adapters: UrbanPlatformAdapters,
        parcel_id: str,
        cost: Decimal,
        boost_pct: Decimal,
    ) -> Decimal:
        assert adapters.architecture is not None
        new_value = adapters.architecture.renovate_building(parcel_id, cost, boost_pct)
        self._record(f"renewal_value:{parcel_id}:{new_value}")
        return new_value

    def link_hotel_to_tourism(self, hotel_id: str, guest_count: int) -> None:
        self.tourism_visitors += int(guest_count)
        self._record(f"hotel_tourism:{hotel_id}:{guest_count}")

    def link_mall_to_retail(self, mall_id: str, shop_count: int) -> None:
        self.retail_shops_opened += int(shop_count)
        self._record(f"mall_retail:{mall_id}:{shop_count}")

    def link_building_to_utilities(
        self,
        adapters: UrbanPlatformAdapters,
        building_id: str,
        power_kw: Decimal,
        water_m3: Decimal,
    ) -> None:
        assert adapters.municipal is not None
        p_kw = to_decimal(power_kw, "0.01")
        w_m3 = to_decimal(water_m3, "0.01")
        adapters.municipal.register_utility_load(building_id, p_kw, w_m3)
        self.utility_power_kw = to_decimal(self.utility_power_kw + p_kw, "0.01")
        self.utility_water_m3 = to_decimal(self.utility_water_m3 + w_m3, "0.01")
        self._record(f"building_utility:{building_id}:{p_kw}kW:{w_m3}m3")

    def link_complex_to_population_transit(
        self,
        adapters: UrbanPlatformAdapters,
        complex_id: str,
        residents: int,
        transit_demand: int,
    ) -> None:
        assert adapters.municipal is not None
        adapters.municipal.register_population_transit_impact(complex_id, residents, transit_demand)
        self.population_added += int(residents)
        self.transit_riders_added += int(transit_demand)
        self._record(f"complex_transit:{complex_id}:{residents}:{transit_demand}")

    def city_economic_report(self, adapters: UrbanPlatformAdapters) -> Dict[str, Any]:
        assert adapters.market is not None and adapters.municipal is not None
        city_totals = adapters.municipal.get_city_totals()
        return {
            "hired_jobs_count": self.hired_jobs_count,
            "labor_market_demand_index": self.labor_market_demand_index,
            "goods_market_volume": self.goods_market_volume,
            "banking_project_credit": self.banking_project_credit,
            "asset_ledger_entries": self.asset_ledger_entries,
            "rental_cashflow_total": self.rental_cashflow_total,
            "tourism_visitors": self.tourism_visitors,
            "retail_shops_opened": self.retail_shops_opened,
            "utility_power_kw": self.utility_power_kw,
            "utility_water_m3": self.utility_water_m3,
            "population_added": self.population_added,
            "transit_riders_added": self.transit_riders_added,
            "market_activities": adapters.market.count_activities(),
            "municipal_totals": city_totals,
            "bridge_events_logged": len(self.event_log),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "hired_jobs_count": self.hired_jobs_count,
            "labor_market_demand_index": self.labor_market_demand_index,
            "goods_market_volume": self.goods_market_volume,
            "banking_project_credit": self.banking_project_credit,
            "asset_ledger_entries": self.asset_ledger_entries,
            "rental_cashflow_total": self.rental_cashflow_total,
            "tourism_visitors": self.tourism_visitors,
            "retail_shops_opened": self.retail_shops_opened,
            "utility_power_kw": self.utility_power_kw,
            "utility_water_m3": self.utility_water_m3,
            "population_added": self.population_added,
            "transit_riders_added": self.transit_riders_added,
            "event_log": list(self.event_log),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EcosystemBridge":
        return cls(
            hired_jobs_count=int(data.get("hired_jobs_count", 0)),
            labor_market_demand_index=to_decimal(data.get("labor_market_demand_index", "1.00"), "0.01"),
            goods_market_volume=quantize_money(data.get("goods_market_volume", "0.00")),
            banking_project_credit=quantize_money(data.get("banking_project_credit", "0.00")),
            asset_ledger_entries=int(data.get("asset_ledger_entries", 0)),
            rental_cashflow_total=quantize_money(data.get("rental_cashflow_total", "0.00")),
            tourism_visitors=int(data.get("tourism_visitors", 0)),
            retail_shops_opened=int(data.get("retail_shops_opened", 0)),
            utility_power_kw=to_decimal(data.get("utility_power_kw", "0.00"), "0.01"),
            utility_water_m3=to_decimal(data.get("utility_water_m3", "0.00"), "0.01"),
            population_added=int(data.get("population_added", 0)),
            transit_riders_added=int(data.get("transit_riders_added", 0)),
            event_log=list(data.get("event_log", [])),
        )
