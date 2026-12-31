"""Section I: Keyboard-first, text-first bilingual CLI (``cli.py``).

Compatible with NVDA / system screen readers (no forced custom TTS engine).
Provides bilingual ``en``/``fa`` output with ``dir="rtl"/"ltr"`` and ``aria-live`` metadata.
"""

from __future__ import annotations

import json
import sys
from typing import Callable

from .academies import build_default_academies
from .athlete_profile import AthleteProfile
from .demo import run_acceptance_demo
from .models import (
    Language,
    SCHEMA_VERSION,
    format_aria_announcement,
    t,
    text_direction,
)
from .pathway import ProgressionPathway
from .skills import AthleticSkillSet


class SportsAthleteCLI:
    """Interactive keyboard-first CLI for ``sports_athlete_dev``."""

    def __init__(
        self,
        lang: Language = Language.EN,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.lang = lang
        self.input_fn = input_fn
        self.output_fn = output_fn
        self.athlete = AthleteProfile(
            name="Arman Naderi",
            age=17,
            discipline="football",
            athlete_id="ath_cli_001",
        )
        self.skills = AthleticSkillSet()
        self.academies = build_default_academies()
        self.pathway = ProgressionPathway(athlete_id=self.athlete.athlete_id)

    def announce(self, message: str, politeness: str = "polite") -> dict[str, str]:
        meta = format_aria_announcement(message, lang=self.lang, politeness=politeness)
        prefix = f"[{meta['lang']} dir={meta['dir']} aria-live={meta['aria_live']}]"
        self.output_fn(f"{prefix} {meta['text']}")
        return meta

    def toggle_language(self) -> Language:
        self.lang = Language.FA if self.lang == Language.EN else Language.EN
        self.announce(
            f"Language switched to {self.lang.value} (dir={text_direction(self.lang)})",
            politeness="assertive",
        )
        return self.lang

    def render_menu(self) -> str:
        lines = [
            f"=== {t('app_title', self.lang)} [dir={text_direction(self.lang)}] ===",
            f"1) {t('menu_view_profile', self.lang)}",
            f"2) {t('menu_view_skills', self.lang)}",
            f"3) {t('menu_view_academies', self.lang)}",
            f"4) {t('menu_view_pathway', self.lang)}",
            f"5) {t('menu_run_demo', self.lang)}",
            f"6) {t('menu_save_snapshot', self.lang)}",
            f"7) {t('menu_toggle_lang', self.lang)}",
            f"q) {t('menu_quit', self.lang)}",
        ]
        return "\n".join(lines)

    def handle_choice(self, choice: str) -> bool:
        """Process one menu command. Returns False to exit, True to continue."""
        cmd = choice.strip().lower()
        if cmd in {"q", "quit", "exit"}:
            self.announce(t("goodbye", self.lang), politeness="polite")
            return False
        if cmd == "1":
            self.announce(self.athlete.summary_text(self.lang))
            self.announce(t("sighted_default_note", self.lang))
        elif cmd == "2":
            for skill in self.skills.skills.values():
                self.output_fn(
                    f"- {skill.label(self.lang)} ({skill.key}): "
                    f"Lv {skill.level} | XP {skill.xp:.1f}/{skill.xp_required_for_next():.0f} | "
                    f"Impact {skill.performance_impact():.2f}"
                )
            self.announce(f"Overall score: {self.skills.overall_performance_score():.2f}")
        elif cmd == "3":
            for idx, acad in enumerate(self.academies.values(), start=1):
                self.output_fn(
                    f"{idx:2d}. {acad.label(self.lang)} ({acad.academy_type.value}) — "
                    f"Tuition: {acad.monthly_tuition}"
                )
            self.announce(f"Total academies listed: {len(self.academies)}")
        elif cmd == "4":
            self.announce(
                f"{self.pathway.stage_label(self.lang)} "
                f"({self.pathway.current_stage.value}, {self.pathway.progress_percent():.1f}%)"
            )
        elif cmd == "5":
            result = run_acceptance_demo()
            self.announce(
                f"Demo finished: stage={result['final_pathway_stage']}, "
                f"earnings={result['total_career_earnings']}",
                politeness="assertive",
            )
        elif cmd == "6":
            snapshot = {
                "schema_version": SCHEMA_VERSION,
                "athlete": self.athlete.to_dict(),
                "skills": self.skills.to_dict(),
                "pathway": self.pathway.to_dict(),
            }
            self.output_fn(json.dumps(snapshot, indent=2, ensure_ascii=False))
        elif cmd == "7":
            self.toggle_language()
        else:
            self.announce(t("invalid_choice", self.lang), politeness="assertive")
        return True

    def run(self) -> None:
        while True:
            self.output_fn(self.render_menu())
            try:
                choice = self.input_fn(t("menu_prompt", self.lang))
            except (EOFError, KeyboardInterrupt):
                self.announce(t("goodbye", self.lang))
                break
            if not self.handle_choice(choice):
                break


def main(argv: list[str] | None = None) -> None:
    args = argv if argv is not None else sys.argv[1:]
    lang = Language.FA if "--fa" in args else Language.EN
    cli = SportsAthleteCLI(lang=lang)
    if "--demo" in args:
        cli.handle_choice("5")
        return
    cli.run()


if __name__ == "__main__":
    main()
