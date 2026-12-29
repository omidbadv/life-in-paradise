"""Keyboard-first, bilingual command shell for the Life in Paradise simulation."""
from __future__ import annotations

from life_in_paradise.simulation.clock import SimulationClock
from life_in_paradise.systems.national_services import (
    NationalServices,
    NationalServicesError,
    default_repository_root,
)


MESSAGES = {
    "fa": {
        "welcome": "به Life in Paradise خوش آمدید.",
        "help": (
            "فرمان‌ها: help، status، advance <minutes>، health status، "
            "health at <settlement-id>، insurance plans، "
            "insurance quote <plan> <service> <amount> [out-of-network] [emergency] "
            "[immediate-threat] [medical-necessity]، "
            "emergency <settlement-id> <minor|moderate|urgent|critical> [no-fly]، quit"
        ),
        "status": "روز {day}، ساعت {time}",
        "advanced": "زمان جهان جلو رفت. روز {day}، ساعت {time}",
        "invalid": "فرمان نامعتبر است. برای راهنما help را وارد کنید.",
        "bad_minutes": "تعداد دقیقه باید یک عدد صحیح نامنفی باشد.",
        "bad_command": "ساختار فرمان درست نیست. برای راهنما help را وارد کنید.",
        "service_error": "خطا: {message}",
        "bye": "تا دیدار بعد. بدرود!",
        "health_status": (
            "شبکهٔ ملی: {settlements} سکونتگاه، {hospitals} بیمارستان، "
            "{health_facilities} مرکز سلامت، {airports} فرودگاه، "
            "{airlines} ایرلاین، {air_routes} مسیر هوایی، {islands} جزیره، "
            "{insurance_plans} طرح بیمه."
        ),
        "care_header": "مراکز درمانی در {location}:",
        "care_item": "{name}؛ نوع مرکز: {kind}؛ وضعیت: {status}",
        "referral_header": "بیمارستان‌های ارجاعی:",
        "referral_item": "{name}؛ ظرفیت برنامه‌ریزی‌شده: {beds} تخت",
        "no_facilities": "برای این مکان مرکز درمانی محلی ثبت نشده است.",
        "plans_header": "طرح‌های بیمهٔ سلامت:",
        "plan_item": "{id}: {name}؛ حق بیمهٔ ماهانه: {premium} اعتبار؛ سقف سالانه: {limit} اعتبار",
        "quote": (
            "برآورد خسارت: پرداخت بیمه {insurer} اعتبار؛ سهم بیمار {member} اعتبار؛ "
            "فرانشیز اعمال‌شده {deductible} اعتبار؛ نیاز به مجوز قبلی: {authorisation}."
        ),
        "yes": "بله",
        "no": "خیر",
        "emergency": (
            "سطح فوریت {severity}؛ پاسخ پیشنهادی {mode}؛ بیمارستان مقصد {hospital}؛ "
            "فاصلهٔ مستقیم برآوردی {distance} کیلومتر. ظرفیت بیمارستان و آماده‌بودن واحد "
            "امدادی باید در شبیه‌سازی تأیید شود."
        ),
    },
    "en": {
        "welcome": "Welcome to Life in Paradise.",
        "help": (
            "Commands: help, status, advance <minutes>, health status, "
            "health at <settlement-id>, insurance plans, "
            "insurance quote <plan> <service> <amount> [out-of-network] [emergency] "
            "[immediate-threat] [medical-necessity], "
            "emergency <settlement-id> <minor|moderate|urgent|critical> [no-fly], quit"
        ),
        "status": "Day {day}, time {time}",
        "advanced": "World time advanced. Day {day}, time {time}",
        "invalid": "Unknown command. Type help for available commands.",
        "bad_minutes": "Minutes must be a non-negative whole number.",
        "bad_command": "Command format is invalid. Type help for available commands.",
        "service_error": "Error: {message}",
        "bye": "Until next time. Goodbye!",
        "health_status": (
            "National network: {settlements} settlements, {hospitals} hospitals, "
            "{health_facilities} health facilities, {airports} airports, "
            "{airlines} airlines, {air_routes} air routes, {islands} islands, "
            "{insurance_plans} insurance plans."
        ),
        "care_header": "Care facilities at {location}:",
        "care_item": "{name}; type: {kind}; status: {status}",
        "referral_header": "Referral hospitals:",
        "referral_item": "{name}; planned capacity: {beds} beds",
        "no_facilities": "No local care facility is registered for this location.",
        "plans_header": "Health insurance plans:",
        "plan_item": "{id}: {name}; monthly premium: {premium} credits; annual limit: {limit} credits",
        "quote": (
            "Claim estimate: insurer pays {insurer} credits; member pays {member} credits; "
            "deductible applied {deductible} credits; prior authorisation required: {authorisation}."
        ),
        "yes": "yes",
        "no": "no",
        "emergency": (
            "Triage {severity}; recommended response {mode}; receiving hospital {hospital}; "
            "estimated straight-line distance {distance} km. Hospital capacity and unit "
            "availability must be confirmed in the simulation."
        ),
    },
}


def _service_system() -> NationalServices:
    return NationalServices(default_repository_root())


def _run_service_command(parts: list[str], messages: dict[str, str], services: NationalServices | None):
    """Execute a national service command and return its output and cached facade."""
    action = parts[0].casefold()

    if action == "health" and len(parts) == 2 and parts[1].casefold() == "status":
        services = services or _service_system()
        return messages["health_status"].format(**services.summary()), services

    if action == "health" and len(parts) == 3 and parts[1].casefold() == "at":
        services = services or _service_system()
        result = services.care_at(parts[2])
        location = result["location"]
        lines = [messages["care_header"].format(location=location["name"])]
        if not result["facilities"]:
            lines.append(messages["no_facilities"])
        for facility in result["facilities"]:
            lines.append(messages["care_item"].format(
                name=facility["name"],
                kind=facility["facility_type"],
                status=facility.get("status", "planned"),
            ))
        if result["referral_hospitals"]:
            lines.append(messages["referral_header"])
            for hospital in result["referral_hospitals"]:
                lines.append(messages["referral_item"].format(
                    name=hospital["name"], beds=hospital.get("beds", "unknown")
                ))
        return "\n".join(lines), services

    if action == "insurance" and len(parts) == 2 and parts[1].casefold() == "plans":
        services = services or _service_system()
        lines = [messages["plans_header"]]
        for plan in services.list_insurance_plans():
            lines.append(messages["plan_item"].format(
                id=plan["id"],
                name=plan.get("name_fa") if messages is MESSAGES["fa"] else plan.get("name_en"),
                premium=plan["monthly_premium"],
                limit=plan["annual_limit"],
            ))
        return "\n".join(lines), services

    if action == "insurance" and len(parts) >= 5 and parts[1].casefold() == "quote":
        services = services or _service_system()
        try:
            amount = float(parts[4])
        except ValueError as exc:
            raise NationalServicesError("Claim amount must be numeric") from exc
        flags = {item.casefold() for item in parts[5:]}
        result = services.quote_insurance(
            parts[2],
            parts[3],
            amount,
            in_network="out-of-network" not in flags,
            emergency="emergency" in flags,
            immediate_threat="immediate-threat" in flags,
            medical_necessity_confirmed="medical-necessity" in flags,
        )
        return messages["quote"].format(
            insurer=result["insurer_payment"],
            member=result["member_payment"],
            deductible=result["deductible_applied"],
            authorisation=messages["yes"] if result["prior_authorisation_required"] else messages["no"],
        ), services

    if action == "emergency" and len(parts) in {3, 4}:
        services = services or _service_system()
        result = services.emergency_at(
            parts[1],
            parts[2],
            weather_allows_flight=not (len(parts) == 4 and parts[3].casefold() == "no-fly"),
        )
        return messages["emergency"].format(
            severity=result["severity"],
            mode=result["response_mode"],
            hospital=result["receiving_hospital_name"],
            distance=result["estimated_straight_line_distance_km"],
        ), services

    raise NationalServicesError(messages["bad_command"])


def run_cli(language: str = "fa") -> int:
    """Run the accessible text shell; output remains plain and screen-reader friendly."""
    messages = MESSAGES.get(language, MESSAGES["fa"])
    clock = SimulationClock()
    services: NationalServices | None = None

    print(messages["welcome"])
    print(messages["help"])

    while True:
        try:
            command = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            print(messages["bye"])
            return 0

        if not command:
            continue

        parts = command.split()
        action = parts[0].casefold()

        if action in {"quit", "exit"} and len(parts) == 1:
            print(messages["bye"])
            return 0
        if action == "help" and len(parts) == 1:
            print(messages["help"])
            continue
        if action == "status" and len(parts) == 1:
            print(messages["status"].format(day=clock.day, time=clock.time_label))
            continue
        if action == "advance" and len(parts) == 2:
            try:
                minutes = int(parts[1])
                clock.advance(minutes)
            except (ValueError, TypeError):
                print(messages["bad_minutes"])
                continue
            print(messages["advanced"].format(day=clock.day, time=clock.time_label))
            continue

        try:
            output, services = _run_service_command(parts, messages, services)
        except (NationalServicesError, ValueError, OSError) as exc:
            print(messages["service_error"].format(message=str(exc)))
            continue
        print(output)


def main() -> int:
    """Console script entry point."""
    return run_cli()
