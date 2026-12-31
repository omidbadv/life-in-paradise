"""Section G: End-to-End Acceptance Demo for film_theatre_media.

Demonstrates:
1. Producing a strictly fictional film with crew, contracts, budget, studio
   booking, expenses, quality evaluation, marketing, premiere prep,
   distribution rights sale, box office & net revenue, and crew fame updates.
2. Premiering the film in an active cinema with 100% non-visual accessible seat
   booking, ticket & concession sales, audience survey, and revenue tracking.
3. Launching an independent radio show / podcast with scheduled airtime,
   episodes, listener stats, and ad + subscription revenue (+ PR #31 hook).
4. Brief Theatre (play, puppet, opera, comedy/satire, festival) and TV
   (network, live show, series, ad revenue) showcase for Sections D & E.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict

from . import FilmTheatreMediaWorld
from .cinemas import Cinema, CinemaType, ScreeningHall
from .core import decimal_str, money
from .film_industry import CrewRole, FilmCompany, FilmCrewMember, MovieStudio, ProductionStage
from .film_production import FilmGenre
from .radio_podcasts import AudioCreator, AudioMedium, AudioSeries, PodcastStudio, RadioNetwork, RadioShowType
from .television import (
    BroadcastSlot,
    ContentProductionContract,
    TVNetwork,
    TVNetworkType,
    TVShow,
    TVShowFormat,
    TVStaff,
    TVStudio,
)
from .theatre import PerformanceHall, PerformanceType, TheatreTroupe


def run_acceptance_demo(lang: str = "en") -> Dict[str, Any]:
    """Run the full interconnected acceptance demo and return world + summary."""
    world = FilmTheatreMediaWorld(lang=lang)
    base_snapshot = world.to_dict()

    # --- Section A: Film Industry ---
    company = world.industry.register_company(
        FilmCompany(
            company_id="co_aurora",
            name="Aurora Horizon Pictures",
            city="Paradise City",
            capital=money("850000.00"),
            founded_year=2019,
        )
    )
    studio = world.industry.register_studio(
        MovieStudio(
            studio_id="st_lantern",
            name="Lantern Soundstages",
            owner_company_id=company.company_id,
            soundstages=4,
            daily_rate=money("2500.00"),
        )
    )

    crew_specs = [
        ("cr_prod", "Mina Karimi", CrewRole.PRODUCER, "15000.00", ["budgeting", "scheduling"]),
        ("cr_dir", "Darius Nouri", CrewRole.DIRECTOR, "22000.00", ["staging", "pacing"]),
        ("cr_scr", "Hana Darzi", CrewRole.SCREENWRITER, "12000.00", ["dialogue", "worldbuilding"]),
        ("cr_act1", "Soran Azad", CrewRole.ACTOR, "18000.00", ["drama", "voicework"]),
        ("cr_snd", "Laleh Tehrani", CrewRole.SOUND_RECORDIST, "8500.00", ["foley", "boom"]),
        ("cr_edit", "Kian Rahimi", CrewRole.EDITOR, "9500.00", ["montage", "color"]),
        ("cr_cin", "Nadia Farhadi", CrewRole.CINEMATOGRAPHER, "14000.00", ["lighting", "lens"]),
        ("cr_set", "Omid Rastegar", CrewRole.SET_DESIGNER, "7500.00", ["miniatures", "props"]),
        ("cr_cos", "Parisa Jalali", CrewRole.COSTUME_DESIGNER, "6500.00", ["tailoring", "period"]),
    ]
    for cid, name, role, _, skills in crew_specs:
        world.industry.register_crew_member(
            FilmCrewMember(
                character_id=cid,
                name=name,
                role=role.value,
                is_blind=False,  # Sighted by default
                fame=money("20.00"),
                skills=skills,
            )
        )

    # --- Section B: Film Production Lifecycle ---
    film = world.production.create_project(
        film_id="film_glass_obs",
        title="The Glass Observatory" if lang == "en" else "رصدخانه شیشه‌ای",
        genre=FilmGenre.SCI_FI,
        synopsis="A fictional astronomer decodes harmonic signals from a drifting ice moon.",
        company_id=company.company_id,
        budget=money("220000.00"),
        producer_id="cr_prod",
        director_id="cr_dir",
        screenwriter_id="cr_scr",
        cast_ids=["cr_act1"],
        crew_ids=["cr_snd", "cr_edit", "cr_cin", "cr_set", "cr_cos"],
    )

    for idx, (cid, _, role, fee, _) in enumerate(crew_specs, start=1):
        world.industry.sign_contract(
            contract_id=f"ctr_{idx:02d}",
            work_id=film.film_id,
            crew_id=cid,
            role=role,
            fee=fee,
            royalty_pct="2.50" if role in (CrewRole.DIRECTOR, CrewRole.SCREENWRITER) else "0.50",
        )

    copyright_reg = world.industry.register_copyright(
        registration_id="cpr_glass_obs_001",
        work_id=film.film_id,
        owner_id=company.company_id,
        registered_date="2026-01-12",
    )
    film.copyright_id = copyright_reg.registration_id

    world.production.advance_stage(film.film_id, ProductionStage.PRE_PRODUCTION)
    world.production.book_studio(film.film_id, studio.studio_id, days=12, start_date="2026-01-20")
    world.production.advance_stage(film.film_id, ProductionStage.PRODUCTION)
    world.production.log_expense(
        film.film_id, "exp_cast_crew", "crew_contracts", "Principal cast & crew fees",
        world.industry.total_contract_value(film.film_id),
    )
    world.production.log_expense(
        film.film_id, "exp_vfx", "post_production", "Fictional orbital observatory models", "18500.00"
    )
    world.production.advance_stage(film.film_id, ProductionStage.POST_PRODUCTION)
    quality = world.production.evaluate_quality(film.film_id)
    world.production.launch_marketing(
        film.film_id, "mkt_premiere", budget="24000.00", channels=["cinema_trailers", "radio_spots", "press"]
    )
    world.production.prepare_premiere(film.film_id, premiere_date="2026-03-20")
    world.production.sell_distribution_rights(
        film.film_id, "deal_fed_01", "Starlight Distribution Co.", "Paradise Federation", "145000.00"
    )

    # --- Section C: Cinema Network & Non-Visual Seat Reservation ---
    cinema = world.cinemas.register_cinema(
        Cinema(
            cinema_id="cin_meridian",
            name="Meridian Grand Multiplex",
            cinema_type=CinemaType.MULTIPLEX.value,
            city="Paradise City",
            halls={
                "hall_1": ScreeningHall("hall_1", "Hall 1 — Accessible Dolby", rows=5, seats_per_row=8),
            },
            concession_menu={
                "popcorn_large": money("6.50"),
                "herbal_tea": money("3.75"),
                "sparkling_water": money("2.50"),
                "roasted_almonds": money("4.25"),
            },
        )
    )
    showtime = world.cinemas.schedule_showtime(
        showtime_id="st_premiere_01",
        cinema_id=cinema.cinema_id,
        hall_id="hall_1",
        film_id=film.film_id,
        film_title=film.title,
        day_of_week="Friday",
        start_time="19:30",
        ticket_price="14.50",
    )

    # Non-visual accessible seat reservations by exact row/number label
    world.cinemas.reserve_seat(showtime.showtime_id, "A-01", "Arash Mehr")
    world.cinemas.reserve_seat(showtime.showtime_id, "C-04", "Sara Vakili")
    world.cinemas.reserve_seat(showtime.showtime_id, "C-05", "Nima Shirazi")
    world.cinemas.order_concessions(
        showtime.showtime_id, "ord_01", {"popcorn_large": 2, "herbal_tea": 2, "roasted_almonds": 1}
    )
    world.cinemas.submit_survey(
        showtime.showtime_id, "srv_01", rating=5,
        comment="Superb sound design and seamless non-visual seat booking.",
        accessibility_rating=5,
    )

    # Sync box-office from premiere showtime + wider theatrical run
    world.production.record_box_office(film.film_id, showtime.ticket_revenue + money("182000.00"))
    fame_updates = world.production.release_and_update_fame(film.film_id)
    cinema_rev = world.cinemas.cinema_revenue_summary(cinema.cinema_id)

    # --- Section D: Theatre & Performing Arts ---
    world.theatre.register_hall(PerformanceHall("th_hall_1", "Cypress Stage", capacity=220, city="Paradise City", has_orchestra_pit=True))
    world.theatre.register_troupe(TheatreTroupe("tr_cypress", "Cypress Players", "Paradise City", "Ramin Hedayat", ["Tara Mohammadi", "Farhad Behbahani"]))
    play = world.theatre.create_production("play_clockmaker", "The Clockmaker's Lantern", PerformanceType.PLAY, "tr_cypress", "22.00")
    world.theatre.log_rehearsal(play.production_id, 6)
    world.theatre.stage_live_show("show_t01", play.production_id, "th_hall_1", "2026-03-18", tickets_sold=185)
    world.theatre.add_critic_review(play.production_id, "rev_01", "Behnaz Salimi", "9.10", "Crisp ensemble pacing.")
    fest = world.theatre.create_festival("fest_spring", "Paradise Spring Stage Festival", "Spring 2026", "th_hall_1", [play.production_id], pass_revenue="14200.00")
    world.theatre.grant_festival_award(fest.festival_id, "Best Original Stagecraft", play.production_id)

    # --- Section E: Television ---
    world.television.register_network(TVNetwork("tv_cultural", "Paradise Cultural TV", TVNetworkType.CULTURAL.value, channel_number=4))
    world.television.register_studio(TVStudio("tv_st_1", "Studio B Live", stage_count=2, supports_live=True))
    world.television.register_staff(TVStaff("tv_host_1", "Elham Safari", "host", is_blind=False))
    tv_show = world.television.create_show(
        TVShow(
            show_id="tvs_cinema_hour",
            title="Behind the Curtain",
            show_format=TVShowFormat.TALK_SHOW.value,
            network_id="tv_cultural",
            studio_id="tv_st_1",
            producer_id="tv_host_1",
            host_id="tv_host_1",
            ad_rate_per_spot=money("1200.00"),
        )
    )
    world.television.schedule_slot(BroadcastSlot("slot_01", "tv_cultural", tv_show.show_id, "Saturday", "21:00", 60))
    world.television.air_episode(tv_show.show_id, viewers=84000, ad_spots=6)
    world.television.sign_production_contract(
        ContentProductionContract("tv_ctr_01", "tv_cultural", tv_show.show_id, "Aurora Horizon Pictures", money("16000.00"), 12)
    )

    # --- Section F: Radio & Podcasts ---
    world.audio.register_network(RadioNetwork("rad_indie", "Paradise Indie FM", "98.7 FM", "Paradise City"))
    world.audio.register_studio(PodcastStudio("pod_st_1", "Echo Room Studio", mic_count=4))
    world.audio.register_creator(AudioCreator("aud_cr_1", "Yasmin Rahmati", "host", is_blind=False))
    podcast = world.audio.create_series(
        AudioSeries(
            series_id="pod_lantern",
            title="Lantern Frequencies" if lang == "en" else "فرکانس‌های فانوس",
            medium=AudioMedium.PODCAST.value,
            show_type=RadioShowType.CULTURAL.value,
            studio_id="pod_st_1",
            creator_ids=["aud_cr_1"],
            network_id="rad_indie",
            schedule_slot="Sundays 20:00",
            monthly_subscription_fee=money("3.50"),
            ad_cpm=money("22.00"),
        )
    )
    world.audio.publish_episode(podcast.series_id, "ep_01", "Sound Design of Fictional Worlds", 42, "2026-03-21", listeners=12500, new_subscribers=320)
    world.audio.publish_episode(podcast.series_id, "ep_02", "Inside the Glass Observatory Score", 38, "2026-03-28", listeners=15200, new_subscribers=140)
    audio_rev = world.audio.total_audio_revenue()
    pr31_payload = world.audio.compat.export_broadcast_payload(podcast.series_id)

    delta = world.diff_from(base_snapshot)

    return {
        "world": world,
        "summary": {
            "film_title": film.title,
            "film_genre": film.genre,
            "film_quality": decimal_str(quality),
            "film_net_revenue": decimal_str(film.net_revenue),
            "film_box_office": decimal_str(film.box_office_revenue),
            "film_rights_revenue": decimal_str(film.total_rights_revenue),
            "crew_fame_updates": {k: decimal_str(v) for k, v in fame_updates.items()},
            "cinema_ticket_revenue": decimal_str(cinema_rev["ticket_revenue"]),
            "cinema_concession_revenue": decimal_str(cinema_rev["concession_revenue"]),
            "cinema_total_revenue": decimal_str(cinema_rev["total_revenue"]),
            "cinema_avg_rating": decimal_str(showtime.average_rating),
            "theatre_total_revenue": decimal_str(world.theatre.total_theatre_revenue()),
            "tv_ad_revenue": decimal_str(world.television.total_ad_revenue()),
            "audio_ad_revenue": decimal_str(audio_rev["ad_revenue"]),
            "audio_subscription_revenue": decimal_str(audio_rev["subscription_revenue"]),
            "audio_total_revenue": decimal_str(audio_rev["total_revenue"]),
            "pr31_compat_contract": pr31_payload["compat_contract"],
            "delta_top_keys": sorted(delta.keys()),
        },
        "delta": delta,
        "base_snapshot": base_snapshot,
    }
