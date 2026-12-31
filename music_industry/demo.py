"""Section H: Complete runnable end-to-end player lifecycle demo."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict

from .audio_adapter import AudioTrackMetadata
from .careers import assign_career, pay_monthly_salary, promote_character
from .i18n import announce, render_cli_banner
from .models import MusicCharacter, SCHEMA_VERSION
from .state import MusicIndustryState


def run_full_demo(lang: str = "en") -> Dict[str, Any]:
    """Execute the full player lifecycle from music school to live concert and delta save/load.

    Player enters music school -> learns skill & earns certificate -> buys/rents instrument
    -> joins a band -> books studio & produces fictional track/album -> books venue,
    sells tickets, performs live concert, earns Decimal income -> verifies delta JSON save/load.
    """
    state = MusicIndustryState(schema_version=SCHEMA_VERSION)
    player = MusicCharacter(
        character_id="plr_01",
        name="Aria Sol",
        preferred_lang=lang,
        wallet=Decimal("6500.00"),
        is_blind=False,
    )
    state.add_character(player)
    base_snapshot = state.to_dict()

    # 1. Music School (Section B)
    enr_inst = state.school.enroll(player, "instrument_class")
    for _ in range(4):
        state.school.attend_session(player, enr_inst.enrollment_id)
    state.school.daily_practice(player, "instrument_performance", Decimal("2.5"))
    state.school.daily_practice(player, "music_theory", Decimal("1.5"))
    passed, exam_score, cert = state.school.take_exam(player, enr_inst.enrollment_id)

    # 2. Career assignment & monthly salary (Section A)
    assigned, assign_msg = assign_career(player, "musician")
    salary_paid = pay_monthly_salary(player)
    promoted, promo_msg = promote_character(player)

    # 3. Instruments & Band (Section C)
    tar = state.instruments_bands.buy_instrument(player, "tar")
    state.instruments_bands.train_with_instrument(player, tar.instance_id, intensity=5)
    state.instruments_bands.use_instrument(player, tar.instance_id, wear=12)
    repair_cost = state.instruments_bands.repair_instrument(player, tar.instance_id)

    rented_piano = state.instruments_bands.rent_instrument(player, "piano", days=3)
    band = state.instruments_bands.form_band(
        leader=player,
        name="Horizon Echo Ensemble",
        ensemble_type="folk_local_band",
        leader_role="lead_tar",
    )
    band.rehearse(15)

    # 4. Studio booking, fictional contract, track & album production (Section D)
    contract = state.studio.sign_contract(
        player,
        label_id="label_saffron_wave",
        stage_name="Aria Horizon",
        track_commitment=2,
    )
    booking = state.studio.book_room(
        player,
        room_id="room_rec_a",
        hours=3,
        crew_fee=Decimal("90.00"),
        purpose="recording",
    )
    track = state.studio.produce_track(
        player,
        title="Echoes Over Paradise Gardens (Original)",
        genre="persian_folk",
        duration_seconds=224,
        booking_id=booking.booking_id,
        crew_fee=Decimal("60.00"),
        label_id="label_saffron_wave",
    )
    album = state.studio.create_album(
        player,
        title="Dawn of the Conservatory (Original)",
        track_ids=[track.track_id],
        packaging_fee=Decimal("100.00"),
        label_id="label_saffron_wave",
    )
    royalty_earned = state.studio.record_streaming_and_sales(
        player, track.track_id, streams=12000, units_sold=180
    )

    # 5. Live Performance, Ticketing, Revenue & Fame (Section E)
    state.live.rehearse_for_concert(band, intensity=14)
    concert = state.live.book_concert(
        character=player,
        title="Evening at Paradise Cultural Hall",
        venue_id="venue_cultural_hall",
        event_date="2027-01-15",
        setlist_track_ids=[track.track_id],
        ticket_price=Decimal("25.00"),
        band_id=band.band_id,
        promotion_budget=Decimal("120.00"),
        crew_budget=Decimal("140.00"),
    )
    ticket_sales = state.live.sell_tickets(concert.concert_id, 140)
    executed = state.live.execute_concert(player, concert.concert_id, band=band)

    # 6. Daily World Hooks & Audio Adapter (Sections F & G)
    state.daily.set_cultural_center_ambient(track.track_id, mood="serene")
    state.daily.broadcast_radio_music_show(
        show_title="Paradise Acoustic Hour",
        host_name="Host Leyla",
        track_ids=[track.track_id],
    )
    state.audio.register_track(
        AudioTrackMetadata(
            track_id=track.track_id,
            title=track.title,
            artist=track.stage_name,
            audio_format="FLAC",
            duration_seconds=track.duration_seconds,
            license_status="original_fictional",
            file_path_hint="audio/original/echoes_over_paradise.flac",
        )
    )
    state.audio.set_ambient_cue("live")
    alert = announce(
        text_en="Live show starting now: music ducked for clear speech.",
        text_fa="اجرای زنده آغاز شد: صدای موسیقی برای وضوح گفتار کاهش یافت.",
        aria_live="assertive",
        lang=lang,
    )
    audio_event = state.audio.dispatch_announcement(alert)
    banner = render_cli_banner(alert)

    # 7. Delta JSON Save / Load check
    delta = state.diff_from(base_snapshot)
    restored = MusicIndustryState.restore_with_delta(base_snapshot, delta)
    roundtrip_ok = restored.to_dict() == state.to_dict()

    return {
        "schema_version": state.schema_version,
        "player_name": player.name,
        "stage_name": player.stage_name,
        "is_blind": player.is_blind,
        "exam_passed": passed,
        "exam_score": exam_score,
        "certificate_id": cert.certificate_id if cert else None,
        "career_assigned": assigned,
        "career_message": assign_msg,
        "salary_paid": str(salary_paid),
        "promoted": promoted,
        "promotion_message": promo_msg,
        "instrument_owned": tar.instrument_type,
        "repair_cost": str(repair_cost),
        "instrument_rented": rented_piano.instrument_type,
        "band_name": band.name,
        "contract_id": contract.contract_id,
        "track_id": track.track_id,
        "album_id": album.album_id,
        "royalty_earned": str(royalty_earned),
        "concert_ticket_sales": str(ticket_sales),
        "concert_net_profit": str(executed.net_profit),
        "concert_quality": executed.performance_quality,
        "fame": player.fame,
        "final_wallet": str(player.wallet),
        "audio_ducking_active": audio_event["ducking_active"],
        "audio_effective_music_volume": audio_event["music_volume_effective"],
        "banner": banner,
        "delta_keys": sorted(delta.keys()),
        "delta_roundtrip_ok": roundtrip_ok,
    }


if __name__ == "__main__":
    summary = run_full_demo("en")
    for k, v in summary.items():
        print(f"{k}: {v}")
