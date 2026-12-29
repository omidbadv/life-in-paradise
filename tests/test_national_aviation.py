from pathlib import Path

from life_in_paradise.systems.aviation import build_national_aviation_network
from life_in_paradise.systems.healthcare import build_national_healthcare_network


ROOT = Path(__file__).resolve().parents[1]


def test_airports_cover_all_major_cities_and_airlines_have_routes():
    network = build_national_aviation_network(ROOT)
    assert network["coverage"]["major_cities_with_airports"] == 60
    assert len(network["airlines"]) == 6
    assert len(network["routes"]) >= 57
    assert len({item["code"] for item in network["airports"]}) == 60


def test_island_access_and_medical_helipads_are_generated():
    health = build_national_healthcare_network(ROOT)
    network = build_national_aviation_network(ROOT, health)
    assert network["coverage"]["islands_with_air_access"] == 30
    assert network["coverage"]["hospitals_with_helipads"] == health["hospital_count"]
    assert len(network["medical_air_bases"]) == 60
    assert network["fleet_unit_total"] == 268
