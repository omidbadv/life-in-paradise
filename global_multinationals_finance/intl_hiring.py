"""Section D: International Hiring & Transfers.

Covers foreign job postings, specialist search, international resume,
language proficiencies, skill checks, interview simulation, job offer,
foreign employment contract, salary in destination currency (Decimal),
work shift, cross-country work relocation, intra-company transfers, and
international career history.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional

from .adapters import DefaultTravelImmigrationAdapter, TravelImmigrationAdapter
from .core import D, dec_str, money, pct


@dataclass
class JobPosting:
    posting_id: str
    corp_id: str
    branch_id: str
    country_code: str
    title: str
    role_level: str
    required_languages: List[str]
    required_skills: List[str]
    currency: str
    salary_offered: Decimal
    work_shift: str = "day"  # "day", "evening", "night", "hybrid"
    open_status: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "posting_id": self.posting_id,
            "corp_id": self.corp_id,
            "branch_id": self.branch_id,
            "country_code": self.country_code,
            "title": self.title,
            "role_level": self.role_level,
            "required_languages": list(self.required_languages),
            "required_skills": list(self.required_skills),
            "currency": self.currency,
            "salary_offered": dec_str(self.salary_offered),
            "work_shift": self.work_shift,
            "open_status": self.open_status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "JobPosting":
        return cls(
            posting_id=str(data["posting_id"]),
            corp_id=str(data["corp_id"]),
            branch_id=str(data["branch_id"]),
            country_code=str(data["country_code"]),
            title=str(data["title"]),
            role_level=str(data["role_level"]),
            required_languages=list(data.get("required_languages", [])),
            required_skills=list(data.get("required_skills", [])),
            currency=str(data["currency"]),
            salary_offered=money(data["salary_offered"]),
            work_shift=str(data.get("work_shift", "day")),
            open_status=bool(data.get("open_status", True)),
        )


@dataclass
class CareerEntry:
    company: str
    country_code: str
    role: str
    years: Decimal

    def to_dict(self) -> Dict[str, Any]:
        return {
            "company": self.company,
            "country_code": self.country_code,
            "role": self.role,
            "years": dec_str(self.years),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CareerEntry":
        return cls(
            company=str(data["company"]),
            country_code=str(data["country_code"]),
            role=str(data["role"]),
            years=pct(data["years"]),
        )


@dataclass
class InternationalResume:
    candidate_id: str
    name: str
    nationality: str
    languages: Dict[str, str]  # {"en": "C1", "fa": "native"}
    skills: List[str]
    years_experience: Decimal
    is_blind: bool = False
    career_history: List[CareerEntry] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "name": self.name,
            "nationality": self.nationality,
            "languages": dict(self.languages),
            "skills": list(self.skills),
            "years_experience": dec_str(self.years_experience),
            "is_blind": self.is_blind,
            "career_history": [c.to_dict() for c in self.career_history],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "InternationalResume":
        return cls(
            candidate_id=str(data["candidate_id"]),
            name=str(data["name"]),
            nationality=str(data["nationality"]),
            languages=dict(data.get("languages", {})),
            skills=list(data.get("skills", [])),
            years_experience=pct(data.get("years_experience", "0")),
            is_blind=bool(data.get("is_blind", False)),
            career_history=[CareerEntry.from_dict(x) for x in data.get("career_history", [])],
        )


@dataclass
class EmploymentContract:
    contract_id: str
    candidate_id: str
    corp_id: str
    branch_id: str
    country_code: str
    role: str
    currency: str
    salary: Decimal
    work_shift: str
    status: str = "active"  # "active", "transferred", "ended"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "candidate_id": self.candidate_id,
            "corp_id": self.corp_id,
            "branch_id": self.branch_id,
            "country_code": self.country_code,
            "role": self.role,
            "currency": self.currency,
            "salary": dec_str(self.salary),
            "work_shift": self.work_shift,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EmploymentContract":
        return cls(
            contract_id=str(data["contract_id"]),
            candidate_id=str(data["candidate_id"]),
            corp_id=str(data["corp_id"]),
            branch_id=str(data["branch_id"]),
            country_code=str(data["country_code"]),
            role=str(data["role"]),
            currency=str(data["currency"]),
            salary=money(data["salary"]),
            work_shift=str(data["work_shift"]),
            status=str(data.get("status", "active")),
        )


@dataclass
class IntlHiringManager:
    postings: Dict[str, JobPosting] = field(default_factory=dict)
    resumes: Dict[str, InternationalResume] = field(default_factory=dict)
    contracts: Dict[str, EmploymentContract] = field(default_factory=dict)
    transfer_history: List[Dict[str, Any]] = field(default_factory=list)

    def add_posting(self, posting: JobPosting) -> None:
        self.postings[posting.posting_id] = posting

    def add_resume(self, resume: InternationalResume) -> None:
        self.resumes[resume.candidate_id] = resume

    def search_specialists(
        self,
        required_skill: str,
        required_language: Optional[str] = None,
    ) -> List[InternationalResume]:
        skill_lower = required_skill.lower()
        results: List[InternationalResume] = []
        for res in self.resumes.values():
            skills_l = {s.lower() for s in res.skills}
            if skill_lower not in skills_l:
                continue
            if required_language and required_language.lower() not in {k.lower() for k in res.languages}:
                continue
            results.append(res)
        return results

    def evaluate_candidate(
        self,
        posting_id: str,
        candidate_id: str,
        immigration_adapter: Optional[TravelImmigrationAdapter] = None,
    ) -> Dict[str, Any]:
        """Run language, skill, and work-permit checks plus interview score."""
        posting = self.postings[posting_id]
        resume = self.resumes[candidate_id]
        imm = immigration_adapter or DefaultTravelImmigrationAdapter()

        req_langs = {l.lower() for l in posting.required_languages}
        cand_langs = {l.lower() for l in resume.languages}
        lang_match = pct(
            Decimal(len(req_langs & cand_langs)) / Decimal(len(req_langs))
            if req_langs
            else Decimal("1")
        )

        req_skills = {s.lower() for s in posting.required_skills}
        cand_skills = {s.lower() for s in resume.skills}
        skill_match = pct(
            Decimal(len(req_skills & cand_skills)) / Decimal(len(req_skills))
            if req_skills
            else Decimal("1")
        )

        permit_ok = imm.check_work_permit_eligible(
            candidate_nationality=resume.nationality,
            destination_country=posting.country_code,
            role_level=posting.role_level,
        )

        interview_score = pct(
            (skill_match * Decimal("0.50"))
            + (lang_match * Decimal("0.30"))
            + (min(resume.years_experience, Decimal("10")) / Decimal("10") * Decimal("0.20"))
        )
        passed = permit_ok and interview_score >= Decimal("0.6000")
        return {
            "posting_id": posting_id,
            "candidate_id": candidate_id,
            "language_match": dec_str(lang_match),
            "skill_match": dec_str(skill_match),
            "work_permit_eligible": permit_ok,
            "interview_score": dec_str(interview_score),
            "offer_recommended": passed,
        }

    def issue_contract(
        self,
        contract_id: str,
        posting_id: str,
        candidate_id: str,
        immigration_adapter: Optional[TravelImmigrationAdapter] = None,
    ) -> EmploymentContract:
        evaluation = self.evaluate_candidate(posting_id, candidate_id, immigration_adapter=immigration_adapter)
        if not evaluation["offer_recommended"]:
            raise ValueError(f"Candidate {candidate_id} did not pass hiring checks for {posting_id}")
        posting = self.postings[posting_id]
        resume = self.resumes[candidate_id]
        contract = EmploymentContract(
            contract_id=contract_id,
            candidate_id=candidate_id,
            corp_id=posting.corp_id,
            branch_id=posting.branch_id,
            country_code=posting.country_code,
            role=posting.title,
            currency=posting.currency,
            salary=money(posting.salary_offered),
            work_shift=posting.work_shift,
        )
        self.contracts[contract_id] = contract
        posting.open_status = False
        resume.career_history.append(
            CareerEntry(
                company=posting.corp_id,
                country_code=posting.country_code,
                role=posting.title,
                years=pct("0"),
            )
        )
        return contract

    def intra_company_transfer(
        self,
        contract_id: str,
        new_branch_id: str,
        new_country_code: str,
        new_currency: str,
        new_salary: Any,
        new_shift: Optional[str] = None,
        immigration_adapter: Optional[TravelImmigrationAdapter] = None,
    ) -> Dict[str, Any]:
        """Relocate an employee across branches/countries and log history."""
        contract = self.contracts[contract_id]
        imm = immigration_adapter or DefaultTravelImmigrationAdapter()
        old_country = contract.country_code
        old_branch = contract.branch_id
        reloc = imm.record_relocation(contract.candidate_id, old_country, new_country_code)

        contract.branch_id = new_branch_id
        contract.country_code = new_country_code.upper()
        contract.currency = new_currency.upper()
        contract.salary = money(new_salary)
        if new_shift:
            contract.work_shift = new_shift
        contract.status = "transferred"

        record = {
            "contract_id": contract_id,
            "candidate_id": contract.candidate_id,
            "from_branch": old_branch,
            "to_branch": new_branch_id,
            "from_country": old_country,
            "to_country": contract.country_code,
            "new_currency": contract.currency,
            "new_salary": dec_str(contract.salary),
            "relocation_status": reloc.get("status", "relocated"),
        }
        self.transfer_history.append(record)
        resume = self.resumes.get(contract.candidate_id)
        if resume:
            resume.career_history.append(
                CareerEntry(
                    company=contract.corp_id,
                    country_code=contract.country_code,
                    role=f"{contract.role} (Transferred)",
                    years=pct("0"),
                )
            )
        return record

    def to_dict(self) -> Dict[str, Any]:
        return {
            "postings": {k: v.to_dict() for k, v in self.postings.items()},
            "resumes": {k: v.to_dict() for k, v in self.resumes.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
            "transfer_history": list(self.transfer_history),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "IntlHiringManager":
        mgr = cls()
        for k, v in data.get("postings", {}).items():
            mgr.postings[k] = JobPosting.from_dict(v)
        for k, v in data.get("resumes", {}).items():
            mgr.resumes[k] = InternationalResume.from_dict(v)
        for k, v in data.get("contracts", {}).items():
            mgr.contracts[k] = EmploymentContract.from_dict(v)
        mgr.transfer_history = list(data.get("transfer_history", []))
        return mgr
