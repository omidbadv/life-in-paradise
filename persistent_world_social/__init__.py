"""persistent_world_social — Grand Autonomous World Expansion (Sections 32, 48, 49)."""

from .global_events import EventDefinition, GlobalEventEngine, LoopGuardError, VALID_SCOPES
from .i18n import (
    AccessibleMessage,
    DEFAULT_LOCALE,
    DEFAULT_SIGHTED_MODE,
    SCHEMA_VERSION,
    SUPPORTED_LOCALES,
    apply_delta,
    compute_delta,
    normalize_aria_live,
    normalize_locale,
    text_direction,
)
from .offline_catchup import (
    ACTIVITY_LEVELS,
    CatchUpConfig,
    OfflineCatchUpEngine,
    default_world_snapshot,
)
from .social_network import (
    ALLOWED_REACTIONS,
    AntiSpamConfig,
    SocialNetworkEngine,
    SpamGuardError,
)

__all__ = [
    "ACTIVITY_LEVELS",
    "ALLOWED_REACTIONS",
    "AccessibleMessage",
    "AntiSpamConfig",
    "CatchUpConfig",
    "DEFAULT_LOCALE",
    "DEFAULT_SIGHTED_MODE",
    "EventDefinition",
    "GlobalEventEngine",
    "LoopGuardError",
    "OfflineCatchUpEngine",
    "SCHEMA_VERSION",
    "SUPPORTED_LOCALES",
    "SocialNetworkEngine",
    "SpamGuardError",
    "VALID_SCOPES",
    "apply_delta",
    "compute_delta",
    "default_world_snapshot",
    "normalize_aria_live",
    "normalize_locale",
    "text_direction",
]
