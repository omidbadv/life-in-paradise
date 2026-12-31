"""Section I: Keyboard-first, text-first, NVDA-friendly bilingual CLI."""

from __future__ import annotations

from typing import List, Optional

from .core import money_to_str
from .departments import DepartmentType
from .i18n import (
    ScreenReaderAnnouncement,
    announce_department_location,
    announce_turn_queue,
    department_label,
    get_direction,
    translate,
)
from .sample_hospital import HealthcareWorld, build_sample_hospital


def _fmt(text: str, locale: str, aria_live: str = "polite") -> str:
    direction = get_direction(locale)
    return f'[dir="{direction}" lang="{locale}" aria-live="{aria_live}"] {text}'


def handle_command(world: HealthcareWorld, raw_cmd: str, facility_id: str = "FAC_MAIN") -> List[str]:
    """Execute a single keyboard command and return structured screen-reader-ready lines."""
    cmd = raw_cmd.strip().lower()
    loc = world.locale
    out: List[str] = []

    if cmd in ("h", "help", "?"):
        out.append(_fmt(translate("cli_help", loc), loc))
    elif cmd in ("s", "status"):
        facility = world.ministry.facilities[facility_id]
        report = world.operations.generate_operational_report(
            period=f"turn_{world.turn}",
            facility=facility,
            departments=world.departments,
            staff_map=world.staff,
            admissions=world.admissions,
            resources=world.resources,
        )
        out.append(_fmt(translate("app_title", loc), loc))
        out.append(
            _fmt(
                f"{facility.name} | Turn={world.turn} | Budget={report['facility_budget']} | "
                f"Beds={report['occupied_beds']}/{report['total_beds']} | Waiting={report['waiting_patients']}",
                loc,
            )
        )
        out.append(_fmt(translate("disclaimer", loc), loc))
    elif cmd in ("q", "queue"):
        dept_id = f"{facility_id}_{DepartmentType.RECEPTION.value}"
        q = world.admissions.queues.get(dept_id, [])
        if not q:
            out.append(_fmt("Reception queue is empty." if loc == "en" else "صف پذیرش خالی است.", loc))
        else:
            for idx, aid in enumerate(q, start=1):
                ann = announce_turn_queue(world.turn, idx, DepartmentType.RECEPTION.value, len(q), loc)
                out.append(ann.format_cli_line())
    elif cmd in ("d", "departments"):
        facility = world.ministry.facilities[facility_id]
        for dept in world.departments.values():
            if dept.facility_id == facility_id:
                ann = announce_department_location(
                    world.turn, facility.name, dept.department_type.value, dept.floor, dept.wing, loc
                )
                out.append(ann.format_cli_line())
    elif cmd in ("b", "beds"):
        for dept in world.departments.values():
            if dept.facility_id == facility_id and dept.bed_capacity > 0:
                msg = translate(
                    "bed_capacity",
                    loc,
                    department=department_label(dept.department_type.value, loc),
                    occupied=dept.occupied_beds,
                    capacity=dept.effective_bed_capacity,
                    available=dept.available_beds,
                )
                out.append(_fmt(msg, loc))
    elif cmd in ("r", "resources"):
        for item in world.resources.items.values():
            if item.facility_id == facility_id:
                flag = "LOW" if item.is_low_stock else "OK"
                out.append(
                    _fmt(
                        f"{item.name} ({item.category.value}): qty={item.quantity}, "
                        f"min={item.reorder_level}, unit={money_to_str(item.unit_cost)} [{flag}]",
                        loc,
                        aria_live="assertive" if item.is_low_stock else "polite",
                    )
                )
    elif cmd in ("a", "admit", "admit-next"):
        res = world.process_next_reception_visit(facility_id=facility_id)
        if res is None:
            out.append(_fmt("No waiting patients to process." if loc == "en" else "بیماری در صف انتظار نیست.", loc))
        else:
            for ann_dict in res["announcements"]:
                out.append(ScreenReaderAnnouncement.from_dict(ann_dict).format_cli_line())
    elif cmd in ("n", "next", "next-turn"):
        emitted = world.step_turn(primary_facility_id=facility_id)
        out.append(_fmt(translate("turn_announcement", loc, turn=world.turn, message="Turn advanced."), loc))
        for ann in emitted:
            out.append(ann.format_cli_line())
    elif cmd in ("l", "lang", "locale"):
        world.locale = "fa" if world.locale == "en" else "en"
        out.append(_fmt(translate("locale_switched", world.locale), world.locale))
    elif cmd in ("x", "exit", "quit"):
        out.append(_fmt(translate("cli_exit", loc), loc))
    else:
        out.append(_fmt(translate("cli_unknown", loc, cmd=raw_cmd), loc, aria_live="assertive"))
    return out


def run_cli(world: Optional[HealthcareWorld] = None, max_commands: Optional[int] = None) -> None:
    """Interactive keyboard-first CLI loop compatible with NVDA/system screen readers."""
    sim = world or build_sample_hospital(locale="en")
    print(_fmt(translate("app_title", sim.locale), sim.locale))
    print(_fmt(translate("disclaimer", sim.locale), sim.locale))
    print(_fmt(translate("cli_help", sim.locale), sim.locale))

    count = 0
    while max_commands is None or count < max_commands:
        try:
            raw = input(translate("cli_prompt", sim.locale))
        except EOFError:
            break
        count += 1
        lines = handle_command(sim, raw)
        for line in lines:
            print(line)
        if raw.strip().lower() in ("x", "exit", "quit"):
            break


if __name__ == "__main__":
    run_cli()
