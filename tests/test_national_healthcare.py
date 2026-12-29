from pathlib import Path

from life_in_paradise.systems.healthcare import build_national_healthcare_network, load_national_settlements


ROOT = Path(__file__).resolve().parents[1]


def test_every_mapped_national_settlement_is_included_once():
    settlements = load_national_settlements(ROOT)
    ids = [item["id"] for item in settlements]
    assert len(ids) == 16870
    assert len(ids) == len(set(ids))
    assert sum(item["kind"] == "major_city" for item in settlements) == 60
    assert sum(item["kind"] == "satellite_city" for item in settlements) == 2060
    assert sum(item["kind"] == "township" for item in settlements) == 3600
    assert sum(item["kind"] == "village" for item in settlements) == 11150


def test_health_facility_coverage_and_referrals():
    network = build_national_healthcare_network(ROOT)
    assert network["settlement_count"] == 16870
    assert network["hospital_count"] >= 60
    assert network["island_health_post_count"] == 30
    settlement_ids = {item["id"] for item in network["settlements"]}
    facilities_by_settlement = {
        item["settlement_id"] for item in network["facilities"]
        if item["facility_type"] != "specialty_hospital" and item["settlement_id"] in settlement_ids
    }
    assert facilities_by_settlement == settlement_ids
    hospital_ids = {item["id"] for item in network["hospitals"]}
    for facility in network["facilities"]:
        if facility["facility_type"] in {"rural_health_post", "primary_care_clinic", "community_health_centre"}:
            assert facility["referral_hospital_id"] in hospital_ids


def test_health_facilities_include_accessibility_contract():
    network = build_national_healthcare_network(ROOT)
    required = {"step_free_entrance", "audible_wayfinding", "screen_reader_compatible_kiosks"}
    assert required.issubset(set(network["hospitals"][0]["accessibility"]))
