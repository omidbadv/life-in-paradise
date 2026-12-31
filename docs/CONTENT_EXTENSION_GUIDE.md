# Content Extension Guide — `property_business_integration`

## Adding a New Property Business Type
Add a `PropertyBusinessTypeSpec` entry to `PROPERTY_BUSINESS_TYPES` in `property_business_integration/business_types.py` with bilingual `name_en` / `name_fa`, `Decimal` `min_capital`, and `avg_margin_pct`.

## Adding a New Mission
Append a `MissionSpec` to `DEFAULT_MISSION_SPECS` in `property_business_integration/missions.py` specifying `mission_id`, `title_en`, `title_fa`, `prerequisite_ids`, `Decimal` `reward`, and `target_count`.

## Wiring Live Urban Packages 01–05
Replace the reference adapters inside `UrbanPlatformAdapters` with any object implementing the corresponding runtime-checkable Protocol in `property_business_integration/adapters.py`:
- `urban_planning_zoning` -> `UrbanPlanningZoningBridge`
- `construction_industry` -> `ConstructionIndustryBridge`
- `real_estate_market` -> `RealEstateMarketBridge`
- `architecture_interior_home` -> `ArchitectureInteriorHomeBridge`
- `city_expansion_municipal` -> `CityExpansionMunicipalBridge`

## Schema & Save Compatibility
All serialized objects carry `schema_version = 1`. Use `compute_delta` and `apply_delta` for lightweight incremental saves while preserving exact `Decimal` precision via `{"__decimal__": "..."}` encoding.
