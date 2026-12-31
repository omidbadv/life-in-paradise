# Final Ecology & Resilience Metrics Report (Package 06)

> **Notice:** Strictly fictional in-world game simulation. All disasters, alerts, grants, insurance impacts, and recovery actions are synthetic gameplay mechanics and do not constitute real-world emergency, medical, or legal advice.

## Live Extracted Simulation Metrics

| Metric | Value |
| --- | --- |
| Schema Version | `1` (`v0 -> v1` migration supported) |
| Biomes | 5 |
| Registered Species | 464 |
| Protected Areas | 3 |
| Water Sources | 4 |
| Water Reserve | 674960.00 m3 (22.13%) |
| Power Plants | 7 |
| Generation Capacity | 1050.00 MW |
| Simulated Consumption | 758.50 MW |
| Recycling Centers | 4 |
| Recycling Rate | 58.16% |
| Pollution Index | 25.02 / 100 |
| Air Quality Index | 88.0 / 100 |
| Water Quality Index | 88.0 / 100 |
| Environmental Quality Composite | 88.0 / 100 |
| Urban Resilience Index | 66.37 / 100 |
| Conservation Projects | 4 (3 completed) |
| Disaster Scenario Types | 11 |
| Cross-System Bridge Links | 13 |

## Fictional Disaster Economics (`Decimal`, Credits)

- Reserve Fund Remaining: `17837093.76`
- Total Damage Recorded: `571200.00`
- Total Relief Grants Disbursed: `162906.24`
- Total Reconstruction Contracts: `317667.17`
- Total Insurance Payouts: `199920.00`
- Sustainability Investments: `2550000.00`

## Integration Tests & Accessibility Status

- Integration Tests: `{'tests_run': 20, 'passed': 20, 'failed': 0, 'errors': 0, 'pass_rate_pct': 100.0, 'duration_seconds': 0.107}`
- Languages: `en, fa` (`ltr, rtl`)
- `aria-live`: `polite, assertive`
- Forced Custom TTS: `False` (NVDA / system screen-reader friendly CLI)
- Default Character Sighted (`is_blind=False`): `True`

## Long-Run Benchmark (`perf_counter` + `tracemalloc`)

- Result: `{'ticks': 200, 'elapsed_seconds': 0.1635, 'avg_tick_ms': 0.8176, 'ticks_per_second': 1223.1, 'current_memory_kb': 1177.86, 'peak_memory_kb': 1180.65, 'active_events_end': 2, 'archived_events_end': 167, 'alerts_generated': 169, 'reconstructions_total': 169, 'npc_reactions_total': 1014}`

## Remaining Caveats & Delivery Status

- Packages 01-05 are bridged via typed Protocol adapters with standalone default implementations when upstream modules are not mounted in the current checkout.
- All disasters, alerts, grants, contracts, and insurance impacts are strictly fictional in-world gameplay mechanics.
- GitHub branch push and pull-request merge await user execution locally.
