from pathlib import Path

import pytest

from life_in_paradise.systems.insurance import (
    InsuranceDataError,
    calculate_insurance_claim,
    load_insurance_plans,
)


ROOT = Path(__file__).resolve().parents[1]


def test_all_national_insurance_plans_load():
    plans = load_insurance_plans(ROOT)
    assert {"public_basic", "public_plus", "comprehensive", "employer_group", "visitor_travel"} <= set(plans)


def test_basic_insurance_calculates_in_network_emergency():
    plan = load_insurance_plans(ROOT)["public_basic"]
    claim = calculate_insurance_claim(plan, "emergency", 1000, emergency=True)
    assert claim["insurer_payment"] == 1000
    assert claim["member_payment"] == 0
    assert claim["prior_authorisation_required"] is False


def test_annual_limit_caps_insurer_payment():
    plan = load_insurance_plans(ROOT)["public_basic"]
    claim = calculate_insurance_claim(plan, "inpatient", 1000, annual_paid_so_far=249500)
    assert claim["insurer_payment"] == 500
    assert claim["member_payment"] == 500


def test_out_of_network_rate_is_applied():
    plan = load_insurance_plans(ROOT)["public_basic"]
    claim = calculate_insurance_claim(plan, "emergency", 1000, in_network=False, emergency=True)
    assert claim["insurer_payment"] == 550
    assert claim["member_payment"] == 450


def test_annual_deductible_is_applied_before_coverage():
    plan = load_insurance_plans(ROOT)["visitor_travel"]
    claim = calculate_insurance_claim(plan, "primary_care", 500)
    assert claim["deductible_applied"] == 100
    assert claim["insurer_payment"] == 240
    assert claim["member_payment"] == 260
    assert claim["annual_deductible_remaining"] == 0


def test_air_ambulance_authorisation_exceptions_are_respected():
    plan = load_insurance_plans(ROOT)["public_basic"]
    standard = calculate_insurance_claim(plan, "air_ambulance", 1000)
    emergency = calculate_insurance_claim(plan, "air_ambulance", 1000, emergency=True)
    immediate = calculate_insurance_claim(plan, "air_ambulance", 1000, immediate_threat=True)
    medically_necessary = calculate_insurance_claim(
        plan, "air_ambulance", 1000, medical_necessity_confirmed=True
    )
    assert standard["prior_authorisation_required"] is True
    assert emergency["prior_authorisation_required"] is False
    assert immediate["prior_authorisation_required"] is False
    assert medically_necessary["prior_authorisation_required"] is False


def test_negative_claim_amount_is_rejected():
    plan = load_insurance_plans(ROOT)["public_basic"]
    with pytest.raises(InsuranceDataError):
        calculate_insurance_claim(plan, "emergency", -1)
