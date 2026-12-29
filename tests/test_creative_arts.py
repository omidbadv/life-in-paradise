"""Comprehensive pytest- and unittest-compatible tests for `creative_arts/`."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from creative_arts import (
    SCHEMA_VERSION,
    ActingGenre,
    CreativeArtsManager,
    DesignDiscipline,
    ExternalHooks,
    Instrument,
    QualityTier,
)


class TestCreativeArtsPackage(unittest.TestCase):
    def test_cooking_recipes_quality_spoilage_and_catering(self) -> None:
        mgr = CreativeArtsManager(seed=101, language="fa")
        recipes = mgr.cooking.list_recipes()
        self.assertGreaterEqual(len(recipes), 7)
        self.assertTrue(any(r.id == "ghormeh_sabzi" for r in recipes))
        self.assertTrue(any(r.id == "margherita_pizza" for r in recipes))

        dish, xp_info = mgr.cooking.cook_recipe("ghormeh_sabzi")
        self.assertFalse(dish.burnt)
        self.assertGreater(dish.quality_score, 30.0)
        self.assertGreater(xp_info["gained_xp"], 0.0)
        self.assertIn("قورمه سبزی", dish.describe("fa"))
        self.assertIn("Ghormeh Sabzi", dish.describe("en"))

        # Test overheated burnt dish
        burnt_dish, _ = mgr.cooking.cook_recipe("tahdig_saffron", actual_temp_c=320, actual_minutes=80)
        self.assertTrue(burnt_dish.burnt)
        self.assertEqual(burnt_dish.quality_tier, QualityTier.BURNT)
        self.assertEqual(burnt_dish.sale_value, 0.0)

        # Catering payout & spoilage
        cater = mgr.cooking.cater_event(20, "fesenjan")
        self.assertGreater(cater["payout"], 0.0)

        spoiled = mgr.cooking.advance_time(100.0)
        self.assertIn(dish.dish_id, spoiled)
        self.assertEqual(mgr.cooking.sell_dish(dish.dish_id), 0.0)

    def test_design_projects_commissions_portfolio_and_exhibition(self) -> None:
        mgr = CreativeArtsManager(seed=202, language="en")
        art, _ = mgr.design.create_project(
            "غروب کویر",
            "Desert Sunset",
            DesignDiscipline.PAINTING,
            color_harmony=84.0,
            composition=88.0,
            technique=82.0,
        )
        self.assertEqual(art.discipline, DesignDiscipline.PAINTING)
        self.assertGreaterEqual(art.quality_score, 80.0)
        self.assertIn("Desert Sunset", mgr.design.describe_artwork(art.project_id, "en"))
        self.assertIn("غروب کویر", mgr.design.describe_artwork(art.project_id, "fa"))

        comm = mgr.design.generate_commission(DesignDiscipline.PAINTING)
        delivery = mgr.design.deliver_commission(comm.commission_id, art.project_id)
        self.assertTrue(delivery["accepted"])
        self.assertGreater(delivery["payout"], 0.0)

        art2, _ = mgr.design.create_project("فرم‌های سفالی", "Clay Forms", DesignDiscipline.POTTERY_SCULPTURE)
        exh = mgr.design.host_exhibition("نمایشگاه بهار", "Spring Expo", [art2.project_id])
        self.assertGreater(exh.attendance, 0)
        self.assertGreater(exh.ticket_revenue, 0.0)
        self.assertTrue(art2.exhibited)

    def test_music_practice_composition_concert_and_frequencies(self) -> None:
        captured_sounds: list[tuple[str, dict]] = []
        hooks = ExternalHooks(on_sound_event=lambda k, p: captured_sounds.append((k, p)))
        mgr = CreativeArtsManager(seed=303, language="fa", hooks=hooks)

        prac = mgr.music.practice(Instrument.TAR, minutes=40, scale="persian_shur", tempo_bpm=92)
        self.assertTrue(prac.sound_event.startswith("music.instrument.tar"))
        self.assertTrue(all(freq > 200.0 for freq in prac.note_sequence_hz))
        self.assertGreater(prac.rhythm_accuracy, 0.0)

        comp, _ = mgr.music.compose("نوای سحر", "Dawn Melody", Instrument.SANTOOR, scale="persian_mahour", is_album=False)
        self.assertEqual(len(comp.note_sequence_hz), 8)
        self.assertIn("music.composition.santoor", comp.sound_event_key)

        result = mgr.perform_music(Instrument.TAR, venue_type="concert", composition_id=comp.composition_id)
        perf = result["performance"]
        self.assertGreater(perf.audience_size, 40)
        self.assertGreater(perf.ticket_revenue, 0.0)
        self.assertGreater(len(captured_sounds), 0)

    def test_acting_audition_rehearsal_production_and_agent(self) -> None:
        mgr = CreativeArtsManager(seed=404, language="fa")
        mgr.acting.skill.level = 18
        role = mgr.acting.create_casting_call("شب‌های تهران", "Tehran Nights", medium="film", genre=ActingGenre.DRAMA, difficulty=30)
        aud = mgr.acting.audition(role.role_id, emotional_delivery=85.0, improvisation=80.0)
        self.assertTrue(aud.passed)

        mem = mgr.acting.rehearse(role.role_id, minutes=90)
        self.assertGreater(mem, 40.0)

        rec = mgr.acting.perform_production(role.role_id, emotional_delivery=88.0, improvisation=82.0)
        self.assertGreater(rec.net_salary, 0.0)
        self.assertGreater(mgr.acting.fame, 0.0)
        self.assertGreater(mgr.acting.fanbase, 0)

        if mgr.acting.fame >= 10.0:
            agent = mgr.acting.upgrade_agent()
            self.assertGreaterEqual(agent.tier, 1)

    def test_other_arts_writing_film_dance_and_crafts(self) -> None:
        mgr = CreativeArtsManager(seed=505, language="en")
        poem = mgr.other_arts.write_work("باغ نور", "Garden of Light", form="poem", word_count=300)
        film = mgr.other_arts.direct_film("باد پاییزی", "Autumn Wind", genre="drama", runtime_min=25)
        dance = mgr.other_arts.choreograph_dance("رقص باران", "Rain Dance", style="persian_folk", duration_min=7.5)
        craft = mgr.other_arts.create_craft("قالیچه ترنج", "Toranj Rug", craft_type="carpet_weaving")

        self.assertGreater(poem.royalties, 0.0)
        self.assertGreater(film.box_office_revenue, 0.0)
        self.assertGreater(dance.performance_fee, 0.0)
        self.assertGreater(craft.sale_value, 0.0)
        self.assertGreater(mgr.other_arts.total_earnings, 0.0)

    def test_bilingual_aria_live_and_json_round_trip(self) -> None:
        mgr = CreativeArtsManager(seed=606, language="fa")
        mgr.cook_and_update("tahdig_saffron")
        mgr.create_artwork("پوستر شهر", "City Poster", DesignDiscipline.GRAPHIC_DESIGN)

        fa_events = mgr.drain_announcements("fa")
        self.assertGreaterEqual(len(fa_events), 2)
        for ev in fa_events:
            self.assertIn(ev["aria_live"], ("polite", "assertive"))
            self.assertEqual(ev["lang"], "fa")
            self.assertEqual(ev["dir"], "rtl")
            self.assertEqual(ev["aria_atomic"], "true")

        mgr.music.practice(Instrument.PIANO, minutes=20, scale="major")
        en_events = mgr.drain_announcements("en")
        self.assertEqual(len(en_events), 1)
        self.assertEqual(en_events[0]["lang"], "en")
        self.assertEqual(en_events[0]["dir"], "ltr")

        with tempfile.TemporaryDirectory() as tmp:
            save_path = Path(tmp) / "creative_arts_save.json"
            mgr.save_json(save_path)
            loaded = CreativeArtsManager.load_json(save_path)
            payload = loaded.to_dict()

            self.assertEqual(payload["schema_version"], SCHEMA_VERSION)
            self.assertEqual(loaded.seed, 606)
            self.assertEqual(loaded.cooking.total_cooked, mgr.cooking.total_cooked)
            self.assertEqual(len(loaded.design.portfolio), len(mgr.design.portfolio))
            self.assertAlmostEqual(
                loaded.music.instrument_mastery["piano"],
                mgr.music.instrument_mastery["piano"],
                places=2,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
