"""Sections D-F: Cross-Ecosystem Integration Bridges for Packages 01-05.

Clean typed Protocol adapters + real working default implementations connecting:
- Education & Labor (school_education, university_vocational)
- Health & Economy (healthcare_network, health_insurance_wellbeing)
- Research & Tech (science_research_tech)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Dict, List, Protocol, runtime_checkable

from .models import CharacterState, decimal_to_str, money


# ---------------------------------------------------------------------------
# Typed Adapter Protocols (for clean integration with Packages 01-05)
# ---------------------------------------------------------------------------

@runtime_checkable
class EducationLaborAdapter(Protocol):
    def enroll_university(self, character: CharacterState, major: str) -> dict: ...
    def graduate(self, character: CharacterState, degree: str, skill_bonus: Dict[str, int]) -> dict: ...
    def evaluate_job_offer(self, character: CharacterState, role: str, base_salary: Decimal, required_degree: str | None) -> dict: ...
    def assign_internship(self, character: CharacterState, company: str, stipend: Decimal) -> dict: ...
    def toggle_part_time_study(self, character: CharacterState, studying: bool) -> dict: ...
    def retrain_for_career(self, character: CharacterState, new_track: str, skill_gain: int) -> dict: ...
    def specialist_shortage_impact(self, specialist_demand: int, specialist_supply: int) -> Decimal: ...
    def university_economic_growth(self, graduates_count: int, industry_multiplier: Decimal) -> Decimal: ...


@runtime_checkable
class HealthEconomyAdapter(Protocol):
    def allocate_hospital_budget(self, hospital_id: str, amount: Decimal) -> Decimal: ...
    def process_insurance_claim(self, character: CharacterState, service_cost: Decimal, coverage_ratio: Decimal) -> dict: ...
    def book_clinic_appointment(self, character_id: str, clinic_id: str, reason: str) -> dict: ...
    def assign_healthcare_staff(self, staff_id: str, role: str, salary: Decimal) -> dict: ...
    def update_pharmacy_stock(self, item: str, delta: int) -> int: ...
    def supply_equipment(self, item: str, qty: int, unit_cost: Decimal) -> Decimal: ...
    def evaluate_capacity(self, population: int, beds: int) -> dict: ...
    def link_health_to_needs(self, character: CharacterState) -> dict: ...
    def compute_facility_transit_access(self, facility_id: str, distance_km: float) -> dict: ...
    def dispatch_ems(self, hospital_id: str, emergency_level: str) -> dict: ...
    def city_health_economy_report(self) -> dict: ...


@runtime_checkable
class ResearchTechAdapter(Protocol):
    def register_research_center(self, center_id: str, university_id: str, budget: Decimal) -> dict: ...
    def launch_project(self, character: CharacterState, project_id: str, title: str, budget: Decimal) -> dict: ...
    def publish_output(self, project_id: str, output_title: str, publisher_id: str) -> dict: ...
    def file_patent(self, character: CharacterState, project_id: str, patent_title: str) -> dict: ...
    def launch_company(self, character: CharacterState, patent_id: str, company_name: str, seed_capital: Decimal, hires: int) -> dict: ...
    def link_library_resource(self, topic: str, education_level: str) -> dict: ...
    def announce_science_event(self, title: str, channel: str) -> dict: ...


# ---------------------------------------------------------------------------
# Default Working Implementations
# ---------------------------------------------------------------------------

class DefaultEducationLaborBridge:
    """Section D: Education -> University -> Vocational -> Job -> Salary -> Growth."""

    def __init__(self) -> None:
        self.enrollments: List[dict] = []
        self.internships: List[dict] = []
        self.retraining_events: List[dict] = []
        self.total_graduates: int = 0
        self.part_time_students: Dict[str, bool] = {}

    def enroll_university(self, character: CharacterState, major: str) -> dict:
        character.education_level = "university_student"
        rec = {"character_id": character.character_id, "major": major, "status": "enrolled"}
        self.enrollments.append(rec)
        return rec

    def graduate(self, character: CharacterState, degree: str, skill_bonus: Dict[str, int]) -> dict:
        if degree not in character.degrees:
            character.degrees.append(degree)
        for skill, bonus in skill_bonus.items():
            character.skills[skill] = min(100, character.skills.get(skill, 0) + bonus)
        character.education_level = "graduate"
        self.total_graduates += 1
        return {"degree": degree, "skills": dict(character.skills)}

    def evaluate_job_offer(
        self,
        character: CharacterState,
        role: str,
        base_salary: Decimal,
        required_degree: str | None = None,
    ) -> dict:
        eligible = True
        if required_degree and required_degree not in character.degrees:
            eligible = False
        skill_avg = sum(character.skills.values()) / max(1, len(character.skills)) if character.skills else 0.0
        scale = Decimal("1.00") + (Decimal(str(round(skill_avg, 2))) / Decimal("200.00"))
        if character.degrees:
            scale += Decimal("0.15")
        offered = money(money(base_salary) * scale)
        if eligible:
            character.current_job = role
            character.monthly_income = offered
        return {
            "eligible": eligible,
            "role": role,
            "offered_salary": decimal_to_str(offered),
            "scale_factor": str(scale.quantize(Decimal("0.01"))),
        }

    def assign_internship(self, character: CharacterState, company: str, stipend: Decimal) -> dict:
        amount = money(stipend)
        character.cash = money(character.cash + amount)
        rec = {"character_id": character.character_id, "company": company, "stipend": decimal_to_str(amount)}
        self.internships.append(rec)
        return rec

    def toggle_part_time_study(self, character: CharacterState, studying: bool) -> dict:
        self.part_time_students[character.character_id] = studying
        if studying:
            character.stress = min(100, character.stress + 5)
        return {"character_id": character.character_id, "part_time_study": studying}

    def retrain_for_career(self, character: CharacterState, new_track: str, skill_gain: int = 15) -> dict:
        character.skills[new_track] = min(100, character.skills.get(new_track, 0) + skill_gain)
        rec = {"character_id": character.character_id, "new_track": new_track, "skill_level": character.skills[new_track]}
        self.retraining_events.append(rec)
        return rec

    def specialist_shortage_impact(self, specialist_demand: int, specialist_supply: int) -> Decimal:
        gap = max(0, specialist_demand - specialist_supply)
        if specialist_demand <= 0:
            return money("1.00")
        ratio = Decimal(gap) / Decimal(specialist_demand)
        return (Decimal("1.00") + ratio * Decimal("0.40")).quantize(Decimal("0.01"))

    def university_economic_growth(self, graduates_count: int, industry_multiplier: Decimal = Decimal("18500.00")) -> Decimal:
        return money(Decimal(max(0, graduates_count)) * money(industry_multiplier))


class DefaultHealthEconomyBridge:
    """Section E: Hospital, Insurance, Clinic, Staff, Pharmacy, Supply Chain, EMS & City Health Economy."""

    def __init__(self) -> None:
        self.hospital_budgets: Dict[str, Decimal] = {}
        self.insurance_payouts: Decimal = money("0.00")
        self.patient_out_of_pocket: Decimal = money("0.00")
        self.appointments: List[dict] = []
        self.staff_payroll: Decimal = money("0.00")
        self.staff_count: int = 0
        self.pharmacy_stock: Dict[str, int] = {"antibiotic": 120, "bandage": 300, "pain_reliever": 200}
        self.equipment_spend: Decimal = money("0.00")
        self.ems_dispatches: List[dict] = []

    def allocate_hospital_budget(self, hospital_id: str, amount: Decimal) -> Decimal:
        amt = money(amount)
        self.hospital_budgets[hospital_id] = money(self.hospital_budgets.get(hospital_id, money("0.00")) + amt)
        return self.hospital_budgets[hospital_id]

    def process_insurance_claim(
        self,
        character: CharacterState,
        service_cost: Decimal,
        coverage_ratio: Decimal = Decimal("0.80"),
    ) -> dict:
        cost = money(service_cost)
        ratio = coverage_ratio if character.insurance_active else Decimal("0.00")
        covered = money(cost * ratio)
        patient_share = money(cost - covered)
        character.cash = money(character.cash - patient_share)
        self.insurance_payouts = money(self.insurance_payouts + covered)
        self.patient_out_of_pocket = money(self.patient_out_of_pocket + patient_share)
        record = {
            "service_cost": decimal_to_str(cost),
            "insurance_covered": decimal_to_str(covered),
            "patient_paid": decimal_to_str(patient_share),
            "insured": character.insurance_active,
        }
        character.health_records.append(record)
        return record

    def book_clinic_appointment(self, character_id: str, clinic_id: str, reason: str) -> dict:
        appt = {
            "appointment_id": f"appt_{len(self.appointments) + 1:04d}",
            "character_id": character_id,
            "clinic_id": clinic_id,
            "reason": reason,
            "status": "scheduled",
        }
        self.appointments.append(appt)
        return appt

    def assign_healthcare_staff(self, staff_id: str, role: str, salary: Decimal) -> dict:
        sal = money(salary)
        self.staff_count += 1
        self.staff_payroll = money(self.staff_payroll + sal)
        return {"staff_id": staff_id, "role": role, "salary": decimal_to_str(sal)}

    def update_pharmacy_stock(self, item: str, delta: int) -> int:
        new_qty = max(0, self.pharmacy_stock.get(item, 0) + delta)
        self.pharmacy_stock[item] = new_qty
        return new_qty

    def supply_equipment(self, item: str, qty: int, unit_cost: Decimal) -> Decimal:
        total = money(Decimal(max(0, qty)) * money(unit_cost))
        self.equipment_spend = money(self.equipment_spend + total)
        return total

    def evaluate_capacity(self, population: int, beds: int) -> dict:
        ratio = round((beds / population) * 1000, 2) if population > 0 else 0.0
        status = "adequate" if ratio >= 2.5 else "strained"
        return {"population": population, "beds": beds, "beds_per_1000": ratio, "status": status}

    def link_health_to_needs(self, character: CharacterState) -> dict:
        needs_rest = character.health < 50 or character.energy < 35
        high_stress = character.stress > 70
        return {"needs_rest": needs_rest, "high_stress": high_stress, "recommended_action": "clinic_and_recovery" if needs_rest else "maintain"}

    def compute_facility_transit_access(self, facility_id: str, distance_km: float) -> dict:
        eta_min = max(5, round(distance_km * 4.5))
        return {"facility_id": facility_id, "distance_km": distance_km, "transit_eta_minutes": eta_min}

    def dispatch_ems(self, hospital_id: str, emergency_level: str = "urgent") -> dict:
        rec = {
            "dispatch_id": f"ems_{len(self.ems_dispatches) + 1:04d}",
            "hospital_id": hospital_id,
            "emergency_level": emergency_level,
            "eta_minutes": 6 if emergency_level == "critical" else 12,
        }
        self.ems_dispatches.append(rec)
        return rec

    def city_health_economy_report(self) -> dict:
        total_budget = money(sum(self.hospital_budgets.values(), Decimal("0.00")))
        return {
            "total_hospital_budget": decimal_to_str(total_budget),
            "insurance_payouts": decimal_to_str(self.insurance_payouts),
            "patient_out_of_pocket": decimal_to_str(self.patient_out_of_pocket),
            "staff_count": self.staff_count,
            "staff_payroll": decimal_to_str(self.staff_payroll),
            "equipment_spend": decimal_to_str(self.equipment_spend),
            "appointments_booked": len(self.appointments),
            "ems_dispatches": len(self.ems_dispatches),
        }


class DefaultResearchTechBridge:
    """Section F: University -> Research Center -> Project -> Patent -> Company -> Hiring -> Media."""

    def __init__(self) -> None:
        self.centers: Dict[str, dict] = {}
        self.projects: Dict[str, dict] = {}
        self.publications: List[dict] = []
        self.patents: Dict[str, dict] = {}
        self.companies: Dict[str, dict] = {}
        self.library_links: List[dict] = []
        self.media_events: List[dict] = []
        self.total_research_budget: Decimal = money("0.00")
        self.total_venture_capital: Decimal = money("0.00")

    def register_research_center(self, center_id: str, university_id: str, budget: Decimal) -> dict:
        b = money(budget)
        rec = {"center_id": center_id, "university_id": university_id, "budget": decimal_to_str(b)}
        self.centers[center_id] = rec
        self.total_research_budget = money(self.total_research_budget + b)
        return rec

    def launch_project(self, character: CharacterState, project_id: str, title: str, budget: Decimal) -> dict:
        b = money(budget)
        rec = {
            "project_id": project_id,
            "title": title,
            "lead_id": character.character_id,
            "budget": decimal_to_str(b),
            "status": "active",
        }
        self.projects[project_id] = rec
        self.total_research_budget = money(self.total_research_budget + b)
        if project_id not in character.research_projects:
            character.research_projects.append(project_id)
        return rec

    def publish_output(self, project_id: str, output_title: str, publisher_id: str = "paradise_press") -> dict:
        rec = {"project_id": project_id, "output_title": output_title, "publisher_id": publisher_id}
        self.publications.append(rec)
        return rec

    def file_patent(self, character: CharacterState, project_id: str, patent_title: str) -> dict:
        patent_id = f"pat_{len(self.patents) + 1:04d}"
        rec = {
            "patent_id": patent_id,
            "project_id": project_id,
            "title": patent_title,
            "owner_id": character.character_id,
        }
        self.patents[patent_id] = rec
        if patent_id not in character.patents:
            character.patents.append(patent_id)
        return rec

    def launch_company(
        self,
        character: CharacterState,
        patent_id: str,
        company_name: str,
        seed_capital: Decimal,
        hires: int = 3,
    ) -> dict:
        cap = money(seed_capital)
        company_id = f"cmp_{len(self.companies) + 1:04d}"
        rec = {
            "company_id": company_id,
            "name": company_name,
            "patent_id": patent_id,
            "founder_id": character.character_id,
            "seed_capital": decimal_to_str(cap),
            "employees_hired": max(1, hires),
        }
        self.companies[company_id] = rec
        self.total_venture_capital = money(self.total_venture_capital + cap)
        if company_name not in character.companies:
            character.companies.append(company_name)
        return rec

    def link_library_resource(self, topic: str, education_level: str) -> dict:
        rec = {"topic": topic, "education_level": education_level}
        self.library_links.append(rec)
        return rec

    def announce_science_event(self, title: str, channel: str = "city_media") -> dict:
        rec = {"title": title, "channel": channel}
        self.media_events.append(rec)
        return rec

    def summary(self) -> dict:
        return {
            "research_centers": len(self.centers),
            "projects": len(self.projects),
            "publications": len(self.publications),
            "patents": len(self.patents),
            "companies": len(self.companies),
            "employees_created": sum(c["employees_hired"] for c in self.companies.values()),
            "total_research_budget": decimal_to_str(self.total_research_budget),
            "total_venture_capital": decimal_to_str(self.total_venture_capital),
            "library_links": len(self.library_links),
            "media_events": len(self.media_events),
        }


@dataclass
class EcosystemBridge:
    """Unified facade holding Education, Health, and Research/Tech adapter bridges."""

    education: DefaultEducationLaborBridge = field(default_factory=DefaultEducationLaborBridge)
    health: DefaultHealthEconomyBridge = field(default_factory=DefaultHealthEconomyBridge)
    research: DefaultResearchTechBridge = field(default_factory=DefaultResearchTechBridge)
