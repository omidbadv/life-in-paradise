"""Section D: Sports Clubs, Branches, Staff/Coach Hiring, and Membership Lifecycle."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .adapters import SportsAdapters
from .models import (
    ClubType,
    MembershipCycle,
    MembershipStatus,
    StaffMember,
    money,
    parse_decimal,
)


@dataclass
class ClubBranch:
    branch_id: str
    name: str
    city: str
    district: str
    venue_ids: List[str] = field(default_factory=list)
    daily_schedule: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "branch_id": self.branch_id,
            "name": self.name,
            "city": self.city,
            "district": self.district,
            "venue_ids": list(self.venue_ids),
            "daily_schedule": list(self.daily_schedule),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ClubBranch":
        return cls(
            branch_id=data["branch_id"],
            name=data["name"],
            city=data["city"],
            district=data["district"],
            venue_ids=list(data.get("venue_ids", [])),
            daily_schedule=list(data.get("daily_schedule", [])),
        )


@dataclass
class ClubMembership:
    membership_id: str
    club_id: str
    branch_id: Optional[str]
    member_id: str
    member_name: str
    cycle: MembershipCycle
    tuition_paid: Decimal
    start_date: str
    status: MembershipStatus = MembershipStatus.ACTIVE
    renewal_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "membership_id": self.membership_id,
            "club_id": self.club_id,
            "branch_id": self.branch_id,
            "member_id": self.member_id,
            "member_name": self.member_name,
            "cycle": self.cycle.value,
            "tuition_paid": str(money(self.tuition_paid)),
            "start_date": self.start_date,
            "status": self.status.value,
            "renewal_count": self.renewal_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ClubMembership":
        return cls(
            membership_id=data["membership_id"],
            club_id=data["club_id"],
            branch_id=data.get("branch_id"),
            member_id=data["member_id"],
            member_name=data["member_name"],
            cycle=MembershipCycle(data["cycle"]),
            tuition_paid=parse_decimal(data["tuition_paid"]),
            start_date=data["start_date"],
            status=MembershipStatus(data.get("status", MembershipStatus.ACTIVE.value)),
            renewal_count=int(data.get("renewal_count", 0)),
        )


@dataclass
class SportsClub:
    """Represents a fictional independent, private, public, professional, or local club."""

    club_id: str
    name: str
    club_type: ClubType
    sport_focus: str
    monthly_tuition: Decimal = field(default_factory=lambda: money("40.00"))
    annual_tuition: Decimal = field(default_factory=lambda: money("400.00"))
    branches: List[ClubBranch] = field(default_factory=list)
    manager: Optional[StaffMember] = None
    coaches: List[StaffMember] = field(default_factory=list)
    staff: List[StaffMember] = field(default_factory=list)
    facilities: List[str] = field(default_factory=list)
    daily_schedule: List[str] = field(default_factory=list)
    memberships: Dict[str, ClubMembership] = field(default_factory=dict)
    total_revenue: Decimal = field(default_factory=lambda: money("0.00"))

    def add_branch(self, branch: ClubBranch) -> None:
        self.branches.append(branch)

    def assign_manager(self, manager: StaffMember, adapters: Optional[SportsAdapters] = None) -> None:
        manager.assigned_unit_id = self.club_id
        self.manager = manager
        if adapters is not None:
            adapters.jobs.register_position(manager.staff_id, self.club_id, "club_manager", manager.salary)

    def hire_coach(self, coach: StaffMember, adapters: Optional[SportsAdapters] = None) -> None:
        coach.assigned_unit_id = self.club_id
        self.coaches.append(coach)
        if adapters is not None:
            adapters.jobs.register_position(coach.staff_id, self.club_id, "coach", coach.salary)

    def hire_staff(self, member: StaffMember, adapters: Optional[SportsAdapters] = None) -> None:
        member.assigned_unit_id = self.club_id
        self.staff.append(member)
        if adapters is not None:
            adapters.jobs.register_position(member.staff_id, self.club_id, member.role, member.salary)

    def _tuition_for_cycle(self, cycle: MembershipCycle) -> Decimal:
        return money(self.annual_tuition if cycle == MembershipCycle.ANNUAL else self.monthly_tuition)

    def signup_member(
        self,
        membership_id: str,
        member_id: str,
        member_name: str,
        cycle: MembershipCycle,
        start_date: str,
        branch_id: Optional[str] = None,
        adapters: Optional[SportsAdapters] = None,
    ) -> ClubMembership:
        fee = self._tuition_for_cycle(cycle)
        if adapters is not None:
            receipt = adapters.economy.charge(member_id, fee, f"Club signup {self.club_id} ({cycle.value})")
            if not receipt.success:
                raise RuntimeError(f"Payment failed for membership signup: {receipt.message}")
            adapters.economy.credit(self.club_id, fee, f"Membership tuition from {member_id}")
        membership = ClubMembership(
            membership_id=membership_id,
            club_id=self.club_id,
            branch_id=branch_id,
            member_id=member_id,
            member_name=member_name,
            cycle=cycle,
            tuition_paid=fee,
            start_date=start_date,
            status=MembershipStatus.ACTIVE,
        )
        self.memberships[membership_id] = membership
        self.total_revenue = money(self.total_revenue + fee)
        if adapters is not None:
            adapters.qa.emit_event(
                "club_membership_signup",
                {"club_id": self.club_id, "member_id": member_id, "cycle": cycle.value, "fee": str(fee)},
            )
        return membership

    def renew_membership(
        self,
        membership_id: str,
        new_cycle: Optional[MembershipCycle] = None,
        adapters: Optional[SportsAdapters] = None,
    ) -> ClubMembership:
        membership = self.memberships[membership_id]
        cycle = new_cycle or membership.cycle
        fee = self._tuition_for_cycle(cycle)
        if adapters is not None:
            receipt = adapters.economy.charge(
                membership.member_id, fee, f"Club renewal {self.club_id} ({cycle.value})"
            )
            if not receipt.success:
                raise RuntimeError(f"Payment failed for renewal: {receipt.message}")
            adapters.economy.credit(self.club_id, fee, f"Renewal tuition from {membership.member_id}")
        membership.cycle = cycle
        membership.status = MembershipStatus.ACTIVE
        membership.renewal_count += 1
        membership.tuition_paid = money(membership.tuition_paid + fee)
        self.total_revenue = money(self.total_revenue + fee)
        return membership

    def cancel_membership(
        self,
        membership_id: str,
        adapters: Optional[SportsAdapters] = None,
    ) -> ClubMembership:
        membership = self.memberships[membership_id]
        membership.status = MembershipStatus.CANCELLED
        if adapters is not None:
            adapters.qa.emit_event(
                "club_membership_cancelled",
                {"club_id": self.club_id, "membership_id": membership_id},
            )
        return membership

    def active_member_count(self) -> int:
        return sum(1 for m in self.memberships.values() if m.status == MembershipStatus.ACTIVE)

    def total_payroll(self) -> Decimal:
        total = self.manager.salary if self.manager else Decimal("0.00")
        for member in self.coaches:
            total += member.salary
        for member in self.staff:
            total += member.salary
        return money(total)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "club_id": self.club_id,
            "name": self.name,
            "club_type": self.club_type.value,
            "sport_focus": self.sport_focus,
            "monthly_tuition": str(money(self.monthly_tuition)),
            "annual_tuition": str(money(self.annual_tuition)),
            "branches": [b.to_dict() for b in self.branches],
            "manager": self.manager.to_dict() if self.manager else None,
            "coaches": [c.to_dict() for c in self.coaches],
            "staff": [s.to_dict() for s in self.staff],
            "facilities": list(self.facilities),
            "daily_schedule": list(self.daily_schedule),
            "memberships": {k: v.to_dict() for k, v in self.memberships.items()},
            "total_revenue": str(money(self.total_revenue)),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SportsClub":
        return cls(
            club_id=data["club_id"],
            name=data["name"],
            club_type=ClubType(data["club_type"]),
            sport_focus=data["sport_focus"],
            monthly_tuition=parse_decimal(data["monthly_tuition"]),
            annual_tuition=parse_decimal(data["annual_tuition"]),
            branches=[ClubBranch.from_dict(b) for b in data.get("branches", [])],
            manager=StaffMember.from_dict(data["manager"]) if data.get("manager") else None,
            coaches=[StaffMember.from_dict(c) for c in data.get("coaches", [])],
            staff=[StaffMember.from_dict(s) for s in data.get("staff", [])],
            facilities=list(data.get("facilities", [])),
            daily_schedule=list(data.get("daily_schedule", [])),
            memberships={k: ClubMembership.from_dict(v) for k, v in data.get("memberships", {}).items()},
            total_revenue=parse_decimal(data.get("total_revenue", "0.00")),
        )


class ClubRegistry:
    """Registry managing all fictional sports clubs."""

    def __init__(self, adapters: Optional[SportsAdapters] = None) -> None:
        self.adapters = adapters or SportsAdapters.default()
        self.clubs: Dict[str, SportsClub] = {}

    def register_club(self, club: SportsClub) -> None:
        self.clubs[club.club_id] = club
        self.adapters.qa.emit_event(
            "club_registered",
            {"club_id": club.club_id, "club_type": club.club_type.value},
        )

    def get(self, club_id: str) -> Optional[SportsClub]:
        return self.clubs.get(club_id)

    def list_all(self) -> List[SportsClub]:
        return list(self.clubs.values())

    def list_by_type(self, club_type: ClubType) -> List[SportsClub]:
        return [c for c in self.clubs.values() if c.club_type == club_type]

    def total_club_revenue(self) -> Decimal:
        return money(sum((c.total_revenue for c in self.clubs.values()), Decimal("0.00")))

    def to_dict(self) -> Dict[str, Any]:
        return {"clubs": {k: v.to_dict() for k, v in self.clubs.items()}}

    @classmethod
    def from_dict(cls, data: Dict[str, Any], adapters: Optional[SportsAdapters] = None) -> "ClubRegistry":
        reg = cls(adapters=adapters)
        for k, v in data.get("clubs", {}).items():
            reg.clubs[k] = SportsClub.from_dict(v)
        return reg
