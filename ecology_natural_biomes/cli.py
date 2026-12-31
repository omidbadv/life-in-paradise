"""Keyboard-first, bilingual (fa/en), NVDA-compatible text CLI (no forced custom TTS)."""

from __future__ import annotations

import sys
from typing import Callable, List, Optional

from .demo import build_acceptance_world
from .engine import EcologyWorldEngine
from .i18n import announce, t


class EcologyCLI:
    """Interactive screen-reader-friendly CLI exposing location search and species guides."""

    def __init__(
        self,
        engine: Optional[EcologyWorldEngine] = None,
        lang: str = "en",
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        self.engine = engine or build_acceptance_world()
        self.lang = "fa" if lang == "fa" else "en"
        self.input_fn = input_fn
        self.output_fn = output_fn

    def _emit(self, text: str, urgency: str = "polite") -> str:
        msg = announce(text, lang=self.lang, urgency=urgency).render_cli()
        self.output_fn(msg)
        return msg

    def list_biomes(self) -> List[str]:
        lines: List[str] = []
        for biome in self.engine.biomes.values():
            line = (
                f"{biome.name.get(self.lang)} ({biome.biome_type.value}) | "
                f"water={biome.water.availability_index():.2f} "
                f"veg={biome.vegetation_density:.2f} "
                f"canopy={biome.canopy_density:.2f} "
                f"wildlife={self.engine.total_wildlife_in_biome(biome.biome_id)} "
                f"health={biome.health_score:.2f}"
            )
            lines.append(self._emit(line))
        return lines

    def search_locations(self, query: str) -> List[str]:
        hits = self.engine.geography.search(query, lang=self.lang)
        if not hits:
            return [self._emit(t("no_results", self.lang))]
        lines: List[str] = []
        for feat in hits:
            line = (
                f"{feat.name.get(self.lang)} [{feat.feature_type.value}] | "
                f"biome={feat.biome_id or 'none'} | "
                f"region={feat.hierarchy.province_id}/{feat.hierarchy.state_id}"
            )
            lines.append(self._emit(line))
        return lines

    def show_species_guide(self, query: str = "") -> List[str]:
        guides = self.engine.get_species_guide(query)
        if not guides:
            return [self._emit(t("no_results", self.lang))]
        lines: List[str] = []
        for guide in guides:
            text = (
                f"{guide.title.get(self.lang)} — {guide.transcript.get(self.lang)} "
                f"({guide.habitat_summary.get(self.lang)}) "
                f"[cue={guide.sound_cue_metadata}; {guide.duration_seconds}s]"
            )
            lines.append(self._emit(text))
        return lines

    def list_parks(self) -> List[str]:
        lines: List[str] = []
        for site in self.engine.ecotourism_sites.values():
            line = (
                f"{site.name.get(self.lang)} [{site.site_type.value}] | "
                f"fee={site.entry_fee} lodge={site.lodge_nightly_rate} "
                f"cap={site.daily_visitor_cap} hours={site.visit_schedule.get(self.lang)}"
            )
            lines.append(self._emit(line))
        return lines

    def handle_command(self, key: str) -> bool:
        """Process a single keyboard command. Returns False when quitting."""
        cmd = key.strip().upper()
        if cmd == "Q":
            self._emit(t("goodbye", self.lang))
            return False
        if cmd == "H":
            self._emit(t("cli_help", self.lang))
        elif cmd == "L":
            self.list_biomes()
        elif cmd == "S":
            query = self.input_fn(t("prompt_search", self.lang))
            self.search_locations(query)
        elif cmd == "G":
            query = self.input_fn(t("prompt_species", self.lang))
            self.show_species_guide(query)
        elif cmd == "T":
            raw = self.input_fn(t("prompt_ticks", self.lang)).strip()
            ticks = int(raw) if raw.isdigit() and int(raw) > 0 else 1
            self.engine.step(ticks=ticks)
            self._emit(f"tick={self.engine.tick}")
            self.list_biomes()
        elif cmd == "R":
            mode = self.input_fn(t("prompt_mode", self.lang)).strip().lower()
            if mode not in ("rain", "drought", "normal"):
                mode = "normal"
            self.engine.weather_adapter.set_mode(mode)
            if mode == "drought":
                self._emit(t("drought_alert", self.lang), urgency="assertive")
            elif mode == "rain":
                self._emit(t("rain_boost", self.lang), urgency="polite")
            else:
                self._emit(t("normal_weather", self.lang), urgency="polite")
        elif cmd == "P":
            self.list_parks()
        elif cmd == "F":
            self.lang = "fa" if self.lang == "en" else "en"
            self._emit(t("lang_switched", self.lang))
        else:
            self._emit(t("unknown_command", self.lang))
        return True

    def run(self) -> None:
        self._emit(t("cli_title", self.lang))
        self._emit(t("cli_help", self.lang))
        while True:
            key = self.input_fn(t("prompt_choice", self.lang))
            if not self.handle_command(key):
                break


def main() -> None:
    lang = "fa" if "--fa" in sys.argv else "en"
    EcologyCLI(lang=lang).run()


if __name__ == "__main__":
    main()
