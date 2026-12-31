"""Section H: Keyboard-First, Text-First, Screen-Reader / NVDA-Friendly CLI.

Uses structured text, bilingual Persian (fa) / English (en) output, dir="rtl"/"ltr",
and aria-live ("polite"/"assertive") hints without forcing any custom TTS engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .i18n import AriaLive, Language, format_aria_attrs, get_direction, t
from .system import EducationSystem


@dataclass
class CLIResponse:
    """Structured screen-reader-ready CLI output payload."""

    text: str
    lang: Language
    direction: str
    aria_live: AriaLive
    should_quit: bool = False

    def attrs(self) -> dict[str, str]:
        return format_aria_attrs(self.lang, self.aria_live)


class SchoolEducationCLI:
    """Interactive and testable keyboard-first CLI for EducationSystem."""

    def __init__(
        self,
        system: EducationSystem,
        school_id: str,
        student_id: str | None = None,
        lang: Language = "en",
    ) -> None:
        self.system = system
        self.school_id = school_id
        self.student_id = student_id
        self.lang: Language = lang

    def _wrap(self, lines: list[str], aria_live: AriaLive = "polite", should_quit: bool = False) -> CLIResponse:
        direction = get_direction(self.lang)
        header = f"[lang={self.lang} dir={direction} aria-live={aria_live}]"
        return CLIResponse(
            text="\n".join([header] + lines),
            lang=self.lang,
            direction=direction,
            aria_live=aria_live,
            should_quit=should_quit,
        )

    def render_menu(self) -> CLIResponse:
        lines = [
            f"=== {t('app_title', self.lang)} ===",
            t("screen_reader_hint", self.lang),
            f"1) {t('menu_school_info', self.lang)}",
            f"2) {t('menu_schedule', self.lang)}",
            f"3) {t('menu_report_card', self.lang)}",
            f"4) {t('menu_students', self.lang)}",
            f"5) {t('menu_facilities', self.lang)}",
            f"6) {t('menu_guidance', self.lang)}",
            f"7) {t('menu_announcements', self.lang)}",
            f"L) {t('menu_language', self.lang)}",
            f"Q) {t('menu_quit', self.lang)}",
            t("menu_prompt", self.lang),
        ]
        return self._wrap(lines, aria_live="polite")

    def render_school_info(self) -> CLIResponse:
        school = self.system.schools.get(self.school_id)
        district = self.system.infrastructure.districts.get(school.district_id)
        principal = self.system.staff.staff.get(school.principal_id) if school.principal_id else None
        status_text = t("active", self.lang) if school.active else t("inactive", self.lang)
        lines = [
            f"{school.name.get(self.lang)} ({school.school_type.value})",
            f"{t('district', self.lang)}: {district.name.get(self.lang) if district else school.district_id}",
            f"Address: {school.address.get(self.lang)}" if self.lang == "en" else f"نشانی: {school.address.get(self.lang)}",
            f"{t('capacity', self.lang)}: {len(school.student_ids)}/{school.capacity}",
            f"{t('tuition', self.lang)}: {school.tuition_fee}",
            f"{t('status', self.lang)}: {status_text}",
            f"Principal: {principal.full_name}" if (principal and self.lang == "en") else f"مدیر: {principal.full_name if principal else '-'}",
        ]
        return self._wrap(lines, aria_live="polite")

    def render_weekly_schedule(self) -> CLIResponse:
        school = self.system.schools.get(self.school_id)
        student = self.system.students.students.get(self.student_id) if self.student_id else None
        target_class_id = student.class_id if student and student.class_id else (school.class_ids[0] if school.class_ids else None)
        if not target_class_id or target_class_id not in self.system.curriculum.classes:
            return self._wrap(["No class schedule found."], aria_live="assertive")
        cls = self.system.curriculum.classes[target_class_id]
        lines = [f"{cls.name.get(self.lang)} - {t('menu_schedule', self.lang)}"]
        for slot in cls.timetable:
            subj = self.system.curriculum.subjects.get(slot.subject_id)
            teacher = self.system.staff.staff.get(slot.teacher_id)
            fac = self.system.facilities.facilities.get(slot.facility_id)
            subj_name = subj.name.get(self.lang) if subj else slot.subject_id
            teacher_name = teacher.full_name if teacher else slot.teacher_id
            fac_name = fac.name.get(self.lang) if fac else slot.facility_id
            lines.append(
                f"{slot.day_of_week} P{slot.period_number}: {subj_name} | {teacher_name} | {fac_name}"
            )
        return self._wrap(lines, aria_live="polite")

    def render_report_card(self, academic_year: str = "2026-2027", semester: int = 1) -> CLIResponse:
        if not self.student_id or self.student_id not in self.system.students.students:
            return self._wrap(["No student selected."], aria_live="assertive")
        student = self.system.students.students[self.student_id]
        card = self.system.curriculum.generate_report_card(
            student_id=student.id,
            school_id=student.school_id,
            academic_year=academic_year,
            semester=semester,
            grade_level=student.grade_level,
            track=student.track,
        )
        lines = [
            f"{t('menu_report_card', self.lang)}: {student.full_name}",
            f"{t('gpa', self.lang)} (0-20): {card.weighted_gpa_20} | (0-4.0): {card.weighted_gpa_4}",
        ]
        for subject_id, score in card.subject_scores.items():
            subj = self.system.curriculum.subjects.get(subject_id)
            name = subj.name.get(self.lang) if subj else subject_id
            lines.append(f"- {name}: {score}")
        return self._wrap(lines, aria_live="polite")

    def render_students_summary(self) -> CLIResponse:
        school = self.system.schools.get(self.school_id)
        lines = [f"{t('menu_students', self.lang)} ({len(school.student_ids)})"]
        for sid in school.student_ids:
            st = self.system.students.students.get(sid)
            if not st:
                continue
            att = self.system.students.attendance_summary(sid)
            lines.append(
                f"- {st.full_name} (G{st.grade_level}, {st.track.value}, is_blind={st.is_blind}) | "
                f"P:{att['present']} A:{att['absent']} E:{att['excused']} T:{att['tardy']}"
            )
        return self._wrap(lines, aria_live="polite")

    def render_facilities_summary(self) -> CLIResponse:
        facs = self.system.facilities.list_by_school(self.school_id)
        tickets = self.system.facilities.open_tickets_for_school(self.school_id)
        lines = [
            f"{t('menu_facilities', self.lang)}: {len(facs)}",
            f"{t('open_tickets', self.lang)}: {len(tickets)}",
        ]
        for tk in tickets:
            lines.append(f"- [{tk.priority.value}/{tk.status.value}] {tk.equipment_name}: {tk.description}")
        return self._wrap(lines, aria_live="polite")

    def render_guidance_summary(self) -> CLIResponse:
        if not self.student_id or self.student_id not in self.system.students.students:
            return self._wrap(["No student selected."], aria_live="assertive")
        student = self.system.students.students[self.student_id]
        elig = self.system.guidance.check_university_eligibility(student)
        opts = self.system.guidance.evaluate_transition_options(student)
        lines = [
            f"{t('menu_guidance', self.lang)}: {student.full_name}",
            f"Track: {student.track.value} | GPA: {elig.student_gpa_20} | University eligible: {elig.eligible}",
            f"High school options: {[x.value for x in opts['theoretical_high_school']]}",
            f"Conservatory/Vocational options: {[x.value for x in opts['conservatory_or_vocational']]}",
        ]
        return self._wrap(lines, aria_live="polite")

    def render_announcements(self) -> CLIResponse:
        rendered = self.system.announcements.render_all(self.lang)
        if not rendered:
            return self._wrap([t("no_announcements", self.lang)], aria_live="polite")
        live: AriaLive = (
            "assertive"
            if any(a.aria_live == "assertive" for a in self.system.announcements.items)
            else "polite"
        )
        return self._wrap(rendered, aria_live=live)

    def handle_command(self, key: str) -> CLIResponse:
        cmd = key.strip().lower()
        if cmd == "1":
            return self.render_school_info()
        if cmd == "2":
            return self.render_weekly_schedule()
        if cmd == "3":
            return self.render_report_card()
        if cmd == "4":
            return self.render_students_summary()
        if cmd == "5":
            return self.render_facilities_summary()
        if cmd == "6":
            return self.render_guidance_summary()
        if cmd == "7":
            return self.render_announcements()
        if cmd == "l":
            self.lang = "fa" if self.lang == "en" else "en"
            return self._wrap([t("language_switched", self.lang)], aria_live="assertive")
        if cmd == "q":
            msg = "Exiting School Education System." if self.lang == "en" else "خروج از سامانه آموزش و پرورش."
            return self._wrap([msg], aria_live="polite", should_quit=True)
        return self._wrap([t("invalid_choice", self.lang)], aria_live="assertive")
