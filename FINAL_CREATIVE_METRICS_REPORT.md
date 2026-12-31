# Final Creative Metrics Report — Package 06 (`creative_festivals_integration`)

Live metrics extracted directly from the executing Python stdlib simulation for `omidbadv/life-in-paradise` (branch `feat/creative-festivals-integration`).

## 1. Live Simulation Metrics

| Metric | Value |
| --- | --- |
| Cultural centers | 5 |
| Studios (music, film/theatre, game/XR) | 6 |
| Art & creative companies (total) | 9 |
| NPC artists (`is_blind=False` default) | 6 |
| Works produced (catalog + autonomous ticks) | 21 |
| Active city events | 15 |
| City event types covered (Section A) | 15 / 15 |
| Festivals managed | 2 |
| Venues | 5 |
| Creative / art jobs | 174 |
| Digital entertainment firms | 2 |
| Festival tickets sold | 1396 |
| Media reputation score | 87.34 / 100 |
| All 12 ecosystem bridge links active | True |

## 2. Revenue Breakdown (`Decimal`)

| Revenue Stream | Amount |
| --- | --- |
| Base creative industry revenue (Packages 01–05 adapters) | 2754900.00 |
| Festival revenue (tickets, sponsors, booths, merch, ads) | 279003.00 |
| Cultural tourism package revenue | 19040.00 |
| **Total creative industry revenue** | **3052943.00** |

## 3. Benchmarks (`perf_counter` & `tracemalloc`)

| Benchmark Workload | Metric |
| --- | --- |
| Build full simulation + 12-link bridge | 2.911 ms |
| Economy & spillover evaluation (50x) | 4.154 ms |
| NPC offline ticks (50x) | 1.768 ms |
| Persistence snapshot + delta round-trip | 2.215 ms |
| Total benchmark CPU time | 11.048 ms |
| Current traced memory | 159.92 KB |
| Peak traced memory | 167.24 KB |
| Snapshot JSON size | 10929 bytes |

## 4. Verification & Integration Test Results

- Test suite: `11 passed / 11 total in 0.017s (100% pass rate)`
- External dependencies: **None** (100% Python standard library)
- Accessibility: Bilingual `fa`/`en`, `dir="rtl"`/`"ltr"`, `aria-live` (`polite`/`assertive`), NVDA-compatible text-first CLI, independent music vs. speech volume controls, zero poster/image dependency.

## 5. Remaining Items & Deployment Status

- Packages 01–05 adapters currently execute with built-in typed seed data when run standalone; pass live runtime instances via `external_ref` once merged into the full monorepo.
- **GitHub push & PR merge await user execution** on branch `feat/creative-festivals-integration` (local repo `C:\Users\ECC\life-in-paradise`).
