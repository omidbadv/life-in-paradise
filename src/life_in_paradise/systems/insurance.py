"""National health insurance plans and deterministic claim settlement."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class InsuranceDataError(ValueError):
    """Raised for invalid insurance plans or claim inputs."""


def load_insurance_plans(repository_root: str | Path) -> dict[str, dict[str, Any]]:
    path = Path(repository_root).expanduser().resolve() / "data/world/national_healthcare_aviation.json"
    try:
        with path.open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise InsuranceDataError("Unable to load national insurance plans") from exc
    plans = data.get("insurance", {}).get("plans")
    if not isinstance(plans, list) or not plans:
        raise InsuranceDataError("The national insurance catalogue is empty")
    result = {plan["id"]: plan for plan in plans}
    if len(result) != len(plans):
        raise InsuranceDataError("Insurance plan IDs must be unique")
    return result


def calculate_insurance_claim(
    plan: dict[str, Any],
    service_code: str,
    gross_amount: float,
    *,
    annual_paid_so_far: float = 0.0,
    annual_deductible_paid_so_far: float = 0.0,
    in_network: bool = True,
    emergency: bool = False,
    immediate_threat: bool = False,
    medical_necessity_confirmed: bool = False,
) -> dict[str, float | str | bool]:
    """Calculate insurer/member shares, deductible, limit and authorisation.

    Emergency stabilisation and an immediate threat bypass prior authorisation.
    Air ambulance claims also bypass it once medical necessity is confirmed.
    """
    amounts = (gross_amount, annual_paid_so_far, annual_deductible_paid_so_far)
    if any(float(value) < 0 for value in amounts):
        raise InsuranceDataError("Claim amounts cannot be negative")
    rates = plan.get("coverage_percent", {})
    if service_code not in rates:
        raise InsuranceDataError(f"Unsupported insurance service: {service_code}")
    rate = float(rates[service_code] if in_network else plan.get("out_of_network_coverage_percent", 0))
    if not 0 <= rate <= 100:
        raise InsuranceDataError("Coverage percentage must be between 0 and 100")

    annual_limit = float(plan.get("annual_limit", 0))
    deductible = float(plan.get("annual_deductible", 0))
    if annual_limit < 0 or deductible < 0:
        raise InsuranceDataError("Policy limits and deductibles cannot be negative")
    remaining_limit = max(0.0, annual_limit - float(annual_paid_so_far))
    remaining_deductible = max(
        0.0, deductible - float(annual_deductible_paid_so_far)
    )
    deductible_applied = min(float(gross_amount), remaining_deductible)
    eligible_amount = float(gross_amount) - deductible_applied
    eligible_payment = eligible_amount * rate / 100.0
    insurer_payment = min(eligible_payment, remaining_limit)
    member_payment = float(gross_amount) - insurer_payment

    prior_authorisation_required = (
        service_code == "air_ambulance"
        and not emergency
        and not immediate_threat
        and not medical_necessity_confirmed
    )
    return {
        "plan_id": str(plan["id"]),
        "service_code": service_code,
        "gross_amount": round(float(gross_amount), 2),
        "coverage_percent": rate,
        "deductible_applied": round(deductible_applied, 2),
        "insurer_payment": round(insurer_payment, 2),
        "member_payment": round(member_payment, 2),
        "annual_limit_remaining": round(max(0.0, remaining_limit - insurer_payment), 2),
        "annual_deductible_remaining": round(max(0.0, remaining_deductible - deductible_applied), 2),
        "in_network": bool(in_network),
        "emergency": bool(emergency),
        "immediate_threat": bool(immediate_threat),
        "medical_necessity_confirmed": bool(medical_necessity_confirmed),
        "prior_authorisation_required": prior_authorisation_required,
    }
