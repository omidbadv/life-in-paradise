# Global Diplomacy (`global_diplomacy/`)

**Global Civilization Master Mission — Package 02** for `omidbadv/life-in-paradise`.

Pure Python standard library (`Decimal`, `dataclasses`, `json`, `argparse`, `unittest`) with zero external dependencies, `schema_version = 1`, recursive delta JSON save/load, clean adapter compatibility with `global_world_countries/`, bilingual English (`en`, `dir="ltr"`) / Persian (`fa`, `dir="rtl"`), `aria-live` (`polite` / `assertive`) screen-reader output compatible with NVDA and system screen readers (no custom TTS engine), and sighted-by-default characters (`is_blind=False`).

## Sections Implemented (A–H)
- **A. Diplomatic Structure** (`global_diplomacy/structure.py`): MFAs, 8 official ranks (`minister`, `deputy_minister`, `ambassador`, `diplomat`, `economic_attache`, `cultural_attache`, `embassy_staff`, `official_representative`), foreign relations offices, diplomatic records, mission schedules, and embassy activity reports.
- **B. Embassies & Consulates** (`global_diplomacy/missions.py`): Abroad missions, staff, operating hours, citizen/cultural/commercial services, fictional consular requests, request archive, dispatch link to home MFA, and performance reports.
- **C. Bilateral Country Relations** (`global_diplomacy/relations.py`): Relation score/tier (`strained`, `neutral`, `friendly`, `strategic`), commercial/cultural/scientific/tourism cooperation, fictional disputes, negotiations, treaties, gradual drift, and computed `Decimal` impacts on trade, tourism, and citizen travel.
- **D. International Agreements — 10 Types** (`global_diplomacy/agreements.py`): `trade`, `tourism`, `education`, `university`, `research`, `transport`, `cultural`, `industrial`, `environmental`, `skilled_labor_exchange`. Tracks duration, obligations, parties, `Decimal` annual/projected value, execution status, renewal/termination, and history.
- **E. International Organizations — 7 Types** (`global_diplomacy/organizations.py`): `economic`, `cultural`, `scientific`, `educational`, `environmental`, `tourism`, `transport`. Tracks member countries, HQ, secretariat, directors, representatives, formal meetings, `Decimal` budget, joint projects, and performance reports.
- **F. Official Events & Summits** (`global_diplomacy/events.py`): `leaders_summit`, `economic_ministers_meeting`, `cultural_conference`, `university_symposium`, `business_forum`, `tourism_summit`, `bilateral_meeting`, `international_expo`. Tracks venue/time, delegations, registrations, resulting agreements, and generated in-world news items.
- **G. Diplomatic Careers — 12 Roles** (`global_diplomacy/careers.py`): `mfa_clerk`, `foreign_relations_specialist`, `diplomat`, `ambassador`, `economic_attache`, `cultural_attache`, `consulate_director`, `international_org_specialist`, `official_translator`, `protocol_officer`, `international_office_manager`, `scientific_cooperation_specialist`. Includes hiring, training, language requirement checks, `Decimal` salaries, postings, shifts, and promotion ladder.
- **H. Player Mission, CLI & Tests** (`global_diplomacy/player_mission.py`, `global_diplomacy/cli.py`, `tests/test_global_diplomacy.py`): Complete playable workflow across 3 connected countries (Paradise `PRD`, Aurelia `AUR`, Solaria `SOL`) with bilateral ties, embassies, representatives, and an active trade agreement.

## Quick Start
```cmd
python -m unittest discover -s tests -v
python -m global_diplomacy.cli --demo --lang en --choice win_win
python -m global_diplomacy.cli --demo --lang fa --choice ambitious
```
