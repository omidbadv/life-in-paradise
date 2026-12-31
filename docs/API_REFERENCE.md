# API Reference — `property_business_integration` (Package 06)

Pure Python stdlib package (`schema_version = 1`) using `Decimal` for all monetary amounts.

## Core Modules
- `i18n.py`: `CharacterProfile(is_blind=False)`, `I18nManager(locale="en"|"fa")`, `LiveAnnouncement(aria_live="polite"|"assertive", direction="ltr"|"rtl")`, `get_direction(locale)`.
- `persistence.py`: `SCHEMA_VERSION = 1`, `to_decimal`, `quantize_money`, `dumps_json`, `loads_json`, `compute_delta`, `apply_delta`, `save_state_file`, `load_state_file`.
- `adapters.py`: Typed Protocols (`UrbanPlanningZoningBridge`, `ConstructionIndustryBridge`, `RealEstateMarketBridge`, `ArchitectureInteriorHomeBridge`, `CityExpansionMunicipalBridge`) + standalone in-memory adapters inside `UrbanPlatformAdapters`.
- `company_founding.py` (Section A): `ConstructionCompany`, `StaffMember`, `EquipmentItem`, `TenderOffer`, `CompanyProject`.
- `business_types.py` (Section B): `PROPERTY_BUSINESS_TYPES` (14 specs), `PropertyBusinessInstance`, `list_business_types`, `get_business_type`.
- `complexes.py` (Section C): `COMPLEX_TYPES` (6 types), `ComplexUnit`, `LargeComplex`.
- `hospitality.py` (Section D): `HOTEL_TYPES` (6 types), `HotelRoom`, `Reservation`, `HospitalityProperty`.
- `assets.py` (Section E): `RepairRequest`, `PropertyAsset`, `AssetPortfolio`.
- `ecosystem_bridge.py` (Section F): `EcosystemBridge` (11 cross-system links + `city_economic_report`).
- `missions.py` (Section G): `DEFAULT_MISSION_SPECS` (16 missions), `MissionTracker`.
- `cli.py` (Section H): `ManagementContext`, `PropertyManagementCLI` (keyboard-first, NVDA-friendly, bilingual).
- `guards.py` (Section I): `IntegrityGuards`, `GuardViolation`, `INCOMPATIBLE_CONTRACT_PAIRS`.
- `benchmarks.py` (Section J): `run_benchmarks()`.
- `acceptance_scenario.py` (Section K): `run_acceptance_scenario()`, `ScenarioResult`.
- `metrics.py` (Section L): `extract_live_metrics(tests_passed, tests_total)`.
