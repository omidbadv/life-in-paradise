"""Section B: Embassies & Consulates — abroad missions, services, consular requests, archive, dispatches, and performance reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from .common import LocalizedText, SCHEMA_VERSION, utc_now_iso

MISSION_TYPES = ("embassy", "consulate")
REQUEST_STATUSES = ("pending", "in_review", "approved", "rejected", "archived")


@dataclass
class ConsularRequest:
    """Fictional consular service request lodged by a citizen or organization."""

    request_id: str
    mission_id: str
    applicant_name: LocalizedText
    service_type: str  # passport_renewal, visa_inquiry, document_legalization, citizen_assistance, trade_cert
    details: LocalizedText
    status: str = "pending"
    resolution_note: LocalizedText | None = None
    created_at: str = field(default_factory=utc_now_iso)
    resolved_at: str | None = None

    def resolve(self, status: str, note: LocalizedText) -> None:
        if status not in ("approved", "rejected", "archived"):
            raise ValueError(f"Invalid resolution status: {status}")
        self.status = status
        self.resolution_note = note
        self.resolved_at = utc_now_iso()

    def to_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "mission_id": self.mission_id,
            "applicant_name": self.applicant_name.to_dict(),
            "service_type": self.service_type,
            "details": self.details.to_dict(),
            "status": self.status,
            "resolution_note": self.resolution_note.to_dict() if self.resolution_note else None,
            "created_at": self.created_at,
            "resolved_at": self.resolved_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ConsularRequest":
        note_raw = data.get("resolution_note")
        return cls(
            request_id=str(data["request_id"]),
            mission_id=str(data["mission_id"]),
            applicant_name=LocalizedText.from_dict(data["applicant_name"]),
            service_type=str(data["service_type"]),
            details=LocalizedText.from_dict(data["details"]),
            status=str(data.get("status", "pending")),
            resolution_note=LocalizedText.from_dict(note_raw) if note_raw else None,
            created_at=str(data.get("created_at", utc_now_iso())),
            resolved_at=data.get("resolved_at"),
        )


@dataclass
class DispatchMessage:
    """Formal dispatch link connecting an embassy/consulate back to its home country MFA."""

    dispatch_id: str
    mission_id: str
    home_country_id: str
    subject: LocalizedText
    body: LocalizedText
    priority: str = "normal"  # normal, urgent
    sent_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "dispatch_id": self.dispatch_id,
            "mission_id": self.mission_id,
            "home_country_id": self.home_country_id,
            "subject": self.subject.to_dict(),
            "body": self.body.to_dict(),
            "priority": self.priority,
            "sent_at": self.sent_at,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DispatchMessage":
        return cls(
            dispatch_id=str(data["dispatch_id"]),
            mission_id=str(data["mission_id"]),
            home_country_id=str(data["home_country_id"]),
            subject=LocalizedText.from_dict(data["subject"]),
            body=LocalizedText.from_dict(data["body"]),
            priority=str(data.get("priority", "normal")),
            sent_at=str(data.get("sent_at", utc_now_iso())),
        )


@dataclass
class MissionMeeting:
    """Diplomatic meeting hosted by or attended at an embassy/consulate."""

    meeting_id: str
    mission_id: str
    topic: LocalizedText
    participants: list[str]
    scheduled_time: str
    outcome_summary: LocalizedText | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "meeting_id": self.meeting_id,
            "mission_id": self.mission_id,
            "topic": self.topic.to_dict(),
            "participants": list(self.participants),
            "scheduled_time": self.scheduled_time,
            "outcome_summary": self.outcome_summary.to_dict() if self.outcome_summary else None,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MissionMeeting":
        out_raw = data.get("outcome_summary")
        return cls(
            meeting_id=str(data["meeting_id"]),
            mission_id=str(data["mission_id"]),
            topic=LocalizedText.from_dict(data["topic"]),
            participants=[str(x) for x in data.get("participants", [])],
            scheduled_time=str(data["scheduled_time"]),
            outcome_summary=LocalizedText.from_dict(out_raw) if out_raw else None,
        )


@dataclass
class MissionPerformanceReport:
    """Computed performance snapshot for an embassy or consulate."""

    mission_id: str
    home_country_id: str
    host_country_id: str
    total_requests: int
    active_requests: int
    archived_requests: int
    meetings_count: int
    dispatches_count: int
    staff_count: int
    cultural_services_count: int
    commercial_services_count: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "mission_id": self.mission_id,
            "home_country_id": self.home_country_id,
            "host_country_id": self.host_country_id,
            "total_requests": self.total_requests,
            "active_requests": self.active_requests,
            "archived_requests": self.archived_requests,
            "meetings_count": self.meetings_count,
            "dispatches_count": self.dispatches_count,
            "staff_count": self.staff_count,
            "cultural_services_count": self.cultural_services_count,
            "commercial_services_count": self.commercial_services_count,
        }


@dataclass
class DiplomaticMission:
    """An embassy or consulate operating in a host country."""

    mission_id: str
    mission_type: str  # embassy | consulate
    name: LocalizedText
    home_country_id: str
    host_country_id: str
    city: LocalizedText
    address: LocalizedText
    operating_hours: str
    head_of_mission_id: str | None = None
    staff_ids: list[str] = field(default_factory=list)
    citizen_services: list[str] = field(default_factory=list)
    cultural_services: list[str] = field(default_factory=list)
    commercial_services: list[str] = field(default_factory=list)
    active_requests: dict[str, ConsularRequest] = field(default_factory=dict)
    request_archive: list[ConsularRequest] = field(default_factory=list)
    meetings: list[MissionMeeting] = field(default_factory=list)
    dispatches: list[DispatchMessage] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.mission_type not in MISSION_TYPES:
            raise ValueError(f"Invalid mission_type: {self.mission_type}")

    def file_request(self, request: ConsularRequest) -> None:
        self.active_requests[request.request_id] = request

    def resolve_and_archive_request(self, request_id: str, status: str, note: LocalizedText) -> ConsularRequest:
        if request_id not in self.active_requests:
            raise KeyError(f"Active request not found: {request_id}")
        req = self.active_requests.pop(request_id)
        req.resolve(status=status, note=note)
        self.request_archive.append(req)
        return req

    def record_meeting(self, meeting: MissionMeeting) -> None:
        self.meetings.append(meeting)

    def send_dispatch(self, dispatch_id: str, subject: LocalizedText, body: LocalizedText, priority: str = "normal") -> DispatchMessage:
        msg = DispatchMessage(
            dispatch_id=dispatch_id,
            mission_id=self.mission_id,
            home_country_id=self.home_country_id,
            subject=subject,
            body=body,
            priority=priority,
        )
        self.dispatches.append(msg)
        return msg

    def performance_report(self) -> MissionPerformanceReport:
        total = len(self.active_requests) + len(self.request_archive)
        return MissionPerformanceReport(
            mission_id=self.mission_id,
            home_country_id=self.home_country_id,
            host_country_id=self.host_country_id,
            total_requests=total,
            active_requests=len(self.active_requests),
            archived_requests=len(self.request_archive),
            meetings_count=len(self.meetings),
            dispatches_count=len(self.dispatches),
            staff_count=len(self.staff_ids),
            cultural_services_count=len(self.cultural_services),
            commercial_services_count=len(self.commercial_services),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "mission_id": self.mission_id,
            "mission_type": self.mission_type,
            "name": self.name.to_dict(),
            "home_country_id": self.home_country_id,
            "host_country_id": self.host_country_id,
            "city": self.city.to_dict(),
            "address": self.address.to_dict(),
            "operating_hours": self.operating_hours,
            "head_of_mission_id": self.head_of_mission_id,
            "staff_ids": list(self.staff_ids),
            "citizen_services": list(self.citizen_services),
            "cultural_services": list(self.cultural_services),
            "commercial_services": list(self.commercial_services),
            "active_requests": {rid: r.to_dict() for rid, r in sorted(self.active_requests.items())},
            "request_archive": [r.to_dict() for r in self.request_archive],
            "meetings": [m.to_dict() for m in self.meetings],
            "dispatches": [d.to_dict() for d in self.dispatches],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "DiplomaticMission":
        mission = cls(
            mission_id=str(data["mission_id"]),
            mission_type=str(data["mission_type"]),
            name=LocalizedText.from_dict(data["name"]),
            home_country_id=str(data["home_country_id"]),
            host_country_id=str(data["host_country_id"]),
            city=LocalizedText.from_dict(data["city"]),
            address=LocalizedText.from_dict(data["address"]),
            operating_hours=str(data["operating_hours"]),
            head_of_mission_id=data.get("head_of_mission_id"),
            staff_ids=[str(x) for x in data.get("staff_ids", [])],
            citizen_services=[str(x) for x in data.get("citizen_services", [])],
            cultural_services=[str(x) for x in data.get("cultural_services", [])],
            commercial_services=[str(x) for x in data.get("commercial_services", [])],
        )
        for rdata in data.get("active_requests", {}).values():
            req = ConsularRequest.from_dict(rdata)
            mission.active_requests[req.request_id] = req
        mission.request_archive = [ConsularRequest.from_dict(r) for r in data.get("request_archive", [])]
        mission.meetings = [MissionMeeting.from_dict(m) for m in data.get("meetings", [])]
        mission.dispatches = [DispatchMessage.from_dict(d) for d in data.get("dispatches", [])]
        return mission


class MissionNetwork:
    """Collection of embassies and consulates worldwide."""

    def __init__(self) -> None:
        self.missions: dict[str, DiplomaticMission] = {}

    def register(self, mission: DiplomaticMission) -> None:
        self.missions[mission.mission_id] = mission

    def get(self, mission_id: str) -> DiplomaticMission:
        if mission_id not in self.missions:
            raise KeyError(f"Unknown mission_id: {mission_id}")
        return self.missions[mission_id]

    def find_embassy(self, home_country_id: str, host_country_id: str) -> DiplomaticMission | None:
        for m in self.missions.values():
            if m.mission_type == "embassy" and m.home_country_id == home_country_id and m.host_country_id == host_country_id:
                return m
        return None

    def for_country(self, home_country_id: str) -> list[DiplomaticMission]:
        return [m for m in self.missions.values() if m.home_country_id == home_country_id]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "missions": {mid: m.to_dict() for mid, m in sorted(self.missions.items())},
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MissionNetwork":
        net = cls()
        for mdata in data.get("missions", {}).values():
            net.register(DiplomaticMission.from_dict(mdata))
        return net
