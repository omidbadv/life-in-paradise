from pathlib import Path

from life_in_paradise.systems.insurance import calculate_insurance_claim, load_insurance_plans


ROOT = Path(__file__).resolve().parents[1]


def test_all_national_insurance_plans_load():
    plans = load_insurance_plans(ROOT)
    assert {"public_basic", "public_plus", "comprehensive", "employer_group", "visitor_travel"} <= set(plans)


def test_basic_insurance_calculates_in_network_emergency():
    plan = load_insurance_plans(ROOT)["public_basic"]
    claim = calculate_insurance_claim(plan, "emergency", 1000)
    assert claim["insurer_payment"] == 1000
    assert claim["member_payment"] == 0


def test_annual_limit_caps_insurer_payment():
    plan = load_insurance_plans(ROOT)["public_basic"]
    claim = calculate_insurance_claim(plan, "inpatient", 1000, annual_paid_so_far=249500)
    assert claim["insurer_payment"] == 500
    assert claim["member_payment"] == 500


def test_out_of_network_rate_is_applied():
    plan = load_insurance_plans(ROOT)["public_basic"]
    claim = calculate_insurance_claim(plan, "emergency", 1000, in_network=False)
    assert claim["insurer_payment"] == 550
    assert claim["member_payment"] == 450
