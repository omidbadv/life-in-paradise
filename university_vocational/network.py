"""Section A: University Network — types, campuses, faculties, budgets, governance & partnerships."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import DECIMAL_ZERO, I18nText, decimal_to_str, money

UNIVERSITY_TYPES = (
    "public",
    "private",
    "specialized",
    "technical_industrial",
    "medical",
    "arts",
    "humanities",
    "technology",
)


@dataclass
class Faculty:
    faculty_id: str
    name: I18nText
    major_ids: List[str] = field(default_factory=list)
    dean_name: str = ""
    capacity: int = 120

    def to_dict(self) -> Dict[str, Any]:
        return {
            "faculty_id": self.faculty_id,
            "name": self.name.to_dict(),
            "major_ids": list(self.major_ids),
            "dean_name": self.dean_name,
            "capacity": self.capacity,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Faculty":
        return cls(
            faculty_id=data["faculty_id"],
            name=I18nText.from_dict(data["name"]),
            major_ids=list(data.get("major_ids", [])),
            dean_name=data.get("dean_name", ""),
            capacity=int(data.get("capacity", 120)),
        )


@dataclass
class Campus:
    campus_id: str
    name: I18nText
    city: str
    is_branch: bool = False
    facilities: List[str] = field(default_factory=list)
    capacity: int = 500

    def to_dict(self) -> Dict[str, Any]:
        return {
            "campus_id": self.campus_id,
            "name": self.name.to_dict(),
            "city": self.city,
            "is_branch": self.is_branch,
            "facilities": list(self.facilities),
            "capacity": self.capacity,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Campus":
        return cls(
            campus_id=data["campus_id"],
            name=I18nText.from_dict(data["name"]),
            city=data["city"],
            is_branch=bool(data.get("is_branch", False)),
            facilities=list(data.get("facilities", [])),
            capacity=int(data.get("capacity", 500)),
        )


@dataclass
class IndustryPartnership:
    partner_id: str
    company_name: str
    sector: str
    internship_slots: int = 5
    annual_grant: Decimal = field(default_factory=lambda: DECIMAL_ZERO)

    def __post_init__(self) -> None:
        self.annual_grant = money(self.annual_grant)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "partner_id": self.partner_id,
            "company_name": self.company_name,
            "sector": self.sector,
            "internship_slots": self.internship_slots,
            "annual_grant": decimal_to_str(self.annual_grant),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IndustryPartnership":
        return cls(
            partner_id=data["partner_id"],
            company_name=data["company_name"],
            sector=data["sector"],
            internship_slots=int(data.get("internship_slots", 5)),
            annual_grant=money(data.get("annual_grant", "0.00")),
        )


@dataclass
class GovernanceProfile:
    president: str
    board_of_trustees: List[str] = field(default_factory=list)
    academic_senate_size: int = 12
    accreditation_status: str = "accredited"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "president": self.president,
            "board_of_trustees": list(self.board_of_trustees),
            "academic_senate_size": self.academic_senate_size,
            "accreditation_status": self.accreditation_status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GovernanceProfile":
        return cls(
            president=data["president"],
            board_of_trustees=list(data.get("board_of_trustees", [])),
            academic_senate_size=int(data.get("academic_senate_size", 12)),
            accreditation_status=data.get("accreditation_status", "accredited"),
        )


@dataclass
class University:
    university_id: str
    name: I18nText
    university_type: str
    academic_ranking: int
    admission_capacity: int
    enrolled_count: int
    tuition_per_semester: Decimal
    budget: Decimal
    min_high_school_gpa: Decimal
    campuses: List[Campus] = field(default_factory=list)
    faculties: List[Faculty] = field(default_factory=list)
    facilities: List[str] = field(default_factory=list)
    governance: GovernanceProfile = field(
        default_factory=lambda: GovernanceProfile(president="Dr. TBD")
    )
    partnerships: List[IndustryPartnership] = field(default_factory=list)
    tuition_revenue_collected: Decimal = field(default_factory=lambda: DECIMAL_ZERO)

    def __post_init__(self) -> None:
        if self.university_type not in UNIVERSITY_TYPES:
            raise ValueError(f"Unsupported university_type: {self.university_type}")
        self.tuition_per_semester = money(self.tuition_per_semester)
        self.budget = money(self.budget)
        self.min_high_school_gpa = money(self.min_high_school_gpa)
        self.tuition_revenue_collected = money(self.tuition_revenue_collected)

    @property
    def available_seats(self) -> int:
        return max(0, self.admission_capacity - self.enrolled_count)

    def offers_major(self, major_id: str) -> bool:
        return any(major_id in f.major_ids for f in self.faculties)

    def reserve_seat(self) -> None:
        if self.available_seats <= 0:
            raise ValueError(f"University {self.university_id} has no available seats")
        self.enrolled_count += 1

    def release_seat(self) -> None:
        if self.enrolled_count > 0:
            self.enrolled_count -= 1

    def collect_tuition(self, amount: Decimal) -> Decimal:
        amt = money(amount)
        if amt <= DECIMAL_ZERO:
            raise ValueError("Tuition amount must be positive")
        self.budget = money(self.budget + amt)
        self.tuition_revenue_collected = money(self.tuition_revenue_collected + amt)
        return self.budget

    def spend_budget(self, amount: Decimal, purpose: str = "operations") -> Decimal:
        amt = money(amount)
        if amt <= DECIMAL_ZERO:
            raise ValueError("Budget expense must be positive")
        if self.budget < amt:
            raise ValueError(
                f"Insufficient university budget for {purpose}: {self.budget} < {amt}"
            )
        self.budget = money(self.budget - amt)
        return self.budget

    def add_partnership(self, partnership: IndustryPartnership) -> None:
        self.partnerships.append(partnership)
        if partnership.annual_grant > DECIMAL_ZERO:
            self.budget = money(self.budget + partnership.annual_grant)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "university_id": self.university_id,
            "name": self.name.to_dict(),
            "university_type": self.university_type,
            "academic_ranking": self.academic_ranking,
            "admission_capacity": self.admission_capacity,
            "enrolled_count": self.enrolled_count,
            "tuition_per_semester": decimal_to_str(self.tuition_per_semester),
            "budget": decimal_to_str(self.budget),
            "min_high_school_gpa": decimal_to_str(self.min_high_school_gpa),
            "campuses": [c.to_dict() for c in self.campuses],
            "faculties": [f.to_dict() for f in self.faculties],
            "facilities": list(self.facilities),
            "governance": self.governance.to_dict(),
            "partnerships": [p.to_dict() for p in self.partnerships],
            "tuition_revenue_collected": decimal_to_str(self.tuition_revenue_collected),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "University":
        return cls(
            university_id=data["university_id"],
            name=I18nText.from_dict(data["name"]),
            university_type=data["university_type"],
            academic_ranking=int(data["academic_ranking"]),
            admission_capacity=int(data["admission_capacity"]),
            enrolled_count=int(data.get("enrolled_count", 0)),
            tuition_per_semester=money(data["tuition_per_semester"]),
            budget=money(data["budget"]),
            min_high_school_gpa=money(data.get("min_high_school_gpa", "2.50")),
            campuses=[Campus.from_dict(c) for c in data.get("campuses", [])],
            faculties=[Faculty.from_dict(f) for f in data.get("faculties", [])],
            facilities=list(data.get("facilities", [])),
            governance=GovernanceProfile.from_dict(data["governance"]),
            partnerships=[
                IndustryPartnership.from_dict(p) for p in data.get("partnerships", [])
            ],
            tuition_revenue_collected=money(
                data.get("tuition_revenue_collected", "0.00")
            ),
        )


class UniversityNetwork:
    """Registry and manager for all universities across all 8 institutional types."""

    def __init__(self, universities: Optional[Dict[str, University]] = None) -> None:
        self.universities: Dict[str, University] = universities or {}

    def register(self, university: University) -> None:
        self.universities[university.university_id] = university

    def get(self, university_id: str) -> University:
        if university_id not in self.universities:
            raise KeyError(f"Unknown university_id: {university_id}")
        return self.universities[university_id]

    def find_by_type(self, university_type: str) -> List[University]:
        return [
            u for u in self.universities.values() if u.university_type == university_type
        ]

    def find_offering_major(self, major_id: str) -> List[University]:
        return sorted(
            [u for u in self.universities.values() if u.offers_major(major_id)],
            key=lambda u: u.academic_ranking,
        )

    def total_budget(self) -> Decimal:
        total = DECIMAL_ZERO
        for uni in self.universities.values():
            total = money(total + uni.budget)
        return total

    def to_dict(self) -> Dict[str, Any]:
        return {
            "universities": {
                uid: uni.to_dict() for uid, uni in self.universities.items()
            }
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UniversityNetwork":
        universities = {
            uid: University.from_dict(udata)
            for uid, udata in data.get("universities", {}).items()
        }
        return cls(universities=universities)


def build_default_university_network() -> UniversityNetwork:
    """Create the default Paradise University Network spanning all 8 types."""
    net = UniversityNetwork()

    net.register(
        University(
            university_id="uni_paradise_public",
            name=I18nText("Paradise National University", "دانشگاه ملی بهشت"),
            university_type="public",
            academic_ranking=1,
            admission_capacity=2000,
            enrolled_count=1420,
            tuition_per_semester=money("1200.00"),
            budget=money("8500000.00"),
            min_high_school_gpa=money("3.20"),
            campuses=[
                Campus(
                    "cmp_pn_main",
                    I18nText("Central Campus", "پردیس مرکزی"),
                    "Paradise City",
                    False,
                    ["central_library", "dormitory", "dining_hall", "sports_complex", "research_labs"],
                    1400,
                ),
                Campus(
                    "cmp_pn_north",
                    I18nText("North Branch", "شعبه شمال"),
                    "North Harbor",
                    True,
                    ["study_hall", "cafe", "computer_lab"],
                    600,
                ),
            ],
            faculties=[
                Faculty("fac_science", I18nText("Faculty of Sciences", "دانشکده علوم پایه"), ["biology", "chemistry", "physics", "mathematics", "environmental_science"], "Dr. Sara Karimi", 400),
                Faculty("fac_eng", I18nText("Faculty of Engineering", "دانشکده مهندسی"), ["computer_science", "software_engineering", "electrical_engineering", "mechanical_engineering", "civil_engineering", "industrial_engineering", "aerospace_engineering"], "Dr. Amir Hosseini", 600),
                Faculty("fac_social", I18nText("Faculty of Social & Economic Studies", "دانشکده علوم اجتماعی و اقتصاد"), ["psychology", "law", "educational_sciences", "social_sciences", "economics", "management", "accounting", "tourism"], "Dr. Maryam Nouri", 500),
                Faculty("fac_agri", I18nText("Faculty of Agriculture & Sports", "دانشکده کشاورزی و علوم ورزشی"), ["agriculture", "sports_sciences"], "Dr. Reza Rahimi", 250),
            ],
            facilities=["central_library", "dormitory", "dining_hall", "cafe", "study_hall", "innovation_hub"],
            governance=GovernanceProfile("Dr. Farhad Moradi", ["Ministry of Science", "City Council", "Alumni Chair"], 18, "national_tier_1"),
            partnerships=[
                IndustryPartnership("pt_paradise_tech", "Paradise Cloud Corp", "technology", 12, money("150000.00")),
                IndustryPartnership("pt_green_agri", "GreenValley Agro", "agriculture", 6, money("45000.00")),
            ],
        )
    )

    net.register(
        University(
            university_id="uni_harbor_private",
            name=I18nText("Harbor International Private University", "دانشگاه بین‌المللی غیردولتی بندر"),
            university_type="private",
            academic_ranking=3,
            admission_capacity=900,
            enrolled_count=610,
            tuition_per_semester=money("3800.00"),
            budget=money("4200000.00"),
            min_high_school_gpa=money("2.70"),
            campuses=[
                Campus("cmp_hp_main", I18nText("Harbor Campus", "پردیس بندر"), "South Bay", False, ["library", "cafe", "business_incubator", "dormitory"], 900)
            ],
            faculties=[
                Faculty("fac_biz", I18nText("Business & Law School", "دانشکده مدیریت و حقوق"), ["management", "accounting", "economics", "law", "tourism", "foreign_languages"], "Dr. Elena Brooks", 450),
                Faculty("fac_cs_priv", I18nText("Digital Computing College", "دانشکده رایانش دیجیتال"), ["computer_science", "software_engineering", "psychology"], "Dr. David Chen", 450),
            ],
            facilities=["library", "dormitory", "cafe", "career_center", "incubator"],
            governance=GovernanceProfile("Dr. Claire Bennett", ["Private Endowment Board", "Industry Advisory"], 10, "accredited"),
            partnerships=[
                IndustryPartnership("pt_fin_group", "Harbor Finance Group", "finance", 10, money("120000.00")),
            ],
        )
    )

    net.register(
        University(
            university_id="uni_polytech_ind",
            name=I18nText("Paradise Industrial & Technical University", "دانشگاه صنعتی و فنی بهشت"),
            university_type="technical_industrial",
            academic_ranking=2,
            admission_capacity=1200,
            enrolled_count=980,
            tuition_per_semester=money("1650.00"),
            budget=money("6100000.00"),
            min_high_school_gpa=money("3.10"),
            campuses=[
                Campus("cmp_pi_main", I18nText("Industrial Campus", "پردیس صنعتی"), "Paradise City", False, ["robotics_lab", "wind_tunnel", "workshops", "dormitory"], 1200)
            ],
            faculties=[
                Faculty("fac_ind_eng", I18nText("Core Engineering Faculty", "دانشکده مهندسی کاربردی"), ["electrical_engineering", "mechanical_engineering", "civil_engineering", "industrial_engineering", "aerospace_engineering", "architecture"], "Dr. Behzad Jalali", 800),
                Faculty("fac_applied_sci", I18nText("Applied Sciences", "دانشکده علوم کاربردی"), ["mathematics", "physics", "chemistry", "environmental_science"], "Dr. Mina Tavakoli", 400),
            ],
            facilities=["heavy_workshops", "robotics_lab", "library", "dormitory", "dining_hall"],
            governance=GovernanceProfile("Dr. Kamran Tehrani", ["Industrial Chamber", "Engineering Guild"], 14, "national_tier_1"),
            partnerships=[
                IndustryPartnership("pt_aero", "Skyline Aerospace Ltd", "aerospace", 8, money("200000.00")),
            ],
        )
    )

    net.register(
        University(
            university_id="uni_tech_institute",
            name=I18nText("Institute of Future Technology", "مؤسسه فناوری‌های آینده"),
            university_type="technology",
            academic_ranking=2,
            admission_capacity=750,
            enrolled_count=590,
            tuition_per_semester=money("2900.00"),
            budget=money("5300000.00"),
            min_high_school_gpa=money("3.15"),
            campuses=[
                Campus("cmp_ti_main", I18nText("Tech Park Campus", "پردیس پارک فناوری"), "Innovation District", False, ["ai_lab", "cloud_cluster", "study_hall", "cafe"], 750)
            ],
            faculties=[
                Faculty("fac_computing", I18nText("School of Computing", "دانشکده علوم رایانه"), ["computer_science", "software_engineering", "electrical_engineering", "mathematics", "industrial_engineering"], "Dr. Nima Farahani", 750),
            ],
            facilities=["ai_lab", "maker_space", "study_hall", "cafe", "startup_accelerator"],
            governance=GovernanceProfile("Dr. Ladan Sadeghi", ["Tech Venture Board", "Faculty Council"], 9, "accredited"),
            partnerships=[
                IndustryPartnership("pt_nexus", "Nexus Software Labs", "software", 15, money("250000.00")),
            ],
        )
    )

    net.register(
        University(
            university_id="uni_medical_paradise",
            name=I18nText("Paradise University of Medical Sciences", "دانشگاه علوم پزشکی بهشت"),
            university_type="medical",
            academic_ranking=1,
            admission_capacity=800,
            enrolled_count=690,
            tuition_per_semester=money("2400.00"),
            budget=money("9400000.00"),
            min_high_school_gpa=money("3.50"),
            campuses=[
                Campus("cmp_mp_main", I18nText("Hospital & Medical Campus", "پردیس بیمارستان و پزشکی"), "Paradise City", False, ["teaching_hospital", "anatomy_lab", "pharmacy_lab", "dormitory"], 800)
            ],
            faculties=[
                Faculty("fac_med", I18nText("Medical & Health Faculty", "دانشکده پزشکی و سلامت"), ["medicine", "nursing", "pharmacy", "dentistry", "laboratory_sciences", "biology", "psychology"], "Dr. Hassan Alavi", 800),
            ],
            facilities=["teaching_hospital", "simulation_ward", "central_library", "dormitory", "dining_hall"],
            governance=GovernanceProfile("Dr. Zahra Mansouri", ["Health Ministry", "Hospital Directors"], 16, "national_tier_1"),
            partnerships=[
                IndustryPartnership("pt_pharma", "VitalCare Pharmaceuticals", "healthcare", 10, money("180000.00")),
            ],
        )
    )

    net.register(
        University(
            university_id="uni_arts_academy",
            name=I18nText("Paradise Academy of Arts & Design", "آکادمی هنر و طراحی بهشت"),
            university_type="arts",
            academic_ranking=4,
            admission_capacity=450,
            enrolled_count=310,
            tuition_per_semester=money("2600.00"),
            budget=money("2100000.00"),
            min_high_school_gpa=money("2.60"),
            campuses=[
                Campus("cmp_aa_main", I18nText("Creative Arts Quarter", "پردیس هنرهای خلاق"), "Old Town", False, ["music_studio", "cinema_hall", "art_galleries", "cafe"], 450)
            ],
            faculties=[
                Faculty("fac_arts", I18nText("Fine Arts & Media", "دانشکده هنرهای زیبا و رسانه"), ["architecture", "music", "visual_arts", "cinema"], "Dr. Shiva Rastegar", 450),
            ],
            facilities=["recording_studio", "screening_room", "exhibition_gallery", "cafe"],
            governance=GovernanceProfile("Dr. Cyrus Bahrami", ["Arts Guild", "Cultural Foundation"], 8, "accredited"),
            partnerships=[
                IndustryPartnership("pt_studio", "Horizon Media Studios", "media", 6, money("60000.00")),
            ],
        )
    )

    net.register(
        University(
            university_id="uni_humanities",
            name=I18nText("Paradise Humanities & Letters University", "دانشگاه علوم انسانی و ادبیات بهشت"),
            university_type="humanities",
            academic_ranking=3,
            admission_capacity=650,
            enrolled_count=480,
            tuition_per_semester=money("1350.00"),
            budget=money("2900000.00"),
            min_high_school_gpa=money("2.80"),
            campuses=[
                Campus("cmp_hm_main", I18nText("Letters Campus", "پردیس ادبیات"), "West Garden", False, ["rare_books_library", "language_lab", "lecture_hall"], 650)
            ],
            faculties=[
                Faculty("fac_hum", I18nText("Humanities & Languages", "دانشکده علوم انسانی و زبان‌ها"), ["linguistics", "literature", "foreign_languages", "educational_sciences", "social_sciences", "law", "psychology"], "Dr. Parviz Hakimi", 650),
            ],
            facilities=["rare_books_library", "language_lab", "study_hall", "cafe"],
            governance=GovernanceProfile("Dr. Nasrin Keshavarz", ["Cultural Council", "Faculty Senate"], 11, "accredited"),
            partnerships=[
                IndustryPartnership("pt_press", "Paradise Academic Press", "publishing", 5, money("35000.00")),
            ],
        )
    )

    net.register(
        University(
            university_id="uni_specialized_eco",
            name=I18nText("Specialized University of Environment, Agro & Tourism", "دانشگاه تخصصی محیط‌زیست، کشاورزی و گردشگری"),
            university_type="specialized",
            academic_ranking=3,
            admission_capacity=500,
            enrolled_count=340,
            tuition_per_semester=money("1800.00"),
            budget=money("3100000.00"),
            min_high_school_gpa=money("2.75"),
            campuses=[
                Campus("cmp_se_main", I18nText("Eco Research Campus", "پردیس پژوهشی محیط‌زیست"), "Green Valley", False, ["greenhouse", "eco_lab", "sports_field", "dormitory"], 500)
            ],
            faculties=[
                Faculty("fac_spec", I18nText("Applied Sustainability", "دانشکده پایداری کاربردی"), ["environmental_science", "agriculture", "tourism", "sports_sciences", "biology"], "Dr. Ali Zamani", 500),
            ],
            facilities=["greenhouse", "eco_monitoring_station", "sports_field", "library", "dormitory"],
            governance=GovernanceProfile("Dr. Fatemeh Shirazi", ["Tourism Board", "Environmental Trust"], 9, "accredited"),
            partnerships=[
                IndustryPartnership("pt_eco_tour", "Paradise Eco Tours", "tourism", 8, money("50000.00")),
            ],
        )
    )

    return net
