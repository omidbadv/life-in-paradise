"""Comprehensive unit tests for global_world_countries (Sections A-G)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

from global_world_countries import (
    CharacterProfile,
    CityDirectory,
    CountryRegistry,
    CultureLanguageEngine,
    EconomicArchetype,
    EconomyAnalyzer,
    GeographicGraph,
    GlobalTimeEngine,
    GlobalWorldCLI,
    LocationTracker,
    ParadiseScaleGenerator,
    SCHEMA_VERSION,
)


def _sample_new_country_dict() -> dict:
    return {
        "schema_version": 1,
        "country_id": "borealis",
        "official_name": {"en": "Borealis Polar Republic", "fa": "جمهوری قطبی بورئالیس"},
        "common_name": {"en": "Borealis", "fa": "بورئالیس"},
        "capital_city_id": "aurora_port",
        "flag": {
            "colors": ["ice_blue", "white", "emerald"],
            "layout": "horizontal_tricolor",
            "symbol": "polar_star",
            "description": {
                "en": "Ice blue, white, and emerald bands with a polar star.",
                "fa": "نوارهای آبی یخی، سفید و زمردی با ستاره قطبی.",
            },
        },
        "population": 5200000,
        "area_km2": "340000.00",
        "governance": "parliamentary_republic",
        "administrative_structure": "5_polar_regions",
        "national_calendar": "gregorian",
        "timezone_offset_minutes": 120,
        "iana_timezone": "Europe/Borealis",
        "hemisphere": "northern",
        "development_index": 0.91,
        "quality_of_life_index": 0.90,
        "infrastructure_index": 0.89,
        "foreign_relations": {"velora": "ally", "ferrumia": "trade_partner"},
        "borders": ["ferrumia"],
        "geographic_tags": ["coastal", "arctic", "mountainous"],
        "natural_regions": ["Aurora Fjord"],
        "islands": ["Frost Isle"],
        "holidays": [
            {
                "holiday_id": "bor_solstice",
                "name": {"en": "Winter Aurora Day", "fa": "روز شفق زمستانی"},
                "month": 12,
                "day": 21,
                "calendar": "gregorian",
                "is_public": True,
            }
        ],
        "divisions": [
            {
                "division_id": "bor_north",
                "name": {"en": "North Fjord Province", "fa": "استان فیورد شمالی"},
                "division_type": "province",
                "counties": ["Glacier County"],
                "towns": ["Pineport"],
                "villages": ["Snowcove"],
            }
        ],
        "cities": [
            {
                "city_id": "aurora_port",
                "name": {"en": "Aurora Port", "fa": "بندر شفق"},
                "city_types": ["capital", "port", "tourism"],
                "population": 610000,
                "province_id": "bor_north",
                "timezone_offset_minutes": 120,
                "iana_timezone": "Europe/Borealis",
                "latitude": 64.14,
                "longitude": -21.94,
                "local_transit": ["electric_ferry", "tram"],
                "municipal_services": ["arctic_clinic"],
                "cultural_centers": ["Aurora Observatory"],
                "recreation_centers": ["Hot Springs Park"],
                "local_jobs": ["glaciologist", "harbor_pilot"],
                "working_hours_start": 9,
                "working_hours_end": 17,
                "is_capital": True,
                "districts": [
                  {
                      "district_id": "bor_harbor",
                      "name": {"en": "Harbor Quarter", "fa": "محله بندر"},
                      "district_type": "port",
                      "neighborhoods": ["Ice Quay"],
                      "local_jobs": ["dock_engineer"],
                      "municipal_services": ["coast_station"],
                      "cultural_centers": ["Sailing Hall"],
                  }
                ],
            }
        ],
        "economy": {
            "archetype": "technology",
            "currency_code": "BRS",
            "fx_to_usd": "0.95",
            "gdp_billions_usd": "290.00",
            "cost_of_living_index": "118.00",
            "average_monthly_salary_local": "4100.00",
            "average_monthly_salary_usd": "3895.00",
            "average_housing_price_usd": "340000.00",
            "average_service_cost_usd": "60.00",
            "job_availability_index": 0.86,
            "education_capacity_index": 0.92,
            "healthcare_capacity_index": 0.91,
            "population_density_per_km2": "15.29",
            "major_industries": ["geothermal_cloud", "maritime_robotics"],
            "natural_resources": ["geothermal_energy", "hydro"],
            "exports": ["green_aluminum", "data_hosting"],
            "imports": ["fruits", "microchips"],
        },
        "culture": {
            "official_languages": ["bor", "en"],
            "regional_languages": ["fjordic"],
            "dialects": {"bor": ["Fjord Coastal"]},
            "first_names": ["Erik", "Freya", "Soren", "Astrid"],
            "last_names": ["Lind", "Solberg", "Holm"],
            "social_etiquette": ["Respect quiet trails", "Remove wet boots indoors"],
            "cuisine": ["smoked_salmon", "rye_flatbread"],
            "music_styles": ["nordic_folk", "ambient_harp"],
            "architectural_styles": ["nordic_timber"],
            "festivals": ["Aurora Music Week"],
            "npc_modifiers": {"hospitality": 1.05, "formality": 0.60, "punctuality": 0.92},
            "public_culture_summary": {
                "en": "Northern coastal republic rooted in clean energy and quiet hospitality.",
                "fa": "جمهوری ساحلی شمال با تمرکز بر انرژی پاک و مهمان‌نوازی آرام.",
            },
        },
    }


class TestGlobalWorldCountries(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = CountryRegistry()
        self.graph = GeographicGraph(self.registry)
        self.economy = EconomyAnalyzer(self.registry)
        self.culture = CultureLanguageEngine(self.registry)
        self.cities = CityDirectory(self.registry)
        self.time_engine = GlobalTimeEngine(self.registry)

    def test_initial_countries_loaded_from_json(self) -> None:
        self.assertGreaterEqual(len(self.registry), 8)
        self.assertIn("paradise", self.registry)
        self.assertIn("zaristan", self.registry)
        self.assertIn("verdania", self.registry)

    def test_dynamic_json_add_country_without_code_edit(self) -> None:
        before = len(self.registry)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "borealis.json"
            path.write_text(json.dumps(_sample_new_country_dict()), encoding="utf-8")
            loaded = self.registry.load_country_file(path)
            self.assertEqual(loaded.country_id, "borealis")
            self.assertEqual(len(self.registry), before + 1)
            # Newly loaded nation participates immediately in BFS & economy & time
            self.assertEqual(self.graph.border_distance("borealis", "ferrumia"), 1)
            self.assertEqual(self.graph.border_distance("borealis", "paradise"), 2)
            self.assertEqual(self.time_engine.season_for("borealis", 12), "winter")
            # CLI dynamic load check
            cli = GlobalWorldCLI(registry=CountryRegistry())
            msg = cli.handle_command(f"load {path}")
            self.assertIn("Borealis", msg.text)
            self.assertEqual(msg.aria_live, "assertive")

    def test_paradise_500_provinces_and_500_states_descriptor(self) -> None:
        paradise = self.registry.require("paradise")
        gen = ParadiseScaleGenerator(paradise)
        self.assertEqual(gen.province_count, 500)
        self.assertEqual(gen.state_count, 500)
        self.assertEqual(gen.total_divisions, 1000)
        p1 = gen.get_province(1)
        self.assertTrue(p1.featured)
        self.assertEqual(p1.region_id, "paradise_province")
        p250_a = gen.get_province(250)
        p250_b = gen.get_province(250)
        self.assertEqual(p250_a, p250_b)  # Deterministic
        s500 = gen.get_state(500)
        self.assertEqual(s500.region_type, "state")
        self.assertEqual(s500.index, 500)

    def test_all_seven_economic_archetypes_covered(self) -> None:
        coverage = self.economy.archetype_coverage()
        expected = {a.value for a in EconomicArchetype}
        self.assertEqual(set(coverage.keys()), expected)
        for archetype, cids in coverage.items():
            self.assertTrue(len(cids) >= 1, f"Missing country for archetype {archetype}")

    def test_decimal_economy_comparisons_and_fx(self) -> None:
        cmp_res = self.economy.compare("paradise", "velora")
        self.assertIsInstance(cmp_res.cost_of_living_ratio, Decimal)
        self.assertIsInstance(cmp_res.salary_usd_diff, Decimal)
        self.assertIsInstance(cmp_res.housing_price_usd_diff, Decimal)
        self.assertIsInstance(cmp_res.service_cost_usd_diff, Decimal)
        self.assertGreater(cmp_res.housing_price_usd_diff, Decimal("0"))
        self.assertGreater(cmp_res.salary_usd_diff, Decimal("0"))
        converted = self.economy.convert_currency(Decimal("100.00"), "paradise", "zaristan")
        self.assertIsInstance(converted, Decimal)
        self.assertGreater(converted, Decimal("1000.00"))
        years = self.economy.housing_years_of_salary("paradise")
        self.assertIsInstance(years, Decimal)
        self.assertGreater(years, Decimal("0"))

    def test_border_adjacency_bfs_and_search(self) -> None:
        self.assertEqual(self.graph.border_distance("paradise", "paradise"), 0)
        self.assertEqual(self.graph.border_distance("paradise", "ferrumia"), 1)
        self.assertEqual(self.graph.border_distance("zaristan", "ferrumia"), 2)
        self.assertIsNone(self.graph.border_distance("paradise", "verdania"))
        coastal = [c.country_id for c in self.graph.countries_by_tag("coastal")]
        self.assertIn("paradise", coastal)
        self.assertIn("solaris", coastal)
        fa_hits = self.registry.search_countries("بهشت", lang="fa")
        self.assertEqual(fa_hits[0].country_id, "paradise")
        city_hits = self.graph.search_cities("Sunharbor")
        self.assertEqual(city_hits[0][1].city_id, "sunharbor")

    def test_international_cities_and_districts(self) -> None:
        caps = self.cities.capitals()
        self.assertEqual(len(caps), len(self.registry))
        megacities = [city.city_id for _c, city in self.cities.by_type("megacity")]
        self.assertIn("paradise_capital", megacities)
        self.assertIn("novacircuit", megacities)
        district = self.cities.find_district("paradise", "paradise_capital", "par_university_quarter")
        self.assertIsNotNone(district)
        self.assertIn("Lantern Walk", district.neighborhoods)
        jobs = self.cities.find_jobs("engineer")
        self.assertGreaterEqual(len(jobs), 2)

    def test_culture_language_learning_and_multilingual_npc(self) -> None:
        player = CharacterProfile(
            character_id="p1",
            name="Aria",
            preferred_language="fa",
            known_languages={"en": 0.9},
        )
        self.assertFalse(player.is_blind)  # Sighted by default
        before = player.known_languages.get("fa", 0.0)
        score, tier = self.culture.practice_language(player, "fa", study_hours=20, immersion_country_id="zaristan")
        self.assertGreater(score, before)
        self.assertIn(tier, ("conversational", "fluent", "native"))

        npc_name = self.culture.generate_local_name("zaristan", "npc_01")
        self.assertIn(" ", npc_name)

        outcome_good = self.culture.interact_with_npc(
            player,
            "zaristan",
            npc_languages={"fa": 1.0, "en": 0.3},
            respected_etiquette=True,
        )
        outcome_rude = self.culture.interact_with_npc(
            player,
            "zaristan",
            npc_languages={"fa": 1.0, "en": 0.3},
            respected_etiquette=False,
        )
        self.assertEqual(outcome_good.shared_language, "fa")
        self.assertGreater(outcome_good.rapport_delta, outcome_rude.rapport_delta)
        self.assertIn("گفت‌وگو", outcome_good.summary("fa"))

    def test_global_time_holidays_seasons_travel_and_meetings(self) -> None:
        ref = datetime(2026, 6, 15, 10, 0, tzinfo=timezone.utc)
        loc_par = self.time_engine.local_time("paradise_capital", ref)
        loc_ver = self.time_engine.local_time("greenfield", ref)
        self.assertEqual(loc_par.hour, 13)  # UTC+03:30
        self.assertEqual(loc_par.minute, 30)
        self.assertEqual(loc_ver.hour, 7)  # UTC-03:00

        # Northern vs Southern hemisphere seasons
        self.assertEqual(self.time_engine.season_for("paradise", 6), "summer")
        self.assertEqual(self.time_engine.season_for("verdania", 6), "winter")
        self.assertEqual(self.time_engine.season_for("verdania", 1), "summer")

        # Holidays & NPC schedule linkage
        self.assertEqual(len(self.time_engine.holidays_on("zaristan", 3, 21)), 1)
        nowruz_utc = datetime(2026, 3, 21, 9, 0, tzinfo=timezone.utc)
        self.assertEqual(
            self.time_engine.npc_activity_state("shahabad", nowruz_utc),
            "holiday_celebration",
        )
        self.assertEqual(
            self.time_engine.npc_activity_state("paradise_capital", ref),
            "working",
        )

        # Travel duration
        flight_h = self.time_engine.estimate_travel_hours("paradise_capital", "ironvale", mode="flight")
        rail_h = self.time_engine.estimate_travel_hours("paradise_capital", "ironvale", mode="rail")
        self.assertGreater(flight_h, 2.0)
        self.assertGreater(rail_h, flight_h)

        # Cross-timezone meeting scheduler
        slots = self.time_engine.find_meeting_slots(
            ["paradise_capital", "clearwater", "ironvale"],
            date_utc=datetime(2026, 6, 15, tzinfo=timezone.utc),
            duration_hours=1,
        )
        self.assertGreaterEqual(len(slots), 1)
        for slot in slots:
            self.assertIn("paradise_capital", slot.local_times)
            self.assertIn("clearwater", slot.local_times)

    def test_delta_json_save_load_round_trip(self) -> None:
        base = self.registry.capture_baseline()
        self.assertEqual(base["schema_version"], SCHEMA_VERSION)

        self.registry.set_relation("paradise", "velora", "strategic_ally")
        delta_env = self.registry.save_delta(base)
        self.assertEqual(delta_env["schema_version"], SCHEMA_VERSION)
        self.assertTrue(bool(delta_env["delta"]))

        # Round-trip via JSON string
        encoded = json.dumps(delta_env)
        decoded = json.loads(encoded)
        restored = self.registry.apply_delta_snapshot(base, decoded)
        self.assertEqual(
            restored.require("paradise").foreign_relations["velora"],
            "strategic_ally",
        )
        self.assertEqual(
            restored.require("velora").foreign_relations["paradise"],
            "strategic_ally",
        )
        # Ensure base snapshot stayed unmodified
        self.assertNotIn("velora", base["countries"]["paradise"]["foreign_relations"])

    def test_bilingual_accessibility_cli_and_sighted_default(self) -> None:
        fixed_now = datetime(2026, 6, 15, 10, 0, tzinfo=timezone.utc)
        cli = GlobalWorldCLI(now_provider=lambda: fixed_now)
        self.assertFalse(cli.player.is_blind)

        en_where = cli.handle_command("where")
        self.assertEqual(en_where.direction, "ltr")
        self.assertEqual(en_where.aria_live, "assertive")
        self.assertIn("Paradise", en_where.text)

        fa_switch = cli.handle_command("lang fa")
        self.assertEqual(fa_switch.direction, "rtl")
        self.assertEqual(fa_switch.aria_live, "assertive")

        fa_where = cli.handle_command("where")
        self.assertEqual(fa_where.direction, "rtl")
        self.assertIn("موقعیت فعلی", fa_where.text)
        html = fa_where.to_html_span()
        self.assertIn('dir="rtl"', html)
        self.assertIn('aria-live="assertive"', html)

        fa_time = cli.handle_command("time paradise_capital")
        self.assertEqual(fa_time.direction, "rtl")
        self.assertIn("ساعت محلی", fa_time.text)

        move_msg = cli.handle_command("move zaristan shahabad")
        self.assertEqual(move_msg.aria_live, "assertive")
        self.assertIn("شاه‌آباد", move_msg.text)


if __name__ == "__main__":
    unittest.main()
