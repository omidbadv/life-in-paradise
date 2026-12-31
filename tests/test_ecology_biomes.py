"""Comprehensive unittest suite for ecology_natural_biomes (Sections A-G)."""

from __future__ import annotations

from decimal import Decimal
import json
import unittest

from ecology_natural_biomes import (
    DEFAULT_PROVINCE_COUNT,
    DEFAULT_STATE_COUNT,
    PARADISE_PROVINCE_ID,
    SCHEMA_VERSION,
    AnimalSpecies,
    BiomeType,
    CharacterProfile,
    CityMapAdapter,
    DailyActivityPhase,
    EcologyWorldEngine,
    EcoSiteType,
    EcotourismSite,
    FloraStand,
    FoodWebLink,
    GeoCoordinate,
    GeoFeatureType,
    GeographyHierarchyIndex,
    LocalizedText,
    NaturalFeature,
    NaturalGeographyGraph,
    PlantCategory,
    PlantSpecies,
    Season,
    SpeciesObservationRegistry,
    TourismAdapter,
    TrophicRole,
    WeatherTimeAdapter,
    WildlifeClass,
    WildlifePopulation,
    WildlifeTour,
    announce,
    apply_delta,
    apply_invasive_pressure,
    build_acceptance_world,
    compute_delta,
    create_biome,
    get_dir,
    run_drought_vs_rainfall_demo,
    t,
)
from ecology_natural_biomes.cli import EcologyCLI


class TestGeographyAndHierarchy(unittest.TestCase):
    def test_all_15_geography_feature_types(self) -> None:
        hierarchy = GeographyHierarchyIndex()
        self.assertEqual(hierarchy.province_count, 500)
        self.assertEqual(hierarchy.state_count, 500)
        self.assertEqual(hierarchy.paradise_province_id, PARADISE_PROVINCE_ID)
        self.assertEqual(DEFAULT_PROVINCE_COUNT, 500)
        self.assertEqual(DEFAULT_STATE_COUNT, 500)

        graph = NaturalGeographyGraph()
        city_adapter = CityMapAdapter()
        all_types = list(GeoFeatureType)
        self.assertEqual(len(all_types), 15)

        for idx, ftype in enumerate(all_types):
            ref = hierarchy.make_ref(
                province_index=idx,
                state_index=idx,
                is_paradise=(idx == 0),
            )
            self.assertTrue(ref.validate())
            feat = NaturalFeature(
                feature_id=f"feat-{idx:02d}",
                feature_type=ftype,
                name=LocalizedText(en=f"Fictional {ftype.value}", fa=f"منطقه {ftype.value}"),
                coordinate=GeoCoordinate(36.0 + idx * 0.05, 52.0 + idx * 0.05, 100.0 + idx * 20),
                hierarchy=ref,
                area_sq_km=12.5 + idx,
                city_node_id=f"city-{idx:02d}",
                is_protected=(ftype == GeoFeatureType.PROTECTED_FOREST_ZONE),
            )
            graph.add_feature(feat, city_adapter=city_adapter)
            if idx > 0:
                graph.connect(f"feat-{idx - 1:02d}", f"feat-{idx:02d}")

        self.assertEqual(len(graph.features), 15)
        self.assertEqual(len(graph.get_neighbors("feat-01")), 2)
        path = graph.shortest_path("feat-00", "feat-03")
        self.assertEqual(path, ["feat-00", "feat-01", "feat-02", "feat-03"])
        self.assertIsNotNone(city_adapter.get_city_context("feat-00"))
        self.assertEqual(len(graph.search("waterfall")), 1)


class TestBiomesAndFoodWebs(unittest.TestCase):
    def test_all_8_biome_types_and_food_chains(self) -> None:
        all_biomes = list(BiomeType)
        self.assertEqual(len(all_biomes), 8)

        created = []
        for idx, btype in enumerate(all_biomes):
            biome = create_biome(
                biome_id=f"biome-{btype.value}",
                biome_type=btype,
                name=LocalizedText(en=f"Fictional {btype.value}", fa=f"زیست‌بوم {btype.value}"),
                carrying_capacity_fauna=300 + idx * 20,
                food_web=[
                    FoodWebLink("fictional-flora", "fictional-herbivore", 0.14, "herbivory"),
                    FoodWebLink("fictional-herbivore", "fictional-predator", 0.10, "predation"),
                ],
            )
            self.assertEqual(len(biome.food_web), 2)
            self.assertGreater(biome.health_score, 0.0)
            self.assertLessEqual(biome.health_score, 1.0)
            created.append(biome)

        self.assertEqual(len({b.biome_type for b in created}), 8)


class TestFloraDynamics(unittest.TestCase):
    def test_growth_drought_dieback_regeneration_and_invasive(self) -> None:
        native = PlantSpecies(
            species_id="starleaf-fern",
            name=LocalizedText(en="Starleaf Fern", fa="سرخس ستاره‌برگ"),
            category=PlantCategory.NATIVE,
            water_demand=0.60,
            optimal_temp_range=(10.0, 26.0),
            growing_seasons=[Season.SPRING, Season.SUMMER],
            base_growth_rate=0.06,
            drought_dieback_rate=0.08,
            regeneration_rate=0.05,
            canopy_contribution=0.50,
            is_native=True,
            is_invasive=False,
        )
        invasive = PlantSpecies(
            species_id="ashcreep-vine",
            name=LocalizedText(en="Ashcreep Vine", fa="پیچک خاکستر"),
            category=PlantCategory.INVASIVE,
            water_demand=0.40,
            optimal_temp_range=(10.0, 35.0),
            growing_seasons=[Season.SPRING, Season.SUMMER, Season.AUTUMN],
            base_growth_rate=0.07,
            drought_dieback_rate=0.03,
            regeneration_rate=0.06,
            canopy_contribution=0.25,
            is_native=False,
            is_invasive=True,
            spread_rate=0.04,
        )
        stand_native = FloraStand("b1", "starleaf-fern", density=0.60, canopy_density=0.30)
        stand_inv = FloraStand("b1", "ashcreep-vine", density=0.35, canopy_density=0.10)

        # Growth in good conditions
        delta_grow = stand_native.step(
            native, Season.SPRING, water_availability=0.80, temperature_c=18.0, habitat_integrity=0.95, is_drought=False
        )
        self.assertGreater(delta_grow, 0.0)

        # Drought dieback
        before_drought = stand_native.density
        stand_native.step(
            native, Season.SUMMER, water_availability=0.20, temperature_c=32.0, habitat_integrity=0.90, is_drought=True
        )
        self.assertLess(stand_native.density, before_drought)

        # Regeneration when water returns and density is low
        stand_native.density = 0.25
        before_regen = stand_native.density
        stand_native.step(
            native, Season.SPRING, water_availability=0.85, temperature_c=18.0, habitat_integrity=0.95, is_drought=False
        )
        self.assertGreater(stand_native.density, before_regen)

        # Fictional invasive pressure suppresses native flora
        catalog = {"starleaf-fern": native, "ashcreep-vine": invasive}
        native_before_inv = stand_native.density
        penalty = apply_invasive_pressure([stand_native, stand_inv], catalog)
        self.assertGreater(penalty, 0.0)
        self.assertLess(stand_native.density, native_before_inv)

        # Habitat destruction erodes stand density
        before_damage = stand_native.density
        stand_native.step(
            native, Season.SPRING, water_availability=0.80, temperature_c=18.0, habitat_integrity=0.35, is_drought=False
        )
        self.assertGreater(stand_native.habitat_damage_factor, 0.5)
        self.assertNotEqual(stand_native.density, before_damage)


class TestWildlifeAndRegistry(unittest.TestCase):
    def test_all_6_wildlife_classes_migration_logging_and_rare(self) -> None:
        world = build_acceptance_world()
        classes_present = {sp.wildlife_class for sp in world.animal_catalog.values()}
        self.assertEqual(classes_present, set(WildlifeClass))

        rare_species = [sp for sp in world.animal_catalog.values() if sp.is_rare and sp.is_protected]
        self.assertGreaterEqual(len(rare_species), 2)

        # Sighted by default
        observer = CharacterProfile(character_id="char-01", name="Omid")
        self.assertFalse(observer.is_blind)

        # Log observation
        rec = world.observations.log_observation(
            character=observer,
            species=rare_species[0],
            biome_id="verdan-canopy-forest",
            tick=1,
            count_seen=2,
        )
        self.assertEqual(rec.species_id, rare_species[0].species_id)
        self.assertIn(rare_species[0].species_id, observer.logged_species_ids)
        self.assertEqual(len(world.observations.records_for_species(rare_species[0].species_id)), 1)

        # Seasonal migration check (Mistwing Heron migrates in winter)
        heron = world.animal_catalog["mistwing-heron"]
        self.assertEqual(heron.migration_target(Season.WINTER), "verdan-canopy-forest")
        self.assertEqual(heron.migration_target(Season.SPRING), "luma-marsh-wetland")


class TestCyclesAndAcceptanceDemo(unittest.TestCase):
    def test_drought_vs_rainfall_measurably_shifts_3_biomes(self) -> None:
        result = run_drought_vs_rainfall_demo(ticks=18)
        biomes = result["biomes"]
        self.assertGreaterEqual(len(biomes), 3)

        for bid, metrics in biomes.items():
            diff = metrics["diff_rain_minus_drought"]
            self.assertGreater(
                diff["water"], 0.0, f"{bid} should have higher water under rainfall"
            )
            self.assertGreater(
                diff["vegetation"], 0.0, f"{bid} should have denser vegetation under rainfall"
            )
            self.assertGreater(
                diff["wildlife"], 0, f"{bid} should sustain more wildlife under rainfall"
            )
            self.assertGreater(
                diff["health"], 0.0, f"{bid} should have higher health under rainfall"
            )


class TestEcotourismDecimal(unittest.TestCase):
    def test_parks_tours_rules_footprint_and_decimal_revenue(self) -> None:
        biome = create_biome(
            biome_id="test-forest",
            biome_type=BiomeType.FOREST,
            name=LocalizedText(en="Test Forest", fa="جنگل آزمایشی"),
        )
        adapter = TourismAdapter()
        park = EcotourismSite(
            site_id="park-1",
            site_type=EcoSiteType.NATIONAL_PARK,
            biome_id=biome.biome_id,
            name=LocalizedText(en="Cloudwood Park", fa="پارک ابردرخت"),
            entry_fee=Decimal("15.25"),
            lodge_nightly_rate=Decimal("80.00"),
            conservation_share_ratio=Decimal("0.40"),
            daily_visitor_cap=50,
            visitor_rules=[LocalizedText(en="Leave no trace", fa="بدون ردپا")],
        )
        initial_integrity = biome.habitat_integrity
        outcome = park.record_visit(visitors=60, biome=biome, tourism_adapter=adapter, nights=1)

        self.assertEqual(outcome["allowed_visitors"], 50)
        self.assertEqual(outcome["rejected_over_cap"], 10)
        self.assertEqual(outcome["gross_total"], Decimal("4762.50"))
        self.assertEqual(outcome["conservation_share"], Decimal("1905.00"))
        self.assertEqual(adapter.recorded_revenue, Decimal("4762.50"))
        self.assertEqual(adapter.conservation_fund, Decimal("1905.00"))
        self.assertLess(biome.habitat_integrity, initial_integrity)

        tour = WildlifeTour(
            tour_id="tour-1",
            site_id=park.site_id,
            title=LocalizedText(en="Owl Walk", fa="گشت جغد"),
            ticket_price=Decimal("22.50"),
            schedule_text=LocalizedText(en="20:00", fa="۲۰:۰۰"),
        )
        self.assertIsInstance(tour.ticket_price, Decimal)


class TestSerializationI18nAndCLI(unittest.TestCase):
    def test_schema_v1_delta_json_round_trip(self) -> None:
        engine = build_acceptance_world()
        base = engine.to_dict()
        self.assertEqual(base["schema_version"], SCHEMA_VERSION)

        engine.weather_adapter.set_mode("drought")
        engine.step(ticks=5)
        delta = engine.export_delta(base)
        self.assertEqual(delta["schema_version"], SCHEMA_VERSION)

        # Ensure JSON serializability
        delta_json = json.loads(json.dumps(delta))
        restored = EcologyWorldEngine.from_delta(base, delta_json)
        self.assertEqual(restored.tick, engine.tick)
        self.assertEqual(
            restored.biomes["luma-marsh-wetland"].water.availability_index(),
            engine.biomes["luma-marsh-wetland"].water.availability_index(),
        )
        self.assertEqual(
            restored.total_wildlife_in_biome("verdan-canopy-forest"),
            engine.total_wildlife_in_biome("verdan-canopy-forest"),
        )

    def test_bilingual_fa_en_dir_aria_live_and_cli(self) -> None:
        self.assertEqual(get_dir("en"), "ltr")
        self.assertEqual(get_dir("fa"), "rtl")

        msg_fa = announce(t("drought_alert", "fa"), lang="fa", urgency="assertive")
        self.assertEqual(msg_fa.direction, "rtl")
        self.assertEqual(msg_fa.aria_live, "assertive")
        self.assertIn('dir="rtl"', msg_fa.render_cli())
        self.assertIn('aria-live="assertive"', msg_fa.render_cli())

        msg_en = announce(t("rain_boost", "en"), lang="en", urgency="polite")
        self.assertEqual(msg_en.direction, "ltr")
        self.assertEqual(msg_en.aria_live, "polite")

        outputs = []
        inputs = iter(["S", "luma", "G", "heron", "F", "L", "Q"])
        cli = EcologyCLI(
            lang="en",
            input_fn=lambda _: next(inputs),
            output_fn=lambda s: outputs.append(s),
        )
        cli.run()
        joined = "\n".join(outputs)
        self.assertIn("Luma", joined)
        self.assertIn("Mistwing Heron", joined)
        self.assertIn('dir="rtl"', joined)


if __name__ == "__main__":
    unittest.main()
