"""Comprehensive unit test suite for film_theatre_media (Sections A–G)."""

from __future__ import annotations

import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from film_theatre_media import (
    FilmGenre,
    FilmTheatreMediaWorld,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    get_direction,
    money,
)
from film_theatre_media.cinemas import Cinema, CinemaType, ScreeningHall
from film_theatre_media.cli import run_cli
from film_theatre_media.core import AccessibilityEmitter, load_json_file, save_json_file, t
from film_theatre_media.demo import run_acceptance_demo
from film_theatre_media.film_industry import (
    CrewRole,
    FictionalWork,
    FilmCompany,
    FilmCrewMember,
    MovieStudio,
    ProductionStage,
)
from film_theatre_media.film_production import ALL_GENRES
from film_theatre_media.radio_podcasts import (
    AudioCreator,
    AudioMedium,
    AudioSeries,
    PodcastStudio,
    RadioNetwork,
    RadioShowType,
)
from film_theatre_media.television import (
    BroadcastSlot,
    ContentProductionContract,
    TVNetwork,
    TVNetworkType,
    TVShow,
    TVShowFormat,
    TVStaff,
    TVStudio,
)
from film_theatre_media.theatre import PerformanceHall, PerformanceType, TheatreTroupe


class TestFilmTheatreMedia(unittest.TestCase):
    def test_all_eight_film_genres(self) -> None:
        expected = {
            "drama",
            "comedy",
            "adventure",
            "mystery",
            "fictional_documentary",
            "family",
            "sci_fi",
            "historical",
        }
        actual = {g.value for g in ALL_GENRES}
        self.assertEqual(expected, actual)
        self.assertEqual(len(ALL_GENRES), 8)

        world = FilmTheatreMediaWorld()
        world.industry.register_company(FilmCompany("co_1", "Northlight Films", "Paradise"))
        for idx, genre in enumerate(ALL_GENRES):
            proj = world.production.create_project(
                film_id=f"film_{idx}",
                title=f"Fictional Tale {idx}",
                genre=genre,
                synopsis="In-world original story.",
                company_id="co_1",
                budget="50000.00",
            )
            self.assertEqual(proj.genre, genre.value)

    def test_film_production_expenses_rights_and_fame(self) -> None:
        world = FilmTheatreMediaWorld()
        world.industry.register_company(FilmCompany("co_p", "Apex Fictional", "Paradise"))
        world.industry.register_studio(MovieStudio("st_1", "Stage Alpha", "co_p", 2, money("1500.00")))
        director = world.industry.register_crew_member(
            FilmCrewMember("d1", "Reza K", CrewRole.DIRECTOR.value, is_blind=False, fame=money("10.00"), skills=["blocking"])
        )
        self.assertFalse(director.is_blind)

        proj = world.production.create_project(
            film_id="f_01",
            title="Harbor of Mirrors",
            genre=FilmGenre.MYSTERY,
            synopsis="A fictional lighthouse mystery.",
            company_id="co_p",
            budget="100000.00",
            director_id="d1",
        )
        ctr = world.industry.sign_contract("c1", "f_01", "d1", CrewRole.DIRECTOR, "12000.00", "3.00")
        self.assertEqual(ctr.fee, Decimal("12000.00"))
        self.assertEqual(director.earnings, Decimal("12000.00"))

        reg = world.industry.register_copyright("reg_01", "f_01", "co_p")
        self.assertEqual(reg.status, "registered")

        studio_cost = world.production.book_studio("f_01", "st_1", days=5, start_date="2026-02-01")
        self.assertEqual(studio_cost, Decimal("7500.00"))
        world.production.log_expense("f_01", "e1", "props", "Lighthouse lantern", "2500.00")
        self.assertEqual(proj.total_expenses, Decimal("10000.00"))

        quality = world.production.evaluate_quality("f_01")
        self.assertGreater(quality, Decimal("45.00"))

        world.production.launch_marketing("f_01", "m1", "5000.00", ["radio", "print"])
        world.production.prepare_premiere("f_01", "2026-04-01")
        self.assertEqual(proj.stage, ProductionStage.PREMIERE_PREP.value)

        world.production.sell_distribution_rights("f_01", "dl1", "Skyline Dist", "Domestic", "40000.00")
        world.production.record_box_office("f_01", "35000.00")
        self.assertEqual(proj.gross_revenue, Decimal("75000.00"))
        self.assertEqual(proj.net_revenue, Decimal("60000.00"))

        updates = world.production.release_and_update_fame("f_01")
        self.assertGreater(updates["d1"], Decimal("10.00"))

    def test_fictional_only_guard(self) -> None:
        world = FilmTheatreMediaWorld()
        with self.assertRaises(ValueError):
            world.industry.register_work(
                FictionalWork("w_bad", "Non-Fictional", "film", "u1", "Bad", is_fictional=False)
            )

    def test_cinema_non_visual_seats_double_booking_and_revenue(self) -> None:
        world = FilmTheatreMediaWorld(lang="en")
        cinema = world.cinemas.register_cinema(
            Cinema(
                cinema_id="cin_1",
                name="Echo Independent Cinema",
                cinema_type=CinemaType.INDEPENDENT.value,
                city="Paradise",
                halls={"h1": ScreeningHall("h1", "Main Hall", rows=3, seats_per_row=6)},
                concession_menu={"popcorn": money("5.25"), "juice": money("3.50")},
            )
        )
        st = world.cinemas.schedule_showtime("st_1", cinema.cinema_id, "h1", "f1", "Midnight Tram", "Friday", "20:00", "12.00")

        accessible_lines = world.cinemas.list_accessible_seats("st_1", required_tag="accessible", lang="en")
        self.assertTrue(len(accessible_lines) >= 2)
        self.assertIn("A-01", accessible_lines[0])

        ticket = world.cinemas.reserve_seat("st_1", "A-01", "Mina")
        self.assertEqual(ticket.price, Decimal("12.00"))
        self.assertEqual(world.emitter.last_event().aria_live, "polite")

        with self.assertRaises(ValueError):
            world.cinemas.reserve_seat("st_1", "A-01", "Duplicate Patron")
        self.assertEqual(world.emitter.last_event().aria_live, "assertive")

        world.cinemas.order_concessions("st_1", "ord_1", {"popcorn": 2, "juice": 1})
        world.cinemas.submit_survey("st_1", "sv_1", rating=5, comment="Great accessibility.")
        world.cinemas.archive_showtime("st_1")

        summary = world.cinemas.cinema_revenue_summary("cin_1")
        self.assertEqual(summary["ticket_revenue"], Decimal("12.00"))
        self.assertEqual(summary["concession_revenue"], Decimal("14.00"))
        self.assertEqual(summary["total_revenue"], Decimal("26.00"))
        self.assertEqual(len(world.cinemas.screening_archive()), 1)

    def test_theatre_play_puppet_opera_comedy_and_festival(self) -> None:
        world = FilmTheatreMediaWorld()
        world.theatre.register_hall(PerformanceHall("th1", "Grand Stage", 150, "Paradise", has_orchestra_pit=True))
        world.theatre.register_troupe(TheatreTroupe("tr1", "Lantern Troupe", "Paradise", "Ali N.", ["Sara M."]))

        p_play = world.theatre.create_production("p1", "Paper Bridges", PerformanceType.PLAY, "tr1", "20.00")
        p_puppet = world.theatre.create_production("p2", "Shadow Caravan", PerformanceType.PUPPET_SHOW, "tr1", "10.00")
        p_opera = world.theatre.create_production("p3", "Echoes of Zephyr", PerformanceType.OPERA, "tr1", "45.00")
        p_comedy = world.theatre.create_production("p4", "Mayor's Hat", PerformanceType.COMEDY_SATIRE, "tr1", "18.00")

        for prod in (p_play, p_puppet, p_opera, p_comedy):
            world.theatre.log_rehearsal(prod.production_id, 3)
            world.theatre.stage_live_show(f"sh_{prod.production_id}", prod.production_id, "th1", "2026-05-01", 50)

        world.theatre.add_critic_review("p1", "r1", "Critic A", "8.50", "Solid ensemble.")
        fest = world.theatre.create_festival("fest1", "Spring Stage", "Spring", "th1", ["p1", "p2", "p3", "p4"], "5000.00")
        world.theatre.grant_festival_award("fest1", "Best Puppetry", "p2")

        expected_rev = Decimal("50") * (Decimal("20") + Decimal("10") + Decimal("45") + Decimal("18")) + Decimal("5000")
        self.assertEqual(world.theatre.total_theatre_revenue(), money(expected_rev))

    def test_television_networks_schedule_shows_and_ad_revenue(self) -> None:
        world = FilmTheatreMediaWorld()
        for idx, ntype in enumerate(TVNetworkType, start=1):
            world.television.register_network(TVNetwork(f"net_{idx}", f"Channel {ntype.value}", ntype.value, idx))
        world.television.register_studio(TVStudio("tvst_1", "Broadcast Hall", 3, supports_live=True))
        staff = world.television.register_staff(TVStaff("ts_1", "Leila R.", "host"))
        self.assertFalse(staff.is_blind)

        live_show = world.television.create_show(
            TVShow("sh_live", "Morning Pulse", TVShowFormat.LIVE_SHOW.value, "net_1", "tvst_1", "ts_1", "ts_1", ad_rate_per_spot=money("800.00"))
        )
        series = world.television.create_show(
            TVShow("sh_ser", "Valley Chronicles", TVShowFormat.SERIES.value, "net_2", "tvst_1", "ts_1", ad_rate_per_spot=money("1500.00"))
        )
        world.television.schedule_slot(BroadcastSlot("sl1", "net_1", live_show.show_id, "Monday", "08:00", 60))
        world.television.air_episode(live_show.show_id, viewers=45000, ad_spots=5)
        world.television.air_episode(series.show_id, viewers=120000, ad_spots=8)
        world.television.sign_production_contract(
            ContentProductionContract("tvc1", "net_2", series.show_id, "Indy House", money("25000.00"), 10)
        )

        self.assertEqual(world.television.total_ad_revenue(), Decimal("16000.00"))
        self.assertEqual(world.television.total_contract_spend(), Decimal("25000.00"))

    def test_radio_podcast_audiobook_and_pr31_compat(self) -> None:
        world = FilmTheatreMediaWorld()
        world.audio.register_network(RadioNetwork("rn1", "Civic Radio", "94.5 FM", "Paradise"))
        world.audio.register_studio(PodcastStudio("ps1", "Booth 1", 3))
        creator = world.audio.register_creator(AudioCreator("ac1", "Kaveh M.", "narrator"))
        self.assertFalse(creator.is_blind)

        radio_show = world.audio.create_series(
            AudioSeries("s_rad", "Morning Notes", AudioMedium.RADIO_SHOW.value, RadioShowType.MORNING.value, "ps1", ["ac1"], "rn1", "Mon-Fri 07:00", ad_cpm=money("20.00"))
        )
        podcast = world.audio.create_series(
            AudioSeries("s_pod", "Voices of Glass", AudioMedium.PODCAST.value, RadioShowType.CULTURAL.value, "ps1", ["ac1"], monthly_subscription_fee=money("4.00"), ad_cpm=money("25.00"))
        )
        audiobook = world.audio.create_series(
            AudioSeries("s_aud", "The Salt Clock", AudioMedium.AUDIOBOOK.value, RadioShowType.RADIO_DRAMA.value, "ps1", ["ac1"], monthly_subscription_fee=money("9.50"), ad_cpm=money("0.00"))
        )

        world.audio.publish_episode(radio_show.series_id, "e1", "Episode 1", 45, "2026-03-01", listeners=10000)
        world.audio.publish_episode(podcast.series_id, "e2", "Episode 1", 35, "2026-03-02", listeners=4000, new_subscribers=100)
        world.audio.publish_episode(audiobook.series_id, "e3", "Chapter 1", 60, "2026-03-03", listeners=1500, new_subscribers=50)

        rev = world.audio.total_audio_revenue()
        self.assertEqual(rev["ad_revenue"], Decimal("300.00"))
        self.assertEqual(rev["subscription_revenue"], Decimal("875.00"))
        self.assertEqual(rev["total_revenue"], Decimal("1175.00"))

        payload = world.audio.compat.export_broadcast_payload("s_pod")
        self.assertEqual(payload["compat_contract"], "pr31_radio_music_studio_v1")
        self.assertTrue(payload["text_first_ready"])
        self.assertFalse(payload["requires_custom_tts"])

    def test_full_demo_and_delta_json_roundtrip(self) -> None:
        result = run_acceptance_demo(lang="en")
        world: FilmTheatreMediaWorld = result["world"]
        base = result["base_snapshot"]
        delta = result["delta"]

        # Verify schema_version = 1 and delta round-trip
        self.assertEqual(world.to_dict()["schema_version"], SCHEMA_VERSION)
        reconstructed = FilmTheatreMediaWorld.from_delta(base, delta)
        self.assertEqual(reconstructed.to_dict(), world.to_dict())

        # Save/load JSON file round-trip
        with tempfile.TemporaryDirectory() as tmp:
            snap_path = Path(tmp) / "world.json"
            delta_path = Path(tmp) / "delta.json"
            save_json_file(snap_path, world.to_dict())
            save_json_file(delta_path, delta)
            loaded = FilmTheatreMediaWorld.from_dict(load_json_file(snap_path))
            loaded_delta = load_json_file(delta_path)
            self.assertEqual(loaded.to_dict(), world.to_dict())
            self.assertEqual(apply_delta(base, loaded_delta), world.to_dict())

    def test_bilingual_fa_en_rtl_ltr_and_aria_live(self) -> None:
        self.assertEqual(get_direction("en"), "ltr")
        self.assertEqual(get_direction("fa"), "rtl")

        emitter = AccessibilityEmitter("fa")
        ev = emitter.emit(t("demo_done", "fa"), aria_live="polite")
        self.assertEqual(ev.lang, "fa")
        self.assertEqual(ev.text_dir, "rtl")
        self.assertIn('dir="rtl"', ev.to_html())
        self.assertIn('aria-live="polite"', ev.to_html())
        self.assertIn('dir="rtl"', ev.to_cli_line())

        ev_switch = emitter.set_lang("en")
        self.assertEqual(ev_switch.lang, "en")
        self.assertEqual(ev_switch.text_dir, "ltr")

        # Interactive CLI smoke test: switch lang -> run demo -> quit
        inputs = iter(["l", "1", "q"])
        rc = run_cli(lang="en", run_demo_only=False, input_fn=lambda _: next(inputs))
        self.assertEqual(rc, 0)

    def test_sighted_by_default(self) -> None:
        crew = FilmCrewMember("c1", "Nima", CrewRole.ACTOR.value)
        staff = TVStaff("t1", "Mina", "reporter")
        creator = AudioCreator("a1", "Sara", "host")
        self.assertFalse(crew.is_blind)
        self.assertFalse(staff.is_blind)
        self.assertFalse(creator.is_blind)


if __name__ == "__main__":
    unittest.main()
