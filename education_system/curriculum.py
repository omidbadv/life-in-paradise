"""Curriculum, credit requirements, prerequisites, and career unlock mappings."""

from __future__ import annotations

from typing import Dict, List, Optional

from .models import CourseSpec, EducationLevel, HighSchoolTrack, Major

# Minimum terms required per level (for fast/clean progression or full simulation)
MIN_TERMS_REQUIRED: Dict[EducationLevel, int] = {
    EducationLevel.ELEMENTARY: 6,      # Grades 1–6
    EducationLevel.MIDDLE_SCHOOL: 3,   # Grades 7–9
    EducationLevel.HIGH_SCHOOL: 3,     # Grades 10–12
    EducationLevel.ASSOCIATE: 2,       # 2-year / 2-term condensed academic unit
    EducationLevel.BACHELOR: 4,
    EducationLevel.MASTER: 2,
    EducationLevel.PHD: 3,
}

# Prerequisite levels allowed to enroll in each target level
LEVEL_PREREQUISITES: Dict[EducationLevel, List[EducationLevel]] = {
    EducationLevel.ELEMENTARY: [],
    EducationLevel.MIDDLE_SCHOOL: [EducationLevel.ELEMENTARY],
    EducationLevel.HIGH_SCHOOL: [EducationLevel.MIDDLE_SCHOOL],
    EducationLevel.ASSOCIATE: [EducationLevel.HIGH_SCHOOL],
    EducationLevel.BACHELOR: [EducationLevel.HIGH_SCHOOL, EducationLevel.ASSOCIATE],
    EducationLevel.MASTER: [EducationLevel.BACHELOR],
    EducationLevel.PHD: [EducationLevel.MASTER],
}

# Minimum GPA required for admission
MIN_ADMISSION_GPA: Dict[EducationLevel, float] = {
    EducationLevel.ELEMENTARY: 0.0,
    EducationLevel.MIDDLE_SCHOOL: 1.5,
    EducationLevel.HIGH_SCHOOL: 2.0,
    EducationLevel.ASSOCIATE: 2.0,
    EducationLevel.BACHELOR: 2.5,
    EducationLevel.MASTER: 3.0,
    EducationLevel.PHD: 3.3,
}

# Career unlocks compatible with jobs_sim/
CAREER_UNLOCKS_BY_LEVEL: Dict[EducationLevel, List[str]] = {
    EducationLevel.ELEMENTARY: [],
    EducationLevel.MIDDLE_SCHOOL: ["apprentice"],
    EducationLevel.HIGH_SCHOOL: ["retail_associate", "office_clerk", "delivery_driver"],
    EducationLevel.ASSOCIATE: ["technician", "junior_developer", "lab_assistant", "paralegal"],
    EducationLevel.BACHELOR: ["analyst", "project_coordinator", "teacher"],
    EducationLevel.MASTER: ["senior_specialist", "research_associate", "department_manager"],
    EducationLevel.PHD: ["professor", "principal_scientist", "chief_researcher"],
}

CAREER_UNLOCKS_BY_MAJOR: Dict[Major, List[str]] = {
    Major.COMPUTER_SCIENCE: ["software_engineer", "systems_architect", "ai_researcher"],
    Major.MEDICINE: ["resident_physician", "general_practitioner", "medical_specialist"],
    Major.CIVIL_ENGINEERING: ["structural_engineer", "urban_planner", "site_director"],
    Major.ELECTRICAL_ENGINEERING: ["power_grid_engineer", "electronics_engineer", "telecom_architect"],
    Major.LAW: ["attorney", "legal_counsel", "judge_candidate"],
    Major.LITERATURE: ["editor", "author", "literary_critic"],
    Major.ECONOMICS: ["economist", "financial_analyst", "policy_advisor"],
    Major.INDUSTRIAL_TECH: ["maintenance_specialist", "grid_technician", "plant_operator"],
    Major.GENERAL: [],
}

HIGH_SCHOOL_TRACK_CAREERS: Dict[HighSchoolTrack, List[str]] = {
    HighSchoolTrack.MATH_PHYSICS: ["engineering_intern"],
    HighSchoolTrack.EXPERIMENTAL_SCIENCES: ["pharmacy_assistant"],
    HighSchoolTrack.HUMANITIES: ["community_coordinator"],
    HighSchoolTrack.VOCATIONAL_TECHNICAL: ["electrician_helper", "plumber_helper", "auto_technician"],
}


def get_courses_for_term(
    level: EducationLevel,
    *,
    grade: int = 1,
    track: Optional[HighSchoolTrack] = None,
    major: Optional[Major] = None,
) -> List[CourseSpec]:
    """Return the deterministic course load for a given level/grade/track/major."""
    if level == EducationLevel.ELEMENTARY:
        return [
            CourseSpec(f"ELM-{grade}-FA", "ادبیات فارسی", "Persian Language", level, 3, 0.25, 8.0, 4.0, grade_number=grade),
            CourseSpec(f"ELM-{grade}-MA", "ریاضیات پایه", "Basic Mathematics", level, 3, 0.30, 9.0, 5.0, grade_number=grade),
            CourseSpec(f"ELM-{grade}-SC", "علوم تجربی", "Elementary Science", level, 2, 0.28, 8.0, 4.0, grade_number=grade),
        ]

    if level == EducationLevel.MIDDLE_SCHOOL:
        return [
            CourseSpec(f"MID-{grade}-MA", "ریاضی متوسطه اول", "Middle Math", level, 3, 0.40, 10.0, 6.0, grade_number=grade),
            CourseSpec(f"MID-{grade}-SC", "علوم و فناوری", "Science & Tech", level, 3, 0.40, 10.0, 6.0, grade_number=grade),
            CourseSpec(f"MID-{grade}-EN", "زبان انگلیسی", "English Language", level, 2, 0.35, 9.0, 5.0, grade_number=grade),
        ]

    if level == EducationLevel.HIGH_SCHOOL:
        chosen_track = track or HighSchoolTrack.MATH_PHYSICS
        track_courses = {
            HighSchoolTrack.MATH_PHYSICS: [
                CourseSpec(f"HS-{grade}-CAL", "حسابان و هندسه", "Calculus & Geometry", level, 4, 0.58, 13.0, 9.0, track=chosen_track, grade_number=grade),
                CourseSpec(f"HS-{grade}-PHY", "فیزیک", "Physics", level, 4, 0.56, 13.0, 9.0, track=chosen_track, grade_number=grade),
            ],
            HighSchoolTrack.EXPERIMENTAL_SCIENCES: [
                CourseSpec(f"HS-{grade}-BIO", "زیست‌شناسی", "Biology", level, 4, 0.56, 13.0, 9.0, track=chosen_track, grade_number=grade),
                CourseSpec(f"HS-{grade}-CHM", "شیمی", "Chemistry", level, 4, 0.55, 13.0, 9.0, track=chosen_track, grade_number=grade),
            ],
            HighSchoolTrack.HUMANITIES: [
                CourseSpec(f"HS-{grade}-LIT", "ادبیات تخصصی", "Advanced Literature", level, 4, 0.48, 11.0, 7.0, track=chosen_track, grade_number=grade),
                CourseSpec(f"HS-{grade}-HIS", "تاریخ و جامعه‌شناسی", "History & Sociology", level, 3, 0.46, 11.0, 7.0, track=chosen_track, grade_number=grade),
            ],
            HighSchoolTrack.VOCATIONAL_TECHNICAL: [
                CourseSpec(f"HS-{grade}-ELC", "کارگاه برق و الکترونیک", "Electrical Workshop", level, 4, 0.48, 14.0, 7.0, track=chosen_track, grade_number=grade),
                CourseSpec(f"HS-{grade}-MEC", "فنی و تأسیسات", "Technical & Utilities Lab", level, 4, 0.47, 14.0, 7.0, track=chosen_track, grade_number=grade),
            ],
        }
        return [
            *track_courses[chosen_track],
            CourseSpec(f"HS-{grade}-LITG", "زبان و ادبیات فارسی", "Persian Literature", level, 2, 0.42, 9.0, 5.0, track=chosen_track, grade_number=grade),
        ]

    chosen_major = major or Major.COMPUTER_SCIENCE
    major_prefix = chosen_major.value.upper()[:3]

    if level == EducationLevel.ASSOCIATE:
        return [
            CourseSpec(f"ASC-{major_prefix}-101", "مبانی فنی و کاربردی", "Applied Fundamentals", level, 4, 0.50, 12.0, 8.0, major=chosen_major),
            CourseSpec(f"ASC-{major_prefix}-102", "کارگاه تخصصی", "Specialized Lab", level, 4, 0.52, 13.0, 8.0, major=chosen_major),
        ]

    if level == EducationLevel.BACHELOR:
        return [
            CourseSpec(f"BSC-{major_prefix}-201", "نظریه و مبانی رشته", "Core Theory", level, 4, 0.62, 14.0, 10.0, major=chosen_major),
            CourseSpec(f"BSC-{major_prefix}-202", "طراحی و پروژه کاربردی", "Applied Design & Project", level, 4, 0.64, 15.0, 10.0, major=chosen_major),
            CourseSpec(f"BSC-{major_prefix}-203", "تحلیل داده‌ها و روش تحقیق", "Analysis & Methods", level, 3, 0.58, 13.0, 9.0, major=chosen_major),
        ]

    if level == EducationLevel.MASTER:
        return [
            CourseSpec(f"MSC-{major_prefix}-501", "مباحث پیشرفته تخصصی", "Advanced Seminar", level, 4, 0.72, 16.0, 12.0, major=chosen_major),
            CourseSpec(f"MSC-{major_prefix}-502", "پژوهش و نگارش پایان‌نامه", "Research & Thesis Prep", level, 4, 0.70, 16.0, 12.0, major=chosen_major),
        ]

    # PhD level
    return [
        CourseSpec(f"PHD-{major_prefix}-801", "سمینار دکتری و مرزهای دانش", "Doctoral Seminar", level, 4, 0.80, 18.0, 14.0, major=chosen_major),
        CourseSpec(f"PHD-{major_prefix}-802", "روش‌های پژوهش پیشرفته", "Advanced Doctoral Research", level, 4, 0.82, 18.0, 15.0, major=chosen_major),
    ]


def compute_unlocked_careers(
    level: EducationLevel,
    *,
    track: Optional[HighSchoolTrack] = None,
    major: Optional[Major] = None,
) -> List[str]:
    """Compute jobs_sim/-compatible career identifiers unlocked by a degree."""
    careers = list(CAREER_UNLOCKS_BY_LEVEL.get(level, []))
    if level == EducationLevel.HIGH_SCHOOL and track is not None:
        for item in HIGH_SCHOOL_TRACK_CAREERS.get(track, []):
            if item not in careers:
                careers.append(item)
    if level in (EducationLevel.ASSOCIATE, EducationLevel.BACHELOR, EducationLevel.MASTER, EducationLevel.PHD):
        if major is not None:
            for item in CAREER_UNLOCKS_BY_MAJOR.get(major, []):
                if item not in careers:
                    careers.append(item)
    return careers
