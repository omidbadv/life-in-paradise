"""Package 05: science_research_tech — Science, Research, Libraries & Tech Innovation.

ALL scientific data, journals, papers, patents, and companies in this package
are strictly fictional / in-world simulation data for `omidbadv/life-in-paradise`.
"""

from .core import (
    SCHEMA_VERSION,
    AccessibilityMessage,
    BilingualText,
    Character,
    D,
    FICTIONAL_NOTICE_EN,
    FICTIONAL_NOTICE_FA,
    announce,
    apply_delta,
    compute_delta,
    get_fictional_notice,
    money_from,
    money_str,
    normalize_lang,
    text_direction,
)
from .world import ScienceWorld

__all__ = [
    "SCHEMA_VERSION",
    "AccessibilityMessage",
    "BilingualText",
    "Character",
    "D",
    "FICTIONAL_NOTICE_EN",
    "FICTIONAL_NOTICE_FA",
    "ScienceWorld",
    "announce",
    "apply_delta",
    "compute_delta",
    "get_fictional_notice",
    "money_from",
    "money_str",
    "normalize_lang",
    "text_direction",
]
