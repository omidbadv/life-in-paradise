"""Section H: Bilingual Accessibility (fa/en, RTL/LTR, aria-live) & Privacy Guards."""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape
from typing import Any, Dict, List, Mapping, Optional, Sequence

from .models import AccessContext, AccessRole, AuthorizationError, LocalizedText


def language_direction(lang: str) -> str:
    """Return HTML direction attribute for supported languages."""
    return "rtl" if lang == "fa" else "ltr"


@dataclass
class Announcement:
    """Screen-reader-ready live announcement (compatible with NVDA/ARIA live regions)."""

    announcement_id: str
    event_type: str
    text: LocalizedText
    politeness: str = "polite"  # "polite" or "assertive"
    day: int = 1

    def __post_init__(self) -> None:
        if self.politeness not in ("polite", "assertive"):
            raise ValueError("politeness must be 'polite' or 'assertive'")

    def render_text(self, lang: str = "en") -> str:
        direction = language_direction(lang)
        prefix = "[ALERT]" if (self.politeness == "assertive" and lang != "fa") else (
            "[هشدار]" if (self.politeness == "assertive" and lang == "fa") else (
                "[INFO]" if lang != "fa" else "[اطلاع]"
            )
        )
        return f"{prefix} ({lang}/{direction}) {self.text.get(lang)}"

    def render_aria_html(self, lang: str = "en") -> str:
        """Render a semantic HTML snippet with lang, dir, and aria-live attributes."""
        direction = language_direction(lang)
        msg = escape(self.text.get(lang))
        return (
            f'<div lang="{lang}" dir="{direction}" role="status" '
            f'aria-live="{self.politeness}" aria-atomic="true">{msg}</div>'
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "announcement_id": self.announcement_id,
            "event_type": self.event_type,
            "text": self.text.to_dict(),
            "politeness": self.politeness,
            "day": self.day,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Announcement":
        return cls(
            announcement_id=str(data["announcement_id"]),
            event_type=str(data["event_type"]),
            text=LocalizedText.from_dict(data["text"]),
            politeness=str(data.get("politeness", "polite")),
            day=int(data.get("day", 1)),
        )


class AccessibilityBroadcaster:
    """Queues bilingual announcements without forcing any custom TTS engine."""

    def __init__(self, default_lang: str = "en") -> None:
        self.default_lang = "fa" if default_lang == "fa" else "en"
        self.announcements: List[Announcement] = []
        self._counter = 0

    def emit(
        self,
        event_type: str,
        en: str,
        fa: str,
        politeness: str = "polite",
        day: int = 1,
    ) -> Announcement:
        self._counter += 1
        item = Announcement(
            announcement_id=f"ann-{self._counter:04d}",
            event_type=event_type,
            text=LocalizedText(en=en, fa=fa),
            politeness=politeness,
            day=day,
        )
        self.announcements.append(item)
        return item

    def latest(self, count: int = 5) -> List[Announcement]:
        if count <= 0:
            return []
        return self.announcements[-count:]

    def render_all(self, lang: Optional[str] = None) -> List[str]:
        active = lang or self.default_lang
        return [a.render_text(active) for a in self.announcements]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "default_lang": self.default_lang,
            "counter": self._counter,
            "announcements": [a.to_dict() for a in self.announcements],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AccessibilityBroadcaster":
        b = cls(default_lang=str(data.get("default_lang", "en")))
        b._counter = int(data.get("counter", 0))
        b.announcements = [Announcement.from_dict(x) for x in data.get("announcements", [])]
        return b


@dataclass
class AccessAuditEntry:
    """Immutable audit log entry for health/counseling record access checks."""

    actor_id: str
    role: str
    subject_id: str
    record_type: str
    allowed: bool
    reason: str
    day: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "actor_id": self.actor_id,
            "role": self.role,
            "subject_id": self.subject_id,
            "record_type": self.record_type,
            "allowed": self.allowed,
            "reason": self.reason,
            "day": self.day,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "AccessAuditEntry":
        return cls(
            actor_id=str(data["actor_id"]),
            role=str(data["role"]),
            subject_id=str(data["subject_id"]),
            record_type=str(data["record_type"]),
            allowed=bool(data["allowed"]),
            reason=str(data["reason"]),
            day=int(data.get("day", 1)),
        )


class ConfidentialityGuard:
    """Enforces strict confidentiality and least-privilege access for health & counseling records."""

    def __init__(self) -> None:
        self.audit_log: List[AccessAuditEntry] = []

    def check_access(
        self,
        context: AccessContext,
        subject_id: str,
        record_type: str = "health_dossier",
        day: int = 1,
        authorized_guardians: Optional[Sequence[str]] = None,
    ) -> bool:
        """Evaluate access policy and record an audit trail entry."""
        guardians = set(authorized_guardians or ())
        allowed = False
        reason = "denied_unauthorized_role"

        if context.role == AccessRole.SYSTEM:
            allowed = True
            reason = "allowed_system_internal"
        elif context.role == AccessRole.SELF and context.actor_id == subject_id:
            allowed = True
            reason = "allowed_record_owner"
        elif context.role == AccessRole.GUARDIAN and context.actor_id in guardians:
            allowed = True
            reason = "allowed_authorized_guardian"
        elif record_type == "counseling_record":
            # Counseling records have stricter rules: only owner or explicitly consented counselor.
            if context.role == AccessRole.AUTHORIZED_COUNSELOR and context.explicit_consent:
                allowed = True
                reason = "allowed_consented_counselor"
            else:
                allowed = False
                reason = "denied_counseling_confidentiality"
        elif record_type == "insurance_claim_summary":
            if context.role == AccessRole.INSURER_CLAIMS_OFFICER and context.explicit_consent:
                allowed = True
                reason = "allowed_consented_claims_review"
            elif context.role == AccessRole.AUTHORIZED_CARE_TEAM and context.explicit_consent:
                allowed = True
                reason = "allowed_consented_care_team"
        elif record_type == "health_dossier":
            if context.role == AccessRole.AUTHORIZED_CARE_TEAM and context.explicit_consent:
                allowed = True
                reason = "allowed_consented_care_team"
        elif record_type == "aggregate_public_health":
            if context.role == AccessRole.PUBLIC_HEALTH_ANALYST:
                allowed = True
                reason = "allowed_anonymized_aggregate"

        self.audit_log.append(
            AccessAuditEntry(
                actor_id=context.actor_id,
                role=context.role.value,
                subject_id=subject_id,
                record_type=record_type,
                allowed=allowed,
                reason=reason,
                day=day,
            )
        )
        return allowed

    def require_access(
        self,
        context: AccessContext,
        subject_id: str,
        record_type: str = "health_dossier",
        day: int = 1,
        authorized_guardians: Optional[Sequence[str]] = None,
    ) -> None:
        if not self.check_access(
            context=context,
            subject_id=subject_id,
            record_type=record_type,
            day=day,
            authorized_guardians=authorized_guardians,
        ):
            raise AuthorizationError(
                f"Access denied for actor '{context.actor_id}' ({context.role.value}) "
                f"to {record_type} of '{subject_id}'."
            )

    def to_dict(self) -> Dict[str, Any]:
        return {"audit_log": [e.to_dict() for e in self.audit_log]}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ConfidentialityGuard":
        g = cls()
        g.audit_log = [AccessAuditEntry.from_dict(x) for x in data.get("audit_log", [])]
        return g
