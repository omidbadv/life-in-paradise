# Global Civilization Master Mission — Package 06: `global_media_integration/`

Pure Python stdlib package implementing Global Media, Grounded World News, 15 International Event Types, Cultural Exchanges & Competitions, Multicultural NPC Lifecycles, Cross-System Global Bridges, Autonomous World Simulation, Accessible Bilingual CLI, and Versioned Persistence with Recovery & Security Guards for `omidbadv/life-in-paradise`.

> Note: Root `README.md` is intentionally omitted to avoid overwriting the repository's existing README. GitHub push and PR merge for branch `feat/global-media-integration` await local execution.

## Design Guarantees

- **Zero heavy external dependencies**: Pure Python 3.11+ stdlib only.
- **Exact financial arithmetic**: `Decimal` with explicit quantization for all prices, contracts, FX rates, budgets, ticket revenues, and economic metrics.
- **Anti-hallucination news guard**: `GroundedWorldNewsEngine` blocks publication (`HallucinatedNewsError`) for any `event_id` that does not exist or is unverified in `AuthoritativeEventLog`.
- **Clean typed adapter bridges**: `Protocol`-based ports + reference in-memory adapters for Global Packages 01–05 (`global_world_countries`, `global_diplomacy`, `global_trade_customs`, `global_travel_immigration`, `global_multinationals_finance`).
- **Accessibility & Localization**: Bilingual Persian (`fa`, `dir="rtl"`) and English (`en`, `dir="ltr"`), `aria-live` (`polite`/`assertive`), keyboard-first text-first CLI compatible with NVDA / system screen readers (no custom TTS forced).
- **Character default**: Characters are sighted by default (`is_blind=False`).
- **Persistence & Security**: `schema_version = 1`, automatic `v0 -> v1` migration, `.bak` backup creation, corrupted-save recovery, delta JSON patch/apply, ID regex validation, and ownership/financial contradiction guards.

## Package Layout

- `global_media_integration/models.py` — Shared `Decimal` helpers, `BilingualText`, `AriaAnnouncement`, `VerifiedSimulationEvent`, `AuthoritativeEventLog`
- `global_media_integration/adapters.py` — Typed `Protocol` ports & reference adapters for Packages 01–05
- `global_media_integration/media.py` — **Section A**: International Media Network
- `global_media_integration/news_engine.py` — **Section B**: Grounded World News Engine + anti-hallucination guard
- `global_media_integration/events.py` — **Section C**: International Events (15 types)
- `global_media_integration/cultural_events.py` — **Section D**: Competitions & Cultural Exchanges
- `global_media_integration/global_npcs.py` — **Section E**: International NPC Lifecycle (`is_blind=False`)
- `global_media_integration/ecosystem_bridge.py` — **Section F**: Cross-System Global Bridge
- `global_media_integration/autonomous_world.py` — **Section G**: Autonomous World Simulation (`full`/`summary`/`cohort` + economic damping guard)
- `global_media_integration/cli.py` — **Section H**: Unified Global Accessibility CLI
- `global_media_integration/persistence.py` — **Section I**: Persistence, Security & Validation
- `global_media_integration/acceptance_scenario.py` — **Section J**: 3-Country End-to-End Acceptance Scenario
- `global_media_integration/benchmarks.py` — **Section K**: Multi-Scale Performance Benchmarks
- `global_media_integration/metrics.py` — **Section L**: Live Metrics Extractor & Report Builder
- `tests/test_global_integration.py` — Unittest suite covering Sections A–L
- `FINAL_GLOBAL_METRICS_REPORT.md` — Extracted live metrics and benchmark table

## Running Tests & Metrics

```cmd
python -m unittest discover -s tests -v
python -c "from global_media_integration.metrics import collect_live_metrics, render_metrics_report_markdown; print(render_metrics_report_markdown(collect_live_metrics()))"
```

## Windows `cmd` Git Integration (`feat/global-media-integration`)

```cmd
cd /d C:\Users\ECC\life-in-paradise
git checkout -b feat/global-media-integration
tar -xf life_in_paradise_global_integration.zip
python -m unittest discover -s tests -v
git status
git add global_media_integration tests/test_global_integration.py README_GLOBAL_INTEGRATION.md FINAL_GLOBAL_METRICS_REPORT.md
git commit -m "feat: add Global Civilization Package 06 (global_media_integration)"
git push -u origin feat/global-media-integration
```
