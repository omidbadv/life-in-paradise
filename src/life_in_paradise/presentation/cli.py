"""Keyboard-first, bilingual command shell for the Life in Paradise simulation."""
from __future__ import annotations

from life_in_paradise.indoor_navigation import (
    IndoorSession,
    IndoorSessionError,
    load_builtin_layout,
    load_builtin_layouts,
)
from life_in_paradise.simulation.clock import SimulationClock
from life_in_paradise.systems.media import MediaDataError, MediaNetwork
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
            "emergency <settlement-id> <minor|moderate|urgent|critical> [no-fly]، "
            "indoor list، indoor enter <home|hospital|shopping_mall|office> [entrance-id]، "
            "indoor look، indoor go <node-id>، indoor open <node-id>، indoor close <node-id>، indoor exit، "
            "patient register <id> <name> <age> <settlement-id> [plan-id]، patient status <id>، patient history <id>، "
            "injury <patient-id> <minor|moderate|severe|critical> <minute> <description>، "
            "care appointment <patient-id> <facility-id> <minute> <reason>، care checkin <appointment-id> <minute>، "
            "care admit <patient-id> <hospital-id> <minute> <diagnosis>، care discharge <patient-id> <minute>، "
            "care visit <patient-id> <facility-id> <minute> <cost> <diagnosis>، "
            "care prescribe <patient-id> <facility-id> <medicine> <quantity> <minute>، "
            "media status، media national، media radio، media television، "
            "media local <settlement-id>، media schedule <channel-id> [HH:MM]، "
            "media news <settlement-id>، quit"
            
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
        "clinical_registered": "پروندهٔ {name} با شناسهٔ {patient_id} ثبت شد؛ سلامت {health_points} از ۱۰۰.",
        "clinical_status": "بیمار {name}؛ سن {age}؛ سلامت {health_points} از ۱۰۰؛ وضعیت {status}؛ بیمه {plan}.",
        "clinical_history": "سوابق پزشکی {patient_id}:",
        "clinical_injury": "آسیب ثبت شد؛ شدت {severity}؛ سلامت اکنون {health_points} از ۱۰۰.",
        "clinical_appointment": "نوبت {appointment_id} برای دقیقهٔ {minute} ثبت شد.",
        "clinical_checkin": "پذیرش نوبت {appointment_id} انجام شد.",
        "clinical_admission": "بستری {admission_id} در بیمارستان {hospital_id} ثبت شد.",
        "clinical_discharge": "بیمار {patient_id} ترخیص شد؛ وضعیت {status}.",
        "clinical_prescription": "داروی {medicine} به تعداد {quantity} تحویل شد؛ هزینه {cost} اعتبار؛ سهم بیمه {insurer} اعتبار.",
        "clinical_visit": "ویزیت ثبت شد؛ تشخیص {diagnosis}؛ سهم بیمار {member} اعتبار؛ سهم بیمه {insurer} اعتبار.",
    },
    "en": {
        "welcome": "Welcome to Life in Paradise.",
        "help": (
            "Commands: help, status, advance <minutes>, health status, "
            "health at <settlement-id>, insurance plans, "
            "insurance quote <plan> <service> <amount> [out-of-network] [emergency] "
            "[immediate-threat] [medical-necessity], "
            "emergency <settlement-id> <minor|moderate|urgent|critical> [no-fly], "
            "indoor list, indoor enter <home|hospital|shopping_mall|office> [entrance-id], "
            "indoor look, indoor go <node-id>, indoor open <node-id>, indoor close <node-id>, indoor exit, "
            "patient register <id> <name> <age> <settlement-id> [plan-id], patient status <id>, patient history <id>, "
            "injury <patient-id> <minor|moderate|severe|critical> <minute> <description>, "
            "care appointment <patient-id> <facility-id> <minute> <reason>, care checkin <appointment-id> <minute>, "
            "care admit <patient-id> <hospital-id> <minute> <diagnosis>, care discharge <patient-id> <minute>, "
            "care visit <patient-id> <facility-id> <minute> <cost> <diagnosis>, "
            "care prescribe <patient-id> <facility-id> <medicine> <quantity> <minute>, "
            "media status, media national, media radio, media television, "
            "media local <settlement-id>, media schedule <channel-id> [HH:MM], "
            "media news <settlement-id>, quit"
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
        "clinical_registered": "Patient {name} ({patient_id}) registered; health {health_points}/100.",
        "clinical_status": "Patient {name}; age {age}; health {health_points}/100; status {status}; insurance {plan}.",
        "clinical_history": "Medical history for {patient_id}:",
        "clinical_injury": "Injury recorded; severity {severity}; health now {health_points}/100.",
        "clinical_appointment": "Appointment {appointment_id} booked for minute {minute}.",
        "clinical_checkin": "Appointment {appointment_id} checked in.",
        "clinical_admission": "Admission {admission_id} recorded at hospital {hospital_id}.",
        "clinical_discharge": "Patient {patient_id} discharged; status {status}.",
        "clinical_prescription": "Dispensed {quantity} of {medicine}; cost {cost} credits; insurer share {insurer} credits.",
        "clinical_visit": "Visit recorded; diagnosis {diagnosis}; member share {member} credits; insurer share {insurer} credits.",
    },
}


def _service_system() -> NationalServices:
    return NationalServices(default_repository_root())



def _run_indoor_command(
    parts: list[str],
    messages: dict[str, str],
    language: str,
    session: IndoorSession | None,
):
    """Execute a bilingual, text-only indoor exploration command."""
    if len(parts) < 2:
        raise IndoorSessionError("Use indoor list, enter, look, go, open, close, or exit")
    action = parts[1].casefold()

    if action == "list" and len(parts) == 2:
        layouts = load_builtin_layouts(default_repository_root())
        heading = "ساختمان‌های نمونه:" if language == "fa" else "Built-in sample buildings:"
        lines = [heading]
        for building_type, layout in layouts.items():
            name = layout.name_fa if language == "fa" else layout.name_en
            lines.append(f"{building_type}: {name}; {len(layout.nodes)} locations")
        return "\\n".join(lines), session

    if action == "enter" and len(parts) in {3, 4}:
        if session is not None and not session.exited:
            raise IndoorSessionError("Exit the current building before entering another")
        layout = load_builtin_layout(default_repository_root(), parts[2].casefold())
        session = IndoorSession(
            layout,
            parts[3] if len(parts) == 4 else None,
            language=language,
        )
        view = session.look()
        prefix = (
            f"وارد {view['building_name']} شدید."
            if language == "fa"
            else f"You entered {view['building_name']}."
        )
        return prefix + "\\n" + view["location"], session

    if action == "exit" and len(parts) == 2:
        if session is None:
            raise IndoorSessionError("You are not inside a building")
        result = session.exit()
        message = (
            f"از {result['building_name']} خارج شدید؛ ورودی: {result['entrance_name']}."
            if language == "fa"
            else f"You left {result['building_name']} through {result['entrance_name']}."
        )
        return message, None

    if session is None:
        raise IndoorSessionError("Enter a building first with indoor enter <building-type>")

    if action == "look" and len(parts) == 2:
        view = session.look()
        lines = [view["location"]]
        lines.append("مسیرهای نزدیک:" if language == "fa" else "Nearby passages:")
        if not view["nearby"]:
            lines.append("مسیر عمومی مجاوری نیست." if language == "fa" else "No nearby public passage.")
        for item in view["nearby"]:
            if language == "fa":
                state = "؛ در بسته" if item["door_closed"] else "؛ در باز" if item["action"] == "door" else ""
                lines.append(f"{item['name']}؛ شناسه {item['node_id']}{state}؛ {item['distance_m']:g} متر")
            else:
                state = "; door closed" if item["door_closed"] else "; door open" if item["action"] == "door" else ""
                lines.append(f"{item['name']}; ID {item['node_id']}{state}; {item['distance_m']:g} m")
        return "\\n".join(lines), session

    if action == "go" and len(parts) == 3:
        route = session.go_to(parts[2])
        distance = (
            f"مسافت مسیر: {route['total_distance_m']:g} متر."
            if language == "fa"
            else f"Route distance: {route['total_distance_m']:g} metres."
        )
        return "\\n".join(route["narration"] + [distance]), session

    if action in {"open", "close"} and len(parts) == 3:
        result = (
            session.open_door(parts[2])
            if action == "open"
            else session.close_door(parts[2])
        )
        if language == "fa":
            state = "باز" if result["is_open"] else "بسته"
            if result["changed"]:
                message = f"درِ {result['name']} {state} شد."
            else:
                message = f"درِ {result['name']} از قبل {state} بود."
        else:
            state = "open" if result["is_open"] else "closed"
            if result["changed"]:
                message = f"The doorway to {result['name']} is now {state}."
            else:
                message = f"The doorway to {result['name']} was already {state}."
        return message, session

    raise IndoorSessionError(
        "Use indoor list, enter, look, go, open, close, or exit with the required arguments"
    )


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


    if action == "patient" and len(parts) >= 3:
        services = services or _service_system()
        if parts[1].casefold() == "register" and len(parts) in {6, 7}:
            patient = services.clinical.register_patient(
                parts[2], parts[3], int(parts[4]), parts[5],
                parts[6] if len(parts) == 7 else "public_basic",
            )
            return messages["clinical_registered"].format(**patient), services
        if parts[1].casefold() == "status" and len(parts) == 3:
            patient = services.clinical.patient_status(parts[2])
            return messages["clinical_status"].format(
                name=patient["name"], age=patient["age_years"],
                health_points=patient["health_points"], status=patient["status"],
                plan=patient["insurance_plan_id"]), services
        if parts[1].casefold() == "history" and len(parts) == 3:
            history = services.clinical.patient_history(parts[2])
            lines = [messages["clinical_history"].format(patient_id=parts[2])]
            for event in history:
                detail = event.get("description", event.get("diagnosis", event.get("medicine_name", "")))
                lines.append(f'{event.get("event_type", "record")}; minute {event.get("minute", "unknown")}; {detail}')
            return "\\n".join(lines), services

    if action == "injury" and len(parts) >= 5:
        services = services or _service_system()
        event = services.clinical.apply_injury(
            parts[1], parts[2], " ".join(parts[4:]), minute=int(parts[3]))
        return messages["clinical_injury"].format(
            severity=event["severity"], health_points=event["health_points_after"]), services

    if action == "care" and len(parts) >= 3:
        services = services or _service_system()
        sub = parts[1].casefold()
        if sub == "appointment" and len(parts) >= 6:
            item = services.clinical.book_appointment(parts[2], parts[3], int(parts[4]), " ".join(parts[5:]))
            return messages["clinical_appointment"].format(appointment_id=item["appointment_id"], minute=item["appointment_minute"]), services
        if sub == "checkin" and len(parts) == 4:
            item = services.clinical.check_in(parts[2], minute=int(parts[3]))
            return messages["clinical_checkin"].format(appointment_id=item["appointment_id"]), services
        if sub == "admit" and len(parts) >= 6:
            item = services.clinical.admit_patient(parts[2], parts[3], " ".join(parts[5:]), minute=int(parts[4]))
            return messages["clinical_admission"].format(admission_id=item["admission_id"], hospital_id=item["hospital_id"]), services
        if sub == "discharge" and len(parts) == 4:
            services.clinical.discharge_patient(parts[2], minute=int(parts[3]))
            patient = services.clinical.patient_status(parts[2])
            return messages["clinical_discharge"].format(patient_id=parts[2], status=patient["status"]), services
        if sub == "visit" and len(parts) >= 7:
            item = services.clinical.record_visit(parts[2], parts[3], " ".join(parts[6:]), minute=int(parts[4]), gross_cost=float(parts[5]))
            return messages["clinical_visit"].format(diagnosis=item["diagnosis"], member=item["claim"]["member_payment"], insurer=item["claim"]["insurer_payment"]), services
        if sub == "prescribe" and len(parts) == 7:
            item = services.clinical.dispense_medication(parts[2], parts[3], parts[4], int(parts[5]), minute=int(parts[6]))
            return messages["clinical_prescription"].format(medicine=item["medicine_name"], quantity=item["quantity"], cost=item["gross_cost"], insurer=item["claim"]["insurer_payment"]), services

    raise NationalServicesError(messages["bad_command"])


def _run_media_command(
    parts: list[str],
    messages: dict[str, str],
    language: str,
    clock: SimulationClock,
    media: MediaNetwork | None,
):
    """Execute a text-only media command and return its output and cached network."""
    if not parts or parts[0].casefold() != "media":
        raise MediaDataError(messages["bad_command"])
    media = media or MediaNetwork(default_repository_root())
    action = parts[1].casefold() if len(parts) > 1 else ""

    if action == "status" and len(parts) == 2:
        summary = media.summary()
        if language == "fa":
            output = (
                f"شبکهٔ رسانه‌ای: {summary['national_radio']} رادیوی سراسری، "
                f"{summary['national_television']} تلویزیون سراسری، "
                f"{summary['local_radio']} خدمت رادیویی محلی، "
                f"{summary['local_television']} تلویزیون محلی، "
                f"{summary['settlements']} سکونتگاه تحت پوشش."
            )
        else:
            output = (
                f"Media network: {summary['national_radio']} national radio channels, "
                f"{summary['national_television']} national television channels, "
                f"{summary['local_radio']} local radio services, "
                f"{summary['local_television']} local television services, "
                f"{summary['settlements']} covered settlements."
            )
        return output, media

    if action in {"national", "radio", "television"} and len(parts) == 2:
        kind = None if action == "national" else action
        channels = media.national_channels(kind, language)
        heading = "شبکه‌های رسانه‌ای سراسری:" if language == "fa" else "National media channels:"
        lines = [heading]
        for item in channels:
            label = ("رادیو" if item["kind"] == "radio" else "تلویزیون") if language == "fa" else item["kind"].title()
            lines.append(f"{item['name']}؛ شناسه: {item['id']}؛ نوع: {label}؛ موضوع: {item['focus']}" if language == "fa" else f"{item['name']}; ID: {item['id']}; type: {label}; focus: {item['focus']}")
        return "\n".join(lines), media

    if action == "local" and len(parts) == 3:
        local = media.local_media(parts[2], language)
        settlement = local["settlement"]
        if language == "fa":
            lines = [
                f"رسانه‌های محلی {settlement['name']}؛ نوع سکونتگاه: {settlement['kind']}.",
                f"{local['radio']['name']}؛ شناسه: {local['radio']['id']}؛ {local['radio']['focus']}.",
            ]
            if local["television"]:
                lines.append(f"{local['television']['name']}؛ شناسه: {local['television']['id']}؛ {local['television']['focus']}.")
            else:
                lines.append("تلویزیون محلی مستقل در این رده تعریف نشده است؛ بولتن متنی محلی ارائه می‌شود.")
        else:
            lines = [
                f"Local media for {settlement['name']}; settlement type: {settlement['kind']}.",
                f"{local['radio']['name']}; ID: {local['radio']['id']}; {local['radio']['focus']}.",
            ]
            if local["television"]:
                lines.append(f"{local['television']['name']}; ID: {local['television']['id']}; {local['television']['focus']}.")
            else:
                lines.append("No standalone local television station is defined at this tier; a text bulletin relay is provided.")
        return "\n".join(lines), media

    if action == "schedule" and len(parts) in {3, 4}:
        time = parts[3] if len(parts) == 4 else clock.time_label
        item = media.schedule_at(parts[2], time, language)
        if language == "fa":
            return f"جدول پخش {item['channel']}؛ ساعت {item['time']}؛ برنامه: {item['program']}؛ دسته: {item['genre']}.", media
        return f"Schedule for {item['channel']}; time {item['time']}; programme: {item['program']}; category: {item['genre']}.", media

    if action == "news" and len(parts) == 3:
        return media.local_news_notice(parts[2], language), media

    raise MediaDataError(messages["bad_command"])


def run_cli(language: str = "fa") -> int:
    """Run the accessible text shell; output remains plain and screen-reader friendly."""
    language = language if language in MESSAGES else "fa"
    messages = MESSAGES[language]
    clock = SimulationClock()
    services: NationalServices | None = None
    media: MediaNetwork | None = None
    indoor_session: IndoorSession | None = None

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
            if action == "indoor":
                output, indoor_session = _run_indoor_command(
                    parts, messages, language, indoor_session
                )
            elif action == "media":
                output, media = _run_media_command(parts, messages, language, clock, media)
            else:
                output, services = _run_service_command(parts, messages, services)
        except (NationalServicesError, MediaDataError, ValueError, OSError) as exc:
            print(messages["service_error"].format(message=str(exc)))
            continue
        print(output)


def main() -> int:
    """Console script entry point."""
    return run_cli()
