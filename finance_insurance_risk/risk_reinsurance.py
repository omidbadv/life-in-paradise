"""Risk modeling, insurer reserves, solvency ratios, catastrophe surges, and reinsurance."""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from .geography import GeoRef
from .hooks import ClimateEcologyHook, EconomyHook
from .models import (
    CatastropheReport,
    InsuranceType,
    Insurer,
    Policy,
    PolicyStatus,
    ReinsuranceTreaty,
)
from .money import ZERO, money, ratio, require_non_negative, safe_div

# Base annual loss/risk rate per insurance type (Decimal)
BASE_RISK_RATES: Dict[InsuranceType, Decimal] = {
    InsuranceType.AUTO_VEHICLE: Decimal("0.0450"),
    InsuranceType.BUILDING_REAL_ESTATE: Decimal("0.0120"),
    InsuranceType.PERSONAL_PROPERTY: Decimal("0.0180"),
    InsuranceType.CARGO_FREIGHT: Decimal("0.0320"),
    InsuranceType.TRAVEL: Decimal("0.0250"),
    InsuranceType.BUSINESS_LIABILITY: Decimal("0.0280"),
    InsuranceType.INDUSTRIAL_EQUIPMENT: Decimal("0.0350"),
    InsuranceType.AGRICULTURE_LIVESTOCK_CROPS: Decimal("0.0550"),
    InsuranceType.NATURAL_DISASTER_ENVIRONMENTAL: Decimal("0.0600"),
    InsuranceType.PROFESSIONAL_CYBER_DIGITAL: Decimal("0.0380"),
}

MIN_SOLVENCY_RATIO = Decimal("1.0000")
HEALTHY_SOLVENCY_RATIO = Decimal("1.5000")
RESERVE_BUFFER_FACTOR = Decimal("0.1500")
DEFAULT_SINGLE_EVENT_PAYOUT_CAP_RATIO = Decimal("0.7500")  # safeguard against draining insurer on one shock


def calculate_risk_score(
    *,
    insurance_type: InsuranceType,
    geo: GeoRef,
    claims_history_count: int = 0,
    activity_risk_factor: Decimal = Decimal("1.0000"),
    climate_hook: Optional[ClimateEcologyHook] = None,
    economy_hook: Optional[EconomyHook] = None,
) -> Decimal:
    """Compute a normalized risk score (Decimal, typically 0.5000 .. 5.0000)."""
    base_type_mult = {
        InsuranceType.AUTO_VEHICLE: Decimal("1.1000"),
        InsuranceType.BUILDING_REAL_ESTATE: Decimal("0.9000"),
        InsuranceType.PERSONAL_PROPERTY: Decimal("0.9500"),
        InsuranceType.CARGO_FREIGHT: Decimal("1.1500"),
        InsuranceType.TRAVEL: Decimal("1.0000"),
        InsuranceType.BUSINESS_LIABILITY: Decimal("1.2000"),
        InsuranceType.INDUSTRIAL_EQUIPMENT: Decimal("1.2500"),
        InsuranceType.AGRICULTURE_LIVESTOCK_CROPS: Decimal("1.3500"),
        InsuranceType.NATURAL_DISASTER_ENVIRONMENTAL: Decimal("1.5000"),
        InsuranceType.PROFESSIONAL_CYBER_DIGITAL: Decimal("1.3000"),
    }.get(insurance_type, Decimal("1.0000"))

    climate_mult = climate_hook.get_hazard_factor(geo) if climate_hook else Decimal("1.0000")
    macro_mult = economy_hook.macro_pricing_multiplier() if economy_hook else Decimal("1.0000")
    claims_mult = Decimal("1.0000") + (Decimal(max(0, claims_history_count)) * Decimal("0.1500"))
    score = base_type_mult * climate_mult * macro_mult * claims_mult * ratio(activity_risk_factor)
    # Safeguard bounds
    if score < Decimal("0.5000"):
        return Decimal("0.5000")
    if score > Decimal("5.0000"):
        return Decimal("5.0000")
    return ratio(score)


def calculate_required_reserves(insurer: Insurer, policies: List[Policy]) -> Decimal:
    """Calculate required reserves for an insurer based on active liabilities and policies."""
    active_exposure = ZERO
    for p in policies:
        if p.insurer_id == insurer.insurer_id and p.status in (PolicyStatus.ACTIVE, PolicyStatus.PENDING_RENEWAL):
            active_exposure += p.remaining_cap()
    required_from_exposure = money(active_exposure * RESERVE_BUFFER_FACTOR)
    return money(insurer.liabilities + required_from_exposure)


def calculate_solvency_ratio(insurer: Insurer, policies: Optional[List[Policy]] = None) -> Decimal:
    """Solvency ratio index = (capital + reserves) / required_reserves.

    When required_reserves is zero, returns a healthy capped ratio of 9.9999.
    """
    available = money(insurer.capital + insurer.reserves)
    if policies is None:
        required = insurer.liabilities
    else:
        required = calculate_required_reserves(insurer, policies)
    if required <= ZERO:
        return Decimal("9.9999") if available > ZERO else Decimal("0.0000")
    return safe_div(available, required)


def allocate_co_insurance_loss(loss_amount: Decimal, policy: Policy) -> Dict[str, Decimal]:
    """Split a policy loss across co-insurers, defaulting 100% to lead insurer."""
    amt = require_non_negative(loss_amount, field_name="loss_amount")
    if not policy.co_insurance:
        return {policy.insurer_id: amt}
    allocations: Dict[str, Decimal] = {}
    remaining = amt
    for idx, share in enumerate(policy.co_insurance):
        if idx == len(policy.co_insurance) - 1:
            alloc = money(remaining)
        else:
            alloc = money(amt * share.share_ratio)
            remaining = money(remaining - alloc)
        allocations[share.insurer_id] = money(allocations.get(share.insurer_id, ZERO) + alloc)
    return allocations


def apply_reinsurance_treaty(
    gross_loss: Decimal,
    treaty: Optional[ReinsuranceTreaty],
) -> Tuple[Decimal, Decimal]:
    """Return (net_insurer_loss, reinsured_ceded_loss) using strict Decimal."""
    loss = require_non_negative(gross_loss, field_name="gross_loss")
    if treaty is None or not treaty.active or loss <= treaty.retention_limit:
        return (loss, ZERO)
    excess = money(loss - treaty.retention_limit)
    ceded = money(excess * treaty.ceded_share)
    if ceded > treaty.treaty_cap:
        ceded = treaty.treaty_cap
    net = money(loss - ceded)
    return (net, ceded)


def simulate_catastrophe(
    *,
    event_id: str,
    geo: GeoRef,
    hazard_type: str,
    loss_severity_ratio: Decimal,
    insurers: Dict[str, Insurer],
    policies: Dict[str, Policy],
    treaties: Optional[List[ReinsuranceTreaty]] = None,
    climate_hook: Optional[ClimateEcologyHook] = None,
) -> CatastropheReport:
    """Simulate a catastrophe / large-event loss surge with reinsurance pooling and safeguards.

    Safeguards:
    - Each policy loss is capped by its remaining_cap().
    - Insurers cannot pay out unbounded amounts exceeding (capital + reserves).
    - Post-catastrophe repricing multiplier rises based on severity.
    - Insurers falling below MIN_SOLVENCY_RATIO trigger solvency alerts (and bankruptcy if depleted).
    """
    severity = ratio(loss_severity_ratio, field_name="loss_severity_ratio")
    if severity <= Decimal("0.0000") or severity > Decimal("1.0000"):
        raise ValueError("loss_severity_ratio must be in (0, 1]")

    treaty_by_cedent: Dict[str, ReinsuranceTreaty] = {}
    for tr in (treaties or []):
        if tr.active:
            treaty_by_cedent[tr.ceding_insurer_id] = tr

    gross_total = ZERO
    reinsured_total = ZERO
    net_total = ZERO
    affected: set[str] = set()
    solvency_alerts: List[str] = []

    policy_list = list(policies.values())
    for p in policy_list:
        if p.status not in (PolicyStatus.ACTIVE, PolicyStatus.PENDING_RENEWAL):
            continue
        if p.geo.province_id != geo.province_id:
            continue
        if geo.state_id is not None and p.geo.state_id is not None and p.geo.state_id != geo.state_id:
            continue

        base_loss = money(p.coverage_amount * severity)
        capped_loss = min(base_loss, p.remaining_cap())
        if capped_loss <= ZERO:
            continue

        gross_total = money(gross_total + capped_loss)
        insurer = insurers.get(p.insurer_id)
        if insurer is None:
            continue
        affected.add(insurer.insurer_id)

        treaty = treaty_by_cedent.get(insurer.insurer_id)
        net_loss, ceded_loss = apply_reinsurance_treaty(capped_loss, treaty)

        # Systemic safeguard: distribute ceded loss across pool reinsurers capped by available funds
        actual_ceded = ZERO
        if ceded_loss > ZERO and treaty and treaty.pool_insurer_ids:
            per_pool = money(ceded_loss / Decimal(len(treaty.pool_insurer_ids)))
            for pool_id in treaty.pool_insurer_ids:
                pool_ins = insurers.get(pool_id)
                if pool_ins is None or not pool_ins.active:
                    continue
                pool_available = money(pool_ins.capital + pool_ins.reserves)
                pool_cap = money(pool_available * DEFAULT_SINGLE_EVENT_PAYOUT_CAP_RATIO)
                absorbed = min(per_pool, pool_cap)
                if absorbed > ZERO:
                    # Deduct from reserves first, then capital
                    from_res = min(pool_ins.reserves, absorbed)
                    pool_ins.reserves = money(pool_ins.reserves - from_res)
                    rem = money(absorbed - from_res)
                    pool_ins.capital = money(max(ZERO, pool_ins.capital - rem))
                    pool_ins.claims_paid_total = money(pool_ins.claims_paid_total + absorbed)
                    actual_ceded = money(actual_ceded + absorbed)
                    affected.add(pool_id)
        elif ceded_loss > ZERO:
            actual_ceded = ceded_loss

        unrecovered_ceded = money(max(ZERO, ceded_loss - actual_ceded))
        cedent_obligation = money(net_loss + unrecovered_ceded)

        # Safeguard: cedent cannot pay beyond total liquid funds (capital + reserves)
        cedent_available = money(insurer.capital + insurer.reserves)
        cedent_paid = min(cedent_obligation, cedent_available)
        from_res = min(insurer.reserves, cedent_paid)
        insurer.reserves = money(insurer.reserves - from_res)
        rem = money(cedent_paid - from_res)
        insurer.capital = money(max(ZERO, insurer.capital - rem))
        insurer.claims_paid_total = money(insurer.claims_paid_total + cedent_paid)
        if cedent_paid < cedent_obligation:
            insurer.liabilities = money(insurer.liabilities + (cedent_obligation - cedent_paid))

        reinsured_total = money(reinsured_total + actual_ceded)
        net_total = money(net_total + cedent_paid)

    repricing_mult = ratio(Decimal("1.0000") + (severity * Decimal("0.5000")))

    # Update climate hazard factor and repricing for affected insurers
    if climate_hook is not None:
        current = climate_hook.get_hazard_factor(geo)
        climate_hook.set_hazard(geo, min(Decimal("3.0000"), ratio(current + (severity * Decimal("0.4000")))))

    for ins_id in sorted(affected):
        ins = insurers[ins_id]
        ins.price_multiplier = min(Decimal("3.5000"), ratio(ins.price_multiplier * repricing_mult))
        solv = calculate_solvency_ratio(ins, policy_list)
        if solv < MIN_SOLVENCY_RATIO:
            solvency_alerts.append(ins_id)
            if ins.capital <= ZERO and ins.reserves <= ZERO:
                ins.bankrupt = True
                ins.active = False

    return CatastropheReport(
        event_id=event_id,
        geo=geo,
        hazard_type=hazard_type,
        gross_loss=gross_total,
        reinsured_loss=reinsured_total,
        net_loss=net_total,
        affected_insurers=sorted(affected),
        solvency_alerts=solvency_alerts,
        repricing_multiplier=repricing_mult,
    )
