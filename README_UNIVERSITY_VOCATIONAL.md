# Package 02: `university_vocational/` — Universities, Vocational Education & Career Pathways

Pure Python standard-library module for `omidbadv/life-in-paradise` covering Sections A through I with real interconnected state, `Decimal` monetary/GPA accounting, `schema_version = 1` delta JSON persistence, bilingual `en`/`fa` (`dir="ltr"` / `dir="rtl"`) support, and NVDA-friendly structured screen-reader announcements (`aria-live="polite"` / `"assertive"`).

> Note: There is intentionally no root `README.md` in this package so it drops cleanly into `C:\Users\ECC\life-in-paradise` without overwriting the repository README.

## Module Layout

- `university_vocational/core.py` — `SCHEMA_VERSION = 1`, `Decimal` helpers (`money`, `gpa_decimal`), delta JSON diff/apply (`compute_delta`, `apply_delta`), `CharacterProfile` (`is_blind=False` by default, with `from_school_education()` adapter for Package 01), `I18nText`, `Announcement`, `AccessibilityManager`.
- `university_vocational/i18n.py` — Bilingual English (`en`) / Persian (`fa`) message catalog.
- `university_vocational/network.py` — **Section A**: University Network across all 8 types (`public`, `private`, `specialized`, `technical_industrial`, `medical`, `arts`, `humanities`, `technology`), campuses/branches, faculties, admission capacities, `Decimal` tuition & budgets, governance, facilities, rankings, and industry partnerships.
- `university_vocational/majors.py` — **Section B**: Data-driven catalog of all **34** required majors with prerequisite-chained courses, units, degree levels, admission capacities, `Decimal` tuition, output skills, and career opportunities.
- `university_vocational/academics.py` — **Section C**: Admissions, dossiers, course registration with prerequisite checks, add/drop, tuition payment (`Decimal`), weekly schedule, attendance, assignments/projects/exams, weighted `Decimal` GPA, probation, academic leave, transfer, major change, advisor, thesis/defense, graduation, and diploma issuance.
- `university_vocational/campus_life.py` — **Section D**: Dormitories, rooms, dining hall, cafe, library, study hall, scientific/cultural/sports associations, student publications, campus events, graduation ceremony, study groups, friendships, part-time jobs, internships, professor networking, and alumni network.
- `university_vocational/vocational.py` — **Section E**: Vocational centers covering all **15** required areas with placement tests, `Decimal` tuition, classes, practical exercises, exams, and certificates.
- `university_vocational/languages.py` — **Section F**: Learnable languages, beginner/intermediate/advanced levels, listening/speaking/reading/writing skills, placement tests, conversation classes, speaking clubs, multilingual NPC teachers, language certificates, and job-requirement matching.
- `university_vocational/career_pathways.py` — **Section G**: Skill acquisition, eligibility checks, internships, job postings, skill assessments, interview simulation, continuing education, career switching/reskilling, `Decimal` salary scaling, work history, resume builder, and `export_for_jobs_sim()` bridge.
- `university_vocational/faculty.py` — **Section H**: All **11** academic & administrative staff roles (`professor`, `lecturer`, `researcher`, `dean`, `university_president`, `academic_advisor`, `admissions_officer`, `education_specialist`, `librarian`, `lab_manager`, `student_affairs_specialist`).
- `university_vocational/world.py` — Unified `UniversityVocationalSystem` aggregate supporting full and delta JSON save/load.
- `university_vocational/cli.py` — **Section I**: Keyboard-first, text-first NVDA-friendly bilingual CLI and runnable `run_end_to_end_demo()`.
- `tests/test_university_vocational.py` — Comprehensive `unittest` suite.

## Quick Verification

```bash
python3 -m unittest discover -s tests -v
python3 -m university_vocational.cli
```

## Compatibility

- **Package 01 (`school_education/`)**: Use `CharacterProfile.from_school_education(payload)` to admit graduates with their GPA, diploma flag, and prior skills.
- **`jobs_sim`**: Use `system.careers.export_for_jobs_sim(character)` to pass verified degrees, certificates, language levels, skills, and resume data.
