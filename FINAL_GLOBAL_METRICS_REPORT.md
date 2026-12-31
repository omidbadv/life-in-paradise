# Global Civilization Package 06 — Final Live Metrics Report

All numbers below are extracted directly from executing `global_media_integration` live in Python stdlib (no mocked figures).

## Live Simulation Counts

- Schema version: `1`
- Media outlet tiers seeded: `6` (global_network, regional_network, local_media, international_newspaper, fictional_news_agency, foreign_radio)
- Media programs seeded: `5`
- Fictional interviews published: `1`
- International event types supported & scheduled: `15`
- Countries in acceptance scenario: `3` (SOL, PRV, VRD)
- Diplomatic relations established: `3`
- Agreed tariff after pact: `0.02`
- Trade shipment status: `settled`
- Multi-currency settlement: `50000.00 USD` -> debited `62500.00 SLR`, credited `200000.00 PRR`
- Migrated NPC: `NPC-001` (`is_blind=False`, birth=`PRV`, current=`VRD`)
- Cultural ticket revenue (USD): `$5400.00`
- Verified news published in archive: `21`
- Unique verified events covered: `21`
- Blocked hallucination attempts: `1`

## Cross-System Bridge Links Executed

- Diplomacy -> Trade links: `1`
- Organizations -> Events links: `15`
- Media -> Grounded News links: `21`
- Global Economy -> Domestic Price adjustments: `30`
- Population -> City Service adjustments: `30`
- Culture -> NPC Behavior evaluations: `10`
- Travel -> Labor Market links: `1`
- Trade -> FX Settlements: `1`

## Multi-Scale Performance Benchmarks (20 ticks per run)

| NPC Count | Mode | Ticks | CPU (ms) | Peak Memory (KB) | Save Size (bytes) |
|---:|:---|---:|---:|---:|---:|
| 101 | `full` | 20 | 4.45 | 19.95 | 89660 |
| 101 | `summary` | 20 | 4.46 | 19.20 | 89696 |
| 101 | `cohort` | 20 | 4.36 | 19.39 | 89684 |
| 1001 | `full` | 20 | 9.06 | 26.22 | 469010 |
| 1001 | `summary` | 20 | 9.17 | 26.23 | 469046 |
| 1001 | `cohort` | 20 | 9.27 | 27.12 | 469034 |
| 2501 | `full` | 20 | 18.31 | 40.70 | 1102760 |
| 2501 | `summary` | 20 | 18.28 | 37.95 | 1102796 |
| 2501 | `cohort` | 20 | 18.46 | 39.03 | 1102784 |

## Delivery Status Note

- GitHub push and PR merge for branch `feat/global-media-integration` await user execution locally via Windows `cmd`.
- Google Drive upload was intentionally skipped per user instruction.
