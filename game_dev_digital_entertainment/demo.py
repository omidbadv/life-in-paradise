"""Section H: Complete runnable sample studio demo.

Demonstrates an end-to-end interconnected simulation using strictly fictional
in-world entities and Decimal accounting:
1. Founds Saffron Lantern Interactive with HQ + Shiraz branch office.
2. Hires specialists across all 6 teams (sighted by default: is_blind=False).
3. Links cultural_infrastructure/, music_industry/, and film_theatre_media/ adapters.
4. Produces 'Echoes of the Cedar Spire' through all 17 stages (incl. QA, bug fixes, patch & DLC).
5. Launches on fictional storefront 'BazaarPlay Digital' with competitors, discounts,
   subscription pass payouts, copy/DLC sales, and NPC reviews.
6. Hosts a gaming club event across categories with rankings and a fictional award.
7. Runs an esports league match in 'Caspian Dome Arena' with sponsors, contracts, and prizes.
8. Broadcasts a live stream & audio channel on 'StreamLoom Live' with ad + sub + brand revenue.
9. Produces a complete Decimal P&L summary and bilingual AriaAnnouncement records.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict

from .adapters import (
    CulturalVenueLink,
    FilmTheatreMediaLink,
    IndustryAdapterHub,
    MusicComposerLink,
)
from .careers import get_role, promote_employee
from .core import D, SCHEMA_VERSION, d_to_str, make_announcement
from .entertainment import ClubMember, GamingAward, GamingClub, GamingEvent
from .esports import EsportsLeague, EsportsTeam, ProPlayer, SponsorDeal
from .online_media import BrandContract, CreatorProfile, StreamingPlatform
from .production import GameProject
from .store import DigitalGameStore, StoreGameListing
from .studios import BranchOffice, Employee, GameStudio


def run_sample_studio_demo(lang: str = "en") -> Dict[str, Any]:
    """Run the complete end-to-end fictional game studio simulation."""
    # A. Found studio & branch
    studio = GameStudio(
        studio_id="stu_saffron_01",
        company_name="Saffron Lantern Interactive",
        director_name="Nima Rad",
        initial_capital=D("250000.00"),
    )
    studio.open_branch(
        BranchOffice(
            branch_id="br_shiraz",
            name="Shiraz Sound & QA Hub",
            city="Shiraz Tech Quarter",
            monthly_rent=D("2400.00"),
            capacity=12,
        ),
        setup_cost=D("12000.00"),
        period="Y1-M1",
    )

    # B. Hire staff across all 6 specialist teams using the 13-role catalog
    hires = [
        ("emp_01", "Arash Mehr", "game_programmer", 78, "hq"),
        ("emp_02", "Shirin Kiani", "level_designer", 72, "hq"),
        ("emp_03", "Kaveh Omid", "systems_designer", 74, "hq"),
        ("emp_04", "Laleh Tehrani", "game_writer", 70, "hq"),
        ("emp_05", "Parsa Nik", "character_designer", 76, "hq"),
        ("emp_06", "Darya Bahari", "sound_designer", 71, "br_shiraz"),
        ("emp_07", "Sina Moradi", "game_composer", 80, "br_shiraz"),
        ("emp_08", "Hasti Zare", "qa_tester", 68, "br_shiraz"),
        ("emp_09", "Ramin Azadi", "project_manager", 75, "hq"),
        ("emp_10", "Nazanin Far", "product_manager", 73, "hq"),
        ("emp_11", "Behrad Sadegh", "marketing_manager", 69, "hq"),
        ("emp_12", "Nima Rad", "studio_director", 85, "hq"),
        ("emp_13", "Mitra Javadi", "publishing_manager", 77, "hq"),
    ]
    for cid, name, role_id, skill, branch_id in hires:
        role = get_role(role_id)
        studio.hire(
            Employee(
                character_id=cid,
                name=name,
                role_id=role_id,
                team=role.team,
                monthly_salary=role.salary_for_level(1),
                skill=skill,
                level=1,
                branch_id=branch_id,
            )
        )

    # Promote the lead QA tester after milestone work
    qa_promo = promote_employee(studio.employees["emp_08"], skill_boost=6)

    # Cross-module adapters (cultural_infrastructure/, music_industry/, film_theatre_media/)
    adapters = IndustryAdapterHub()
    adapters.link_venue(
        CulturalVenueLink(
            venue_id="ven_caspian_dome",
            venue_name="Caspian Dome Arena",
            district="Harbor Cultural Zone",
            capacity=4500,
            cultural_grant=D("15000.00"),
        )
    )
    adapters.link_composer(
        MusicComposerLink(
            composer_id="emp_07",
            composer_name="Sina Moradi",
            track_title="Theme of the Cedar Spire",
            commission_fee=D("8500.00"),
            royalty_rate=D("0.04"),
        )
    )
    adapters.link_media(
        FilmTheatreMediaLink(
            media_id="med_001",
            title="Echoes of the Cedar Spire — Launch Trailer",
            media_type="trailer",
            outlet_name="FramePulse Esports Chronicle",
            license_fee=D("3200.00"),
        )
    )
    studio.record_revenue("cultural_grant", D("15000.00"), "City cultural venue showcase grant", "Y1-M2")

    # C. Full 17-stage production lifecycle
    project = GameProject(
        project_id="proj_cedar_01",
        title="Echoes of the Cedar Spire",
        studio_id=studio.studio_id,
        genre="adventure",
        planned_budget=D("140000.00"),
        schedule_months=10,
        assigned_team_ids=list(studio.employees.keys()),
        gdd_summary="Atmospheric puzzle-adventure climbing a skyward cedar citadel.",
    )
    stage_plan = [
        ("concept_idea", "1500.00", "Core climbing & wind-chime mystery pitch", 3, 0, 0),
        ("genre_selection", "500.00", "Adventure with puzzle & management beats", 2, 0, 0),
        ("team_assembly", "2000.00", "All 6 specialist teams staffed", 4, 0, 0),
        ("gdd", "3500.00", "80-page GDD signed off by studio director", 4, 0, 0),
        ("budget", "1000.00", "140,000.00 Decimal milestone budget locked", 2, 0, 0),
        ("production_schedule", "1000.00", "10-month milestone calendar set", 2, 0, 0),
        ("prototype", "12000.00", "Playable spire vertical slice", 5, 6, 2),
        ("content_creation", "32000.00", "18 levels, original score, character rigs", 8, 12, 4),
        ("alpha_beta_build", "14000.00", "Closed beta with 400 NPC testers", 5, 18, 10),
        ("qa_testing", "7500.00", "Full regression & screen-reader label pass", 4, 10, 0),
        ("bug_fixing", "8000.00", "Resolved critical physics & audio cues", 6, 0, 30),
        ("release_candidate", "4000.00", "Gold master RC1 passed sign-off", 3, 0, 0),
        ("launch_release", "6000.00", "Global in-world launch on BazaarPlay Digital", 3, 0, 0),
        ("marketing", "15000.00", "Trailer, creator previews & launch campaign", 2, 0, 0),
        ("feedback_collection", "2500.00", "Gathered 1,200 NPC player survey notes", 2, 4, 0),
        ("patch_update", "5500.00", "Patch 1.1.0: balance & camera polish", 4, 0, 4),
        ("dlc_expansion_pack", "14000.00", "DLC: Lanterns of the Northern Gale", 5, 0, 0),
    ]
    for sid, cost, notes, q_delta, b_found, b_fixed in stage_plan:
        project.complete_stage(
            sid,
            cost=D(cost),
            notes=notes,
            quality_delta=q_delta,
            bugs_found=b_found,
            bugs_fixed=b_fixed,
        )
        studio.record_expense("production", D(cost), f"{project.title} — {sid}", "Y1-M6")

    studio.run_monthly_payroll("Y1-M6")

    # D. Digital game store & market
    store = DigitalGameStore(
        store_name="BazaarPlay Digital",
        subscription_monthly_price=D("12.99"),
    )
    main_listing = StoreGameListing(
        game_id="game_cedar_01",
        title=project.title,
        publisher="Caspian Arc Publishing",
        developer=studio.company_name,
        genre="adventure",
        base_price=D("39.99"),
        in_subscription_pass=True,
        version=project.version,
        dlc_price=D("14.99"),
    )
    competitor = StoreGameListing(
        game_id="game_mosaic_02",
        title="Mosaic of Nine Winds",
        publisher="Dawncrest Interactive",
        developer="Dawncrest Interactive",
        genre="puzzle",
        base_price=D("24.99"),
        in_subscription_pass=True,
        version="1.4.0",
    )
    store.list_game(main_listing)
    store.list_game(competitor)

    # Full-price launch sales + seasonal 20% discount + DLC sales
    full_sales = store.purchase_copies("game_cedar_01", quantity=5200)
    store.set_discount("game_cedar_01", D("20.00"))
    disc_sales = store.purchase_copies("game_cedar_01", quantity=2400)
    dlc_sales = store.purchase_dlc("game_cedar_01", quantity=1600)
    store.purchase_copies("game_mosaic_02", quantity=2900)

    # Subscriptions (crediting studio's pass payout below)
    sub_payout_total = D("0.00")
    for idx in range(1, 201):
        sub_res = store.add_subscriber(f"NPC_Player_{idx:03d}", months=1)
        sub_payout_total = D(sub_payout_total + sub_res["per_game_payout"])

    # NPC Reviews
    store.add_review("game_cedar_01", "Omid V.", 5, "Atmospheric puzzles and memorable score!")
    store.add_review("game_cedar_01", "Sara N.", 4, "Patch 1.1.0 made the spire controls crisp.")
    store.add_review("game_cedar_01", "Taha R.", 5, "The Northern Gale DLC is worth every coin.")

    # Credit studio revenue from store
    studio.record_revenue(
        "store_sales",
        full_sales["studio_share"] + disc_sales["studio_share"],
        "BazaarPlay Digital base game revenue share",
        "Y1-M9",
    )
    studio.record_revenue(
        "dlc_sales",
        dlc_sales["studio_share"],
        "Lanterns of the Northern Gale DLC revenue share",
        "Y1-M10",
    )
    studio.record_revenue(
        "subscription_pass",
        sub_payout_total,
        "BazaarPlay Digital subscription pass revenue pool",
        "Y1-M10",
    )

    # E. Digital Entertainment & Gaming Clubs
    club = GamingClub(club_id="club_harbor", name="Harbor Lantern Gaming Club", city="Tehran Design District")
    club.add_member(ClubMember(character_id="mem_1", name="Yasmin K.", favorite_category="puzzle"))
    club.add_member(ClubMember(character_id="mem_2", name="Farhad D.", favorite_category="fictional_racing"))
    club.add_member(ClubMember(character_id="mem_3", name="Navid M.", favorite_category="music_games"))
    club.record_friendly_match("m_01", "fictional_racing", "mem_1", "mem_2", "mem_2", "2-1 laps")
    club.record_friendly_match("m_02", "music_games", "mem_2", "mem_3", "mem_3", "940-880 pts")
    club.host_event(
        GamingEvent(
            event_id="evt_autumn_cup",
            name="Autumn Lantern Showcase",
            category="adventure",
            event_type="competition",
            participants=["mem_1", "mem_2", "mem_3"],
            winner_id="mem_1",
            award_title="Cedar Star Community Cup",
        )
    )
    club.grant_award(
        GamingAward(
            award_id="awd_goty",
            title="Golden Lantern Adventure Award",
            category="adventure",
            recipient_name=project.title,
        )
    )

    # F. Esports League Match
    league = EsportsLeague(
        league_id="lg_caspian_2026",
        name="Caspian Digital League",
        game_title="Dune Circuit Zero",
        arena_name="Caspian Dome Arena",
        media_outlet="FramePulse Esports Chronicle",
        prize_pool=D("120000.00"),
    )
    falcons = EsportsTeam(
        team_id="tm_falcons",
        name="Cobalt Falcons",
        coach_name="Ehsan Karimi",
        manager_name="Roya Shams",
        players=[
            ProPlayer(character_id="pro_1", name="Pouya G.", handle="SkyVane", role="captain", rating=88, contract_monthly=D("4200.00")),
            ProPlayer(character_id="pro_2", name="Melika B.", handle="CedarDrift", role="scout", rating=85, contract_monthly=D("3800.00")),
        ],
    )
    falcons.add_sponsor(SponsorDeal(sponsor_name="Khorasan Roasters", amount=D("25000.00")))
    wolves = EsportsTeam(
        team_id="tm_wolves",
        name="Amber Wolves",
        coach_name="Majid Noor",
        manager_name="Taraneh P.",
        players=[
            ProPlayer(character_id="pro_3", name="Arman S.", handle="DunePulse", role="captain", rating=84, contract_monthly=D("3700.00")),
            ProPlayer(character_id="pro_4", name="Negar H.", handle="SandSpark", role="support", rating=82, contract_monthly=D("3400.00")),
        ],
    )
    wolves.add_sponsor(SponsorDeal(sponsor_name="Azar Acoustic Gear", amount=D("18000.00")))
    league.register_team(falcons)
    league.register_team(wolves)
    esports_match = league.play_match(
        match_id="esp_final_01",
        season="2026-Spring",
        team_a_id="tm_falcons",
        team_b_id="tm_wolves",
        winner_id="tm_falcons",
        score="3-1",
        prize_award=D("50000.00"),
    )

    # G. Online Content & Streaming Platform
    platform = StreamingPlatform(platform_id="plat_streamloom", name="StreamLoom Live")
    creator = CreatorProfile(
        character_id="cr_01",
        name="Peyman R.",
        handle="@CedarCast",
        audio_channel_name="Lantern Audio Room",
        followers=14200,
        paid_subscribers=320,
        sub_price_monthly=D("4.99"),
    )
    platform.register_creator(creator)
    stream = platform.broadcast(
        creator_id="cr_01",
        session_id="str_launch_01",
        title="Echoes of the Cedar Spire — Launch Day Run",
        stream_type="live_stream",
        game_title=project.title,
        peak_viewers=8400,
        duration_minutes=180,
        new_followers=1950,
        new_paid_subs=85,
        media_outlet_link="FramePulse Esports Chronicle",
    )
    platform.sign_brand_contract(
        "cr_01",
        BrandContract(
            brand_name="Meridian Fibre",
            campaign_title="Low-Latency Launch Stream",
            payout=D("4500.00"),
        ),
    )

    pnl = studio.profit_and_loss()
    announcement = make_announcement(
        en=(
            f"Demo complete: {studio.company_name} launched '{project.title}' "
            f"({len(project.completed_stages())}/17 stages), net profit {d_to_str(pnl['net_profit'])}."
        ),
        fa=(
            f"اجرای نمونه کامل شد: استودیو {studio.company_name} بازی «{project.title}» را "
            f"({len(project.completed_stages())}/17 مرحله) منتشر کرد، سود خالص: {d_to_str(pnl['net_profit'])}."
        ),
        lang=lang,
        politeness="polite",
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "studio": studio.to_dict(),
        "qa_promotion": qa_promo,
        "adapters": adapters.to_dict(),
        "project": project.to_dict(),
        "store": store.to_dict(),
        "market_rankings": store.market_rankings_by_genre(),
        "club": club.to_dict(),
        "club_rankings": club.rankings(),
        "league": league.to_dict(),
        "esports_match": esports_match.to_dict(),
        "esports_standings": league.standings(),
        "platform": platform.to_dict(),
        "stream_session": stream.to_dict(),
        "pnl": {k: d_to_str(v) for k, v in pnl.items()},
        "announcement": announcement.to_dict(),
    }


if __name__ == "__main__":
    summary = run_sample_studio_demo("en")
    print(summary["announcement"]["message"])
    print("P&L:", summary["pnl"])
