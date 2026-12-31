"""Comprehensive unittest suite for Package 02: music_industry."""

from __future__ import annotations

import unittest
from decimal import Decimal

from music_industry import (
    AMBIENT_CUES,
    AudioEngineAdapter,
    AudioTrackMetadata,
    CAREER_ROLES,
    CLASS_CATALOG,
    ENSEMBLE_TYPES,
    INSTRUMENT_CATALOG,
    MusicCharacter,
    MusicIndustryState,
    NPCMusicProfile,
    SCHEMA_VERSION,
    SUPPORTED_AUDIO_FORMATS,
    announce,
    assign_career,
    get_dir,
    list_careers,
    pay_monthly_salary,
    promote_character,
    render_cli_banner,
    run_full_demo,
)
from music_industry.cli import run_cli


class TestMusicIndustry(unittest.TestCase):
    def test_01_all_14_careers_and_progression(self) -> None:
        expected_ids = {
            "musician",
            "vocalist",
            "composer",
            "arranger",
            "conductor",
            "music_producer",
            "recording_engineer",
            "sound_engineer",
            "artist_manager",
            "studio_manager",
            "music_teacher",
            "music_critic",
            "concert_promoter",
            "band_manager",
        }
        roles = list_careers()
        self.assertEqual(len(roles), 14)
        self.assertEqual(set(CAREER_ROLES.keys()), expected_ids)

        for role in roles:
            inc1 = role.calculate_monthly_income(level=1, skill_score=20)
            inc5 = role.calculate_monthly_income(level=5, skill_score=90)
            self.assertIsInstance(inc1, Decimal)
            self.assertGreater(inc5, inc1)
            self.assertTrue(role.tools)
            self.assertTrue(role.workplace.en)
            self.assertTrue(role.workplace.fa)

        char = MusicCharacter("c1", "Test Artist", wallet=Decimal("1000.00"))
        self.assertFalse(char.is_blind)
        char.train_skill("instrument_performance", 40)
        ok, _ = assign_career(char, "musician")
        self.assertTrue(ok)
        paid = pay_monthly_salary(char)
        self.assertIsInstance(paid, Decimal)
        self.assertGreater(char.wallet, Decimal("1000.00"))

        promoted, _ = promote_character(char)
        self.assertTrue(promoted)
        self.assertEqual(char.career_level, 2)

    def test_02_music_school_classes_practice_exam_certificate(self) -> None:
        expected_classes = {
            "instrument_class",
            "vocal_class",
            "composition_class",
            "arrangement_class",
            "electronic_music_class",
            "music_theory",
            "rhythm_training",
            "ensemble_class",
        }
        self.assertEqual(set(CLASS_CATALOG.keys()), expected_classes)

        state = MusicIndustryState()
        student = MusicCharacter("s1", "Student One", wallet=Decimal("3000.00"))
        enr = state.school.enroll(student, "composition_class")
        self.assertIsInstance(enr.tuition_paid, Decimal)
        self.assertEqual(state.school.total_tuition_revenue, enr.tuition_paid)

        for _ in range(4):
            state.school.attend_session(student, enr.enrollment_id)
        new_lvl = state.school.daily_practice(student, "music_theory", Decimal("2.0"))
        self.assertGreater(new_lvl, 0)

        passed, score, cert = state.school.take_exam(student, enr.enrollment_id)
        self.assertTrue(passed)
        self.assertGreaterEqual(score, 20)
        self.assertIsNotNone(cert)
        assert cert is not None
        self.assertIn(cert.certificate_id, student.certificates)

    def test_03_all_17_instruments_and_5_ensembles(self) -> None:
        expected_instruments = {
            "piano",
            "guitar",
            "violin",
            "cello",
            "tar",
            "setar",
            "santur",
            "kamancheh",
            "tonbak",
            "daf",
            "ney",
            "flute",
            "clarinet",
            "saxophone",
            "trumpet",
            "drums",
            "electronic_instruments",
        }
        self.assertEqual(set(INSTRUMENT_CATALOG.keys()), expected_instruments)
        self.assertEqual(len(INSTRUMENT_CATALOG), 17)

        expected_ensembles = {
            "orchestra",
            "folk_local_band",
            "pop_band",
            "classical_ensemble",
            "jazz_band",
        }
        self.assertEqual(set(ENSEMBLE_TYPES.keys()), expected_ensembles)
        self.assertEqual(len(ENSEMBLE_TYPES), 5)

        state = MusicIndustryState()
        player = MusicCharacter("p1", "Multi Instrumentalist", wallet=Decimal("50000.00"))
        for inst_type in expected_instruments:
            owned = state.instruments_bands.buy_instrument(player, inst_type)
            cond_after_use, _ = state.instruments_bands.use_instrument(player, owned.instance_id, wear=10)
            self.assertEqual(cond_after_use, 90)
            repair_fee = state.instruments_bands.repair_instrument(player, owned.instance_id)
            self.assertIsInstance(repair_fee, Decimal)
            self.assertGreater(repair_fee, Decimal("0.00"))
            self.assertEqual(owned.condition, 100)

            rented = state.instruments_bands.rent_instrument(player, inst_type, days=2)
            self.assertTrue(rented.is_rented)
            state.instruments_bands.train_with_instrument(player, rented.instance_id, intensity=2)
            self.assertTrue(state.instruments_bands.return_rental(player, rented.instance_id))

        for ens_type in expected_ensembles:
            band = state.instruments_bands.form_band(player, f"Band {ens_type}", ens_type)
            self.assertEqual(band.ensemble_type, ens_type)
            cohesion = band.rehearse(10)
            self.assertGreater(cohesion, 30)

    def test_04_studio_booking_contract_track_album_royalty_ownership(self) -> None:
        state = MusicIndustryState()
        artist = MusicCharacter("a1", "Nava", wallet=Decimal("4000.00"))
        artist.train_skill("vocal_performance", 40)
        artist.train_skill("music_theory", 30)

        contract = state.studio.sign_contract(
            artist,
            label_id="label_horizon_echo",
            stage_name="Nava Echo",
            track_commitment=2,
        )
        self.assertEqual(artist.stage_name, "Nava Echo")
        self.assertIsInstance(contract.advance_paid, Decimal)

        bkg = state.studio.book_room(artist, "room_rec_a", hours=2, crew_fee=Decimal("50.00"))
        self.assertIsInstance(bkg.total_fee, Decimal)

        track = state.studio.produce_track(
            artist,
            title="Desert Breeze Original",
            genre="persian_folk",
            booking_id=bkg.booking_id,
            crew_fee=Decimal("40.00"),
            label_id="label_horizon_echo",
        )
        self.assertEqual(track.license_type, "original_fictional")
        self.assertIsNotNone(track.copyright_record_id)
        rec = state.studio.ownership_records[track.copyright_record_id]  # type: ignore[index]
        self.assertEqual(sum(rec.owner_shares.values()), Decimal("1.00"))

        album = state.studio.create_album(
            artist,
            title="Winds of Paradise (Original)",
            track_ids=[track.track_id],
            packaging_fee=Decimal("80.00"),
            label_id="label_horizon_echo",
        )
        self.assertEqual(album.track_ids, [track.track_id])

        wallet_before = artist.wallet
        royalty = state.studio.record_streaming_and_sales(artist, track.track_id, streams=10000, units_sold=100)
        self.assertIsInstance(royalty, Decimal)
        self.assertEqual(artist.wallet, wallet_before + royalty)

    def test_05_live_concert_tour_and_festival(self) -> None:
        state = MusicIndustryState()
        artist = MusicCharacter("a2", "Ramin", wallet=Decimal("10000.00"))
        artist.train_skill("instrument_performance", 50)
        band = state.instruments_bands.form_band(artist, "Sunset Jazz Collective", "jazz_band")
        state.live.rehearse_for_concert(band, 15)

        concert = state.live.book_concert(
            character=artist,
            title="Jazz Under the Stars",
            venue_id="venue_cultural_hall",
            event_date="2027-02-10",
            setlist_track_ids=["trk_original_1"],
            ticket_price=Decimal("30.00"),
            band_id=band.band_id,
            promotion_budget=Decimal("100.00"),
            crew_budget=Decimal("120.00"),
        )
        sales = state.live.sell_tickets(concert.concert_id, 120)
        self.assertEqual(sales, Decimal("3600.00"))

        executed = state.live.execute_concert(artist, concert.concert_id, band=band)
        self.assertTrue(executed.executed)
        self.assertGreater(executed.net_profit, Decimal("0.00"))
        self.assertGreater(artist.fame, 0)

        city_tour = state.live.schedule_tour_or_festival(
            artist, "Paradise Club Tour", "city_tour", ["Paradise City"], Decimal("400.00")
        )
        state.live.complete_tour_or_festival(artist, city_tour.event_id, Decimal("1200.00"))
        self.assertEqual(city_tour.net_profit, Decimal("800.00"))

        intercity = state.live.schedule_tour_or_festival(
            artist, "Coastline Run", "intercity_tour", ["Paradise City", "Harbor Bay"], Decimal("900.00")
        )
        state.live.complete_tour_or_festival(artist, intercity.event_id, Decimal("2500.00"))
        self.assertEqual(intercity.net_profit, Decimal("1600.00"))

        festival = state.live.schedule_tour_or_festival(
            artist, "Paradise Summer Fest", "music_festival", ["Harbor Bay"], Decimal("1500.00")
        )
        state.live.complete_tour_or_festival(artist, festival.event_id, Decimal("4200.00"))
        self.assertEqual(festival.net_profit, Decimal("2700.00"))

    def test_06_daily_music_and_npc_taste_variation(self) -> None:
        state = MusicIndustryState()
        npc_profiles = list(state.daily.npc_profiles.values())
        self.assertGreaterEqual(len(npc_profiles), 3)
        for npc in npc_profiles:
            self.assertFalse(npc.is_blind)

        folk_npc = NPCMusicProfile("n1", "Omid", ["persian_folk"], ["tar"], "reflective", 70)
        jazz_npc = NPCMusicProfile("n2", "Lila", ["jazz"], ["saxophone"], "energetic", 70)
        self.assertGreater(
            folk_npc.affinity_for_genre("persian_folk"),
            jazz_npc.affinity_for_genre("persian_folk"),
        )

        radio = state.daily.broadcast_radio_music_show("Night Melodies", "Host Aria", ["trk_1"])
        self.assertEqual(radio["source_module"], "radio_music_studio")
        amb = state.daily.set_cultural_center_ambient("trk_1", mood="calm")
        self.assertEqual(amb["hook"], "cultural_center_ambient")

    def test_07_audio_adapter_ducking_and_independent_volumes(self) -> None:
        adapter = AudioEngineAdapter(music_volume=75, speech_volume=95, ducking_enabled=True)
        self.assertFalse(adapter.use_custom_tts_engine)
        for fmt in SUPPORTED_AUDIO_FORMATS:
            adapter.register_track(
                AudioTrackMetadata(
                    track_id=f"t_{fmt}",
                    title=f"Original {fmt}",
                    artist="Paradise Ensemble",
                    audio_format=fmt,
                    duration_seconds=180,
                    license_status="original_fictional",
                )
            )
        for cue in AMBIENT_CUES:
            result = adapter.set_ambient_cue(cue)
            self.assertIn("reverb_ms", result)

        adapter.set_music_volume(80)
        adapter.set_speech_volume(60)
        self.assertEqual(adapter.music_volume, 80)
        self.assertEqual(adapter.speech_volume, 60)

        critical = announce("Show starts in 1 minute!", "اجرا تا ۱ دقیقه دیگر آغاز می‌شود!", "assertive", "fa")
        payload = adapter.dispatch_announcement(critical)
        self.assertTrue(payload["ducking_active"])
        self.assertLessEqual(payload["music_volume_effective"], adapter.ducking_target_volume)
        self.assertEqual(payload["speech_volume"], 60)
        self.assertFalse(payload["custom_tts_forced"])

        restored_vol = adapter.release_ducking()
        self.assertEqual(restored_vol, 80)

    def test_08_full_demo_and_delta_json_roundtrip(self) -> None:
        result = run_full_demo(lang="en")
        self.assertEqual(result["schema_version"], SCHEMA_VERSION)
        self.assertFalse(result["is_blind"])
        self.assertTrue(result["exam_passed"])
        self.assertTrue(result["career_assigned"])
        self.assertTrue(result["promoted"])
        self.assertTrue(result["delta_roundtrip_ok"])
        self.assertGreater(result["fame"], 0)
        self.assertTrue(result["audio_ducking_active"])

        state = MusicIndustryState()
        c = MusicCharacter("x1", "Kian", wallet=Decimal("1234.56"))
        state.add_character(c)
        base = state.to_dict()
        c.credit(Decimal("100.00"))
        delta = state.diff_from(base)
        restored = MusicIndustryState.restore_with_delta(base, delta)
        self.assertEqual(restored.characters["x1"].wallet, Decimal("1334.56"))
        self.assertEqual(restored.to_dict(), state.to_dict())

        # Ensure JSON serialization round-trip works cleanly
        raw_json = restored.to_json()
        loaded = MusicIndustryState.from_json(raw_json)
        self.assertEqual(loaded.schema_version, 1)
        self.assertEqual(loaded.characters["x1"].wallet, Decimal("1334.56"))

    def test_09_bilingual_accessibility_rtl_ltr_and_aria_live(self) -> None:
        self.assertEqual(get_dir("fa"), "rtl")
        self.assertEqual(get_dir("en"), "ltr")

        msg_fa = announce("Hello", "سلام", aria_live="polite", lang="fa")
        msg_en = announce("Alert", "هشدار", aria_live="assertive", lang="en")
        self.assertEqual(msg_fa.direction, "rtl")
        self.assertEqual(msg_en.direction, "ltr")
        self.assertFalse(msg_fa.requires_ducking)
        self.assertTrue(msg_en.requires_ducking)

        banner_fa = render_cli_banner(msg_fa)
        self.assertIn('dir=rtl', banner_fa)
        self.assertIn('aria-live="polite"', banner_fa)

    def test_10_cli_smoke_test(self) -> None:
        inputs = iter(["1", "6", "5", "Q"])
        outputs: list[str] = []
        run_cli(input_fn=lambda _p: next(inputs), output_fn=outputs.append, initial_lang="en")
        joined = "\n".join(outputs)
        self.assertIn("is_blind=False", joined)
        self.assertIn("dir=rtl", joined)
        self.assertIn("Demo OK", joined)


if __name__ == "__main__":
    unittest.main()
