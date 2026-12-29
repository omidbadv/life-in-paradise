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
    in_network: bool = True,
) -> dict[str, float | str | bool]:
    """Calculate insurer payment and member share without mutating a policy."""
    if gross_amount < 0 or annual_paid_so_far < 0:
        raise InsuranceDataError("Claim amounts cannot be negative")
    rates = plan.get("coverage_percent", {})
    if service_code not in rates:
        raise InsuranceDataError(f"Unsupported insurance service: {service_code}")
    rate = float(rates[service_code] if in_network else plan.get("out_of_network_coverage_percent", 0))
    if not 0 <= rate <= 100:
        raise InsuranceDataError("Coverage percentage must be between 0 and 100")
    annual_limit = float(plan.get("annual_limit", 0))
    remaining_limit = max(0.0, annual_limit - annual_paid_so_far)
    eligible = gross_amount * rate / 100.0
    insurer_payment = min(eligible, remaining_limit)
    member_payment = gross_amount - insurer_payment
    return {
        "plan_id": str(plan["id"]),
        "service_code": service_code,
        "gross_amount": round(float(gross_amount), 2),
        "coverage_percent": rate,
        "insurer_payment": round(insurer_payment, 2),
        "member_payment": round(member_payment, 2),
        "annual_limit_remaining": round(max(0.0, remaining_limit - insurer_payment), 2),
        "in_network": bool(in_network),
        "prior_authorisation_required": service_code == "air_ambulance",
    }
