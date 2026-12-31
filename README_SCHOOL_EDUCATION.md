# School Education System (`school_education/`)

**Package 01** for `omidbadv/life-in-paradise`. Pure Python stdlib implementation with zero external dependencies, `Decimal` precision for budgets/tuition/fees/salaries/GPA, `schema_version = 1`, delta JSON save/load, bilingual Persian (`fa`) / English (`en`) output (`dir="rtl"` / `"ltr"`), `aria-live` (`polite` / `assertive`) event announcements, NVDA/screen-reader-friendly keyboard-first CLI, and sighted-by-default characters (`is_blind=False`).

## Sections Included

- **A. National Education Infrastructure (`infrastructure.py`)**: Ministry of Education, provincial & municipal offices (scalable to 500 provinces + 500 states + Paradise Province), districts, regulations, academic calendar (semesters, official & educational holidays), `Decimal` budgets, inspections, accreditation, and live student statistical reports.
- **B. School Types (`schools.py`)**: All 12 school types (`elementary`, `lower_secondary`, `upper_secondary`, `theoretical_high_school`, `technical_conservatory`, `arts_conservatory`, `public_school`, `private_school`, `night_school`, `adult_education_center`, `specialized_school`, `vocational_training_center`) with independent attributes and `SchoolRegistry`.
- **C. School Buildings & Facilities (`facilities.py`)**: All 15 building/facility types, cleaning logs, preventive maintenance tasks, and fault/repair ticket workflow (`OPEN` → `IN_PROGRESS` → `RESOLVED` → `CLOSED`) with `Decimal` repair costs.
- **D. Classes & Curriculum Management (`curriculum.py`)**: Grades 1–12, tracks/majors, class capacity enforcement, bell schedule & recesses, weekly timetables, fictional textbooks, instructional resources, assignments (`homework`, `project`, `quiz`, `class_test`, `final_exam`), subject prerequisite graph & cycle detection, weighted `Decimal` GPA (0–20 & 0–4.0), and report card generation.
- **E. Students & School Life (`students.py`)**: Independent NPC student profiles (`is_blind=False` by default), interests, aptitudes, friendships, family links, full transcripts, attendance & tardiness tracking, extracurricular clubs, academic competitions, student elections, school events/field trips, counseling records, and family-school communication logs.
- **F. Teachers & Staff (`staff.py`)**: NPC teachers, principal, vice principal, counselor, librarian, lab technician, admin & custodial staff; specializations, degrees, `Decimal` salaries, shifts, weekly schedules, leave request/approval workflow, in-service training, performance evaluations, promotions, teachers' council meetings, staff relationships, teacher-student interactions, hiring, and inter-school transfers.
- **G. Academic Guidance & Pathways (`guidance.py`)**: Track catalog, fictional aptitude assessment engine, counseling sessions, transition pathways (theoretical high school vs. conservatory/vocational), track switching with preserved transcripts, and university eligibility checks.
- **H. Accessibility, CLI & Interconnected Sample School (`accessibility.py`, `cli.py`, `sample_school.py`)**: Structured screen-reader-ready `AnnouncementQueue` (no forced custom TTS), keyboard-first bilingual CLI, and `create_sample_school()` building a complete interconnected school (`sch_paradise_01`) plus secondary transfer school (`sch_horizon_02`).

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
