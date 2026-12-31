# FINAL SPORTS METRICS REPORT — Package 06 (`sports_media_integration/`)

Generated live from the integrated Python stdlib simulation (`omidbadv/life-in-paradise`).
All sports media, clubs, events, athletes, and Olympiads are strictly fictional / in-world.

## Live Extracted Metrics

| Metric | Live Value |
|---|---|
| Clubs | 7 |
| Stadiums | 4 |
| Active Sports | 14 |
| Teams | 7 |
| Athletes | 25 |
| Leagues | 2 |
| Matches Recorded | 9 |
| Major Events (13 Types) | 13 |
| Training Centers | 3 |
| Sports Businesses | 5 |
| Verified News Items | 28 |
| Business Annual Revenue (`Decimal`) | $9460000.00 |
| Club Total Revenue (`Decimal`) | $4494914.00 |
| Major Event Revenue (`Decimal`) | $4962000.00 |
| Equipment Market Sales (`Decimal`) | $18500.00 |
| **Total Sports Industry Revenue (`Decimal`)** | **$18935414.00** |

## Acceptance Scenario Summary (Section J)

- Player: `Omid Azad` (`is_blind=False`)
- Skill Progression: `64.00` -> `75.04`
- Pro Contract: salary `$42000.00`, signing bonus `$8500.00`
- Home Club Revenue / Net Profit: `$1898552.00` / `$1856552.00`
- International Event Net Profit: `$4701270.00`
- Dynamic News Published: `28` (all verified: `True`)
- Media Shows Produced: `5`

## High-Population Benchmark (`perf_counter` & `tracemalloc`)

- Population: `524` athletes, `6` clubs, `30` simulated days
- Matches Simulated: `30` | News Published: `1564`
- Simulation + News Time: `576.59 ms`
- Save/Load Roundtrip Time: `189.6 ms`
- Total Benchmark Time: `777.24 ms`
- Peak Traced Memory: `10748.48 KB`

## Verification & Caveats

- Unit Tests: 16/16 passed (100%) in 0.051s via python3 -m unittest discover -s tests -v
- Adapter bridges for Packages 01–05 run via typed `Protocol` interfaces with standalone in-world default implementations; swap in live Package 01–05 modules at runtime when integrating in the monorepo.
- Screen-reader CLI is text-first/keyboard-first with `lang`, `dir="rtl"`/`"ltr"`, and `aria-live` (`polite`/`assertive`) envelopes — no forced custom TTS engine.
- **GitHub push / PR merge awaits user execution** (packaged locally only per user instructions; not uploaded to Google Drive or pushed to GitHub).
