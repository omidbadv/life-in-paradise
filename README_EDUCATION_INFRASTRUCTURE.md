# Education & Infrastructure Systems — 1,000 Regions (`omidbadv/life-in-paradise`)

Scaled to cover **ALL 500 independent provinces (`province_001`..`province_500`) AND ALL 500 separate states (`state_001`..`state_500`) = 1,000 administrative regions total**, matching `omidbadv/life-in-paradise` PR #2:

- `nation_registry.py` — Shared deterministic registry for all 1,000 regions with Persian/English names, capitals, climate zones, urban tiers, interconnection corridors (`corridor_01`..`corridor_50`), coordinates, and population.
- `education_system/` — 5,000 institutions (elementary, middle school, high school with all tracks, vocational college, university & PhD center per region) with O(1) regional indexing, weather closures, scholarships, GPA/standing, PhD milestones, career unlocks (`jobs_sim/`), bilingual `aria-live` announcements, and compact delta JSON save/load (`schema_version = 1`).
- `infrastructure_system/` — 1,000 distribution zones, 5,000 facilities, 4,000 distribution links, and 4,000 maintenance crews covering `power`, `water`, `gas`, and `telecom` across all 500 provinces + 500 states, with 50 interconnection corridors, fast `tick()` simulation, selective regional weather alerts, gas safety shutoffs, backup generators, repair tickets, meters/billing, national rollups, bilingual `aria-live` alerts, and compact delta JSON save/load (`schema_version = 1`).

## Quick Usage

```python
from education_system import EducationSystem, EducationLevel

edu = EducationSystem(seed=42, current_year=2026)
print(edu.get_national_summary())  # 500 provinces + 500 states, 5,000 institutions
edu.register_student("player_1", "Omid")
edu.enroll("player_1", "elm_province_001", EducationLevel.ELEMENTARY)
edu.apply_weather_alert("blizzard", region_id="state_003", severity="severe")
print(edu.pop_announcements(lang="fa"))
```

```python
from infrastructure_system import InfrastructureSystem, UtilityType

infra = InfrastructureSystem(seed=42)
print(infra.get_national_summary())  # 500 provinces + 500 states, 50 corridors
infra.tick(hour=19, season="summer", temperature_c=42.0, weather_alert="heatwave", region_ids={"province_001"})
ticket = infra.trigger_incident(UtilityType.POWER, "dist_state_250", reason_fa="طوفان", reason_en="Storm")
infra.dispatch_crew(ticket.ticket_id)
print(infra.query_telecom_coverage("dist_state_500"))
```

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## Extract, Commit & Push (Windows `cmd`)

Run from your local `life-in-paradise` repository root (does **not** overwrite root `README.md`):

```cmd
tar -xf life_in_paradise_education_infrastructure_1000regions.zip && git add nation_registry.py education_system infrastructure_system tests README_EDUCATION_INFRASTRUCTURE.md && git commit -m "Scale education_system and infrastructure_system to 500 provinces and 500 states" && git push
```
