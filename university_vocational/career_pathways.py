"""Section G: Education-to-Employment Pathway — eligibility, interviews, salary scaling, resumes & reskilling."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from .academics import AcademicManager
from .core import AccessibilityManager, CharacterProfile, decimal_to_str, money
from .languages import LEVEL_RANK, LanguageEducationManager


@dataclass
class JobPosting:
    job_id: str
    title: str
    company: str
    sector: str
    base_salary: Decimal
    required_major_ids: List[str] = field(default_factory=list)
    required_skills: Dict[str, int] = field(default_factory=dict)
    required_language: Optional[str] = None
    min_language_level: str = "intermediate"
    required_vocational_area: Optional[str] = None
    is_internship: bool = False

    def __post_init__(self) -> None:
        self.base_salary = money(self.base_salary)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "title": self.title,
            "company": self.company,
            "sector": self.sector,
            "base_salary": decimal_to_str(self.base_salary),
            "required_major_ids": list(self.required_major_ids),
            "required_skills": dict(self.required_skills),
            "required_language": self.required_language,
            "min_language_level": self.min_language_level,
            "required_vocational_area": self.required_vocational_area,
            "is_internship": self.is_internship,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "JobPosting":
        return cls(
            job_id=data["job_id"],
            title=data["title"],
            company=data["company"],
            sector=data["sector"],
            base_salary=money(data["base_salary"]),
            required_major_ids=list(data.get("required_major_ids", [])),
            required_skills=dict(data.get("required_skills", {})),
            required_language=data.get("required_language"),
            min_language_level=data.get("min_language_level", "intermediate"),
            required_vocational_area=data.get("required_vocational_area"),
            is_internship=bool(data.get("is_internship", False)),
        )


@dataclass
class Resume:
    character_id: str
    name: str
    degrees: List[Dict[str, str]]
    certificates: List[str]
    language_certificates: Dict[str, str]
    skills: Dict[str, int]
    work_history: List[Dict[str, str]]
    summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "degrees": list(self.degrees),
            "certificates": list(self.certificates),
            "language_certificates": dict(self.language_certificates),
            "skills": dict(self.skills),
            "work_history": list(self.work_history),
            "summary": self.summary,
        }

    def render_text(self, lang: str = "en") -> str:
        header = "رزومه حرفه‌ای" if lang.startswith("fa") else "Professional Resume"
        lines = [
            f"{header}: {self.name}",
            f"Summary: {self.summary}" if self.summary else "",
            f"Degrees ({len(self.degrees)}): "
            + ", ".join(f"{d['degree_level']} in {d['major_id']} (GPA {d['gpa']})" for d in self.degrees),
            f"Certificates ({len(self.certificates)}): " + ", ".join(self.certificates),
            f"Languages: " + ", ".join(f"{k}:{v}" for k, v in self.language_certificates.items()),
            f"Top Skills: " + ", ".join(f"{k}={v}" for k, v in sorted(self.skills.items(), key=lambda x: -x[1])[:8]),
            f"Experience Entries: {len(self.work_history)}",
        ]
        return "\n".join(line for line in lines if line)


@dataclass
class EmploymentRecord:
    record_id: str
    character_id: str
    job_id: str
    title: str
    company: str
    monthly_salary: Decimal
    years_experience: int = 0
    active: bool = True
    continuing_education_courses: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.monthly_salary = money(self.monthly_salary)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "character_id": self.character_id,
            "job_id": self.job_id,
            "title": self.title,
            "company": self.company,
            "monthly_salary": decimal_to_str(self.monthly_salary),
            "years_experience": self.years_experience,
            "active": self.active,
            "continuing_education_courses": list(self.continuing_education_courses),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EmploymentRecord":
        return cls(
            record_id=data["record_id"],
            character_id=data["character_id"],
            job_id=data["job_id"],
            title=data["title"],
            company=data["company"],
            monthly_salary=money(data["monthly_salary"]),
            years_experience=int(data.get("years_experience", 0)),
            active=bool(data.get("active", True)),
            continuing_education_courses=list(data.get("continuing_education_courses", [])),
        )


class CareerPathwaysManager:
    """Connects diplomas, vocational certs & language skills to hiring, interviews & salary."""

    def __init__(
        self,
        academics: AcademicManager,
        languages: LanguageEducationManager,
        accessibility: AccessibilityManager,
    ) -> None:
        self.academics = academics
        self.languages = languages
        self.accessibility = accessibility
        self.job_postings: Dict[str, JobPosting] = self._build_default_jobs()
        self.work_history: Dict[str, List[EmploymentRecord]] = {}
        self.reskilling_plans: Dict[str, List[str]] = {}

    @staticmethod
    def _build_default_jobs() -> Dict[str, JobPosting]:
        jobs = [
            JobPosting(
                job_id="job_swe_grad",
                title="Software Engineer",
                company="Nexus Software Labs",
                sector="technology",
                base_salary=money("4800.00"),
                required_major_ids=["software_engineering", "computer_science"],
                required_skills={"programming": 35},
                required_language="english",
                min_language_level="intermediate",
            ),
            JobPosting(
                job_id="job_swe_intern",
                title="Software Engineering Intern",
                company="Paradise Cloud Corp",
                sector="technology",
                base_salary=money("1800.00"),
                required_major_ids=["software_engineering", "computer_science"],
                required_skills={"programming": 15},
                is_internship=True,
            ),
            JobPosting(
                job_id="job_accountant",
                title="Junior Accountant",
                company="Harbor Finance Group",
                sector="finance",
                base_salary=money("3600.00"),
                required_major_ids=["accounting", "economics", "management"],
                required_skills={"accounting": 30},
            ),
            JobPosting(
                job_id="job_tour_guide",
                title="International Tour Guide",
                company="Paradise Eco Tours",
                sector="tourism",
                base_salary=money("2800.00"),
                required_major_ids=["tourism", "foreign_languages"],
                required_skills={"tourism": 20},
                required_language="english",
                min_language_level="intermediate",
                required_vocational_area="tourism",
            ),
            JobPosting(
                job_id="job_physician",
                title="Resident Physician",
                company="Paradise Teaching Hospital",
                sector="healthcare",
                base_salary=money("7200.00"),
                required_major_ids=["medicine"],
                required_skills={"clinical_diagnosis": 30},
            ),
            JobPosting(
                job_id="job_psychologist",
                title="Counseling Specialist",
                company="Paradise Wellness Clinic",
                sector="healthcare",
                base_salary=money("3900.00"),
                required_major_ids=["psychology"],
                required_skills={"counseling": 25},
            ),
            JobPosting(
                job_id="job_tech_support",
                title="IT Support Technician",
                company="Paradise Tech Services",
                sector="technology",
                base_salary=money("2900.00"),
                required_major_ids=[],
                required_skills={"it_support": 20},
                required_vocational_area="it",
            ),
        ]
        return {j.job_id: j for j in jobs}

    def assess_skills(self, character: CharacterProfile) -> Dict[str, Any]:
        total = sum(character.skills.values())
        avg = (total // len(character.skills)) if character.skills else 0
        tier = "senior" if total >= 250 else "mid" if total >= 120 else "entry"
        return {
            "total_points": total,
            "skill_count": len(character.skills),
            "average_level": avg,
            "readiness_tier": tier,
        }

    def check_eligibility(
        self, character: CharacterProfile, job_id: str
    ) -> Tuple[bool, List[str]]:
        job = self.job_postings[job_id]
        reasons: List[str] = []

        # Check degrees
        earned_majors = {
            self.academics.diplomas[d_id].major_id
            for d_id in character.degrees
            if d_id in self.academics.diplomas
        }
        if job.required_major_ids and not job.is_internship:
            if not (earned_majors & set(job.required_major_ids)):
                reasons.append(
                    f"Missing required degree in one of: {', '.join(job.required_major_ids)}"
                )

        # Check skills
        for skill, min_val in job.required_skills.items():
            actual = character.skills.get(skill, 0)
            if actual < min_val:
                reasons.append(f"Skill '{skill}' too low ({actual} < {min_val})")

        # Check language requirement
        if job.required_language:
            if not self.languages.meets_requirement(
                character, job.required_language, job.min_language_level
            ):
                reasons.append(
                    f"Requires {job.required_language} >= {job.min_language_level}"
                )

        # Check vocational certificate
        if job.required_vocational_area:
            prefix = f"CERT-{job.required_vocational_area.upper()}-"
            if not any(c.startswith(prefix) for c in character.certificates):
                reasons.append(
                    f"Requires vocational certificate in '{job.required_vocational_area}'"
                )

        return (len(reasons) == 0), reasons

    def calculate_salary_offer(
        self,
        character: CharacterProfile,
        job_id: str,
        years_experience: int = 0,
    ) -> Decimal:
        """Scale base salary with Decimal precision using skills, certs, language & experience."""
        job = self.job_postings[job_id]
        offer = job.base_salary

        # Degree bonus (+12% per matching degree, capped once)
        earned_majors = {
            self.academics.diplomas[d_id].major_id
            for d_id in character.degrees
            if d_id in self.academics.diplomas
        }
        if earned_majors & set(job.required_major_ids):
            offer += job.base_salary * Decimal("0.12")

        # Skill bonus (+1% per 10 points of required/top skills, capped at +25%)
        skill_total = sum(character.skills.values())
        skill_pct = min(Decimal("0.25"), Decimal(skill_total // 10) * Decimal("0.01"))
        offer += job.base_salary * skill_pct

        # Vocational certificate bonus (+6% for first relevant cert, +3% for extra certs)
        voc_certs = [c for c in character.certificates if c.startswith("CERT-")]
        if voc_certs:
            offer += job.base_salary * Decimal("0.06")
            if len(voc_certs) > 1:
                offer += job.base_salary * Decimal("0.03") * Decimal(min(3, len(voc_certs) - 1))

        # Language bonus (+4% intermediate, +8% advanced)
        if character.language_certificates:
            best_rank = max(
                LEVEL_RANK.get(lvl, 0)
                for lvl in character.language_certificates.values()
            )
            if best_rank >= 3:
                offer += job.base_salary * Decimal("0.08")
            elif best_rank == 2:
                offer += job.base_salary * Decimal("0.04")

        # Experience bonus (+5% per year)
        if years_experience > 0:
            offer += job.base_salary * (Decimal("0.05") * Decimal(years_experience))

        return money(offer)

    def simulate_interview(
        self,
        character: CharacterProfile,
        job_id: str,
        communication_bonus: int = 0,
    ) -> Dict[str, Any]:
        eligible, reasons = self.check_eligibility(character, job_id)
        assessment = self.assess_skills(character)
        score = min(100, 45 + (assessment["average_level"] // 2) + communication_bonus)
        if character.language_certificates:
            score = min(100, score + 10)
        if eligible:
            score = min(100, score + 15)
        passed = eligible and score >= 65
        return {
            "job_id": job_id,
            "eligible": eligible,
            "reasons": reasons,
            "interview_score": score,
            "passed": passed,
        }

    def apply_for_job(
        self,
        character: CharacterProfile,
        job_id: str,
        years_experience: int = 0,
        communication_bonus: int = 5,
    ) -> EmploymentRecord:
        result = self.simulate_interview(character, job_id, communication_bonus)
        if not result["passed"]:
            detail = "; ".join(result["reasons"]) or f"Interview score {result['interview_score']} < 65"
            raise ValueError(f"Application rejected for {job_id}: {detail}")

        job = self.job_postings[job_id]
        salary = self.calculate_salary_offer(character, job_id, years_experience)
        rec = EmploymentRecord(
            record_id=f"EMP-{character.character_id}-{job_id.upper()}",
            character_id=character.character_id,
            job_id=job_id,
            title=job.title,
            company=job.company,
            monthly_salary=salary,
            years_experience=years_experience,
        )
        history = self.work_history.setdefault(character.character_id, [])
        for existing in history:
            existing.active = False
        history.append(rec)

        self.accessibility.announce(
            f"Hired as {job.title} at {job.company}! Monthly salary: ${salary}.",
            f"استخدام در موقعیت {job.title} در {job.company} انجام شد! حقوق ماهانه: {salary}.",
            aria_live="assertive",
            audio_cue="confirm",
            category="career",
        )
        return rec

    def enroll_continuing_education(self, character_id: str, course_name: str) -> None:
        history = self.work_history.get(character_id, [])
        for rec in history:
            if rec.active:
                rec.continuing_education_courses.append(course_name)
                return
        raise ValueError("No active employment record for continuing education")

    def plan_career_switch(
        self, character: CharacterProfile, target_job_id: str
    ) -> Dict[str, Any]:
        eligible, gaps = self.check_eligibility(character, target_job_id)
        plan = {
            "target_job_id": target_job_id,
            "already_eligible": eligible,
            "reskilling_gaps": gaps,
        }
        self.reskilling_plans[character.character_id] = gaps
        return plan

    def build_resume(self, character: CharacterProfile) -> Resume:
        degrees_info: List[Dict[str, str]] = []
        for d_id in character.degrees:
            if d_id in self.academics.diplomas:
                d = self.academics.diplomas[d_id]
                degrees_info.append(
                    {
                        "diploma_id": d.diploma_id,
                        "major_id": d.major_id,
                        "degree_level": d.degree_level,
                        "gpa": str(d.final_gpa),
                        "honors": d.honors,
                    }
                )
        history_info = [
            {
                "title": r.title,
                "company": r.company,
                "salary": decimal_to_str(r.monthly_salary),
                "active": str(r.active),
            }
            for r in self.work_history.get(character.character_id, [])
        ]
        summary = (
            f"Candidate with {len(degrees_info)} degree(s), "
            f"{len(character.certificates)} certificate(s), and "
            f"{len(character.language_certificates)} certified language(s)."
        )
        return Resume(
            character_id=character.character_id,
            name=character.name,
            degrees=degrees_info,
            certificates=list(character.certificates),
            language_certificates=dict(character.language_certificates),
            skills=dict(character.skills),
            work_history=history_info,
            summary=summary,
        )

    def export_for_jobs_sim(self, character: CharacterProfile) -> Dict[str, Any]:
        """Bridge payload compatible with `jobs_sim` hiring systems."""
        resume = self.build_resume(character)
        return {
            "source_module": "university_vocational",
            "schema_version": 1,
            "character_id": character.character_id,
            "is_blind": character.is_blind,
            "resume": resume.to_dict(),
            "assessment": self.assess_skills(character),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_postings": {k: v.to_dict() for k, v in self.job_postings.items()},
            "work_history": {
                cid: [r.to_dict() for r in recs]
                for cid, recs in self.work_history.items()
            },
            "reskilling_plans": {k: list(v) for k, v in self.reskilling_plans.items()},
        }

    @classmethod
    def from_dict(
        cls,
        data: Dict[str, Any],
        academics: AcademicManager,
        languages: LanguageEducationManager,
        accessibility: AccessibilityManager,
    ) -> "CareerPathwaysManager":
        mgr = cls(academics=academics, languages=languages, accessibility=accessibility)
        if "job_postings" in data:
            mgr.job_postings = {
                k: JobPosting.from_dict(v) for k, v in data["job_postings"].items()
            }
        mgr.work_history = {
            cid: [EmploymentRecord.from_dict(r) for r in recs]
            for cid, recs in data.get("work_history", {}).items()
        }
        mgr.reskilling_plans = {
            k: list(v) for k, v in data.get("reskilling_plans", {}).items()
        }
        return mgr
