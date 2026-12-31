"""Chapter 10, Section 32: In-World Social Network Engine.

Supports user accounts, character profiles, posts, comments, reactions, followers,
business pages, public notices, social events, interest groups, private DMs,
notifications, digital reputation, online-to-offline relationship impact,
anti-spam / anti-duplication guards, bilingual fa/en output with RTL/LTR and
aria-live metadata, and schema_version=1 delta JSON save/load.
"""

from __future__ import annotations

import copy
import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from .i18n import (
    DEFAULT_LOCALE,
    SCHEMA_VERSION,
    apply_delta,
    compute_delta,
    dumps_json,
    loads_json,
    normalize_aria_live,
    normalize_locale,
    parse_iso_timestamp,
    pick_text,
    text_direction,
    unwrap_envelope,
    utc_now_iso,
    wrap_envelope,
)

MODULE_NAME = "social_network"
ALLOWED_REACTIONS = ("like", "love", "celebrate", "support", "laugh", "dislike")
REACTION_REPUTATION_DELTA = {
    "like": 1.0,
    "love": 2.0,
    "celebrate": 1.5,
    "support": 1.5,
    "laugh": 1.0,
    "dislike": -2.0,
}
REACTION_OFFLINE_IMPACT = {
    "like": 0.5,
    "love": 1.5,
    "celebrate": 1.0,
    "support": 1.2,
    "laugh": 0.6,
    "dislike": -1.5,
}
MIN_REPUTATION = -100.0
MAX_REPUTATION = 100.0
MIN_RELATIONSHIP = -100.0
MAX_RELATIONSHIP = 100.0


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _content_hash(author_id: str, kind: str, content: str, target_id: str = "") -> str:
    raw = f"{author_id}|{kind}|{target_id}|{_normalize_text(content)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _reputation_tier(score: float, locale: str) -> str:
    if score >= 60:
        return pick_text(locale, "Beloved Pillar", "ستون محبوب جامعه")
    if score >= 25:
        return pick_text(locale, "Trusted Neighbor", "همسایه مورد اعتماد")
    if score >= -10:
        return pick_text(locale, "Ordinary Citizen", "شهروند عادی")
    if score >= -45:
        return pick_text(locale, "Controversial", "جنجالی")
    return pick_text(locale, "Outcast", "طردشده")


@dataclass
class AntiSpamConfig:
    """Anti-spam and anti-duplication guard thresholds."""

    duplicate_window_seconds: int = 300
    rate_window_seconds: int = 60
    max_actions_per_window: int = 5
    min_post_interval_seconds: int = 2
    max_content_length: int = 1000
    penalty_on_spam: float = -3.0


class SpamGuardError(ValueError):
    """Raised when an action violates anti-spam or anti-duplication rules."""

    def __init__(self, code: str, message_en: str, message_fa: str, aria_live: str = "assertive") -> None:
        super().__init__(message_en)
        self.code = code
        self.message_en = message_en
        self.message_fa = message_fa
        self.aria_live = normalize_aria_live(aria_live)

    def render(self, locale: str = DEFAULT_LOCALE) -> Dict[str, Any]:
        loc = normalize_locale(locale)
        return {
            "code": self.code,
            "locale": loc,
            "dir": text_direction(loc),
            "aria_live": self.aria_live,
            "message": pick_text(loc, self.message_en, self.message_fa),
        }


class SocialNetworkEngine:
    """Stateful in-world social network engine with delta JSON persistence."""

    def __init__(
        self,
        *,
        spam_config: Optional[AntiSpamConfig] = None,
        locale: str = DEFAULT_LOCALE,
    ) -> None:
        self.locale = normalize_locale(locale)
        self.spam_config = spam_config or AntiSpamConfig()
        self._revision: int = 1
        self._id_counters: Dict[str, int] = {
            "post": 0,
            "comment": 0,
            "page": 0,
            "notice": 0,
            "event": 0,
            "group": 0,
            "dm": 0,
            "notif": 0,
        }
        self.accounts: Dict[str, Dict[str, Any]] = {}
        self.profiles: Dict[str, Dict[str, Any]] = {}
        self.posts: Dict[str, Dict[str, Any]] = {}
        self.comments: Dict[str, Dict[str, Any]] = {}
        self.reactions: Dict[str, Dict[str, str]] = {}  # target_key -> {actor_id: reaction_type}
        self.followers: Dict[str, List[str]] = {}  # target_id -> [follower_id, ...]
        self.business_pages: Dict[str, Dict[str, Any]] = {}
        self.public_notices: Dict[str, Dict[str, Any]] = {}
        self.social_events: Dict[str, Dict[str, Any]] = {}
        self.interest_groups: Dict[str, Dict[str, Any]] = {}
        self.direct_messages: Dict[str, Dict[str, Any]] = {}
        self.notifications: Dict[str, List[Dict[str, Any]]] = {}  # recipient_id -> [notif, ...]
        self.digital_reputation: Dict[str, float] = {}
        self.offline_relationships: Dict[str, float] = {}  # "a->b" -> score
        self.action_log: Dict[str, List[Dict[str, str]]] = {}  # actor_id -> [{ts, kind, hash}]
        self.blocked_spam_count: int = 0
        self._last_saved_snapshot: Optional[Dict[str, Any]] = None

    def _next_id(self, prefix: str) -> str:
        self._id_counters[prefix] = self._id_counters.get(prefix, 0) + 1
        return f"{prefix}_{self._id_counters[prefix]:04d}"

    def _bump(self) -> None:
        self._revision += 1

    def _ts(self, timestamp: Optional[str]) -> str:
        return utc_now_iso() if timestamp is None else parse_iso_timestamp(timestamp).isoformat()

    def _require_account(self, account_id: str) -> Dict[str, Any]:
        if account_id not in self.accounts:
            raise KeyError(f"Unknown social account: {account_id}")
        return self.accounts[account_id]

    def _notify(
        self,
        recipient_id: str,
        *,
        kind: str,
        en: str,
        fa: str,
        aria_live: str = "polite",
        timestamp: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        notif = {
            "id": self._next_id("notif"),
            "recipient_id": recipient_id,
            "kind": kind,
            "en": en,
            "fa": fa,
            "aria_live": normalize_aria_live(aria_live),
            "read": False,
            "timestamp": self._ts(timestamp),
            "metadata": copy.deepcopy(metadata or {}),
        }
        self.notifications.setdefault(recipient_id, []).append(notif)
        return notif

    def _adjust_reputation(self, account_id: str, delta: float) -> float:
        current = self.digital_reputation.get(account_id, 0.0)
        updated = round(_clamp(current + delta, MIN_REPUTATION, MAX_REPUTATION), 2)
        self.digital_reputation[account_id] = updated
        return updated

    def apply_offline_relationship_impact(self, actor_id: str, target_id: str, delta: float) -> float:
        """Apply an online-to-offline relationship affinity change between two characters."""
        if actor_id == target_id:
            return 0.0
        key = f"{actor_id}->{target_id}"
        rev_key = f"{target_id}->{actor_id}"
        updated = round(_clamp(self.offline_relationships.get(key, 0.0) + delta, MIN_RELATIONSHIP, MAX_RELATIONSHIP), 2)
        self.offline_relationships[key] = updated
        # Symmetric slight echo for natural offline rapport
        rev_updated = round(
            _clamp(self.offline_relationships.get(rev_key, 0.0) + delta * 0.5, MIN_RELATIONSHIP, MAX_RELATIONSHIP),
            2,
        )
        self.offline_relationships[rev_key] = rev_updated
        return updated

    def get_offline_relationship(self, actor_id: str, target_id: str) -> float:
        return self.offline_relationships.get(f"{actor_id}->{target_id}", 0.0)

    def _check_anti_spam(
        self,
        actor_id: str,
        kind: str,
        content: str,
        *,
        target_id: str = "",
        timestamp: Optional[str] = None,
    ) -> str:
        ts_str = self._ts(timestamp)
        now = parse_iso_timestamp(ts_str)
        cleaned = (content or "").strip()
        if not cleaned:
            self.blocked_spam_count += 1
            raise SpamGuardError(
                "EMPTY_CONTENT",
                "Content cannot be empty.",
                "متن نمی‌تواند خالی باشد.",
            )
        if len(cleaned) > self.spam_config.max_content_length:
            self.blocked_spam_count += 1
            raise SpamGuardError(
                "TOO_LONG",
                f"Content exceeds maximum length ({self.spam_config.max_content_length} chars).",
                f"طول متن از حد مجاز ({self.spam_config.max_content_length} کاراکتر) بیشتر است.",
            )

        digest = _content_hash(actor_id, kind, cleaned, target_id)
        history = self.action_log.setdefault(actor_id, [])

        # Prune stale history outside max(duplicate_window, rate_window)
        max_window = max(self.spam_config.duplicate_window_seconds, self.spam_config.rate_window_seconds)
        cutoff = now - timedelta(seconds=max_window)
        history = [entry for entry in history if parse_iso_timestamp(entry["ts"]) >= cutoff]
        self.action_log[actor_id] = history

        # 1. Duplicate check
        dup_cutoff = now - timedelta(seconds=self.spam_config.duplicate_window_seconds)
        for entry in history:
            if entry["hash"] == digest and parse_iso_timestamp(entry["ts"]) >= dup_cutoff:
                self.blocked_spam_count += 1
                self._adjust_reputation(actor_id, self.spam_config.penalty_on_spam)
                raise SpamGuardError(
                    "DUPLICATE_CONTENT",
                    "Duplicate submission blocked by anti-spam guard.",
                    "ارسال تکراری توسط سامانه ضداسپم مسدود شد.",
                )

        # 2. Minimum interval check (posts/DMs/comments)
        if kind in {"post", "dm", "comment"} and history:
            last_same = [e for e in history if e["kind"] == kind]
            if last_same:
                elapsed = (now - parse_iso_timestamp(last_same[-1]["ts"])).total_seconds()
                if elapsed < self.spam_config.min_post_interval_seconds:
                    self.blocked_spam_count += 1
                    raise SpamGuardError(
                        "COOLDOWN_ACTIVE",
                        f"Please wait {self.spam_config.min_post_interval_seconds}s between {kind} actions.",
                        f"لطفاً پیش از ارسال دوباره {self.spam_config.min_post_interval_seconds} ثانیه صبر کنید.",
                    )

        # 3. Rate limit check
        rate_cutoff = now - timedelta(seconds=self.spam_config.rate_window_seconds)
        recent_count = sum(1 for entry in history if parse_iso_timestamp(entry["ts"]) >= rate_cutoff)
        if recent_count >= self.spam_config.max_actions_per_window:
            self.blocked_spam_count += 1
            self._adjust_reputation(actor_id, self.spam_config.penalty_on_spam)
            raise SpamGuardError(
                "RATE_LIMITED",
                "Too many actions in a short window; anti-spam guard engaged.",
                "تعداد فعالیت‌ها در بازه زمانی کوتاه زیاد است؛ محدودیت ضداسپم فعال شد.",
            )

        history.append({"ts": ts_str, "kind": kind, "hash": digest})
        return ts_str

    # --- Accounts & Profiles ---

    def register_account(
        self,
        account_id: str,
        username: str,
        display_name_en: str,
        display_name_fa: str,
        *,
        bio_en: str = "",
        bio_fa: str = "",
        role: str = "citizen",
        verified: bool = False,
        initial_reputation: float = 0.0,
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        if account_id in self.accounts:
            raise ValueError(f"Account already exists: {account_id}")
        handle = username.strip().lstrip("@").lower()
        for existing in self.accounts.values():
            if existing["username"] == handle:
                raise ValueError(f"Username already taken: @{handle}")
        ts = self._ts(timestamp)
        account = {
            "account_id": account_id,
            "username": handle,
            "role": role,
            "verified": bool(verified),
            "active": True,
            "created_at": ts,
        }
        profile = {
            "account_id": account_id,
            "display_name_en": display_name_en,
            "display_name_fa": display_name_fa,
            "bio_en": bio_en,
            "bio_fa": bio_fa,
            "tags": [],
            "updated_at": ts,
        }
        self.accounts[account_id] = account
        self.profiles[account_id] = profile
        self.followers.setdefault(account_id, [])
        self.notifications.setdefault(account_id, [])
        self.digital_reputation[account_id] = round(_clamp(initial_reputation, MIN_REPUTATION, MAX_REPUTATION), 2)
        self._bump()
        return {"account": copy.deepcopy(account), "profile": copy.deepcopy(profile)}

    def update_profile(
        self,
        account_id: str,
        *,
        display_name_en: Optional[str] = None,
        display_name_fa: Optional[str] = None,
        bio_en: Optional[str] = None,
        bio_fa: Optional[str] = None,
        tags: Optional[List[str]] = None,
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        self._require_account(account_id)
        prof = self.profiles[account_id]
        if display_name_en is not None:
            prof["display_name_en"] = display_name_en
        if display_name_fa is not None:
            prof["display_name_fa"] = display_name_fa
        if bio_en is not None:
            prof["bio_en"] = bio_en
        if bio_fa is not None:
            prof["bio_fa"] = bio_fa
        if tags is not None:
            prof["tags"] = sorted(set(t.strip().lower() for t in tags if t.strip()))
        prof["updated_at"] = self._ts(timestamp)
        self._bump()
        return copy.deepcopy(prof)

    def get_reputation_summary(self, account_id: str, locale: Optional[str] = None) -> Dict[str, Any]:
        self._require_account(account_id)
        loc = normalize_locale(locale or self.locale)
        score = self.digital_reputation.get(account_id, 0.0)
        return {
            "account_id": account_id,
            "score": score,
            "tier": _reputation_tier(score, loc),
            "followers_count": len(self.followers.get(account_id, [])),
            "locale": loc,
            "dir": text_direction(loc),
            "aria_live": "polite",
        }

    # --- Posts, Comments, Reactions, Followers ---

    def create_post(
        self,
        author_id: str,
        content_en: str,
        content_fa: str = "",
        *,
        tags: Optional[List[str]] = None,
        business_page_id: Optional[str] = None,
        group_id: Optional[str] = None,
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        self._require_account(author_id)
        if business_page_id and business_page_id not in self.business_pages:
            raise KeyError(f"Unknown business page: {business_page_id}")
        if group_id and group_id not in self.interest_groups:
            raise KeyError(f"Unknown interest group: {group_id}")
        check_text = content_en or content_fa
        ts = self._check_anti_spam(
            author_id,
            "post",
            check_text,
            target_id=business_page_id or group_id or "feed",
            timestamp=timestamp,
        )
        post_id = self._next_id("post")
        post = {
            "post_id": post_id,
            "author_id": author_id,
            "content_en": content_en.strip(),
            "content_fa": (content_fa or content_en).strip(),
            "tags": sorted(set(t.strip().lower() for t in (tags or []) if t.strip())),
            "business_page_id": business_page_id,
            "group_id": group_id,
            "comment_ids": [],
            "created_at": ts,
        }
        self.posts[post_id] = post
        self.reactions[post_id] = {}
        self._adjust_reputation(author_id, 0.5)

        for fid in self.followers.get(author_id, []):
            self._notify(
                fid,
                kind="new_post",
                en=f"{self.profiles[author_id]['display_name_en']} published a new post.",
                fa=f"{self.profiles[author_id]['display_name_fa']} یک پست جدید منتشر کرد.",
                aria_live="polite",
                timestamp=ts,
                metadata={"post_id": post_id, "author_id": author_id},
            )
        self._bump()
        return copy.deepcopy(post)

    def add_comment(
        self,
        post_id: str,
        author_id: str,
        content_en: str,
        content_fa: str = "",
        *,
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        self._require_account(author_id)
        if post_id not in self.posts:
            raise KeyError(f"Unknown post: {post_id}")
        ts = self._check_anti_spam(
            author_id,
            "comment",
            content_en or content_fa,
            target_id=post_id,
            timestamp=timestamp,
        )
        comment_id = self._next_id("comment")
        comment = {
            "comment_id": comment_id,
            "post_id": post_id,
            "author_id": author_id,
            "content_en": content_en.strip(),
            "content_fa": (content_fa or content_en).strip(),
            "created_at": ts,
        }
        self.comments[comment_id] = comment
        self.posts[post_id]["comment_ids"].append(comment_id)

        post_author = self.posts[post_id]["author_id"]
        if post_author != author_id:
            self.apply_offline_relationship_impact(author_id, post_author, 0.8)
            self._notify(
                post_author,
                kind="comment",
                en=f"{self.profiles[author_id]['display_name_en']} commented on your post.",
                fa=f"{self.profiles[author_id]['display_name_fa']} روی پست شما نظر گذاشت.",
                aria_live="polite",
                timestamp=ts,
                metadata={"post_id": post_id, "comment_id": comment_id},
            )
        self._bump()
        return copy.deepcopy(comment)

    def react_to_post(
        self,
        post_id: str,
        actor_id: str,
        reaction: str,
        *,
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        self._require_account(actor_id)
        if post_id not in self.posts:
            raise KeyError(f"Unknown post: {post_id}")
        rx = reaction.strip().lower()
        if rx not in ALLOWED_REACTIONS:
            raise ValueError(f"Unsupported reaction: {reaction!r}. Allowed: {ALLOWED_REACTIONS}")
        ts = self._ts(timestamp)
        bucket = self.reactions.setdefault(post_id, {})
        prev = bucket.get(actor_id)
        if prev == rx:
            return {"post_id": post_id, "actor_id": actor_id, "reaction": rx, "changed": False}
        bucket[actor_id] = rx

        post_author = self.posts[post_id]["author_id"]
        if post_author != actor_id:
            undo_rep = REACTION_REPUTATION_DELTA[prev] if prev else 0.0
            undo_rel = REACTION_OFFLINE_IMPACT[prev] if prev else 0.0
            self._adjust_reputation(post_author, REACTION_REPUTATION_DELTA[rx] - undo_rep)
            self.apply_offline_relationship_impact(actor_id, post_author, REACTION_OFFLINE_IMPACT[rx] - undo_rel)
            self._notify(
                post_author,
                kind="reaction",
                en=f"{self.profiles[actor_id]['display_name_en']} reacted '{rx}' to your post.",
                fa=f"{self.profiles[actor_id]['display_name_fa']} به پست شما واکنش «{rx}» نشان داد.",
                aria_live="polite",
                timestamp=ts,
                metadata={"post_id": post_id, "reaction": rx},
            )
        self._bump()
        return {"post_id": post_id, "actor_id": actor_id, "reaction": rx, "changed": True}

    def follow(self, follower_id: str, target_id: str, *, timestamp: Optional[str] = None) -> bool:
        self._require_account(follower_id)
        if target_id not in self.accounts and target_id not in self.business_pages:
            raise KeyError(f"Unknown follow target: {target_id}")
        if follower_id == target_id:
            raise ValueError("Accounts cannot follow themselves.")
        flist = self.followers.setdefault(target_id, [])
        if follower_id in flist:
            return False
        flist.append(follower_id)
        if target_id in self.accounts:
            self._adjust_reputation(target_id, 1.0)
            self.apply_offline_relationship_impact(follower_id, target_id, 0.5)
            self._notify(
                target_id,
                kind="follow",
                en=f"{self.profiles[follower_id]['display_name_en']} started following you.",
                fa=f"{self.profiles[follower_id]['display_name_fa']} شما را دنبال کرد.",
                aria_live="polite",
                timestamp=timestamp,
                metadata={"follower_id": follower_id},
            )
        self._bump()
        return True

    def unfollow(self, follower_id: str, target_id: str) -> bool:
        flist = self.followers.get(target_id, [])
        if follower_id not in flist:
            return False
        flist.remove(follower_id)
        self._bump()
        return True

    # --- Business Pages, Public Notices, Events, Interest Groups ---

    def create_business_page(
        self,
        owner_id: str,
        name_en: str,
        name_fa: str,
        category: str,
        *,
        description_en: str = "",
        description_fa: str = "",
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        self._require_account(owner_id)
        page_id = self._next_id("page")
        page = {
            "page_id": page_id,
            "owner_id": owner_id,
            "name_en": name_en,
            "name_fa": name_fa,
            "category": category.strip().lower(),
            "description_en": description_en,
            "description_fa": description_fa,
            "verified": False,
            "rating_sum": 0.0,
            "rating_count": 0,
            "created_at": self._ts(timestamp),
        }
        self.business_pages[page_id] = page
        self.followers.setdefault(page_id, [])
        self._bump()
        return copy.deepcopy(page)

    def publish_public_notice(
        self,
        author_id: str,
        title_en: str,
        title_fa: str,
        body_en: str,
        body_fa: str,
        *,
        severity: str = "info",
        district: str = "citywide",
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        self._require_account(author_id)
        ts = self._ts(timestamp)
        aria = "assertive" if severity in {"warning", "urgent", "emergency"} else "polite"
        notice_id = self._next_id("notice")
        notice = {
            "notice_id": notice_id,
            "author_id": author_id,
            "title_en": title_en,
            "title_fa": title_fa,
            "body_en": body_en,
            "body_fa": body_fa,
            "severity": severity,
            "aria_live": aria,
            "district": district,
            "created_at": ts,
        }
        self.public_notices[notice_id] = notice
        for acc_id in self.accounts:
            if acc_id != author_id:
                self._notify(
                    acc_id,
                    kind="public_notice",
                    en=f"Public Notice: {title_en}",
                    fa=f"اطلاعیه عمومی: {title_fa}",
                    aria_live=aria,
                    timestamp=ts,
                    metadata={"notice_id": notice_id, "district": district},
                )
        self._bump()
        return copy.deepcopy(notice)

    def create_social_event(
        self,
        host_id: str,
        title_en: str,
        title_fa: str,
        location: str,
        scheduled_for: str,
        *,
        description_en: str = "",
        description_fa: str = "",
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        self._require_account(host_id)
        event_id = self._next_id("event")
        event = {
            "event_id": event_id,
            "host_id": host_id,
            "title_en": title_en,
            "title_fa": title_fa,
            "location": location,
            "scheduled_for": self._ts(scheduled_for),
            "description_en": description_en,
            "description_fa": description_fa,
            "rsvps": {host_id: "going"},
            "created_at": self._ts(timestamp),
        }
        self.social_events[event_id] = event
        self._bump()
        return copy.deepcopy(event)

    def rsvp_event(self, event_id: str, account_id: str, status: str = "going", *, timestamp: Optional[str] = None) -> Dict[str, Any]:
        self._require_account(account_id)
        if event_id not in self.social_events:
            raise KeyError(f"Unknown social event: {event_id}")
        st = status.strip().lower()
        if st not in {"going", "interested", "declined"}:
            raise ValueError(f"Invalid RSVP status: {status!r}")
        ev = self.social_events[event_id]
        ev["rsvps"][account_id] = st
        if st == "going" and account_id != ev["host_id"]:
            self.apply_offline_relationship_impact(account_id, ev["host_id"], 2.0)
            self._notify(
                ev["host_id"],
                kind="event_rsvp",
                en=f"{self.profiles[account_id]['display_name_en']} is going to {ev['title_en']}.",
                fa=f"{self.profiles[account_id]['display_name_fa']} در رویداد «{ev['title_fa']}» شرکت می‌کند.",
                aria_live="polite",
                timestamp=timestamp,
                metadata={"event_id": event_id},
            )
        self._bump()
        return copy.deepcopy(ev)

    def create_interest_group(
        self,
        creator_id: str,
        name_en: str,
        name_fa: str,
        topic: str,
        *,
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        self._require_account(creator_id)
        group_id = self._next_id("group")
        group = {
            "group_id": group_id,
            "creator_id": creator_id,
            "name_en": name_en,
            "name_fa": name_fa,
            "topic": topic.strip().lower(),
            "members": [creator_id],
            "created_at": self._ts(timestamp),
        }
        self.interest_groups[group_id] = group
        self._bump()
        return copy.deepcopy(group)

    def join_group(self, group_id: str, account_id: str) -> bool:
        self._require_account(account_id)
        if group_id not in self.interest_groups:
            raise KeyError(f"Unknown interest group: {group_id}")
        members = self.interest_groups[group_id]["members"]
        if account_id in members:
            return False
        members.append(account_id)
        self._bump()
        return True

    # --- Private DMs & Notifications ---

    def send_dm(
        self,
        sender_id: str,
        recipient_id: str,
        body_en: str,
        body_fa: str = "",
        *,
        timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        self._require_account(sender_id)
        self._require_account(recipient_id)
        if sender_id == recipient_id:
            raise ValueError("Cannot send a direct message to yourself.")
        ts = self._check_anti_spam(
            sender_id,
            "dm",
            body_en or body_fa,
            target_id=recipient_id,
            timestamp=timestamp,
        )
        dm_id = self._next_id("dm")
        dm = {
            "dm_id": dm_id,
            "sender_id": sender_id,
            "recipient_id": recipient_id,
            "body_en": body_en.strip(),
            "body_fa": (body_fa or body_en).strip(),
            "read": False,
            "created_at": ts,
        }
        self.direct_messages[dm_id] = dm
        self.apply_offline_relationship_impact(sender_id, recipient_id, 1.0)
        self._notify(
            recipient_id,
            kind="dm",
            en=f"New message from {self.profiles[sender_id]['display_name_en']}.",
            fa=f"پیام خصوصی جدید از {self.profiles[sender_id]['display_name_fa']}.",
            aria_live="polite",
            timestamp=ts,
            metadata={"dm_id": dm_id, "sender_id": sender_id},
        )
        self._bump()
        return copy.deepcopy(dm)

    def get_notifications(self, account_id: str, *, unread_only: bool = False, locale: Optional[str] = None) -> Dict[str, Any]:
        self._require_account(account_id)
        loc = normalize_locale(locale or self.locale)
        items = self.notifications.get(account_id, [])
        if unread_only:
            items = [n for n in items if not n["read"]]
        rendered = [
            {
                "id": n["id"],
                "kind": n["kind"],
                "text": pick_text(loc, n["en"], n["fa"]),
                "aria_live": n["aria_live"],
                "read": n["read"],
                "timestamp": n["timestamp"],
            }
            for n in items
        ]
        highest_aria = "assertive" if any(n["aria_live"] == "assertive" for n in rendered) else "polite"
        return {
            "account_id": account_id,
            "locale": loc,
            "dir": text_direction(loc),
            "aria_live": highest_aria,
            "count": len(rendered),
            "items": rendered,
        }

    # --- Persistence (schema_version=1 + Delta JSON) ---

    def to_state(self) -> Dict[str, Any]:
        return {
            "locale": self.locale,
            "spam_config": asdict(self.spam_config),
            "id_counters": copy.deepcopy(self._id_counters),
            "accounts": copy.deepcopy(self.accounts),
            "profiles": copy.deepcopy(self.profiles),
            "posts": copy.deepcopy(self.posts),
            "comments": copy.deepcopy(self.comments),
            "reactions": copy.deepcopy(self.reactions),
            "followers": copy.deepcopy(self.followers),
            "business_pages": copy.deepcopy(self.business_pages),
            "public_notices": copy.deepcopy(self.public_notices),
            "social_events": copy.deepcopy(self.social_events),
            "interest_groups": copy.deepcopy(self.interest_groups),
            "direct_messages": copy.deepcopy(self.direct_messages),
            "notifications": copy.deepcopy(self.notifications),
            "digital_reputation": copy.deepcopy(self.digital_reputation),
            "offline_relationships": copy.deepcopy(self.offline_relationships),
            "action_log": copy.deepcopy(self.action_log),
            "blocked_spam_count": self.blocked_spam_count,
        }

    def load_state(self, state: Dict[str, Any]) -> None:
        self.locale = normalize_locale(state.get("locale", DEFAULT_LOCALE))
        self.spam_config = AntiSpamConfig(**state.get("spam_config", {}))
        self._id_counters = copy.deepcopy(state.get("id_counters", self._id_counters))
        self.accounts = copy.deepcopy(state.get("accounts", {}))
        self.profiles = copy.deepcopy(state.get("profiles", {}))
        self.posts = copy.deepcopy(state.get("posts", {}))
        self.comments = copy.deepcopy(state.get("comments", {}))
        self.reactions = copy.deepcopy(state.get("reactions", {}))
        self.followers = copy.deepcopy(state.get("followers", {}))
        self.business_pages = copy.deepcopy(state.get("business_pages", {}))
        self.public_notices = copy.deepcopy(state.get("public_notices", {}))
        self.social_events = copy.deepcopy(state.get("social_events", {}))
        self.interest_groups = copy.deepcopy(state.get("interest_groups", {}))
        self.direct_messages = copy.deepcopy(state.get("direct_messages", {}))
        self.notifications = copy.deepcopy(state.get("notifications", {}))
        self.digital_reputation = copy.deepcopy(state.get("digital_reputation", {}))
        self.offline_relationships = copy.deepcopy(state.get("offline_relationships", {}))
        self.action_log = copy.deepcopy(state.get("action_log", {}))
        self.blocked_spam_count = int(state.get("blocked_spam_count", 0))

    def save_full_json(self) -> str:
        state = self.to_state()
        self._last_saved_snapshot = copy.deepcopy(state)
        envelope = wrap_envelope(MODULE_NAME, state, is_delta=False, revision=self._revision)
        return dumps_json(envelope)

    def save_delta_json(self, base_state: Optional[Dict[str, Any]] = None) -> str:
        base = base_state if base_state is not None else self._last_saved_snapshot
        if base is None:
            return self.save_full_json()
        current = self.to_state()
        delta = compute_delta(base, current)
        self._last_saved_snapshot = copy.deepcopy(current)
        envelope = wrap_envelope(
            MODULE_NAME,
            delta,
            is_delta=True,
            base_revision=max(1, self._revision - 1),
            revision=self._revision,
        )
        return dumps_json(envelope)

    def load_json(self, raw_json: str, *, base_state: Optional[Dict[str, Any]] = None) -> None:
        envelope = loads_json(raw_json)
        data, is_delta, revision = unwrap_envelope(envelope, MODULE_NAME)
        if is_delta:
            base = base_state if base_state is not None else self._last_saved_snapshot
            if base is None:
                raise ValueError("Cannot apply delta JSON without a base snapshot.")
            merged = apply_delta(base, data)
            self.load_state(merged)
            self._last_saved_snapshot = copy.deepcopy(merged)
        else:
            self.load_state(data)
            self._last_saved_snapshot = copy.deepcopy(data)
        self._revision = revision

    @property
    def revision(self) -> int:
        return self._revision
