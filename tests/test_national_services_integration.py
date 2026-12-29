from pathlib import Path

import pytest

from life_in_paradise.systems.national_services import (
    NationalServices,
    NationalServicesError,
)


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def services():
    return NationalServices(ROOT)


def test_national_services_facade_joins_all_domain_networks(services):
    summary = services.summary()
    assert summary["settlements"] == 16870
    assert summary["hospitals"] == 174
    assert summary["airports"] == 60
    assert summary["airlines"] == 6
    assert summary["islands"] == 30
    assert summary["insurance_plans"] == 5


def test_care_lookup_returns_local_facilities_and_hospital_referrals(services):
    result = services.care_at("city_paradise")
    assert result["facilities"]
    assert any(
        item["facility_type"] == "general_hospital"
        for item in result["facilities"]
    )
    assert result["referral_hospitals"]


def test_island_location_is_resolvable_and_uses_medical_air_response(services):
    island_id = next(iter(services.islands))
    location = services.resolve_location(island_id)
    assert location["kind"] == "island"
    result = services.emergency_at(island_id, "critical")
    assert result["response_mode"] == "air_ambulance"


def test_insurance_quote_uses_plan_catalogue_and_emergency_exception(services):
    result = services.quote_insurance(
        "public_basic", "air_ambulance", 1000, emergency=True
    )
    assert result["insurer_payment"] == 800
    assert result["prior_authorisation_required"] is False


def test_unknown_location_and_plan_are_rejected(services):
    with pytest.raises(NationalServicesError):
        services.resolve_location("not-a-real-place")
    with pytest.raises(NationalServicesError):
        services.quote_insurance("not-a-plan", "emergency", 100)
