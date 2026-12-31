"""Bilingual (fa/en) localization and screen-reader-ready aria-live announcements.

Provides structured announcements suitable for NVDA / system screen readers
without forcing any custom TTS engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Dict, Literal

from .core import money_to_str

Locale = Literal["en", "fa"]
AriaLive = Literal["polite", "assertive"]

SUPPORTED_LOCALES = ("en", "fa")

DIRECTION_MAP: Dict[str, str] = {
    "en": "ltr",
    "fa": "rtl",
}

MESSAGES: Dict[str, Dict[str, str]] = {
    "en": {
        "app_title": "Healthcare Network & Hospital Simulation",
        "turn_announcement": "Turn {turn}: {message}",
        "queue_status": "Queue position {position} in {department}. Waiting patients: {count}.",
        "department_location": "Location: {facility}, {department} (floor {floor}, wing {wing}).",
        "admission_status": "Admission {admission_id} for patient {patient_id}: {status}.",
        "service_cost": "Service cost: {total} | Insurance covered: {covered} | Patient share: {patient_share}.",
        "bed_capacity": "Department {department} beds: {occupied}/{capacity} occupied ({available} available).",
        "shortage_alert": "Shortage alert for {item_name}: {quantity} remaining (minimum {reorder_level}).",
        "surge_alert": "Surge mode active at {facility}. Load factor: {load_factor}. Extra beds activated: {extra_beds}.",
        "shift_assigned": "Staff {staff_name} assigned to {shift} shift in {department}.",
        "discharge_complete": "Patient {patient_id} discharged from {department}. Final balance: {patient_share}.",
        "cli_help": "Commands: [s]tatus, [q]ueue, [d]epartments, [b]eds, [r]esources, [a]dmit-next, [n]ext-turn, [l]ang, [h]elp, [x]exit",
        "cli_prompt": "Enter command key: ",
        "cli_exit": "Exiting Healthcare Network simulation.",
        "cli_unknown": "Unknown command '{cmd}'. Press h for help.",
        "locale_switched": "Language switched to English (LTR).",
        "disclaimer": "Simulation notice: Administrative and logistics simulation only. No medical diagnosis, dosing, or treatment advice.",
    },
    "fa": {
        "app_title": "شبیه‌ساز شبکه سلامت و بیمارستان",
        "turn_announcement": "نوبت {turn}: {message}",
        "queue_status": "جایگاه در صف {position} در بخش {department}. تعداد بیماران منتظر: {count}.",
        "department_location": "موقعیت: {facility}، بخش {department} (طبقه {floor}، بال {wing}).",
        "admission_status": "وضعیت پذیرش {admission_id} برای بیمار {patient_id}: {status}.",
        "service_cost": "هزینه خدمت: {total} | سهم بیمه: {covered} | سهم بیمار: {patient_share}.",
        "bed_capacity": "تخت‌های بخش {department}: {occupied} از {capacity} اشغال ({available} آزاد).",
        "shortage_alert": "هشدار کمبود برای {item_name}: موجودی {quantity} (حداقل سفارش {reorder_level}).",
        "surge_alert": "حالت اوج مراجعه در {facility} فعال شد. ضریب بار: {load_factor}. تخت‌های اضافه: {extra_beds}.",
        "shift_assigned": "کارمند {staff_name} به شیفت {shift} در بخش {department} اختصاص یافت.",
        "discharge_complete": "بیمار {patient_id} از بخش {department} ترخیص شد. مانده نهایی: {patient_share}.",
        "cli_help": "دستورات: [s] وضعیت، [q] صف، [d] بخش‌ها، [b] تخت‌ها، [r] منابع، [a] پذیرش بعدی، [n] نوبت بعد، [l] زبان، [h] راهنما، [x] خروج",
        "cli_prompt": "کلید دستور را وارد کنید: ",
        "cli_exit": "خروج از شبیه‌ساز شبکه سلامت.",
        "cli_unknown": "دستور ناشناخته «{cmd}». برای راهنما کلید h را بزنید.",
        "locale_switched": "زبان به فارسی (راست‌به‌چپ) تغییر یافت.",
        "disclaimer": "توجه: این شبیه‌ساز صرفاً اداری و لجستیکی است و هیچ‌گونه تشخیص پزشکی، دوز دارو یا توصیه درمانی ارائه نمی‌دهد.",
    },
}

DEPARTMENT_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "reception": "Reception",
        "information_desk": "Information Desk",
        "waiting_area": "Waiting Area",
        "inpatient_ward": "Inpatient Ward",
        "icu": "ICU (Management)",
        "pediatrics": "Pediatrics",
        "internal_medicine": "Internal Medicine",
        "surgery": "Surgery (Service Sim)",
        "emergency_department": "Emergency Department",
        "laboratory": "Laboratory",
        "imaging": "Imaging",
        "pharmacy": "Pharmacy",
        "medical_records": "Medical Records",
        "finance": "Finance",
        "insurance_management": "Insurance Management",
        "staff_lounge": "Staff Lounge",
        "equipment_warehouse": "Equipment Warehouse",
        "general_services": "General Services",
    },
    "fa": {
        "reception": "پذیرش",
        "information_desk": "اطلاعات",
        "waiting_area": "سالن انتظار",
        "inpatient_ward": "بخش بستری",
        "icu": "مراقبت‌های ویژه (مدیریت)",
        "pediatrics": "کودکان",
        "internal_medicine": "داخلی",
        "surgery": "جراحی (شبیه‌سازی خدمت)",
        "emergency_department": "اورژانس",
        "laboratory": "آزمایشگاه",
        "imaging": "تصویربرداری",
        "pharmacy": "داروخانه",
        "medical_records": "مدارک پزشکی",
        "finance": "مالی",
        "insurance_management": "مدیریت بیمه",
        "staff_lounge": "اتاق استراحت کارکنان",
        "equipment_warehouse": "انبار تجهیزات",
        "general_services": "خدمات عمومی",
    },
}


def get_direction(locale: str) -> str:
    """Return 'rtl' for Persian ('fa') and 'ltr' for English ('en')."""
    if locale not in DIRECTION_MAP:
        raise ValueError(f"Unsupported locale: {locale!r}. Expected one of {SUPPORTED_LOCALES}.")
    return DIRECTION_MAP[locale]


def translate(key: str, locale: str = "en", **kwargs: Any) -> str:
    """Translate a message key into the requested locale."""
    if locale not in MESSAGES:
        raise ValueError(f"Unsupported locale: {locale!r}.")
    template = MESSAGES[locale][key]
    return template.format(**kwargs)


def department_label(dept_type: str, locale: str = "en") -> str:
    """Return localized display label for a department type."""
    if locale not in DEPARTMENT_LABELS:
        raise ValueError(f"Unsupported locale: {locale!r}.")
    return DEPARTMENT_LABELS[locale].get(dept_type, dept_type.replace("_", " ").title())


@dataclass
class ScreenReaderAnnouncement:
    """Structured aria-live announcement compatible with NVDA / system screen readers."""

    text: str
    locale: str = "en"
    direction: str = "ltr"
    aria_live: AriaLive = "polite"
    category: str = "status"
    turn: int = 0
    metadata: Dict[str, Any] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.direction = get_direction(self.locale)
        if self.aria_live not in ("polite", "assertive"):
            raise ValueError(f"Invalid aria_live value: {self.aria_live!r}")
        if self.metadata is None:
            self.metadata = {}

    def format_cli_line(self) -> str:
        """Render a clean text-first line with explicit dir and aria-live tags."""
        return f'[dir="{self.direction}" lang="{self.locale}" aria-live="{self.aria_live}"] {self.text}'

    def to_dict(self) -> Dict[str, Any]:
        return {
            "text": self.text,
            "locale": self.locale,
            "direction": self.direction,
            "aria_live": self.aria_live,
            "category": self.category,
            "turn": self.turn,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScreenReaderAnnouncement":
        return cls(
            text=data["text"],
            locale=data.get("locale", "en"),
            direction=data.get("direction", get_direction(data.get("locale", "en"))),
            aria_live=data.get("aria_live", "polite"),
            category=data.get("category", "status"),
            turn=int(data.get("turn", 0)),
            metadata=dict(data.get("metadata", {})),
        )


def announce_turn_queue(
    turn: int,
    position: int,
    department_type: str,
    waiting_count: int,
    locale: str = "en",
) -> ScreenReaderAnnouncement:
    dept = department_label(department_type, locale)
    body = translate("queue_status", locale, position=position, department=dept, count=waiting_count)
    full = translate("turn_announcement", locale, turn=turn, message=body)
    return ScreenReaderAnnouncement(
        text=full,
        locale=locale,
        aria_live="polite",
        category="queue",
        turn=turn,
        metadata={"position": position, "department": department_type, "waiting_count": waiting_count},
    )


def announce_department_location(
    turn: int,
    facility_name: str,
    department_type: str,
    floor: int,
    wing: str,
    locale: str = "en",
) -> ScreenReaderAnnouncement:
    dept = department_label(department_type, locale)
    text = translate(
        "department_location",
        locale,
        facility=facility_name,
        department=dept,
        floor=floor,
        wing=wing,
    )
    return ScreenReaderAnnouncement(
        text=text,
        locale=locale,
        aria_live="polite",
        category="location",
        turn=turn,
        metadata={"facility": facility_name, "department": department_type, "floor": floor, "wing": wing},
    )


def announce_admission_status(
    turn: int,
    admission_id: str,
    patient_id: str,
    status: str,
    locale: str = "en",
    urgent: bool = False,
) -> ScreenReaderAnnouncement:
    text = translate(
        "admission_status",
        locale,
        admission_id=admission_id,
        patient_id=patient_id,
        status=status,
    )
    return ScreenReaderAnnouncement(
        text=text,
        locale=locale,
        aria_live="assertive" if urgent else "polite",
        category="admission",
        turn=turn,
        metadata={"admission_id": admission_id, "patient_id": patient_id, "status": status},
    )


def announce_service_cost(
    turn: int,
    total_cost: Decimal,
    insurance_covered: Decimal,
    patient_share: Decimal,
    locale: str = "en",
) -> ScreenReaderAnnouncement:
    text = translate(
        "service_cost",
        locale,
        total=money_to_str(total_cost),
        covered=money_to_str(insurance_covered),
        patient_share=money_to_str(patient_share),
    )
    return ScreenReaderAnnouncement(
        text=text,
        locale=locale,
        aria_live="polite",
        category="billing",
        turn=turn,
        metadata={
            "total_cost": money_to_str(total_cost),
            "insurance_covered": money_to_str(insurance_covered),
            "patient_share": money_to_str(patient_share),
        },
    )


def announce_alert(
    turn: int,
    key: str,
    locale: str = "en",
    category: str = "alert",
    **kwargs: Any,
) -> ScreenReaderAnnouncement:
    text = translate(key, locale, **kwargs)
    return ScreenReaderAnnouncement(
        text=text,
        locale=locale,
        aria_live="assertive",
        category=category,
        turn=turn,
        metadata=dict(kwargs),
    )
