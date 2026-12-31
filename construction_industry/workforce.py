"""Section F: Construction Workforce (12 roles, salaries, capacity, shifts, shortage impact)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from .core import Character, dec_to_str, money, pick_text, str_to_dec


class WorkerRole(str, Enum):
    CIVIL_ENGINEER = "civil_engineer"
    ARCHITECT = "architect"
    MEP_ENGINEER = "mep_engineer"
    PROJECT_MANAGER = "project_manager"
    SITE_SUPERVISOR = "site_supervisor"
    INSPECTION_SPECIALIST = "inspection_specialist"
    TECHNICIAN = "technician"
    MASTER_CRAFTSMAN = "master_craftsman"
    CONSTRUCTION_WORKER = "construction_worker"
    MATERIALS_OFFICER = "materials_officer"
    PROJECT_ACCOUNTANT = "project_accountant"
    SAFETY_SPECIALIST = "safety_specialist"


ROLE_SPECS: dict[WorkerRole, dict[str, str | Decimal]] = {
    WorkerRole.CIVIL_ENGINEER: {
        "en": "Civil Engineer",
        "fa": "مهندس عمران",
        "desc_en": "Structural calculations, excavation oversight, and frame integrity.",
        "desc_fa": "محاسبات سازه، نظارت بر گودبرداری و پایداری اسکلت.",
        "daily_rate": Decimal("320.00"),
    },
    WorkerRole.ARCHITECT: {
        "en": "Architect",
        "fa": "معمار",
        "desc_en": "Architectural plans, facade detailing, and interior spatial layout.",
        "desc_fa": "طراحی پلان معماری، جزئیات نما و چیدمان داخلی.",
        "daily_rate": Decimal("340.00"),
    },
    WorkerRole.MEP_ENGINEER: {
        "en": "MEP Engineer",
        "fa": "مهندس تأسیسات",
        "desc_en": "Mechanical, electrical, plumbing, and HVAC engineering.",
        "desc_fa": "طراحی و اجرای تأسیسات مکانیکی، برقی، لوله‌کشی و تهویه.",
        "daily_rate": Decimal("310.00"),
    },
    WorkerRole.PROJECT_MANAGER: {
        "en": "Project Manager",
        "fa": "مدیر پروژه",
        "desc_en": "Schedule governance, stakeholder coordination, and risk control.",
        "desc_fa": "مدیریت زمان‌بندی، هماهنگی ذی‌نفعان و کنترل ریسک.",
        "daily_rate": Decimal("400.00"),
    },
    WorkerRole.SITE_SUPERVISOR: {
        "en": "Site Supervisor",
        "fa": "سرپرست کارگاه",
        "desc_en": "Daily crew dispatch, stage sequencing, and progress logging.",
        "desc_fa": "توزیع روزانه نیروها، توالی مراحل و ثبت پیشرفت.",
        "daily_rate": Decimal("250.00"),
    },
    WorkerRole.INSPECTION_SPECIALIST: {
        "en": "Inspection Specialist",
        "fa": "کارشناس بازرسی",
        "desc_en": "Quality audits, code compliance checks, and occupancy sign-off.",
        "desc_fa": "ممیزی کیفیت، بررسی انطباق با ضوابط و تأیید پایان کار.",
        "daily_rate": Decimal("290.00"),
    },
    WorkerRole.TECHNICIAN: {
        "en": "Technician",
        "fa": "تکنسین",
        "desc_en": "Specialized electrical, HVAC, and equipment commissioning.",
        "desc_fa": "راه‌اندازی و نصب تخصصی تجهیزات برقی و تأسیساتی.",
        "daily_rate": Decimal("180.00"),
    },
    WorkerRole.MASTER_CRAFTSMAN: {
        "en": "Master Craftsman",
        "fa": "استادکار",
        "desc_en": "High-precision masonry, stonework, tiling, and finishing.",
        "desc_fa": "اجرای دقیق بنایی، سنگ‌کاری، کاشی‌کاری و نازک‌کاری.",
        "daily_rate": Decimal("195.00"),
    },
    WorkerRole.CONSTRUCTION_WORKER: {
        "en": "Construction Worker",
        "fa": "کارگر ساختمانی",
        "desc_en": "General site labor, material handling, and cleanup.",
        "desc_fa": "کارهای عمومی کارگاه، جابه‌جایی مصالح و نظافت.",
        "daily_rate": Decimal("110.00"),
    },
    WorkerRole.MATERIALS_OFFICER: {
        "en": "Materials Officer",
        "fa": "مسئول مصالح",
        "desc_en": "Inventory control, delivery verification, and stock tracking.",
        "desc_fa": "کنترل موجودی، تحویل مصالح و رهگیری مصرف.",
        "daily_rate": Decimal("170.00"),
    },
    WorkerRole.PROJECT_ACCOUNTANT: {
        "en": "Project Accountant",
        "fa": "حسابدار پروژه",
        "desc_en": "Budget tracking, invoicing, payroll, and penalty calculations.",
        "desc_fa": "کنترل بودجه، صورت‌وضعیت‌ها، حقوق و جرایم.",
        "daily_rate": Decimal("230.00"),
    },
    WorkerRole.SAFETY_SPECIALIST: {
        "en": "Safety Specialist",
        "fa": "متخصص ایمنی",
        "desc_en": "HSE compliance, PPE enforcement, and incident prevention.",
        "desc_fa": "انطباق ایمنی کارگاه، تجهیزات حفاظت فردی و پیشگیری از حوادث.",
        "daily_rate": Decimal("220.00"),
    },
}


@dataclass
class Worker:
    """Construction worker entity (sighted by default via Character.is_blind=False)."""

    worker_id: str
    name: str
    role: WorkerRole
    skill_level: int  # 1-10
    daily_salary: Decimal
    daily_capacity_hours: int = 8
    shift: str = "day"  # day, evening, night
    experience_years: int = 3
    assigned_project_id: str | None = None
    is_blind: bool = False

    def __post_init__(self) -> None:
        if isinstance(self.role, str):
            self.role = WorkerRole(self.role)
        self.daily_salary = money(self.daily_salary)
        self.skill_level = max(1, min(10, int(self.skill_level)))

    @property
    def job_description(self) -> str:
        return str(ROLE_SPECS[self.role]["desc_en"])

    def localized_role(self, lang: str = "en") -> str:
        spec = ROLE_SPECS[self.role]
        return pick_text(lang, str(spec["en"]), str(spec["fa"]))

    def localized_description(self, lang: str = "en") -> str:
        spec = ROLE_SPECS[self.role]
        return pick_text(lang, str(spec["desc_en"]), str(spec["desc_fa"]))

    def to_character(self) -> Character:
        return Character(
            character_id=self.worker_id,
            name=self.name,
            role=self.role.value,
            is_blind=self.is_blind,
        )

    def to_dict(self) -> dict:
        return {
            "worker_id": self.worker_id,
            "name": self.name,
            "role": self.role.value,
            "skill_level": self.skill_level,
            "daily_salary": dec_to_str(self.daily_salary),
            "daily_capacity_hours": self.daily_capacity_hours,
            "shift": self.shift,
            "experience_years": self.experience_years,
            "assigned_project_id": self.assigned_project_id,
            "is_blind": self.is_blind,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Worker":
        return cls(
            worker_id=data["worker_id"],
            name=data["name"],
            role=WorkerRole(data["role"]),
            skill_level=int(data["skill_level"]),
            daily_salary=str_to_dec(data["daily_salary"]),
            daily_capacity_hours=int(data.get("daily_capacity_hours", 8)),
            shift=data.get("shift", "day"),
            experience_years=int(data.get("experience_years", 3)),
            assigned_project_id=data.get("assigned_project_id"),
            is_blind=bool(data.get("is_blind", False)),
        )


class WorkforceRoster:
    """Manages hiring, staffing ratios, labor shortages, and payroll."""

    def __init__(self, workers: dict[str, Worker] | None = None) -> None:
        self.workers: dict[str, Worker] = workers or {}

    def add_worker(self, worker: Worker) -> None:
        self.workers[worker.worker_id] = worker

    def assign_to_project(self, worker_id: str, project_id: str) -> None:
        if worker_id not in self.workers:
            raise KeyError(f"Worker not found: {worker_id}")
        self.workers[worker_id].assigned_project_id = project_id

    def count_by_role(self, project_id: str | None = None) -> dict[WorkerRole, int]:
        counts: dict[WorkerRole, int] = {role: 0 for role in WorkerRole}
        for w in self.workers.values():
            if project_id is None or w.assigned_project_id == project_id:
                counts[w.role] += 1
        return counts

    def evaluate_shortage(
        self,
        required_roles: dict[WorkerRole, int],
        project_id: str | None = None,
    ) -> tuple[dict[WorkerRole, int], int]:
        """Return (missing_by_role, extra_delay_days)."""
        available = self.count_by_role(project_id)
        missing: dict[WorkerRole, int] = {}
        total_missing = 0
        for role, needed in required_roles.items():
            short = max(0, needed - available.get(role, 0))
            if short > 0:
                missing[role] = short
                total_missing += short
        # Each missing worker adds 2 days of delay impact on a stage
        return missing, total_missing * 2

    def compute_payroll(
        self,
        days: int,
        required_roles: dict[WorkerRole, int],
        project_id: str | None = None,
    ) -> Decimal:
        """Compute total Decimal payroll for assigned workers matching required_roles."""
        total = Decimal("0.00")
        role_quota = dict(required_roles)
        for w in self.workers.values():
            if project_id is not None and w.assigned_project_id != project_id:
                continue
            remaining = role_quota.get(w.role, 0)
            if remaining > 0:
                total += w.daily_salary * Decimal(days)
                role_quota[w.role] = remaining - 1
        return money(total)

    def to_dict(self) -> dict:
        return {"workers": {k: v.to_dict() for k, v in self.workers.items()}}

    @classmethod
    def from_dict(cls, data: dict) -> "WorkforceRoster":
        return cls({k: Worker.from_dict(v) for k, v in data.get("workers", {}).items()})


def build_default_roster(project_id: str | None = None) -> WorkforceRoster:
    """Create a complete roster covering all 12 workforce roles."""
    roster = WorkforceRoster()
    sample_names = [
        "Amir Rezaei",
        "Hana Shirvani",
        "Omid Nazari",
        "Kaveh Farhadi",
        "Saeed Mohammadi",
        "Parisa Ghasemi",
        "Pouya Alavi",
        "Farhad Bakhtiari",
        "Mahdi Hashemi",
        "Neda Rahmani",
        "Shirin Maleki",
        "Arash Niknam",
    ]
    for idx, role in enumerate(WorkerRole, start=1):
        spec = ROLE_SPECS[role]
        w = Worker(
            worker_id=f"WRK-{idx:02d}",
            name=sample_names[idx - 1],
            role=role,
            skill_level=7 if idx <= 6 else 6,
            daily_salary=spec["daily_rate"],
            experience_years=5 if idx <= 6 else 4,
            assigned_project_id=project_id,
            is_blind=False,
        )
        roster.add_worker(w)
    # Add 2 extra general workers for realistic crew sizing
    roster.add_worker(
        Worker("WRK-13", "Sina Akbari", WorkerRole.CONSTRUCTION_WORKER, 5, Decimal("110.00"), assigned_project_id=project_id)
    )
    roster.add_worker(
        Worker("WRK-14", "Yasin Kazemi", WorkerRole.CONSTRUCTION_WORKER, 5, Decimal("110.00"), assigned_project_id=project_id)
    )
    return roster
