"""Charities & NGOs subsystem (`charities_ngos.py` — مؤسسات خیریه و NGOها).

Maintains distinct `charity` (مؤسسه خیریه) and `ngo` (سازمان مردم‌نهاد) entities
across ALL 1,000 regions covering humanitarian aid, disaster relief,
accessibility support, environment, education scholarships, healthcare,
and legal/community advocacy.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import random
from typing import Dict, List, Optional, Tuple

from .accessibility import AccessibilityHub
from .registry import NationRegistry


FOCUS_DOMAINS: Tuple[str, ...] = (
    "humanitarian_aid",
    "disaster_relief",
    "accessibility_support",
    "environment",
    "education_scholarships",
    "healthcare",
    "legal_community_advocacy",
)


@dataclass(slots=True)
class CharityNGO:
    org_id: str
    region_id: str
    org_type: str  # "charity" | "ngo"
    focus_domain: str
    name_fa: str
    name_en: str
    donations_usd: float
    grants_usd: float
    volunteers: int
    beneficiaries: int
    transparency_score: float  # 0.0 .. 100.0
    impact_score: float  # 0.0 .. 100.0


@dataclass(slots=True)
class CrisisCampaign:
    campaign_id: str
    region_id: str
    org_id: str
    org_type: str
    crisis_type: str
    target_usd: float
    raised_usd: float
    volunteers_mobilized: int
    beneficiaries_reached: int
    status: str  # active | completed
    started_tick: int
    remaining_ticks: int


class CharitiesNGOsSubsystem:
    """Distinct charities & NGOs across all 500 provinces + 500 states."""

    def __init__(
        self,
        registry: NationRegistry,
        a11y: AccessibilityHub,
        seed: int = 42,
    ) -> None:
        self._registry = registry
        self._a11y = a11y
        self._seed = seed
        self._orgs: Dict[str, CharityNGO] = {}
        self._region_orgs: Dict[str, List[str]] = {}
        self._campaigns: Dict[str, CrisisCampaign] = {}
        self._region_campaigns: Dict[str, List[str]] = {}
        self._dirty_orgs: set[str] = set()
        self._campaign_seq: int = 0
        self._build_baseline()

    def _build_baseline(self) -> None:
        rng = random.Random(self._seed + 505)
        for spec in self._registry.regions:
            rid = spec.region_id
            charity_domain = FOCUS_DOMAINS[(spec.index - 1) % 3]  # humanitarian / disaster / accessibility
            ngo_domain = FOCUS_DOMAINS[3 + (spec.index % 4)]  # env / edu / health / legal

            charity_id = f"charity_{rid}"
            ngo_id = f"ngo_{rid}"

            self._orgs[charity_id] = CharityNGO(
                org_id=charity_id,
                region_id=rid,
                org_type="charity",
                focus_domain=charity_domain,
                name_fa=f"مؤسسه خیریه {spec.name_fa}",
                name_en=f"{spec.name_en} Charity Foundation",
                donations_usd=round(rng.uniform(25_000.0, 480_000.0), 2),
                grants_usd=round(rng.uniform(10_000.0, 120_000.0), 2),
                volunteers=rng.randint(40, 620),
                beneficiaries=rng.randint(250, 4500),
                transparency_score=round(rng.uniform(80.0, 98.0), 1),
                impact_score=round(rng.uniform(76.0, 96.0), 1),
            )
            self._orgs[ngo_id] = CharityNGO(
                org_id=ngo_id,
                region_id=rid,
                org_type="ngo",
                focus_domain=ngo_domain,
                name_fa=f"سازمان مردم‌نهاد {spec.name_fa}",
                name_en=f"{spec.name_en} Civic NGO",
                donations_usd=round(rng.uniform(15_000.0, 260_000.0), 2),
                grants_usd=round(rng.uniform(20_000.0, 210_000.0), 2),
                volunteers=rng.randint(35, 510),
                beneficiaries=rng.randint(180, 3200),
                transparency_score=round(rng.uniform(78.0, 97.0), 1),
                impact_score=round(rng.uniform(74.0, 95.0), 1),
            )
            self._region_orgs[rid] = [charity_id, ngo_id]
            self._region_campaigns[rid] = []

    def get_org(self, org_id: str) -> Optional[CharityNGO]:
        return self._orgs.get(org_id)

    def get_region_orgs(
        self,
        region_id: str,
        *,
        org_type: Optional[str] = None,
    ) -> List[CharityNGO]:
        orgs = [self._orgs[oid] for oid in self._region_orgs.get(region_id, ())]
        if org_type is not None:
            orgs = [o for o in orgs if o.org_type == org_type]
        return orgs

    def record_donation(
        self,
        org_id: str,
        amount_usd: float,
        *,
        tick: int = 0,
    ) -> CharityNGO:
        org = self._orgs[org_id]
        amount = max(0.0, float(amount_usd))
        org.donations_usd = round(org.donations_usd + amount, 2)
        org.beneficiaries += int(amount // 250)
        self._dirty_orgs.add(org_id)
        self._a11y.emit(
            message_fa=f"کمک مالی به مبلغ {amount:,.2f} دلار به {org.name_fa} ثبت شد.",
            message_en=f"Donation of {amount:,.2f} USD recorded for {org.name_en}.",
            aria_live="polite",
            sound_key="civic.donation.received",
            category="charities_ngos",
            region_id=org.region_id,
            tick=tick,
        )
        return org

    def launch_volunteer_drive(
        self,
        org_id: str,
        new_volunteers: int,
        *,
        tick: int = 0,
    ) -> CharityNGO:
        org = self._orgs[org_id]
        added = max(0, int(new_volunteers))
        org.volunteers += added
        org.impact_score = round(min(100.0, org.impact_score + 0.5), 1)
        self._dirty_orgs.add(org_id)
        self._a11y.emit(
            message_fa=f"پویش داوطلبی {org.name_fa} با جذب {added} داوطلب جدید اجرا شد.",
            message_en=f"Volunteer drive at {org.name_en} recruited {added} new volunteers.",
            aria_live="polite",
            sound_key="civic.volunteer.drive",
            category="charities_ngos",
            region_id=org.region_id,
            tick=tick,
        )
        return org

    def launch_crisis_campaign(
        self,
        region_id: str,
        crisis_type: str,
        *,
        target_usd: float = 100_000.0,
        duration_ticks: int = 3,
        org_type: str = "charity",
        tick: int = 0,
    ) -> CrisisCampaign:
        spec = self._registry.require(region_id)
        candidates = self.get_region_orgs(region_id, org_type=org_type) or self.get_region_orgs(region_id)
        org = candidates[0]
        self._campaign_seq += 1
        camp_id = f"camp_{self._campaign_seq:05d}"
        volunteers = max(25, org.volunteers // 3)
        camp = CrisisCampaign(
            campaign_id=camp_id,
            region_id=region_id,
            org_id=org.org_id,
            org_type=org.org_type,
            crisis_type=crisis_type,
            target_usd=round(float(target_usd), 2),
            raised_usd=round(float(target_usd) * 0.25, 2),
            volunteers_mobilized=volunteers,
            beneficiaries_reached=volunteers * 6,
            status="active",
            started_tick=tick,
            remaining_ticks=max(1, duration_ticks),
        )
        self._campaigns[camp_id] = camp
        self._region_campaigns.setdefault(region_id, []).append(camp_id)
        org.beneficiaries += camp.beneficiaries_reached
        self._dirty_orgs.add(org.org_id)

        self._a11y.emit(
            message_fa=(
                f"پویش بحران {crisis_type} توسط {org.name_fa} در {spec.name_fa} "
                f"با هدف {camp.target_usd:,.0f} دلار آغاز شد."
            ),
            message_en=(
                f"Crisis campaign for {crisis_type} launched by {org.name_en} in "
                f"{spec.name_en} targeting {camp.target_usd:,.0f} USD."
            ),
            aria_live="assertive",
            sound_key="civic.crisis.campaign",
            category="charities_ngos",
            region_id=region_id,
            tick=tick,
        )
        return camp

    def get_active_campaigns(self, region_id: Optional[str] = None) -> List[CrisisCampaign]:
        if region_id is not None:
            ids = self._region_campaigns.get(region_id, ())
            return [self._campaigns[i] for i in ids if self._campaigns[i].status == "active"]
        return [c for c in self._campaigns.values() if c.status == "active"]

    def tick(
        self,
        *,
        weather_by_region: Optional[Dict[str, Dict[str, object]]] = None,
        power_by_region: Optional[Dict[str, Dict[str, object]]] = None,
        tick: int = 0,
    ) -> int:
        started = 0
        for camp in self._campaigns.values():
            if camp.status != "active":
                continue
            camp.remaining_ticks -= 1
            camp.raised_usd = round(min(camp.target_usd, camp.raised_usd + camp.target_usd * 0.25), 2)
            if camp.remaining_ticks <= 0:
                camp.status = "completed"

        if weather_by_region:
            for rid, w in weather_by_region.items():
                if rid in self._region_orgs and bool(w.get("severe", False)):
                    if not self.get_active_campaigns(rid):
                        self.launch_crisis_campaign(
                            rid, str(w.get("condition", "storm")), tick=tick
                        )
                        started += 1

        if power_by_region:
            for rid, p in power_by_region.items():
                if rid in self._region_orgs and bool(p.get("outage", False)):
                    if not self.get_active_campaigns(rid):
                        self.launch_crisis_campaign(rid, "grid_outage", tick=tick)
                        started += 1
        return started

    def get_region_overview(self, region_id: str) -> Dict[str, object]:
        orgs = self.get_region_orgs(region_id)
        return {
            "charities_count": sum(1 for o in orgs if o.org_type == "charity"),
            "ngos_count": sum(1 for o in orgs if o.org_type == "ngo"),
            "total_donations_usd": round(sum(o.donations_usd for o in orgs), 2),
            "total_beneficiaries": sum(o.beneficiaries for o in orgs),
            "active_campaigns": len(self.get_active_campaigns(region_id)),
            "organizations": [asdict(o) for o in orgs],
        }

    def get_summary(self) -> Dict[str, object]:
        charities = 0
        ngos = 0
        donations = 0.0
        grants = 0.0
        volunteers = 0
        beneficiaries = 0
        trans_sum = 0.0
        for o in self._orgs.values():
            if o.org_type == "charity":
                charities += 1
            else:
                ngos += 1
            donations += o.donations_usd
            grants += o.grants_usd
            volunteers += o.volunteers
            beneficiaries += o.beneficiaries
            trans_sum += o.transparency_score
        n = len(self._orgs)
        return {
            "total_organizations": n,
            "charities_count": charities,
            "ngos_count": ngos,
            "total_donations_usd": round(donations, 2),
            "total_grants_usd": round(grants, 2),
            "total_volunteers": volunteers,
            "total_beneficiaries": beneficiaries,
            "avg_transparency_score": round(trans_sum / n, 1) if n else 0.0,
            "active_campaigns": sum(1 for c in self._campaigns.values() if c.status == "active"),
        }

    def export_delta(self) -> Dict[str, object]:
        return {
            "orgs": {
                oid: {
                    "donations_usd": self._orgs[oid].donations_usd,
                    "grants_usd": self._orgs[oid].grants_usd,
                    "volunteers": self._orgs[oid].volunteers,
                    "beneficiaries": self._orgs[oid].beneficiaries,
                    "impact_score": self._orgs[oid].impact_score,
                }
                for oid in sorted(self._dirty_orgs)
                if oid in self._orgs
            },
            "campaigns": [asdict(c) for c in self._campaigns.values()],
            "campaign_seq": self._campaign_seq,
        }

    def apply_delta(self, delta: Dict[str, object]) -> None:
        for oid, patch in dict(delta.get("orgs", {})).items():
            org = self._orgs.get(oid)
            if org is None:
                continue
            for key, value in patch.items():
                if hasattr(org, key):
                    setattr(org, key, value)
            self._dirty_orgs.add(oid)

        self._campaigns.clear()
        for rid in self._region_campaigns:
            self._region_campaigns[rid].clear()
        for raw in delta.get("campaigns", []):
            camp = CrisisCampaign(**raw)
            self._campaigns[camp.campaign_id] = camp
            self._region_campaigns.setdefault(camp.region_id, []).append(camp.campaign_id)
        self._campaign_seq = int(delta.get("campaign_seq", len(self._campaigns)))
