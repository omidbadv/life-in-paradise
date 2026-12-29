from pathlib import Path

from life_in_paradise.systems.aviation import build_national_aviation_network
from life_in_paradise.systems.emergency import dispatch_medical_emergency
from life_in_paradise.systems.healthcare import build_national_healthcare_network


ROOT = Path(__file__).resolve().parents[1]


def test_critical_case_considers_air_ambulance():
    health = build_national_healthcare_network(ROOT)
    aviation = build_national_aviation_network(ROOT, health)
    result = dispatch_medical_emergency(5000, 5000, "critical", health, aviation)
    assert result["response_mode"] == "air_ambulance"
    assert result["requires_hospital_capacity_confirmation"] is True


def test_flight_weather_restriction_falls_back_to_ground_response():
    health = build_national_healthcare_network(ROOT)
    aviation = build_national_aviation_network(ROOT, health)
    result = dispatch_medical_emergency(5000, 5000, "critical", health, aviation, weather_allows_flight=False)
    assert result["response_mode"] == "ground_ambulance"


def test_invalid_triage_is_rejected():
    health = build_national_healthcare_network(ROOT)
    aviation = build_national_aviation_network(ROOT, health)
    try:
        dispatch_medical_emergency(0, 0, "unknown", health, aviation)
    except ValueError:
        pass
    else:
        raise AssertionError("Unknown triage level should be rejected")
