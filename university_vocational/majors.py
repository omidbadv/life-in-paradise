"""Section B: Data-driven Academic Majors Catalog (all 34 required majors)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .core import I18nText, decimal_to_str, money


@dataclass
class CourseDef:
    course_code: str
    title: I18nText
    units: int
    semester: int
    prerequisites: List[str] = field(default_factory=list)
    skills_granted: Dict[str, int] = field(default_factory=dict)
    is_core: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "course_code": self.course_code,
            "title": self.title.to_dict(),
            "units": self.units,
            "semester": self.semester,
            "prerequisites": list(self.prerequisites),
            "skills_granted": dict(self.skills_granted),
            "is_core": self.is_core,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CourseDef":
        return cls(
            course_code=data["course_code"],
            title=I18nText.from_dict(data["title"]),
            units=int(data["units"]),
            semester=int(data["semester"]),
            prerequisites=list(data.get("prerequisites", [])),
            skills_granted=dict(data.get("skills_granted", {})),
            is_core=bool(data.get("is_core", True)),
        )


@dataclass
class MajorDef:
    major_id: str
    name: I18nText
    domain: str
    duration_semesters: int
    degree_levels: List[str]
    admission_capacity: int
    tuition_per_semester: Decimal
    courses: List[CourseDef]
    output_skills: List[str]
    career_opportunities: List[str]

    def __post_init__(self) -> None:
        self.tuition_per_semester = money(self.tuition_per_semester)

    def get_course(self, course_code: str) -> CourseDef:
        for c in self.courses:
            if c.course_code == course_code:
                return c
        raise KeyError(f"Course {course_code} not found in major {self.major_id}")

    def total_units(self) -> int:
        return sum(c.units for c in self.courses)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "major_id": self.major_id,
            "name": self.name.to_dict(),
            "domain": self.domain,
            "duration_semesters": self.duration_semesters,
            "degree_levels": list(self.degree_levels),
            "admission_capacity": self.admission_capacity,
            "tuition_per_semester": decimal_to_str(self.tuition_per_semester),
            "courses": [c.to_dict() for c in self.courses],
            "output_skills": list(self.output_skills),
            "career_opportunities": list(self.career_opportunities),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MajorDef":
        return cls(
            major_id=data["major_id"],
            name=I18nText.from_dict(data["name"]),
            domain=data["domain"],
            duration_semesters=int(data["duration_semesters"]),
            degree_levels=list(data["degree_levels"]),
            admission_capacity=int(data["admission_capacity"]),
            tuition_per_semester=money(data["tuition_per_semester"]),
            courses=[CourseDef.from_dict(c) for c in data.get("courses", [])],
            output_skills=list(data.get("output_skills", [])),
            career_opportunities=list(data.get("career_opportunities", [])),
        )


def _make_major(
    major_id: str,
    en: str,
    fa: str,
    domain: str,
    semesters: int,
    levels: List[str],
    capacity: int,
    tuition: str,
    prefix: str,
    c1: Tuple[str, str],
    c2: Tuple[str, str],
    c3: Tuple[str, str],
    c4: Tuple[str, str],
    skills: List[str],
    careers: List[str],
) -> MajorDef:
    """Build a structured major entry with a realistic 4-course prerequisite chain."""
    s0 = skills[0] if skills else "analysis"
    s1 = skills[1] if len(skills) > 1 else s0
    s2 = skills[2] if len(skills) > 2 else s1
    courses = [
        CourseDef(
            course_code=f"{prefix}101",
            title=I18nText(c1[0], c1[1]),
            units=3,
            semester=1,
            prerequisites=[],
            skills_granted={s0: 15},
        ),
        CourseDef(
            course_code=f"{prefix}201",
            title=I18nText(c2[0], c2[1]),
            units=4,
            semester=2,
            prerequisites=[f"{prefix}101"],
            skills_granted={s0: 15, s1: 15},
        ),
        CourseDef(
            course_code=f"{prefix}301",
            title=I18nText(c3[0], c3[1]),
            units=3,
            semester=3,
            prerequisites=[f"{prefix}201"],
            skills_granted={s1: 15, s2: 15},
        ),
        CourseDef(
            course_code=f"{prefix}401",
            title=I18nText(c4[0], c4[1]),
            units=4,
            semester=4,
            prerequisites=[f"{prefix}301"],
            skills_granted={s2: 20, "research": 10},
        ),
    ]
    return MajorDef(
        major_id=major_id,
        name=I18nText(en, fa),
        domain=domain,
        duration_semesters=semesters,
        degree_levels=levels,
        admission_capacity=capacity,
        tuition_per_semester=money(tuition),
        courses=courses,
        output_skills=skills,
        career_opportunities=careers,
    )


def build_default_major_catalog() -> Dict[str, MajorDef]:
    """Return all 34 required academic majors keyed by `major_id`."""
    specs = [
        ("psychology", "Psychology", "روان‌شناسی", "humanities", 8, ["bachelor", "master", "phd"], 90, "1500.00", "PSY", ("General Psychology", "روان‌شناسی عمومی"), ("Developmental Psychology", "روان‌شناسی رشد"), ("Cognitive Psychology", "روان‌شناسی شناختی"), ("Clinical Assessment", "ارزیابی بالینی"), ["counseling", "research", "empathy"], ["counselor", "hr_specialist", "research_psychologist"]),
        ("law", "Law", "حقوق", "humanities", 8, ["bachelor", "master", "phd"], 100, "1600.00", "LAW", ("Introduction to Law", "مقدمه علم حقوق"), ("Civil Law", "حقوق مدنی"), ("Criminal Law", "حقوق جزا"), ("Legal Practice & Moot Court", "کارورزی و دادگاه صوری"), ["legal_analysis", "contract_law", "advocacy"], ["lawyer", "legal_advisor", "judge_trainee"]),
        ("educational_sciences", "Educational Sciences", "علوم تربیتی", "humanities", 8, ["bachelor", "master", "phd"], 80, "1200.00", "EDU", ("Foundations of Education", "مبانی آموزش"), ("Curriculum Design", "طراحی برنامه درسی"), ("Educational Psychology", "روان‌شناسی تربیتی"), ("Instructional Evaluation", "ارزشیابی آموزشی"), ["teaching", "curriculum_design", "assessment"], ["teacher", "instructional_designer", "school_advisor"]),
        ("social_sciences", "Social Sciences", "علوم اجتماعی", "humanities", 8, ["bachelor", "master", "phd"], 85, "1200.00", "SOC", ("Introduction to Sociology", "مبانی جامعه‌شناسی"), ("Social Research Methods", "روش تحقیق اجتماعی"), ("Urban Studies", "مطالعات شهری"), ("Social Policy Analysis", "تحلیل سیاست‌های اجتماعی"), ["social_research", "statistics", "policy_analysis"], ["sociologist", "policy_analyst", "community_manager"]),
        ("economics", "Economics", "اقتصاد", "business", 8, ["bachelor", "master", "phd"], 95, "1450.00", "ECO", ("Microeconomics", "اقتصاد خرد"), ("Macroeconomics", "اقتصاد کلان"), ("Econometrics", "اقتصادسنجی"), ("Public Finance", "مالیه عمومی"), ["economic_modeling", "data_analysis", "forecasting"], ["economist", "financial_analyst", "market_researcher"]),
        ("management", "Management", "مدیریت", "business", 8, ["bachelor", "master", "phd"], 120, "1550.00", "MGT", ("Principles of Management", "اصول مدیریت"), ("Organizational Behavior", "رفتار سازمانی"), ("Operations Management", "مدیریت عملیات"), ("Strategic Management", "مدیریت استراتژیک"), ["leadership", "management", "strategy"], ["project_manager", "operations_manager", "business_consultant"]),
        ("accounting", "Accounting", "حسابداری", "business", 8, ["bachelor", "master"], 110, "1450.00", "ACC", ("Financial Accounting", "حسابداری مالی"), ("Cost Accounting", "حسابداری صنعتی"), ("Auditing", "حسابرسی"), ("Tax Accounting", "حسابداری مالیاتی"), ["accounting", "auditing", "financial_reporting"], ["accountant", "auditor", "tax_specialist"]),
        ("computer_science", "Computer Science", "علوم رایانه", "computing", 8, ["bachelor", "master", "phd"], 110, "2100.00", "CSC", ("Programming Fundamentals", "مبانی برنامه‌نویسی"), ("Data Structures & Algorithms", "ساختمان داده و الگوریتم"), ("Operating Systems", "سیستم‌های عامل"), ("Artificial Intelligence", "هوش مصنوعی"), ["programming", "algorithms", "ai_ml"], ["software_developer", "data_scientist", "ai_engineer"]),
        ("software_engineering", "Software Engineering", "مهندسی نرم‌افزار", "computing", 8, ["bachelor", "master", "phd"], 120, "2200.00", "SWE", ("Software Programming", "برنامه‌نویسی نرم‌افزار"), ("Software Architecture", "معماری نرم‌افزار"), ("Databases & APIs", "پایگاه داده و رابط‌ها"), ("Software Quality & DevOps", "کیفیت نرم‌افزار و دواپس"), ["programming", "software_architecture", "testing"], ["software_engineer", "backend_developer", "qa_engineer"]),
        ("electrical_engineering", "Electrical Engineering", "مهندسی برق", "engineering", 8, ["bachelor", "master", "phd"], 90, "1950.00", "EEE", ("Circuit Theory", "نظریه مدارها"), ("Electronics", "الکترونیک"), ("Signals & Systems", "سیگنال‌ها و سیستم‌ها"), ("Control & Power Systems", "سیستم‌های کنترل و قدرت"), ["electronics", "circuit_design", "control_systems"], ["electrical_engineer", "embedded_engineer", "power_engineer"]),
        ("mechanical_engineering", "Mechanical Engineering", "مهندسی مکانیک", "engineering", 8, ["bachelor", "master", "phd"], 90, "1900.00", "MEC", ("Statics & Dynamics", "استاتیک و دینامیک"), ("Thermodynamics", "ترمودینامیک"), ("Fluid Mechanics", "مکانیک سیالات"), ("Machine Design", "طراحی اجزا و ماشین"), ["mechanics", "cad_design", "thermodynamics"], ["mechanical_engineer", "hvac_engineer", "manufacturing_engineer"]),
        ("civil_engineering", "Civil Engineering", "مهندسی عمران", "engineering", 8, ["bachelor", "master", "phd"], 95, "1850.00", "CIV", ("Engineering Mechanics", "مکانیک مهندسی"), ("Structural Analysis", "تحلیل سازه‌ها"), ("Geotechnical Engineering", "مهندسی ژئوتکنیک"), ("Construction Management", "مدیریت ساخت"), ["structural_design", "surveying", "project_planning"], ["civil_engineer", "site_engineer", "structural_engineer"]),
        ("industrial_engineering", "Industrial Engineering", "مهندسی صنایع", "engineering", 8, ["bachelor", "master", "phd"], 85, "1800.00", "IND", ("Engineering Statistics", "آمار مهندسی"), ("Operations Research", "تحقیق در عملیات"), ("Supply Chain Systems", "سیستم‌های زنجیره تأمین"), ("Quality Engineering", "مهندسی کیفیت"), ["optimization", "supply_chain", "quality_control"], ["industrial_engineer", "supply_chain_analyst", "process_engineer"]),
        ("aerospace_engineering", "Aerospace Engineering", "مهندسی هوافضا", "engineering", 8, ["bachelor", "master", "phd"], 50, "2400.00", "AER", ("Intro to Aerospace", "آشنایی با هوافضا"), ("Aerodynamics", "آیرودینامیک"), ("Propulsion Systems", "سیستم‌های پیشرانش"), ("Flight Dynamics", "دینامیک پرواز"), ["aerodynamics", "propulsion", "cad_design"], ["aerospace_engineer", "flight_test_engineer", "systems_engineer"]),
        ("medicine", "Medicine", "پزشکی", "medical", 14, ["doctorate_md", "residency"], 60, "2800.00", "MED", ("Human Anatomy", "آناتومی انسان"), ("Medical Physiology", "فیزیولوژی پزشکی"), ("Pathology", "پاتولوژی"), ("Clinical Rotations", "کارورزی بالینی"), ["clinical_diagnosis", "patient_care", "medical_ethics"], ["physician", "surgeon_trainee", "clinical_researcher"]),
        ("nursing", "Nursing", "پرستاری", "medical", 8, ["bachelor", "master"], 80, "1700.00", "NUR", ("Nursing Fundamentals", "مبانی پرستاری"), ("Medical-Surgical Nursing", "پرستاری داخلی جراحی"), ("Pharmacology for Nurses", "داروشناسی پرستاری"), ("Critical Care Practicum", "کارورزی مراقبت ویژه"), ["patient_care", "triage", "clinical_safety"], ["registered_nurse", "icu_nurse", "clinic_coordinator"]),
        ("pharmacy", "Pharmacy", "داروسازی", "medical", 12, ["doctorate_pharmd", "phd"], 55, "2500.00", "PHR", ("Pharmaceutical Chemistry", "شیمی دارویی"), ("Pharmacology", "داروشناسی"), ("Pharmaceutics", "داروسازی کاربردی"), ("Clinical Pharmacy", "داروسازی بالینی"), ["pharmacology", "compounding", "drug_safety"], ["pharmacist", "formulation_scientist", "clinical_pharmacist"]),
        ("dentistry", "Dentistry", "دندان‌پزشکی", "medical", 12, ["doctorate_dds", "specialty"], 45, "2700.00", "DEN", ("Oral Anatomy", "آناتومی دهان و دندان"), ("Dental Materials", "مواد دندانی"), ("Restorative Dentistry", "دندان‌پزشکی ترمیمی"), ("Clinical Dentistry", "درمان بالینی دندان"), ["dental_care", "oral_surgery_basics", "patient_care"], ["dentist", "orthodontist_trainee", "clinic_director"]),
        ("laboratory_sciences", "Laboratory Sciences", "علوم آزمایشگاهی", "medical", 8, ["bachelor", "master"], 70, "1650.00", "LAB", ("Clinical Biochemistry", "بیوشیمی بالینی"), ("Hematology", "هماتولوژی"), ("Microbiology", "میکروب‌شناسی"), ("Diagnostic Lab Practicum", "کارآموزی تشخیص طبی"), ["lab_diagnostics", "biosafety", "microscopy"], ["lab_technologist", "diagnostic_analyst", "quality_lab_lead"]),
        ("biology", "Biology", "زیست‌شناسی", "science", 8, ["bachelor", "master", "phd"], 80, "1400.00", "BIO", ("Cell Biology", "زیست‌شناسی سلولی"), ("Genetics", "ژنتیک"), ("Ecology", "بوم‌شناسی"), ("Molecular Biology Lab", "آزمایشگاه زیست مولکولی"), ["biology_research", "lab_diagnostics", "data_analysis"], ["biologist", "biotech_associate", "conservationist"]),
        ("chemistry", "Chemistry", "شیمی", "science", 8, ["bachelor", "master", "phd"], 75, "1450.00", "CHM", ("General Chemistry", "شیمی عمومی"), ("Organic Chemistry", "شیمی آلی"), ("Analytical Chemistry", "شیمی تجزیه"), ("Physical Chemistry Lab", "آزمایشگاه شیمی فیزیک"), ["chemical_analysis", "lab_safety", "synthesis"], ["chemist", "quality_analyst", "materials_researcher"]),
        ("physics", "Physics", "فیزیک", "science", 8, ["bachelor", "master", "phd"], 65, "1400.00", "PHY", ("Classical Mechanics", "مکانیک کلاسیک"), ("Electromagnetism", "الکترومغناطیس"), ("Quantum Physics", "فیزیک کوانتوم"), ("Experimental Physics", "فیزیک تجربی"), ["physics_modeling", "mathematics", "instrumentation"], ["physicist", "optics_engineer", "data_analyst"]),
        ("mathematics", "Mathematics", "ریاضیات", "science", 8, ["bachelor", "master", "phd"], 70, "1300.00", "MTH", ("Calculus & Linear Algebra", "حسابان و جبر خطی"), ("Differential Equations", "معادلات دیفرانسیل"), ("Probability & Statistics", "احتمال و آمار"), ("Numerical Analysis", "آنالیز عددی"), ["mathematics", "statistics", "modeling"], ["actuary", "quantitative_analyst", "statistician"]),
        ("agriculture", "Agriculture", "کشاورزی", "specialized", 8, ["bachelor", "master", "phd"], 75, "1250.00", "AGR", ("Soil Science", "خاک‌شناسی"), ("Crop Production", "زراعت"), ("Irrigation Engineering", "آبیاری"), ("Sustainable Agribusiness", "کشاورزی پایدار"), ["agronomy", "irrigation", "sustainability"], ["agronomist", "farm_manager", "soil_specialist"]),
        ("architecture", "Architecture", "معماری", "arts", 8, ["bachelor", "master"], 70, "2000.00", "ARC", ("Architectural Drawing", "ترسیم معماری"), ("Design Studio I", "کارگاه طراحی ۱"), ("Building Technology", "فناوری ساختمان"), ("Urban Design Studio", "کارگاه طراحی شهری"), ["design", "cad_design", "urban_planning"], ["architect", "interior_designer", "urban_planner"]),
        ("music", "Music", "موسیقی", "arts", 8, ["bachelor", "master"], 50, "1900.00", "MUS", ("Music Theory", "تئوری موسیقی"), ("Ear Training & Solfege", "تربیت شنوایی و سلفژ"), ("Harmony & Counterpoint", "هارمونی و کنترپوان"), ("Performance & Composition", "اجرا و آهنگسازی"), ["music", "composition", "performance"], ["musician", "composer", "music_instructor"]),
        ("visual_arts", "Visual Arts", "هنرهای تجسمی", "arts", 8, ["bachelor", "master"], 55, "1800.00", "ART", ("Drawing & Composition", "طراحی و ترکیب‌بندی"), ("Color Theory", "نظریه رنگ"), ("Digital Illustration", "تصویرسازی دیجیتال"), ("Exhibition Portfolio", "نمونه‌کار نمایشگاهی"), ["design", "illustration", "visual_storytelling"], ["graphic_designer", "illustrator", "art_director"]),
        ("cinema", "Cinema", "سینما", "arts", 8, ["bachelor", "master"], 50, "2050.00", "CIN", ("Film History & Language", "تاریخ و زبان سینما"), ("Cinematography", "فیلم‌برداری"), ("Directing & Screenwriting", "کارگردانی و فیلمنامه‌نویسی"), ("Post-Production & Editing", "تدوین و پساتولید"), ["filmmaking", "editing", "storytelling"], ["film_director", "editor", "cinematographer"]),
        ("linguistics", "Linguistics", "زبان‌شناسی", "humanities", 8, ["bachelor", "master", "phd"], 60, "1300.00", "LIN", ("Phonetics & Phonology", "آواشناسی و واج‌شناسی"), ("Morphology & Syntax", "صرف و نحو"), ("Semantics", "معنی‌شناسی"), ("Applied Linguistics", "زبان‌شناسی کاربردی"), ["linguistics", "translation", "language_analysis"], ["linguist", "localization_specialist", "nlp_annotator"]),
        ("literature", "Literature", "ادبیات", "humanities", 8, ["bachelor", "master", "phd"], 70, "1200.00", "LIT", ("Literary Theory", "نظریه ادبی"), ("Classical Literature", "ادبیات کلاسیک"), ("Modern Literature", "ادبیات معاصر"), ("Creative Writing & Criticism", "نویسندگی خلاق و نقد"), ["writing", "editing", "critical_analysis"], ["writer", "editor", "literary_critic"]),
        ("foreign_languages", "Foreign Languages", "زبان‌های خارجی", "humanities", 8, ["bachelor", "master"], 85, "1400.00", "FLG", ("Intermediate Grammar", "دستور زبان متوسط"), ("Oral Communication", "مکالمه و بیان شفاهی"), ("Translation Workshop", "کارگاه ترجمه"), ("Intercultural Studies", "مطالعات میان‌فرهنگی"), ["translation", "communication", "intercultural"], ["translator", "interpreter", "language_teacher"]),
        ("tourism", "Tourism", "گردشگری", "specialized", 8, ["bachelor", "master"], 80, "1400.00", "TOU", ("Tourism Principles", "مبانی گردشگری"), ("Hospitality Management", "مدیریت هتلداری"), ("Tour Guiding & Heritage", "راهنمای تور و میراث"), ("Destination Marketing", "بازاریابی مقصد"), ["tourism", "hospitality", "customer_service"], ["tour_guide", "hotel_manager", "travel_consultant"]),
        ("sports_sciences", "Sports Sciences", "علوم ورزشی", "specialized", 8, ["bachelor", "master", "phd"], 75, "1350.00", "SPT", ("Exercise Physiology", "فیزیولوژی ورزشی"), ("Kinesiology", "حرکت‌شناسی"), ("Coaching Methodology", "اصول مربیگری"), ("Sports Rehabilitation", "بازتوانی ورزشی"), ["coaching", "fitness_training", "biomechanics"], ["coach", "fitness_trainer", "sports_coordinator"]),
        ("environmental_science", "Environmental Science", "علوم محیط‌زیست", "specialized", 8, ["bachelor", "master", "phd"], 70, "1500.00", "ENV", ("Ecology & Ecosystems", "بوم‌شناسی و اکوسیستم"), ("Environmental Chemistry", "شیمی محیط‌زیست"), ("Pollution Control", "کنترل آلودگی"), ("Climate Impact Assessment", "ارزیابی اثرات اقلیمی"), ["sustainability", "environmental_monitoring", "policy_analysis"], ["environmental_analyst", "conservation_officer", "sustainability_consultant"]),
    ]
    return {s[0]: _make_major(*s) for s in specs}


REQUIRED_34_MAJORS = tuple(build_default_major_catalog().keys())
