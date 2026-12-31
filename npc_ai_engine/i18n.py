"""Bilingual (fa/en) localization and accessible HTML/ARIA helpers.

Pure Python stdlib. Supports RTL ('dir="rtl"') for Persian ('fa') and
LTR ('dir="ltr"') for English ('en'), plus aria-live region rendering
for screen readers (NVDA-friendly text-first output).
"""

from __future__ import annotations

import html
from typing import Dict, Mapping, Optional

SUPPORTED_LANGS = ("en", "fa")
DEFAULT_LANG = "en"

_TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "app_title": {
        "en": "Life in Paradise — NPC AI Engine (Package F)",
        "fa": "زندگی در بهشت — موتور هوش مصنوعی NPC (بسته F)",
    },
    "sighted_default": {
        "en": "sighted",
        "fa": "بینا",
    },
    "blind_status": {
        "en": "blind",
        "fa": "نابینا",
    },
    "decision_header": {
        "en": "Utility AI Decision",
        "fa": "تصمیم هوش مصنوعی مطلوبیت",
    },
    "decision_line": {
        "en": "{npc} chose '{action}' (score={score:.3f}, reason={reason}).",
        "fa": "{npc} کنش «{action}» را انتخاب کرد (امتیاز={score:.3f}، دلیل={reason}).",
    },
    "fallback_triggered": {
        "en": "Plan '{primary}' failed; recovered via fallback '{fallback}'.",
        "fa": "برنامه «{primary}» شکست خورد؛ بازیابی از طریق جایگزین «{fallback}» انجام شد.",
    },
    "contradiction_blocked": {
        "en": "Blocked contradictory action '{action}' (conflicts with '{conflict}').",
        "fa": "کنش متناقض «{action}» مسدود شد (تضاد با «{conflict}»).",
    },
    "coop_agreed": {
        "en": "Negotiation succeeded for team '{team}': {members}.",
        "fa": "مذاکره برای تیم «{team}» به توافق رسید: {members}.",
    },
    "coop_failed": {
        "en": "Negotiation failed for team '{team}': {reason}.",
        "fa": "مذاکره برای تیم «{team}» ناموفق بود: {reason}.",
    },
    "partnership_formed": {
        "en": "{kind} partnership formed: {a} & {b} (synergy={synergy:.2f}).",
        "fa": "شراکت {kind} شکل گرفت: {a} و {b} (هم‌افزایی={synergy:.2f}).",
    },
    "conflict_detected": {
        "en": "Conflict of interest detected between {a} and {b} (severity={severity:.2f}).",
        "fa": "تضاد منافع بین {a} و {b} شناسایی شد (شدت={severity:.2f}).",
    },
    "lod_report_title": {
        "en": "3-Tier LOD Performance Report",
        "fa": "گزارش کارایی بهینه‌ساز سه سطحی LOD",
    },
    "lod_tier_full": {
        "en": "Full Simulation (Near)",
        "fa": "شبیه‌سازی کامل (نزدیک)",
    },
    "lod_tier_summary": {
        "en": "Summarized Ticks (Distant)",
        "fa": "تیک‌های خلاصه‌شده (دور)",
    },
    "lod_tier_cohort": {
        "en": "Statistical Cohort (Very Distant)",
        "fa": "گروه آماری (بسیار دور)",
    },
    "save_ok": {
        "en": "Saved delta snapshot (schema_version={version}) to {path}.",
        "fa": "اسنپ‌شات دلتا (نسخه طرح={version}) در {path} ذخیره شد.",
    },
    "load_ok": {
        "en": "Loaded state (schema_version={version}, npcs={count}) from {path}.",
        "fa": "وضعیت (نسخه طرح={version}، تعداد NPC={count}) از {path} بارگذاری شد.",
    },
    "action_eat": {"en": "eat", "fa": "غذا خوردن"},
    "action_sleep": {"en": "sleep", "fa": "خوابیدن"},
    "action_work": {"en": "work", "fa": "کار کردن"},
    "action_socialize": {"en": "socialize", "fa": "معاشرت"},
    "action_rest": {"en": "rest", "fa": "استراحت"},
    "action_trade": {"en": "trade", "fa": "تجارت"},
    "action_invest": {"en": "invest", "fa": "سرمایه‌گذاری"},
    "action_seek_shelter": {"en": "seek_shelter", "fa": "پناه گرفتن"},
    "action_explore": {"en": "explore", "fa": "کاوش"},
    "action_study": {"en": "study", "fa": "مطالعه"},
    "action_negotiate": {"en": "negotiate", "fa": "مذاکره"},
    "action_heal": {"en": "heal", "fa": "درمان"},
    "action_idle": {"en": "idle", "fa": "بیکار"},
    "kind_commercial": {"en": "commercial", "fa": "تجاری"},
    "kind_social": {"en": "social", "fa": "اجتماعی"},
    "cli_menu_prompt": {
        "en": "Enter command (demo, benchmark, decide, coop, html, help, quit): ",
        "fa": "دستور را وارد کنید (demo, benchmark, decide, coop, html, help, quit): ",
    },
    "cli_unknown": {
        "en": "Unknown command '{cmd}'. Type 'help' for options.",
        "fa": "دستور ناشناخته «{cmd}». برای مشاهده گزینه‌ها 'help' را تایپ کنید.",
    },
}


def normalize_lang(lang: Optional[str]) -> str:
    if not lang:
        return DEFAULT_LANG
    code = lang.strip().lower()
    if code.startswith("fa"):
        return "fa"
    return "en"


def get_dir(lang: Optional[str] = DEFAULT_LANG) -> str:
    """Return HTML direction attribute value: 'rtl' for fa, 'ltr' for en."""
    return "rtl" if normalize_lang(lang) == "fa" else "ltr"


def t(key: str, lang: Optional[str] = DEFAULT_LANG, **kwargs: object) -> str:
    """Translate key in requested language with optional format kwargs."""
    norm = normalize_lang(lang)
    entry = _TRANSLATIONS.get(key)
    if entry is None:
        return key
    template = entry.get(norm) or entry.get(DEFAULT_LANG, key)
    if kwargs:
        try:
            return template.format(**kwargs)
        except (KeyError, ValueError):
            return template
    return template


def format_aria_live(
    message: str,
    lang: Optional[str] = DEFAULT_LANG,
    politeness: str = "polite",
    role: str = "status",
    tag: str = "div",
    extra_attrs: Optional[Mapping[str, str]] = None,
) -> str:
    """Wrap a status message in an accessible bilingual HTML aria-live region."""
    norm = normalize_lang(lang)
    direction = get_dir(norm)
    pol = politeness if politeness in ("polite", "assertive", "off") else "polite"
    attrs = [
        f'lang="{norm}"',
        f'dir="{direction}"',
        f'role="{html.escape(role, quote=True)}"',
        f'aria-live="{pol}"',
        'aria-atomic="true"',
    ]
    if extra_attrs:
        for k, v in extra_attrs.items():
            attrs.append(f'{html.escape(k, quote=True)}="{html.escape(str(v), quote=True)}"')
    attr_str = " ".join(attrs)
    return f"<{tag} {attr_str}>{html.escape(message)}</{tag}>"


def build_accessible_html_document(
    title: str,
    body_html: str,
    lang: Optional[str] = DEFAULT_LANG,
    live_announcement: str = "",
) -> str:
    """Render a minimal, accessible bilingual HTML5 document."""
    norm = normalize_lang(lang)
    direction = get_dir(norm)
    live_block = (
        format_aria_live(live_announcement, lang=norm, politeness="polite")
        if live_announcement
        else ""
    )
    return (
        f'<!DOCTYPE html>\n'
        f'<html lang="{norm}" dir="{direction}">\n'
        f'<head>\n'
        f'  <meta charset="utf-8">\n'
        f'  <title>{html.escape(title)}</title>\n'
        f'  <style>\n'
        f'    body {{ font-family: system-ui, sans-serif; line-height: 1.5; max-width: 900px; margin: 1.5rem auto; padding: 0 1rem; }}\n'
        f'    table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}\n'
        f'    th, td {{ border: 1px solid #ccc; padding: 0.45rem 0.6rem; text-align: start; }}\n'
        f'    [aria-live] {{ padding: 0.5rem 0.75rem; background: #f4f6f8; border-inline-start: 4px solid #2b6cb0; margin: 0.75rem 0; }}\n'
        f'  </style>\n'
        f'</head>\n'
        f'<body>\n'
        f'  <main>\n'
        f'    <h1>{html.escape(title)}</h1>\n'
        f'    {live_block}\n'
        f'    {body_html}\n'
        f'  </main>\n'
        f'</body>\n'
        f'</html>\n'
    )
