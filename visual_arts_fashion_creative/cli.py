"""Section H: Keyboard-first, text-first CLI compatible with NVDA / system screen readers.

Supports bilingual Persian (`fa`, `dir=rtl`) and English (`en`, `dir=ltr`) output
with `aria-live` metadata (`polite` / `assertive`) and zero custom TTS dependency.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Callable, Optional

from .demo import build_demo_state
from .i18n import announce_text, t, text_direction
from .models import dec_str
from .state import CreativeCivilizationState


def render_menu(lang: str) -> str:
    """Return a clean keyboard-first numbered menu."""
    direction = text_direction(lang)
    if lang == "fa":
        return (
            f"\n=== {t('app_title', lang)} [dir={direction}] ===\n"
            "1. مشاهده خلاصه بازار هنر و موزه‌ها\n"
            "2. کاتالوگ صوتی/متنی لباس (مناسب صفحه‌خوان)\n"
            "3. طراحی لباس سفارشی (متنی و بدون نیاز به تصویر)\n"
            "4. خرید لباس از کاتالوگ\n"
            "5. وضعیت صنایع دستی، طراحی و رستوران\n"
            "6. تغییر زبان (English / فارسی)\n"
            "q. خروج\n"
        )
    return (
        f"\n=== {t('app_title', lang)} [dir={direction}] ===\n"
        "1. View Art Market & Museums Summary\n"
        "2. Accessible Clothing Catalog (Screen-Reader Ready)\n"
        "3. Design Custom Clothing (Non-Visual Text Flow)\n"
        "4. Purchase Clothing from Catalog\n"
        "5. Handicrafts, Design Firm & Restaurant P&L\n"
        "6. Toggle Language (English / فارسی)\n"
        "q. Quit\n"
    )


def run_cli(
    state: Optional[CreativeCivilizationState] = None,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> CreativeCivilizationState:
    """Run the interactive keyboard-first CLI loop."""
    active_state = state or build_demo_state("en")

    while True:
        lang = active_state.language
        output_fn(render_menu(lang))
        choice = input_fn(t("menu_prompt", lang)).strip().lower()

        if choice == "q":
            output_fn(announce_text(t("goodbye", "en"), t("goodbye", "fa"), lang=lang).format_cli())
            break

        if choice == "1":
            art_count = len(active_state.visual_arts.artworks)
            ticket_rev = dec_str(active_state.museums_galleries.total_ticket_revenue())
            output_fn(
                announce_text(
                    f"Artworks: {art_count} | Museum & Gallery Ticket Revenue: {ticket_rev}",
                    f"تعداد آثار: {art_count} | درآمد بلیت موزه‌ها و گالری‌ها: {ticket_rev}",
                    lang=lang,
                    aria_live="polite",
                ).format_cli()
            )
        elif choice == "2":
            entries = active_state.fashion.list_accessible_catalog(lang=lang)
            if not entries:
                output_fn(
                    announce_text("Catalog is empty.", "کاتالوگ خالی است.", lang=lang).format_cli()
                )
            else:
                for idx, entry in enumerate(entries, start=1):
                    output_fn(f"{idx}. {entry}")
        elif choice == "3":
            name = input_fn("Garment name: " if lang == "en" else "نام لباس: ").strip() or "Custom Tunic"
            fabric = input_fn("Fabric: " if lang == "en" else "نوع پارچه: ").strip() or "Combed Cotton"
            texture = input_fn("Texture description: " if lang == "en" else "توصیف بافت: ").strip() or "Soft matte weave"
            color = input_fn("Color name: " if lang == "en" else "نام رنگ: ").strip() or "Deep Indigo"
            fit = input_fn("Fit description: " if lang == "en" else "توصیف فرم: ").strip() or "Relaxed tailored fit"
            size = input_fn("Size (S/M/L/XL): " if lang == "en" else "سایز (S/M/L/XL): ").strip() or "M"
            house_id = next(iter(active_state.fashion.houses.keys()))
            gid = f"gar_cli_{len(active_state.fashion.garments) + 1}"
            res = active_state.fashion.player_design_custom_garment(
                garment_id=gid,
                house_id=house_id,
                designer_name=active_state.player.name,
                name=name,
                category="tunic",
                fabric=fabric,
                texture_desc=texture,
                color_name=color,
                fit_desc=fit,
                size=size,
                unit_price=Decimal("125.00"),
                lang=lang,
            )
            output_fn(res["announcement"].format_cli())
        elif choice == "4":
            garment_id = input_fn("Garment ID: " if lang == "en" else "شناسه لباس: ").strip()
            size = input_fn("Size: " if lang == "en" else "سایز: ").strip() or "M"
            try:
                res = active_state.fashion.player_purchase_garment(
                    garment_id=garment_id,
                    buyer_name=active_state.player.name,
                    size=size,
                    quantity=1,
                    lang=lang,
                )
                output_fn(res["announcement"].format_cli())
            except Exception as exc:
                output_fn(
                    announce_text(str(exc), f"خطا: {exc}", lang=lang, aria_live="assertive").format_cli()
                )
        elif choice == "5":
            exp_rev = dec_str(active_state.handicrafts.total_export_revenue())
            des_rev = dec_str(active_state.creative_design.total_revenue())
            rest = next(iter(active_state.culinary_arts.restaurants.values()), None)
            pnl = dec_str(rest.net_profit) if rest else "0.00"
            output_fn(
                announce_text(
                    f"Exports: {exp_rev} | Design Revenue: {des_rev} | Restaurant Net Profit: {pnl}",
                    f"صادرات صنایع دستی: {exp_rev} | درآمد طراحی: {des_rev} | سود خالص رستوران: {pnl}",
                    lang=lang,
                ).format_cli()
            )
        elif choice == "6":
            active_state.language = "fa" if lang == "en" else "en"
            active_state.player.language = active_state.language
            output_fn(
                announce_text(
                    "Language switched to English.",
                    "زبان به فارسی تغییر یافت.",
                    lang=active_state.language,
                    aria_live="assertive",
                ).format_cli()
            )
        else:
            output_fn(
                announce_text(
                    t("invalid_choice", "en"),
                    t("invalid_choice", "fa"),
                    lang=lang,
                    aria_live="assertive",
                ).format_cli()
            )

    return active_state


if __name__ == "__main__":
    run_cli()
