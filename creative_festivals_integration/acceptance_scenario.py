"""Section J — Comprehensive End-to-End Acceptance Scenario.

Exercises fictional:
- music, concert, cinema, film, radio, podcast
- game studio, game release
- art trade, art company
- festival, ticketing, artist economy, NPC behavior
- bilingual audio CLI (EN/FA, RTL/LTR, aria-live, NVDA-compatible)
- persistence (schema_version=1, v0->v1 migration, delta JSON)
- all 12 cross-system integration links
"""

from __future__ import annotations

from decimal import Decimal
import tempfile
from pathlib import Path
from typing import Any

from .adapters import CreativeEcosystemAdapters
from .cli import AccessibleFestivalCLI
from .cultural_tourism import CulturalTourismEngine, TourismPackage, TourismRoute
from .ecosystem_bridge import EcosystemBridge
from .event_economy import EventEconomyEngine
from .events import seed_all_15_city_events
from .festival_manager import Festival, FestivalManager
from .media_pr import MediaItem, MediaPREngine
from .models import HallReservation, LocalizedText, PerformanceSlot, money
from .npc_ai import ArtistNPC, AudienceNPC, NPCSimulationEngine
from .persistence import PersistenceStore, migrate_v0_to_v1


def build_live_simulation() -> dict[str, Any]:
    """Construct and run the complete interconnected Creative Civilization simulation."""
    adapters = CreativeEcosystemAdapters()
    registry = seed_all_15_city_events()
    festivals = FestivalManager()
    economy = EventEconomyEngine()
    npc_engine = NPCSimulationEngine(seed=2026)
    media = MediaPREngine()
    tourism = CulturalTourismEngine()

    # Artists (sighted by default: is_blind=False)
    artists = [
        ArtistNPC("art_01", "Nima Kavian", "music", "headline_symphony", Decimal("42.00")),
        ArtistNPC("art_02", "Sara Mehr", "music", "record_live_album", Decimal("35.00")),
        ArtistNPC("art_03", "Ramin Farhadi", "film", "premiere_feature", Decimal("48.00")),
        ArtistNPC("art_04", "Mina Tabesh", "theatre", "direct_stage_cycle", Decimal("31.00")),
        ArtistNPC("art_05", "Arash Navid", "game_dev", "launch_xr_demo", Decimal("38.00")),
        ArtistNPC("art_06", "Leila Parsi", "visual_art", "host_solo_gallery", Decimal("40.00")),
    ]
    for a in artists:
        npc_engine.add_artist(a)

    # Audience NPCs (sighted by default: is_blind=False)
    audiences = [
        AudienceNPC("aud_01", "Omid R.", ["music", "concert", "music_festival"], {"music": Decimal("1.50")}, Decimal("280.00")),
        AudienceNPC("aud_02", "Darya S.", ["film", "cinema", "film_festival"], {"film": Decimal("1.80")}, Decimal("240.00")),
        AudienceNPC("aud_03", "Kian M.", ["tech", "gamedev", "creative_tech_expo"], {"tech": Decimal("1.70")}, Decimal("320.00")),
        AudienceNPC("aud_04", "Nazanin A.", ["art", "fashion", "gallery"], {"art": Decimal("1.60")}, Decimal("260.00")),
        AudienceNPC("aud_05", "Babak H.", ["theatre", "stage", "heritage"], {"theatre": Decimal("1.40")}, Decimal("220.00")),
        AudienceNPC("aud_06", "Taraneh Z.", ["food", "seasonal", "music"], {"music": Decimal("1.20")}, Decimal("200.00")),
    ]
    for npc in audiences:
        npc_engine.add_audience(npc)

    # Autonomous art collective formation
    npc_engine.form_art_group(
        "grp_01",
        "Zagros Multimedia Collective",
        ["art_01", "art_03", "art_05"],
        "cross_media_live_art",
        "2026-10-15",
    )

    # Festival 1: Paradise Autumn Sound & Media Festival
    fest_music = Festival(
        festival_id="fest_paradise_sound",
        title=LocalizedText("Paradise Sound & Media Festival", "جشنواره صدا و رسانه بهشت"),
        organizer="Paradise Cultural Authority",
        host_city="Tehran",
        venue_id="ctr_azadi_hall",
        start_date="2026-11-10",
        end_date="2026-11-13",
        budget=Decimal("180000.00"),
        capacity=1800,
        marketing_channels=["radio", "podcast", "press_release", "city_alerts"],
        booth_revenue=Decimal("18500.00"),
        product_sales_revenue=Decimal("12400.00"),
        ad_contract_revenue=Decimal("22000.00"),
        staff_cost=Decimal("28000.00"),
        production_cost=Decimal("34000.00"),
        marketing_cost=Decimal("15000.00"),
    )
    fest_music.add_sponsor("Paradise National Bank", Decimal("55000.00"))
    fest_music.add_sponsor("Caspian Telecom", Decimal("25000.00"))
    fest_music.reserve_hall(
        HallReservation("res_01", "ctr_azadi_hall", "Main Symphony Hall", 1800, "2026-11-10", "2026-11-13", Decimal("18000.00"))
    )
    fest_music.book_artist("ctr_art_01", "art_01", "Nima Kavian", Decimal("16000.00"), "2026-11-10 20:00")
    fest_music.book_artist("ctr_art_02", "art_02", "Sara Mehr", Decimal("11500.00"), "2026-11-11 19:30")
    fest_music.add_schedule_slot(
        PerformanceSlot(
            "slot_01",
            "evt_music_01",
            LocalizedText("Echoes of Zagros Live", "اجرای زنده پژواک زاگرس"),
            ["art_01"],
            "Main Symphony Hall",
            "2026-11-10 20:00",
            "2026-11-10 22:00",
            LocalizedText("Full orchestral audio guide available.", "راهنمای صوتی کامل ارکستر در دسترس است."),
            ["music", "concert"],
        )
    )
    fest_music.sell_ticket("tkt_vip_batch", "evt_music_01", "grp_vip_tour", Decimal("65.00"), quantity=140, tier="vip", purchased_on="2026-10-25")
    fest_music.sell_ticket("tkt_std_batch", "evt_music_01", "grp_city_pass", Decimal("45.00"), quantity=620, tier="standard", purchased_on="2026-10-28")
    festivals.create_festival(fest_music)

    # Festival 2: Shiraz Cinema & Creative Tech Biennale
    fest_screen = Festival(
        festival_id="fest_shiraz_screen",
        title=LocalizedText("Shiraz Cinema & Creative Tech Biennale", "دوسالانه سینما و فناوری خلاق شیراز"),
        organizer="Pars Arts Foundation",
        host_city="Shiraz",
        venue_id="ctr_pars_museum",
        start_date="2026-11-15",
        end_date="2026-11-19",
        budget=Decimal("140000.00"),
        capacity=1200,
        marketing_channels=["cinema_trailer", "radio", "tech_podcast"],
        booth_revenue=Decimal("24000.00"),
        product_sales_revenue=Decimal("9800.00"),
        ad_contract_revenue=Decimal("16500.00"),
        staff_cost=Decimal("19500.00"),
        production_cost=Decimal("26000.00"),
        marketing_cost=Decimal("11000.00"),
    )
    fest_screen.add_sponsor("Simurgh Interactive", Decimal("35000.00"))
    fest_screen.reserve_hall(
        HallReservation("res_02", "ctr_pars_museum", "Pars Screening & XR Pavilion", 1200, "2026-11-15", "2026-11-19", Decimal("14500.00"))
    )
    fest_screen.book_artist("ctr_art_03", "art_03", "Ramin Farhadi", Decimal("12000.00"), "2026-11-15 18:00")
    fest_screen.book_artist("ctr_art_05", "art_05", "Arash Navid", Decimal("14000.00"), "2026-11-16 15:00")
    fest_screen.sell_ticket("tkt_scr_01", "evt_film_01", "grp_cine_club", Decimal("28.00"), quantity=410, tier="standard", purchased_on="2026-11-01")
    fest_screen.sell_ticket("tkt_scr_02", "evt_tech_01", "grp_dev_pass", Decimal("55.00"), quantity=220, tier="expo", purchased_on="2026-11-02")
    festivals.create_festival(fest_screen)

    # Autonomous NPC ticketing, attendance, social interactions, reviews & offline ticks
    all_events = registry.all_events()
    npc_engine.autonomous_ticket_and_attendance(all_events, fest_music, purchased_on="2026-11-10")
    npc_engine.offline_tick(ticks=2)

    # Media & PR publications
    media_entries = [
        MediaItem("med_01", "radio_promo", LocalizedText("Paradise Sound Radio Spot", "آگهی رادیویی صدای بهشت"), LocalizedText("Tune in to live broadcasts from Tehran.", "پخش زنده از تهران را بشنوید."), "fest_paradise_sound", "2026-11-01", "Radio Farhang Live", Decimal("4.60"), Decimal("4500.00")),
        MediaItem("med_02", "concert_preview", LocalizedText("Echoes of Zagros Preview", "پیش‌نمایش پژواک زاگرس"), LocalizedText("Nima Kavian unveils an orchestral premiere.", "نیما کاویان اثر ارکسترال جدید خود را معرفی می‌کند."), "evt_music_01", "2026-11-03", "Paradise FM Acoustics", Decimal("4.80"), Decimal("0.00")),
        MediaItem("med_03", "film_preview", LocalizedText("Lanterns of Shiraz Review Preview", "پیش‌نمایش نقد فانوس‌های شیراز"), LocalizedText("Audio-described screening opens the biennale.", "اکران با توضیحات صوتی افتتاحیه دوسالانه است."), "evt_film_01", "2026-11-05", "Cinema Journal", Decimal("4.50"), Decimal("0.00")),
        MediaItem("med_04", "commercial_ad", LocalizedText("Termeh Atelier Autumn Spot", "تیزر تجاری کالکشن پاییزی ترمه"), LocalizedText("Fictional sponsor campaign for textile heritage.", "کمپین تبلیغاتی تخیلی برای میراث نساجی."), "evt_fashion_01", "2026-11-06", "Radio Farhang Live", Decimal("4.10"), Decimal("8200.00")),
        MediaItem("med_05", "artist_interview", LocalizedText("Interview with Arash Navid", "مصاحبه با آرش نوید"), LocalizedText("Discussing Chronicles of Persepolis & XR storytelling.", "گفتگو درباره بازی و روایت تعاملی."), "art_05", "2026-11-07", "Behind the Score", Decimal("4.75"), Decimal("0.00")),
        MediaItem("med_06", "review", LocalizedText("Festival Opening Night Review", "نقد شب افتتاحیه جشنواره"), LocalizedText("Accessible text-first scheduling praised by audiences.", "برنامه‌ریزی دسترس‌پذیر متنی با استقبال مخاطبان روبه‌رو شد."), "fest_paradise_sound", "2026-11-11", "City Culture Press", Decimal("4.90"), Decimal("0.00")),
    ]
    for item in media_entries:
        media.publish(item)
    media.archive_event(
        "evt_music_01",
        LocalizedText("Paradise Sound Festival", "جشنواره صدای بهشت"),
        LocalizedText("Archived with full financial and audience records.", "بایگانی‌شده با سوابق کامل مالی و مخاطبان."),
        "2026-11-14",
    )

    # Cultural tourism routes & Decimal packages
    tourism.add_route(
        TourismRoute(
            "rte_music_01",
            LocalizedText("Silk Road Sound Trail", "مسیر موسیقی جاده ابریشم"),
            "music_tour",
            ["Tehran Azadi Hall", "Isfahan Performing Arts House", "Shiraz Pars Museum"],
            ["High-Speed Rail Line 1", "City Metro Cultural Loop"],
            "Bilingual Certified Cultural Guide",
            cross_country=True,
            base_fare=Decimal("85.00"),
        )
    )
    tourism.add_route(
        TourismRoute(
            "rte_art_02",
            LocalizedText("Heritage Gallery & Museum Walk", "گشت موزه و گالری میراث"),
            "museum_tour",
            ["Pars Contemporary Museum", "Lapis Gallery House"],
            ["Shiraz Eco-Bus Line A"],
            "Audio-Described Art Historian",
            cross_country=False,
            base_fare=Decimal("42.00"),
        )
    )
    tourism.add_package(
        TourismPackage(
            package_id="pkg_sound_lodging",
            title=LocalizedText("Festival Ticket + Lodging Bundle", "بسته بلیت جشنواره + اقامت"),
            festival_id="fest_paradise_sound",
            route_id="rte_music_01",
            ticket_price=Decimal("45.00"),
            lodging_price=Decimal("160.00"),
            guide_fee=Decimal("35.00"),
            transit_fee=Decimal("25.00"),
            bundle_discount=Decimal("15.00"),
            highlights=["Accessible hotel transfer", "Audio guide included"],
        )
    )
    tourism.add_package(
        TourismPackage(
            package_id="pkg_cinema_xr",
            title=LocalizedText("Cinema & XR Weekend Pass", "بسته آخر هفته سینما و فناوری خلاق"),
            festival_id="fest_shiraz_screen",
            route_id="rte_art_02",
            ticket_price=Decimal("55.00"),
            lodging_price=Decimal("130.00"),
            guide_fee=Decimal("28.00"),
            transit_fee=Decimal("18.00"),
            bundle_discount=Decimal("11.00"),
            highlights=["Priority XR slot", "Audio-described cinema"],
        )
    )
    tourism.book_package("pkg_sound_lodging", quantity=48)
    tourism.book_package("pkg_cinema_xr", quantity=32)
    tourism.connect_cross_country_event("Regional Rail Hub North", "evt_music_01", "Trans-Caspian Cultural Express")

    bridge = EcosystemBridge(adapters, registry, festivals, economy, npc_engine, media, tourism)
    return {
        "adapters": adapters,
        "registry": registry,
        "festivals": festivals,
        "economy": economy,
        "npc_engine": npc_engine,
        "media": media,
        "tourism": tourism,
        "bridge": bridge,
    }


def run_acceptance_scenario() -> dict[str, Any]:
    """Execute the end-to-end acceptance scenario and return a structured verification dict."""
    sim = build_live_simulation()
    cli_en = AccessibleFestivalCLI(lang="en")
    cli_fa = AccessibleFestivalCLI(lang="fa")

    fest_music = sim["festivals"].get("fest_paradise_sound")
    assert fest_music is not None

    en_sched = cli_en.announce_festival_schedule(fest_music)
    fa_sched = cli_fa.announce_festival_schedule(fest_music)
    fa_guide = cli_fa.get_audio_guide("gallery")
    cli_en.update_volumes(music_volume=30, speech_volume=90)

    # Financial verification
    econ_music = sim["economy"].evaluate_festival(fest_music)

    # Persistence + v0 -> v1 migration + delta JSON verification
    store = PersistenceStore()
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        v0_legacy = {
            "works": ["Echoes of Zagros"],
            "contracts": [{"contract_id": "c0", "fee": 1200}],
            "artist_fame": {"art_01": 40},
            "event_revenue": {"evt_music_01": 1500.5},
            "audience_records": [{"npc_id": "aud_old", "wallet_budget": 100}],
        }
        migrated = migrate_v0_to_v1(v0_legacy)
        assert migrated["schema_version"] == 1
        assert migrated["audience_records"][0]["is_blind"] is False

        snap_path = tmp / "snapshot.json"
        delta_path = tmp / "delta.json"
        state_v1 = {
            "schema_version": 1,
            "festivals": sim["festivals"].to_dict(),
            "artists": sim["npc_engine"].to_dict()["artists"],
            "event_revenue": {"fest_paradise_sound": str(econ_music.total_revenue)},
            "art_history": sim["media"].event_archive,
        }
        store.save_snapshot(snap_path, state_v1)
        loaded = store.load_snapshot(snap_path)
        updated = {**loaded, "event_revenue": {"fest_paradise_sound": str(money(econ_music.total_revenue + Decimal("45.00")))}}
        store.save_delta(delta_path, loaded, updated)
        reconstructed = store.load_and_apply_delta(loaded, delta_path)
        assert reconstructed["event_revenue"]["fest_paradise_sound"] == updated["event_revenue"]["fest_paradise_sound"]

    links = sim["bridge"].evaluate_all_links()
    return {
        "status": "passed",
        "event_types_covered": len(sim["registry"].covered_types()),
        "festival_count": len(sim["festivals"].all_festivals()),
        "tickets_sold": sim["festivals"].total_tickets_sold(),
        "festival_profit_loss": str(econ_music.profit_loss),
        "spillover_total": str(econ_music.spillover.total_spillover),
        "media_reputation": str(sim["media"].media_reputation_score()),
        "tourism_revenue": str(sim["tourism"].total_tourism_revenue()),
        "all_12_links_active": all(link.active for link in links),
        "cli_en_dir": en_sched[0].direction,
        "cli_fa_dir": fa_sched[0].direction,
        "cli_fa_guide_aria": fa_guide.politeness,
        "music_volume": cli_en.audio.music_volume,
        "speech_volume": cli_en.audio.speech_volume,
        "v0_migrated_schema_version": migrated["schema_version"],
        "delta_roundtrip_verified": True,
    }
