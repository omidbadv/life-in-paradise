# Final Metrics Report — Package 06 (`property_business_integration`)

All counts below were extracted live from `property_business_integration.extract_live_metrics(tests_passed=16, tests_total=16)` after running `python3 -m unittest discover -s tests -v` on Python 3.11.2.

## Extracted Live Statistics
| Metric | Value |
| --- | --- |
| Registered parcels | 6 |
| Zones | 6 |
| Interactive buildings (assets + units + rooms) | 5 |
| Construction projects (company + adapter) | 2 |
| Companies & property businesses | 3 |
| Contract types | 7 |
| Property business types | 14 |
| Large complex types | 6 |
| Hospitality/hotel types | 6 |
| Market activities (listings + transactions) | 8 |
| Jobs created | 3 |
| Missions total | 16 |
| Missions completed in acceptance scenario | 5 |
| Autonomous NPC trades completed | 3 |
| Player final sale price (`Decimal`) | 520000.00 |
| Integration & unit tests | 16 / 16 passed (0.021s) |
| Delta keys changed (pre-sale vs post-sale) | 2 |
| Persistence status | Verified lossless (`schema_version = 1`, `Decimal`-exact JSON + delta diff/apply) |
| Accessibility status | Bilingual `fa`/`en`, `dir="rtl"`/`"ltr"`, `aria-live` (`polite`/`assertive`), keyboard-first NVDA-friendly, no custom TTS forced, `is_blind=False` default |

## Benchmark Numbers (`tracemalloc` & `perf_counter`)
| Benchmark | Result |
| --- | --- |
| Parcels indexed | 1,000 |
| Land search matches (`zone=commercial, district=D-1`) | 100 |
| Land search latency | 0.066 ms |
| Market trades executed | 500 |
| Market throughput | 63,846.2 trades/sec |
| Concurrent projects processed | 50 |
| Concurrent projects elapsed | 3.184 ms |
| Bridge events retained / cap | 250 / 250 |
| Guard violations retained / cap | 200 / 200 |
| Current traced memory | 838.16 KB |
| Peak traced memory | 840.74 KB |
| Total benchmark runtime | 39.588 ms |

## Remaining Known Items
- Live Urban Packages 01–05 adapters are wired via typed runtime-checkable Protocols and ship with standalone in-memory reference implementations; connect them to live repository modules when integrating in `C:\Users\ECC\life-in-paradise`.
- GitHub push and PR merge for branch `feat/property-business-integration` await user execution.
