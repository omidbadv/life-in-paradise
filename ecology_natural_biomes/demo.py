"""Section G: Acceptance Demo — 3+ strictly fictional biomes showing rainfall vs drought shifts."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict

from .biomes import BiomeType, FoodWebLink, create_biome
from .ecotourism import AudioReadySpeciesGuide, EcoSiteType, EcotourismSite, WildlifeTour
from .engine import EcologyWorldEngine
from .flora import FloraStand, PlantCategory, PlantSpecies
from .geography import GeoCoordinate, GeoFeatureType, NaturalFeature
from .models import LocalizedText, Season
from .wildlife import AnimalSpecies, DailyActivityPhase, TrophicRole, WildlifeClass, WildlifePopulation


def build_acceptance_world() -> EcologyWorldEngine:
    """Build a strictly fictional 3-biome showcase world (Forest, Wetland, Desert) in Paradise Province."""
    engine = EcologyWorldEngine()
    h = engine.hierarchy

    # 3 distinct fictional biomes
    forest = create_biome(
        biome_id="verdan-canopy-forest",
        biome_type=BiomeType.FOREST,
        name=LocalizedText(en="Verdan Canopy Forest", fa="جنگل تاج‌سبز وردان"),
        carrying_capacity_fauna=480,
        food_web=[
            FoodWebLink("velvet-moss-shrub", "silverspur-deer", 0.14, "herbivory"),
            FoodWebLink("silverspur-deer", "embertail-lynx", 0.10, "predation"),
        ],
    )
    wetland = create_biome(
        biome_id="luma-marsh-wetland",
        biome_type=BiomeType.WETLAND,
        name=LocalizedText(en="Luma Marsh Wetland", fa="تالاب لوما"),
        carrying_capacity_fauna=540,
        food_web=[
            FoodWebLink("azure-reed-grass", "glassfin-minnow", 0.15, "herbivory"),
            FoodWebLink("glassfin-minnow", "mistwing-heron", 0.12, "predation"),
        ],
    )
    desert = create_biome(
        biome_id="solaris-dune-desert",
        biome_type=BiomeType.DESERT,
        name=LocalizedText(en="Solaris Dune Desert", fa="بیابان تپه‌ماسه سولاریس"),
        carrying_capacity_fauna=220,
        food_web=[
            FoodWebLink("amber-thorn-bush", "dusk-beetle", 0.16, "herbivory"),
            FoodWebLink("dusk-beetle", "sandglass-gecko", 0.12, "predation"),
        ],
    )
    engine.add_biome(forest)
    engine.add_biome(wetland)
    engine.add_biome(desert)

    # Fictional Natural Geography graph linked to city map & hierarchy
    features = [
        NaturalFeature(
            feature_id="geo-verdan-woods",
            feature_type=GeoFeatureType.PROTECTED_FOREST_ZONE,
            name=LocalizedText(en="Verdan Ancient Woods", fa="جنگل باستانی وردان"),
            coordinate=GeoCoordinate(36.41, 52.12, 680.0),
            hierarchy=h.make_ref(0, 1, is_paradise=True),
            area_sq_km=142.5,
            biome_id=forest.biome_id,
            is_protected=True,
            city_node_id="city-paradise-north",
            description=LocalizedText(
                en="Shaded highland canopy with whispering moss streams.",
                fa="تاج‌جنگل سایه‌دار کوهپایه با جویبارهای خزه‌پوش.",
            ),
        ),
        NaturalFeature(
            feature_id="geo-luma-falls",
            feature_type=GeoFeatureType.WATERFALL,
            name=LocalizedText(en="Luma Veil Waterfall", fa="آبشار پرده‌لوما"),
            coordinate=GeoCoordinate(36.32, 52.28, 210.0),
            hierarchy=h.make_ref(12, 18),
            area_sq_km=18.2,
            biome_id=wetland.biome_id,
            is_protected=True,
            city_node_id="city-luma-gate",
            description=LocalizedText(
                en="Twin-tiered waterfall feeding the central marsh basin.",
                fa="آبشار دوطبقه که حوضه مرکزی تالاب را تغذیه می‌کند.",
            ),
        ),
        NaturalFeature(
            feature_id="geo-luma-marsh",
            feature_type=GeoFeatureType.WETLAND,
            name=LocalizedText(en="Luma Reed Basin", fa="حوضه نیزار لوما"),
            coordinate=GeoCoordinate(36.29, 52.31, 45.0),
            hierarchy=h.make_ref(12, 19),
            area_sq_km=94.0,
            biome_id=wetland.biome_id,
            is_protected=True,
            description=LocalizedText(
                en="Seasonal marshland sheltering rare wading birds.",
                fa="تالاب فصلی که پناهگاه پرندگان کمیاب آبچر است.",
            ),
        ),
        NaturalFeature(
            feature_id="geo-solaris-dunes",
            feature_type=GeoFeatureType.DESERT,
            name=LocalizedText(en="Solaris Singing Dunes", fa="تپه‌های آوازخوان سولاریس"),
            coordinate=GeoCoordinate(35.88, 52.75, 420.0),
            hierarchy=h.make_ref(44, 51),
            area_sq_km=310.0,
            biome_id=desert.biome_id,
            is_protected=False,
            city_node_id="city-solaris-outpost",
            description=LocalizedText(
                en="Warm ochre dunes crossed by nocturnal sand beetles.",
                fa="تپه‌های شنی اخرایی که گذرگاه سوسک‌های شب‌زی بیابان است.",
            ),
        ),
        NaturalFeature(
            feature_id="geo-solaris-spring",
            feature_type=GeoFeatureType.SPRING,
            name=LocalizedText(en="Saffron Well Spring", fa="چشمه زعفرانی"),
            coordinate=GeoCoordinate(35.91, 52.70, 390.0),
            hierarchy=h.make_ref(44, 52),
            area_sq_km=3.4,
            biome_id=desert.biome_id,
            is_protected=True,
            description=LocalizedText(
                en="Mineral spring sustaining an oasis pocket on the desert rim.",
                fa="چشمه معدنی که واحه‌ای کوچک در حاشیه بیابان را زنده نگه می‌دارد.",
            ),
        ),
    ]
    for feat in features:
        engine.geography.add_feature(feat, city_adapter=engine.city_adapter)
    engine.geography.connect("geo-verdan-woods", "geo-luma-falls")
    engine.geography.connect("geo-luma-falls", "geo-luma-marsh")
    engine.geography.connect("geo-luma-marsh", "geo-solaris-spring")
    engine.geography.connect("geo-solaris-spring", "geo-solaris-dunes")

    # Fictional Flora (native + 1 fictional invasive species)
    plants = [
        PlantSpecies(
            species_id="silverpine-tree",
            name=LocalizedText(en="Silverpine Tree", fa="کاج نقره‌ای وردان"),
            category=PlantCategory.TREE,
            water_demand=0.58,
            optimal_temp_range=(6.0, 25.0),
            growing_seasons=[Season.SPRING, Season.SUMMER, Season.AUTUMN],
            base_growth_rate=0.045,
            drought_dieback_rate=0.055,
            regeneration_rate=0.035,
            canopy_contribution=0.92,
        ),
        PlantSpecies(
            species_id="velvet-moss-shrub",
            name=LocalizedText(en="Velvet Moss Shrub", fa="بوته خزه‌مخملی"),
            category=PlantCategory.SHRUB,
            water_demand=0.54,
            optimal_temp_range=(8.0, 24.0),
            growing_seasons=[Season.SPRING, Season.AUTUMN],
            base_growth_rate=0.050,
            drought_dieback_rate=0.060,
            regeneration_rate=0.040,
            canopy_contribution=0.45,
        ),
        PlantSpecies(
            species_id="azure-reed-grass",
            name=LocalizedText(en="Azure Reed Grass", fa="نی لاجوردی لوما"),
            category=PlantCategory.PASTURE_GRASS,
            water_demand=0.72,
            optimal_temp_range=(10.0, 30.0),
            growing_seasons=[Season.SPRING, Season.SUMMER],
            base_growth_rate=0.065,
            drought_dieback_rate=0.085,
            regeneration_rate=0.055,
            canopy_contribution=0.40,
        ),
        PlantSpecies(
            species_id="cindervine-creep",
            name=LocalizedText(en="Cindervine Creep (Invasive)", fa="پیچک خاکستری مهاجم"),
            category=PlantCategory.INVASIVE,
            water_demand=0.42,
            optimal_temp_range=(12.0, 34.0),
            growing_seasons=[Season.SPRING, Season.SUMMER, Season.AUTUMN],
            base_growth_rate=0.060,
            drought_dieback_rate=0.030,
            regeneration_rate=0.050,
            canopy_contribution=0.25,
            is_native=False,
            is_invasive=True,
            spread_rate=0.032,
        ),
        PlantSpecies(
            species_id="amber-thorn-bush",
            name=LocalizedText(en="Amber Thorn Bush", fa="بوته خارکهربا"),
            category=PlantCategory.NATIVE,
            water_demand=0.22,
            optimal_temp_range=(15.0, 42.0),
            growing_seasons=[Season.SPRING, Season.SUMMER],
            base_growth_rate=0.035,
            drought_dieback_rate=0.032,
            regeneration_rate=0.028,
            canopy_contribution=0.18,
        ),
    ]
    for sp in plants:
        engine.register_plant(sp)

    engine.add_flora_stand(FloraStand(forest.biome_id, "silverpine-tree", 0.78, 0.72))
    engine.add_flora_stand(FloraStand(forest.biome_id, "velvet-moss-shrub", 0.68, 0.34))
    engine.add_flora_stand(FloraStand(wetland.biome_id, "azure-reed-grass", 0.76, 0.32))
    engine.add_flora_stand(FloraStand(wetland.biome_id, "cindervine-creep", 0.14, 0.08))
    engine.add_flora_stand(FloraStand(desert.biome_id, "amber-thorn-bush", 0.28, 0.06))

    # Fictional Wildlife across all 6 classes
    animals = [
        AnimalSpecies(
            species_id="silverspur-deer",
            name=LocalizedText(en="Silverspur Deer", fa="گوزن مهمیزنقره‌ای"),
            wildlife_class=WildlifeClass.MAMMAL,
            trophic_role=TrophicRole.HERBIVORE,
            preferred_biome_ids=[forest.biome_id],
            water_need=0.52,
            food_need=0.55,
            active_phases=[DailyActivityPhase.DAWN, DailyActivityPhase.DUSK],
            reproduction_rate=0.11,
            mortality_rate=0.03,
            audio_guide_cue=LocalizedText(
                en="Soft hoofbeats across moss needles followed by a gentle bark.",
                fa="صدای نرم قدم‌ها روی خزه‌ها و یک بانگ کوتاه آرام.",
            ),
        ),
        AnimalSpecies(
            species_id="embertail-lynx",
            name=LocalizedText(en="Embertail Lynx", fa="وشق دُم‌آتشی"),
            wildlife_class=WildlifeClass.MAMMAL,
            trophic_role=TrophicRole.PREDATOR,
            preferred_biome_ids=[forest.biome_id],
            water_need=0.48,
            food_need=0.60,
            active_phases=[DailyActivityPhase.DUSK, DailyActivityPhase.NIGHT],
            reproduction_rate=0.08,
            mortality_rate=0.03,
            is_rare=True,
            is_protected=True,
            prey_species_ids=["silverspur-deer"],
            audio_guide_cue=LocalizedText(
                en="Rare protected feline; silent pad steps and low twilight purr.",
                fa="گربه‌سان کمیاب و حفاظت‌شده؛ حرکت بی‌صدا و خُرخر آرام شامگاهی.",
            ),
        ),
        AnimalSpecies(
            species_id="mistwing-heron",
            name=LocalizedText(en="Mistwing Heron", fa="حواصیل مه‌بال"),
            wildlife_class=WildlifeClass.BIRD,
            trophic_role=TrophicRole.PREDATOR,
            preferred_biome_ids=[wetland.biome_id, forest.biome_id],
            water_need=0.68,
            food_need=0.55,
            active_phases=[DailyActivityPhase.DAWN, DailyActivityPhase.DAY],
            reproduction_rate=0.10,
            mortality_rate=0.03,
            is_migratory=True,
            migration_map={Season.WINTER: forest.biome_id, Season.SPRING: wetland.biome_id},
            is_rare=True,
            is_protected=True,
            prey_species_ids=["glassfin-minnow"],
            audio_guide_cue=LocalizedText(
                en="Two hollow wingbeats over still reeds and a crisp morning call.",
                fa="دو بال‌زدن آرام بر فراز نیزار و آوای شفاف صبحگاهی.",
            ),
        ),
        AnimalSpecies(
            species_id="glassfin-minnow",
            name=LocalizedText(en="Glassfin Minnow", fa="ماهی بلورباله"),
            wildlife_class=WildlifeClass.FISH,
            trophic_role=TrophicRole.HERBIVORE,
            preferred_biome_ids=[wetland.biome_id],
            water_need=0.76,
            food_need=0.45,
            active_phases=[DailyActivityPhase.DAY],
            reproduction_rate=0.16,
            mortality_rate=0.04,
            audio_guide_cue=LocalizedText(
                en="Light surface ripples near sunlit reed beds.",
                fa="موج‌های ریز سطح آب کنار نیزارهای آفتاب‌گیر.",
            ),
        ),
        AnimalSpecies(
            species_id="reedbell-frog",
            name=LocalizedText(en="Reedbell Frog", fa="قورباغه زنگ‌نی"),
            wildlife_class=WildlifeClass.AMPHIBIAN,
            trophic_role=TrophicRole.OMNIVORE,
            preferred_biome_ids=[wetland.biome_id],
            water_need=0.78,
            food_need=0.42,
            active_phases=[DailyActivityPhase.DUSK, DailyActivityPhase.NIGHT],
            reproduction_rate=0.14,
            mortality_rate=0.04,
            audio_guide_cue=LocalizedText(
                en="Chime-like evening chorus signaling healthy wetland water levels.",
                fa="هم‌سرایی زنگ‌مانند عصرگاهی که نشانه سلامت آب تالاب است.",
            ),
        ),
        AnimalSpecies(
            species_id="sandglass-gecko",
            name=LocalizedText(en="Sandglass Gecko", fa="مارمولک شیشه‌ریگ"),
            wildlife_class=WildlifeClass.REPTILE,
            trophic_role=TrophicRole.PREDATOR,
            preferred_biome_ids=[desert.biome_id],
            water_need=0.22,
            food_need=0.38,
            active_phases=[DailyActivityPhase.DUSK, DailyActivityPhase.NIGHT],
            reproduction_rate=0.10,
            mortality_rate=0.03,
            prey_species_ids=["dusk-beetle"],
            audio_guide_cue=LocalizedText(
                en="Whisper-soft sand rustle between amber thorn shadows.",
                fa="خش‌خش بسیار آرام شن‌ها میان سایه‌های خارکهربا.",
            ),
        ),
        AnimalSpecies(
            species_id="dusk-beetle",
            name=LocalizedText(en="Dusk Beetle", fa="سوسک شفق"),
            wildlife_class=WildlifeClass.INSECT,
            trophic_role=TrophicRole.POLLINATOR,
            preferred_biome_ids=[desert.biome_id],
            water_need=0.18,
            food_need=0.35,
            active_phases=[DailyActivityPhase.DUSK, DailyActivityPhase.NIGHT],
            reproduction_rate=0.18,
            mortality_rate=0.05,
            audio_guide_cue=LocalizedText(
                en="Steady soft clicking across cooling desert stones.",
                fa="صدای تیک‌تیک آرام روی سنگ‌های خنک بیابان.",
            ),
        ),
    ]
    for sp in animals:
        engine.register_animal(sp)

    engine.add_wildlife_population(WildlifePopulation(forest.biome_id, "silverspur-deer", 120, 220))
    engine.add_wildlife_population(WildlifePopulation(forest.biome_id, "embertail-lynx", 18, 40))
    engine.add_wildlife_population(WildlifePopulation(wetland.biome_id, "mistwing-heron", 42, 95))
    engine.add_wildlife_population(WildlifePopulation(wetland.biome_id, "glassfin-minnow", 190, 340))
    engine.add_wildlife_population(WildlifePopulation(wetland.biome_id, "reedbell-frog", 85, 160))
    engine.add_wildlife_population(WildlifePopulation(desert.biome_id, "sandglass-gecko", 32, 70))
    engine.add_wildlife_population(WildlifePopulation(desert.biome_id, "dusk-beetle", 110, 210))

    # Ecotourism sites, tour, and audio-ready guides
    park = EcotourismSite(
        site_id="site-verdan-park",
        site_type=EcoSiteType.NATIONAL_PARK,
        biome_id=forest.biome_id,
        name=LocalizedText(en="Verdan National Park", fa="پارک ملی وردان"),
        entry_fee=Decimal("18.50"),
        lodge_nightly_rate=Decimal("95.00"),
        conservation_share_ratio=Decimal("0.40"),
        daily_visitor_cap=160,
        visitor_rules=[
            LocalizedText(
                en="Stay on marked nature walking trails.",
                fa="در مسیرهای مشخص‌شده پیاده‌روی طبیعی باقی بمانید.",
            ),
            LocalizedText(
                en="Do not disturb rare Embertail Lynx habitats.",
                fa="به زیستگاه وشق دُم‌آتشی کمیاب نزدیک نشوید.",
            ),
        ],
    )
    reserve = EcotourismSite(
        site_id="site-luma-reserve",
        site_type=EcoSiteType.PROTECTED_RESERVE,
        biome_id=wetland.biome_id,
        name=LocalizedText(en="Luma Wetland Reserve", fa="ذخیره‌گاه تالاب لوما"),
        entry_fee=Decimal("14.00"),
        lodge_nightly_rate=Decimal("82.50"),
        conservation_share_ratio=Decimal("0.45"),
        daily_visitor_cap=100,
        visitor_rules=[
            LocalizedText(
                en="Keep voices low near Mistwing Heron nesting reeds.",
                fa="در نزدیکی آشیانه حواصیل مه‌بال سکوت را رعایت کنید.",
            )
        ],
    )
    engine.ecotourism_sites[park.site_id] = park
    engine.ecotourism_sites[reserve.site_id] = reserve
    engine.wildlife_tours["tour-dawn-heron"] = WildlifeTour(
        tour_id="tour-dawn-heron",
        site_id=reserve.site_id,
        title=LocalizedText(en="Dawn Heron Listening Walk", fa="گشت شنیداری حواصیل سپیده‌دم"),
        ticket_price=Decimal("24.00"),
        schedule_text=LocalizedText(en="Daily 06:00-08:30", fa="همه‌روزه ۰۶:۰۰ تا ۰۸:۳۰"),
        target_species_ids=["mistwing-heron", "reedbell-frog"],
        max_group_size=10,
    )

    for sp in animals:
        engine.species_guides[f"guide-{sp.species_id}"] = AudioReadySpeciesGuide(
            guide_id=f"guide-{sp.species_id}",
            species_id=sp.species_id,
            title=LocalizedText(
                en=f"Field Audio Guide: {sp.name.en}",
                fa=f"راهنمای صوتی میدانی: {sp.name.fa}",
            ),
            transcript=sp.audio_guide_cue,
            habitat_summary=LocalizedText(
                en=f"Preferred biomes: {', '.join(sp.preferred_biome_ids)}. Protected: {sp.is_protected}.",
                fa=f"زیست‌بوم‌های ترجیحی: {', '.join(sp.preferred_biome_ids)}. حفاظت‌شده: {'بله' if sp.is_protected else 'خیر'}.",
            ),
            sound_cue_metadata=f"class:{sp.wildlife_class.value};role:{sp.trophic_role.value}",
        )

    return engine


def run_drought_vs_rainfall_demo(ticks: int = 18) -> Dict[str, Any]:
    """Compare identical 3-biome worlds under sustained drought vs heavy rainfall."""
    rain_world = build_acceptance_world()
    drought_world = build_acceptance_world()

    rain_world.weather_adapter.set_mode("rain")
    drought_world.weather_adapter.set_mode("drought")

    rain_world.step(ticks=ticks)
    drought_world.step(ticks=ticks)

    comparison: Dict[str, Dict[str, Any]] = {}
    for bid in sorted(rain_world.biomes.keys()):
        rb = rain_world.biomes[bid]
        db = drought_world.biomes[bid]
        rw = rain_world.total_wildlife_in_biome(bid)
        dw = drought_world.total_wildlife_in_biome(bid)
        comparison[bid] = {
            "name_en": rb.name.en,
            "rain": {
                "water": rb.water.availability_index(),
                "vegetation": rb.vegetation_density,
                "canopy": rb.canopy_density,
                "wildlife": rw,
                "health": rb.health_score,
            },
            "drought": {
                "water": db.water.availability_index(),
                "vegetation": db.vegetation_density,
                "canopy": db.canopy_density,
                "wildlife": dw,
                "health": db.health_score,
            },
            "diff_rain_minus_drought": {
                "water": round(rb.water.availability_index() - db.water.availability_index(), 4),
                "vegetation": round(rb.vegetation_density - db.vegetation_density, 4),
                "wildlife": rw - dw,
                "health": round(rb.health_score - db.health_score, 4),
            },
        }
    return {"ticks": ticks, "biomes": comparison}


if __name__ == "__main__":
    import json

    result = run_drought_vs_rainfall_demo(ticks=18)
    print(json.dumps(result, indent=2, ensure_ascii=False))
