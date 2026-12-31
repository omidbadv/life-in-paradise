"""Section I: Keyboard-first, text-first NVDA-friendly bilingual CLI & end-to-end demo."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Callable, Dict, List, Optional

from .core import CharacterProfile, money
from .i18n import t
from .world import UniversityVocationalSystem


def run_end_to_end_demo(lang: str = "en") -> Dict[str, Any]:
    """Run a realistic end-to-end student-to-career workflow.

    1. Create a sighted-by-default character (from Package 01 school graduate shape).
    2. Enroll in Paradise National University (Software Engineering).
    3. Pay tuition (Decimal deducted from wallet & added to university budget).
    4. Join dorm, study hall, scientific association, and internship.
    5. Register, complete, and pass all 4 prerequisite-chained core courses.
    6. Submit & defend thesis, graduate, receive diploma, and join alumni network.
    7. Complete a vocational programming course & English language certification.
    8. Build resume and apply for Software Engineer job (receiving boosted salary).
    """
    system = UniversityVocationalSystem(lang=lang)
    char = CharacterProfile.from_school_education(
        {
            "character_id": "char_001",
            "name": "Aria Bahrami",
            "age": 18,
            "wallet": "15000.00",
            "preferred_lang": lang,
            "has_diploma": True,
            "gpa": "3.85",
            "record_id": "PKG01-HS-2026-001",
            "skills": {"mathematics": 25},
        }
    )
    system.register_character(char)

    # University admission & tuition
    uni_id = "uni_paradise_public"
    uni_budget_before = system.network.get(uni_id).budget
    dossier = system.academics.apply_and_enroll(char, uni_id, "software_engineering", "bachelor")
    tuition_paid = system.academics.pay_tuition(dossier.student_id, char)

    # Campus life
    system.campus_life.assign_dorm_room(char, "DORM-A-101", uni_id)
    system.campus_life.study_in_hall(char, 6, "programming")
    system.campus_life.join_association(char.character_id, "assoc_ai")
    system.campus_life.complete_internship(
        char, "Paradise Cloud Corp", "Junior Intern", "programming", 10
    )

    # Complete prerequisite-chained core courses
    for code in ("SWE101", "SWE201", "SWE301", "SWE401"):
        system.academics.register_course(dossier.student_id, code)
        system.academics.complete_course(
            dossier.student_id,
            char,
            code,
            assignment_scores=[Decimal("90"), Decimal("92")],
            project_score=Decimal("94"),
            midterm_score=Decimal("88"),
            final_score=Decimal("93"),
        )

    # Advisor, thesis, defense, graduation
    system.academics.assign_advisor(dossier.student_id, "stf_adv")
    system.academics.submit_thesis(
        dossier.student_id, "Accessible Distributed Learning Systems", "stf_prof", 100
    )
    system.academics.defend_thesis(dossier.student_id, Decimal("91.00"))
    diploma = system.academics.graduate(dossier.student_id, char)
    system.campus_life.register_alumnus(
        char.character_id, char.name, dossier.major_id, diploma.diploma_id
    )

    # Vocational & Language boost
    voc_enr = system.vocational.enroll(char, "voc_prog", placement_score=75)
    system.vocational.attend_class(voc_enr.enrollment_id, 8)
    system.vocational.complete_practical(voc_enr.enrollment_id, 5)
    voc_cert = system.vocational.take_exam_and_certify(
        voc_enr.enrollment_id, char, Decimal("88.00")
    )

    system.languages.placement_test(char.character_id, "english", 70, 68, 76, 72)
    system.languages.attend_conversation_class(char, "english")
    system.languages.join_speaking_club(char, "english")
    lang_cert = system.languages.issue_certificate(char, "english")

    # Resume & Job Application
    resume = system.careers.build_resume(char)
    base_salary = system.careers.job_postings["job_swe_grad"].base_salary
    employment = system.careers.apply_for_job(char, "job_swe_grad", years_experience=1)

    return {
        "character_id": char.character_id,
        "is_blind": char.is_blind,
        "student_id": dossier.student_id,
        "diploma_id": diploma.diploma_id,
        "final_gpa": str(diploma.final_gpa),
        "tuition_paid": str(tuition_paid),
        "university_budget_before": str(uni_budget_before),
        "university_budget_after": str(system.network.get(uni_id).budget),
        "vocational_certificate": voc_cert,
        "language_certificate": lang_cert,
        "base_salary": str(base_salary),
        "offered_salary": str(employment.monthly_salary),
        "resume_text": resume.render_text(lang),
        "announcements": system.accessibility.flush(),
    }


def run_cli(
    system: Optional[UniversityVocationalSystem] = None,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> None:
    """Interactive keyboard-first CLI exposing structured NVDA/screen-reader lines."""
    sys_obj = system or UniversityVocationalSystem(lang="en")
    if "char_cli" not in sys_obj.characters:
        sys_obj.register_character(CharacterProfile("char_cli", "Player", wallet=money("12000.00")))

    def emit_announcements() -> None:
        for item in sys_obj.accessibility.flush():
            output_fn(
                f'[dir="{item["dir"]}" aria-live="{item["aria_live"]}" '
                f'cue="{item["audio_cue"]}"] {item["text"]}'
            )

    while True:
        lang = sys_obj.accessibility.lang
        direction = sys_obj.accessibility.direction
        output_fn(f'\n=== [dir="{direction}"] {t("app_title", lang)} ===')
        output_fn(f"1. {t('menu_language', lang)}")
        output_fn(f"2. {t('menu_universities', lang)}")
        output_fn(f"3. {t('menu_majors', lang)}")
        output_fn(f"4. {t('menu_vocational', lang)}")
        output_fn(f"5. {t('menu_languages', lang)}")
        output_fn(f"6. {t('menu_demo', lang)}")
        output_fn("Q. Quit")

        choice = input_fn(t("menu_prompt", lang)).strip().upper()
        if choice == "Q":
            output_fn(t("exiting", lang))
            break
        elif choice == "1":
            next_lang = "fa" if lang == "en" else "en"
            sys_obj.accessibility.set_language(next_lang)
            emit_announcements()
        elif choice == "2":
            for uni in sys_obj.network.universities.values():
                output_fn(
                    f"- {uni.name.get(lang)} ({uni.university_type}) | "
                    f"Seats: {uni.available_seats} | Budget: ${uni.budget}"
                )
        elif choice == "3":
            output_fn(f"Total majors: {len(sys_obj.majors)}")
            for mid, m in list(sys_obj.majors.items())[:10]:
                output_fn(f"- {mid}: {m.name.get(lang)} (${m.tuition_per_semester}/sem)")
        elif choice == "4":
            for cid, c in sys_obj.vocational.courses.items():
                output_fn(f"- {c.area}: {c.title.get(lang)} (${c.tuition})")
        elif choice == "5":
            output_fn("Languages: " + ", ".join(sys_obj.languages.speaking_clubs.keys()))
        elif choice == "6":
            result = run_end_to_end_demo(lang=lang)
            output_fn(
                f"Demo Complete | Diploma: {result['diploma_id']} | "
                f"GPA: {result['final_gpa']} | Salary: ${result['offered_salary']}"
            )
            for ann in result["announcements"][-4:]:
                output_fn(
                    f'[dir="{ann["dir"]}" aria-live="{ann["aria_live"]}"] {ann["text"]}'
                )
        else:
            sys_obj.accessibility.announce(
                t("invalid_choice", "en"),
                t("invalid_choice", "fa"),
                aria_live="assertive",
                audio_cue="error",
                category="cli",
            )
            emit_announcements()


if __name__ == "__main__":
    run_cli()
