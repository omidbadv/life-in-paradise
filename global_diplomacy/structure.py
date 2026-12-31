"""Section A: Diplomatic Structure — Ministry of Foreign Affairs, officials, offices, records, schedules, and activity reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from .common import LocalizedText, SCHEMA_VERSION, utc_now_iso

DIPLOMATIC_RANKS = (
    "minister",
    "deputy_minister",
    "ambassador",
    "diplomat",
    "economic_attache",
    "cultural_attache",
    "embassy_staff",
    "official_representative",
)


@dataclass
class DiplomaticOfficial:
    """Official serving within a Ministry of Foreign Affairs, embassy, or delegation."""

    official_id: str
    name: LocalizedText
    country_id: str
    rank: str  # One of DIPLOMATIC_RANKS
    title: LocalizedText
    languages: dict[str, int] = field(default_factory=dict)
    assigned_mission_id: str | None = None
    is_blind: bool = False  # Sighted by default

    def __post_init__(self) -> None:
        if self.rank not in DIPLOMATIC_RANKS:
            raise ValueError(f"Invalid diplomatic rank: {self.rank}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "official_id": self.official_id,
            "name": self.name.to_dict(),
            "country_id": self.country_id,
            "rank": self.rank,
            "title": self.title.to_dict(),
            "languages": dict(sorted(self.languages.items())),
            "assigned_mission_id": self.assigned_mission_id,
            "is_blind": bool(self.is_blind),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DiplomaticOfficial":
        return cls(
            official_id=str(data["official_id"]),
            name=LocalizedText.from_dict(data["name"]),
            country_id=str(data["country_id"]),
            rank=str(data["rank"]),
            title=LocalizedText.from_dict(data["title"]),
            languages={str(k): int(v) for k, v in data.get("languages", {}).items()},
            assigned_mission_id=data.get("assigned_mission_id"),
            is_blind=bool(data.get("is_blind", False)),
        )


@dataclass
class ForeignRelationsOffice:
    """A foreign relations desk/office within the Ministry of Foreign Affairs."""

    office_id: str
    name: LocalizedText
    focus_region: str
    head_official_id: str | None = None
    staff_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "office_id": self.office_id,
            "name": self.name.to_dict(),
            "focus_region": self.focus_region,
            "head_official_id": self.head_official_id,
            "staff_ids": list(self.staff_ids),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ForeignRelationsOffice":
        return cls(
            office_id=str(data["office_id"]),
            name=LocalizedText.from_dict(data["name"]),
            focus_region=str(data.get("focus_region", "global")),
            head_official_id=data.get("head_official_id"),
            staff_ids=[str(x) for x in data.get("staff_ids", [])],
        )


@dataclass
class DiplomaticRecord:
    """Archived official diplomatic cable, note verbale, or dossier entry."""

    record_id: str
    country_id: str
    category: str  # cable, note_verbale, briefing, credential, report
    title: LocalizedText
    summary: LocalizedText
    created_at: str = field(default_factory=utc_now_iso)
    related_country_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "record_id": self.record_id,
            "country_id": self.country_id,
            "category": self.category,
            "title": self.title.to_dict(),
            "summary": self.summary.to_dict(),
            "created_at": self.created_at,
            "related_country_id": self.related_country_id,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DiplomaticRecord":
        return cls(
            record_id=str(data["record_id"]),
            country_id=str(data["country_id"]),
            category=str(data["category"]),
            title=LocalizedText.from_dict(data["title"]),
            summary=LocalizedText.from_dict(data["summary"]),
            created_at=str(data.get("created_at", utc_now_iso())),
            related_country_id=data.get("related_country_id"),
        )


@dataclass
class MissionScheduleItem:
    """Scheduled foreign mission, visit, or diplomatic engagement."""

    schedule_id: str
    country_id: str
    host_country_id: str
    purpose: LocalizedText
    scheduled_date: str
    lead_official_id: str
    status: str = "planned"  # planned, active, completed, cancelled

    def to_dict(self) -> dict[str, Any]:
        return {
            "schedule_id": self.schedule_id,
            "country_id": self.country_id,
            "host_country_id": self.host_country_id,
            "purpose": self.purpose.to_dict(),
            "scheduled_date": self.scheduled_date,
            "lead_official_id": self.lead_official_id,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MissionScheduleItem":
        return cls(
            schedule_id=str(data["schedule_id"]),
            country_id=str(data["country_id"]),
            host_country_id=str(data["host_country_id"]),
            purpose=LocalizedText.from_dict(data["purpose"]),
            scheduled_date=str(data["scheduled_date"]),
            lead_official_id=str(data["lead_official_id"]),
            status=str(data.get("status", "planned")),
        )


@dataclass
class EmbassyActivityReport:
    """Periodic activity report submitted by an embassy or diplomatic mission."""

    report_id: str
    mission_id: str
    country_id: str
    period: str
    summary: LocalizedText
    meetings_held: int = 0
    citizen_cases_handled: int = 0
    author_id: str | None = None
    submitted_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_id": self.report_id,
            "mission_id": self.mission_id,
            "country_id": self.country_id,
            "period": self.period,
            "summary": self.summary.to_dict(),
            "meetings_held": int(self.meetings_held),
            "citizen_cases_handled": int(self.citizen_cases_handled),
            "author_id": self.author_id,
            "submitted_at": self.submitted_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EmbassyActivityReport":
        return cls(
            report_id=str(data["report_id"]),
            mission_id=str(data["mission_id"]),
            country_id=str(data["country_id"]),
            period=str(data["period"]),
            summary=LocalizedText.from_dict(data["summary"]),
            meetings_held=int(data.get("meetings_held", 0)),
            citizen_cases_handled=int(data.get("citizen_cases_handled", 0)),
            author_id=data.get("author_id"),
            submitted_at=str(data.get("submitted_at", utc_now_iso())),
        )


@dataclass
class MinistryOfForeignAffairs:
    """Foreign relations organization & MFA for a single sovereign country."""

    country_id: str
    name: LocalizedText
    minister_id: str | None = None
    deputy_ids: list[str] = field(default_factory=list)
    officials: dict[str, DiplomaticOfficial] = field(default_factory=dict)
    offices: dict[str, ForeignRelationsOffice] = field(default_factory=dict)
    records: list[DiplomaticRecord] = field(default_factory=list)
    schedules: list[MissionScheduleItem] = field(default_factory=list)
    activity_reports: list[EmbassyActivityReport] = field(default_factory=list)

    def add_official(self, official: DiplomaticOfficial) -> None:
        self.officials[official.official_id] = official
        if official.rank == "minister":
            self.minister_id = official.official_id
        elif official.rank == "deputy_minister" and official.official_id not in self.deputy_ids:
            self.deputy_ids.append(official.official_id)

    def officials_by_rank(self, rank: str) -> list[DiplomaticOfficial]:
        return [o for o in self.officials.values() if o.rank == rank]

    def add_office(self, office: ForeignRelationsOffice) -> None:
        self.offices[office.office_id] = office

    def log_record(self, record: DiplomaticRecord) -> None:
        self.records.append(record)

    def schedule_mission(self, item: MissionScheduleItem) -> None:
        self.schedules.append(item)

    def submit_activity_report(self, report: EmbassyActivityReport) -> None:
        self.activity_reports.append(report)

    def summary_snapshot(self) -> dict[str, Any]:
        rank_counts = {r: len(self.officials_by_rank(r)) for r in DIPLOMATIC_RANKS}
        return {
            "country_id": self.country_id,
            "total_officials": len(self.officials),
            "rank_counts": rank_counts,
            "offices": len(self.offices),
            "records": len(self.records),
            "schedules": len(self.schedules),
            "activity_reports": len(self.activity_reports),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "country_id": self.country_id,
            "name": self.name.to_dict(),
            "minister_id": self.minister_id,
            "deputy_ids": list(self.deputy_ids),
            "officials": {oid: o.to_dict() for oid, o in sorted(self.officials.items())},
            "offices": {oid: off.to_dict() for oid, off in sorted(self.offices.items())},
            "records": [r.to_dict() for r in self.records],
            "schedules": [s.to_dict() for s in self.schedules],
            "activity_reports": [ar.to_dict() for ar in self.activity_reports],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MinistryOfForeignAffairs":
        mfa = cls(
            country_id=str(data["country_id"]),
            name=LocalizedText.from_dict(data["name"]),
            minister_id=data.get("minister_id"),
            deputy_ids=[str(x) for x in data.get("deputy_ids", [])],
        )
        for odata in data.get("officials", {}).values():
            off = DiplomaticOfficial.from_dict(odata)
            mfa.officials[off.official_id] = off
        for fdata in data.get("offices", {}).values():
            office = ForeignRelationsOffice.from_dict(fdata)
            mfa.offices[office.office_id] = office
        mfa.records = [DiplomaticRecord.from_dict(r) for r in data.get("records", [])]
        mfa.schedules = [MissionScheduleItem.from_dict(s) for s in data.get("schedules", [])]
        mfa.activity_reports = [EmbassyActivityReport.from_dict(ar) for ar in data.get("activity_reports", [])]
        return mfa


class DiplomaticStructureRegistry:
    """Registry managing Ministries of Foreign Affairs across all sovereign countries."""

    def __init__(self) -> None:
        self.ministries: dict[str, MinistryOfForeignAffairs] = {}

    def register_ministry(self, ministry: MinistryOfForeignAffairs) -> None:
        self.ministries[ministry.country_id] = ministry

    def get_ministry(self, country_id: str) -> MinistryOfForeignAffairs:
        if country_id not in self.ministries:
            raise KeyError(f"No MFA registered for country_id={country_id}")
        return self.ministries[country_id]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "ministries": {cid: m.to_dict() for cid, m in sorted(self.ministries.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DiplomaticStructureRegistry":
        reg = cls()
        for mdata in data.get("ministries", {}).values():
            reg.register_ministry(MinistryOfForeignAffairs.from_dict(mdata))
        return reg
