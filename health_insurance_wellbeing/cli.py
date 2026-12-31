"""Section H: Keyboard-First, Screen-Reader-Friendly CLI (NVDA / ARIA-compatible, no forced TTS)."""

from __future__ import annotations

import sys
from typing import Callable, List, Optional

from .accessibility import language_direction
from .models import AccessContext, AccessRole, AuthorizationError
from .simulation import HealthWellbeingWorld


def format_status_view(
    world: HealthWellbeingWorld,
    character_id: str,
    context: AccessContext,
    lang: str = "en",
) -> str:
    """Return a clean, linear text view suitable for NVDA / system screen readers."""
    data = world.read_dossier_secure(character_id, context)
    direction = language_direction(lang)
    if lang == "fa":
        return (
            f"[{lang}/{direction}] وضعیت سلامت {character_id}\n"
            f"شاخص سلامت عمومی: {data['general_health_index']}\n"
            f"انرژی روزانه: {data['daily_energy']}\n"
            f"خستگی: {data['fatigue']}\n"
            f"کیفیت خواب: {data['sleep_quality']}\n"
            f"تغذیه: {data['nutrition']}\n"
            f"فعالیت بدنی: {data['physical_activity']}\n"
            f"نیاز به استراحت: {data['rest_need']}\n"
            f"بینا (پیش‌فرض): {not data['is_blind']}"
        )
    return (
        f"[{lang}/{direction}] Health Status for {character_id}\n"
        f"General Health Index: {data['general_health_index']}\n"
        f"Daily Energy: {data['daily_energy']}\n"
        f"Fatigue: {data['fatigue']}\n"
        f"Sleep Quality: {data['sleep_quality']}\n"
        f"Nutrition: {data['nutrition']}\n"
        f"Physical Activity: {data['physical_activity']}\n"
        f"Rest Need: {data['rest_need']}\n"
        f"Sighted (default): {not data['is_blind']}"
    )


def format_appointments_view(
    world: HealthWellbeingWorld,
    character_id: str,
    context: AccessContext,
    lang: str = "en",
) -> str:
    world.read_dossier_secure(character_id, context)
    appts = world.events.list_appointments(character_id)
    if not appts:
        return "هیچ نوبتی ثبت نشده است." if lang == "fa" else "No appointments recorded."
    lines = []
    for a in appts:
        if lang == "fa":
            lines.append(f"- {a.appointment_id}: {a.service_type} در {a.facility_id} (روز {a.scheduled_day}, وضعیت: {a.status})")
        else:
            lines.append(f"- {a.appointment_id}: {a.service_type} at {a.facility_id} (Day {a.scheduled_day}, status: {a.status})")
    return "\n".join(lines)


def format_visit_history_view(
    world: HealthWellbeingWorld,
    character_id: str,
    context: AccessContext,
    lang: str = "en",
) -> str:
    data = world.read_dossier_secure(character_id, context)
    visits = data["visit_history"]
    if not visits:
        return "سابقه مراجعه‌ای ثبت نشده است." if lang == "fa" else "No visit history recorded."
    lines = []
    for v in visits:
        summary = v["summary_fa"] if lang == "fa" else v["summary_en"]
        lines.append(f"- {v['visit_id']} (Day {v['day']}): {summary}")
    return "\n".join(lines)


def format_insurance_view(
    world: HealthWellbeingWorld,
    character_id: str,
    context: AccessContext,
    lang: str = "en",
) -> str:
    world.read_dossier_secure(character_id, context)
    contracts = world.insurance.active_contracts_for(character_id)
    claims = [c for c in world.insurance.claims.values() if c.policyholder_id == character_id]
    lines: List[str] = []
    if lang == "fa":
        lines.append(f"قراردادهای فعال بیمه برای {character_id}: {len(contracts)}")
        for c in contracts:
            plan = world.insurance.plans[c.plan_id]
            lines.append(f"- {c.contract_id}: {plan.name.fa} (حق بیمه: {plan.monthly_premium:.2f}, سقف: {plan.coverage_cap:.2f})")
        lines.append(f"پرونده‌های خسارت: {len(claims)}")
        for clm in claims:
            lines.append(f"- {clm.claim_id}: {clm.status} | سهم بیمه: {clm.insurer_share:.2f} | سهم بیمار: {clm.patient_share:.2f}")
    else:
        lines.append(f"Active Insurance Contracts for {character_id}: {len(contracts)}")
        for c in contracts:
            plan = world.insurance.plans[c.plan_id]
            lines.append(f"- {c.contract_id}: {plan.name.en} (Premium: {plan.monthly_premium:.2f}, Cap: {plan.coverage_cap:.2f})")
        lines.append(f"Claims: {len(claims)}")
        for clm in claims:
            lines.append(f"- {clm.claim_id}: {clm.status} | Insurer: {clm.insurer_share:.2f} | Patient: {clm.patient_share:.2f}")
    return "\n".join(lines)


def format_costs_view(
    world: HealthWellbeingWorld,
    character_id: str,
    context: AccessContext,
    lang: str = "en",
) -> str:
    world.read_dossier_secure(character_id, context)
    rep = world.economy.citizen_expenditure_report(character_id)
    if lang == "fa":
        return (
            f"گزارش هزینه‌های سلامت {character_id}:\n"
            f"موجودی بانکی: {rep['bank_balance']}\n"
            f"خالص هزینه: {rep['net_expenditure']}\n"
            f"باقی‌مانده بودجه: {rep['remaining_budget']}"
        )
    return (
        f"Health Expenditure Report for {character_id}:\n"
        f"Bank Balance: {rep['bank_balance']}\n"
        f"Net Expenditure: {rep['net_expenditure']}\n"
        f"Remaining Budget: {rep['remaining_budget']}"
    )


def run_cli(
    world: HealthWellbeingWorld,
    character_id: str,
    context: AccessContext,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    initial_lang: str = "en",
) -> None:
    """Interactive keyboard-first CLI loop compatible with standard screen readers."""
    lang = "fa" if initial_lang == "fa" else "en"
    while True:
        if lang == "fa":
            prompt = (
                "\n[منو سلامت - صفحه‌کلیدمحور]\n"
                "1: وضعیت سلامت | 2: نوبت‌ها | 3: سابقه مراجعه | 4: بیمه و خسارت | "
                "5: هزینه‌ها | L: تغییر زبان (fa/en) | Q: خروج\n> "
            )
        else:
            prompt = (
                "\n[Health Menu - Keyboard First]\n"
                "1: Health Status | 2: Appointments | 3: Visit History | 4: Insurance & Claims | "
                "5: Costs | L: Toggle Language (en/fa) | Q: Quit\n> "
            )
        choice = input_fn(prompt).strip().lower()
        try:
            if choice == "q":
                break
            elif choice == "l":
                lang = "fa" if lang == "en" else "en"
                output_fn(f"Language set to {lang} (dir={language_direction(lang)})")
            elif choice == "1":
                output_fn(format_status_view(world, character_id, context, lang))
            elif choice == "2":
                output_fn(format_appointments_view(world, character_id, context, lang))
            elif choice == "3":
                output_fn(format_visit_history_view(world, character_id, context, lang))
            elif choice == "4":
                output_fn(format_insurance_view(world, character_id, context, lang))
            elif choice == "5":
                output_fn(format_costs_view(world, character_id, context, lang))
            else:
                output_fn("گزینه نامعتبر است." if lang == "fa" else "Invalid option. Enter 1-5, L, or Q.")
        except AuthorizationError as exc:
            output_fn(f"ACCESS DENIED: {exc}")


if __name__ == "__main__":
    from .demo import build_demo_world

    demo_world = build_demo_world()
    owner_ctx = AccessContext(actor_id="aria", role=AccessRole.SELF)
    run_cli(demo_world, "aria", owner_ctx, initial_lang="en")
