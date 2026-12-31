"""Section H: Full-lifecycle acceptance demo across all 6 categories + weather closure + delta JSON."""

from __future__ import annotations

from typing import Any, Dict, List

from .core import CharacterProfile, fmt_money, money
from .service import SportsIndividualOutdoorSystem


def run_acceptance_demo(lang: str = "en") -> Dict[str, Any]:
    """Run 6 full-lifecycle activities (register -> equip -> participate -> log -> bill)."""
    system = SportsIndividualOutdoorSystem()
    baseline = system.to_dict()

    player = CharacterProfile(
        character_id="hero_01",
        name="Nima Azari",
        is_blind=False,  # sighted by default
        preferred_lang=lang,
        skills={
            "agility_racket": 74,
            "aquatic": 68,
            "outdoor_endurance": 70,
            "equestrian": 65,
            "racing": 78,
        },
        stamina=92,
        age=26,
        wallet_balance=money("1500.00"),
    )
    system.register_character(player)

    records = [
        # 1. Individual Sport: Tennis
        system.run_full_lifecycle("hero_01", "individual", "tennis", rent_equipment=True, hour=10),
        # 2. Water Sports: Kayaking (tied to Emerald Coast & Tourism Bundle)
        system.run_full_lifecycle(
            "hero_01", "water", "kayaking", rent_equipment=True, hour=11,
            coach_or_guide_id="coach_darya", apply_tourism_bundle=True,
        ),
        # 3. Mountain & Nature: Group Ecotourism (tied to Golden Valley & Tourism Bundle)
        system.run_full_lifecycle(
            "hero_01", "mountain", "group_ecotourism", rent_equipment=True, hour=12,
            group_size=3, coach_or_guide_id="guide_maya", apply_tourism_bundle=True,
        ),
        # 4. Equestrian: Riding Trail & Competition (tied to Golden Valley Tourism)
        system.run_full_lifecycle(
            "hero_01", "equestrian", "competition", rent_equipment=True, hour=14,
            horse_id="horse_sahra", coach_or_guide_id="inst_oliver", apply_tourism_bundle=True,
        ),
        # 5. Motorsports: Karting Open
        system.run_full_lifecycle(
            "hero_01", "motorsport", "spring_kart_open", rent_equipment=True, hour=15,
            tickets_sold=180,
        ),
        # 6. Recreation: Family Bowling Outing
        system.run_full_lifecycle(
            "hero_01", "recreation", "bowling", rent_equipment=True, hour=17,
            group_size=4, family_activity=True,
        ),
    ]

    # Demonstrate weather-triggered temporary closure with aria-live="assertive"
    storm_alerts = system.env_ops.apply_weather_update("emerald_coast", "storm")
    delta_patch = system.save_delta_from(baseline)
    reloaded = SportsIndividualOutdoorSystem.load_from_delta(baseline, delta_patch)

    summary_lines: List[str] = []
    for rec in records:
        summary_lines.append(
            f"[{rec.record_id}] {rec.category}:{rec.activity_id} @ {rec.venue_id} "
            f"| stage={rec.stage} | billed={fmt_money(rec.total_billed)} "
            f"| prize={fmt_money(rec.prize_awarded)} | bundle={rec.tourism_bundle_id or 'none'}"
        )
    for alert in storm_alerts:
        summary_lines.append(alert.render(lang))
    summary_lines.append(
        f"Wallet after 6 lifecycles: {fmt_money(player.wallet_balance)} "
        f"| delta_roundtrip_records={len(reloaded.lifecycle_records)} "
        f"| tourism_bookings={len(reloaded.tourism.bookings)}"
    )

    return {
        "records": [r.to_dict() for r in records],
        "storm_alerts": [a.to_dict() for a in storm_alerts],
        "final_wallet": fmt_money(player.wallet_balance),
        "tourism_bookings": list(system.tourism.bookings),
        "delta_keys": sorted(delta_patch["delta"].keys()),
        "summary_lines": summary_lines,
    }


if __name__ == "__main__":
    result = run_acceptance_demo(lang="en")
    for line in result["summary_lines"]:
        print(line)
