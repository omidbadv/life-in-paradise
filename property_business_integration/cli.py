"""Section H: Voice-Ready Keyboard-First Bilingual Management CLI.

Text-first, NVDA / system screen reader compatible.
Does NOT force a custom TTS engine.
Emits structured ``aria-live`` (polite/assertive) & ``dir`` (rtl/ltr) metadata.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from .adapters import UrbanPlatformAdapters
from .assets import AssetPortfolio
from .company_founding import ConstructionCompany
from .complexes import LargeComplex
from .ecosystem_bridge import EcosystemBridge
from .hospitality import HospitalityProperty
from .i18n import I18nManager, LiveAnnouncement
from .missions import MissionTracker


@dataclass
class ManagementContext:
    """Aggregated runtime context passed to the CLI."""

    adapters: UrbanPlatformAdapters
    portfolio: AssetPortfolio
    ecosystem: EcosystemBridge
    missions: MissionTracker
    companies: Dict[str, ConstructionCompany] = field(default_factory=dict)
    complexes: Dict[str, LargeComplex] = field(default_factory=dict)
    hotels: Dict[str, HospitalityProperty] = field(default_factory=dict)


class PropertyManagementCLI:
    """Keyboard-navigable, text-first, screen-reader-friendly bilingual CLI."""

    MENU_KEYS = [
        ("1", "menu_properties"),
        ("2", "menu_lands"),
        ("3", "menu_prices"),
        ("4", "menu_contracts"),
        ("5", "menu_finances"),
        ("6", "menu_projects"),
        ("7", "menu_companies"),
        ("8", "menu_investments"),
        ("9", "menu_complexes"),
        ("10", "menu_missions"),
        ("11", "menu_report"),
        ("L", "menu_switch_lang"),
        ("0", "menu_quit"),
    ]

    def __init__(self, ctx: ManagementContext, locale: str = "en") -> None:
        self.ctx = ctx
        self.i18n = I18nManager(locale="fa" if locale == "fa" else "en")

    def render_menu(self) -> str:
        lines = [
            f"[{self.i18n.direction.upper()}] {self.i18n.t('app_title')} — {self.i18n.t('menu_main')}",
        ]
        for key, label_key in self.MENU_KEYS:
            lines.append(f"  {key}. {self.i18n.t(label_key)}")
        return "\n".join(lines)

    def handle_choice(self, choice: str) -> LiveAnnouncement:
        key = choice.strip().upper()
        if key == "1":
            return self._view_properties()
        if key == "2":
            return self._view_lands()
        if key == "3":
            return self._view_prices()
        if key == "4":
            return self._view_contracts()
        if key == "5":
            return self._view_finances()
        if key == "6":
            return self._view_projects()
        if key == "7":
            return self._view_companies()
        if key == "8":
            return self._view_investments()
        if key == "9":
            return self._view_complexes_and_hotels()
        if key == "10":
            return self._view_missions()
        if key == "11":
            return self._view_economic_report()
        if key == "L":
            return self.i18n.toggle_locale()
        if key == "0":
            return self.i18n.announce(self.i18n.t("exiting"), aria_live="polite")
        return self.i18n.announce(self.i18n.t("invalid_choice"), aria_live="assertive")

    def _view_properties(self) -> LiveAnnouncement:
        assets = list(self.ctx.portfolio.assets.values())
        if not assets:
            return self.i18n.announce(self.i18n.t("no_records"), aria_live="polite")
        lines = [
            f"{a.name} ({a.property_type}) | {self.i18n.t('label_price')}: {a.appraised_value} | "
            f"{self.i18n.t('label_income')}: {a.monthly_rental_income}"
            for a in assets
        ]
        return self.i18n.announce("\n".join(lines), aria_live="polite")

    def _view_lands(self) -> LiveAnnouncement:
        parcels = self.ctx.adapters.planning.list_parcels()
        if not parcels:
            return self.i18n.announce(self.i18n.t("no_records"), aria_live="polite")
        lines = [
            f"{self.i18n.t('label_parcel')} {p.parcel_id} [{p.district}/{p.zone_type}] "
            f"{p.area_sqm}sqm | {self.i18n.t('label_price')}: {p.appraised_value} | "
            f"permit={p.has_permit}"
            for p in parcels
        ]
        return self.i18n.announce("\n".join(lines), aria_live="polite")

    def _view_prices(self) -> LiveAnnouncement:
        assert self.ctx.adapters.market is not None
        indices = self.ctx.adapters.market.price_indices
        lines = [f"{zone}: index {idx}" for zone, idx in sorted(indices.items())]
        return self.i18n.announce("\n".join(lines), aria_live="polite")

    def _view_contracts(self) -> LiveAnnouncement:
        lines: List[str] = []
        for a in self.ctx.portfolio.assets.values():
            if a.contract_id:
                lines.append(f"{a.name}: {a.contract_id} (ends {a.contract_end_date or 'N/A'})")
        if not lines:
            return self.i18n.announce(self.i18n.t("no_records"), aria_live="polite")
        return self.i18n.announce("\n".join(lines), aria_live="polite")

    def _view_finances(self) -> LiveAnnouncement:
        rep = self.ctx.portfolio.profitability_report()
        text = (
            f"{self.i18n.t('label_income')}: {rep['monthly_rental_income']} | "
            f"{self.i18n.t('label_expense')}: {rep['monthly_maintenance_cost'] + rep['monthly_taxes']} | "
            f"{self.i18n.t('label_profit')}: {rep['monthly_net_profit']}"
        )
        return self.i18n.announce(text, aria_live="polite")

    def _view_projects(self) -> LiveAnnouncement:
        lines: List[str] = []
        for comp in self.ctx.companies.values():
            for proj in comp.projects.values():
                lines.append(
                    f"{proj.name} ({proj.status}) | {self.i18n.t('label_progress')}: {proj.progress_pct}% | "
                    f"{self.i18n.t('label_staff')}: {len(proj.assigned_staff_ids)} | "
                    f"{self.i18n.t('label_materials')}: {sum(proj.material_stock.values())} | "
                    f"{self.i18n.t('label_delivery')}: {proj.delivery_date}"
                )
        if not lines:
            return self.i18n.announce(self.i18n.t("no_records"), aria_live="polite")
        return self.i18n.announce("\n".join(lines), aria_live="polite")

    def _view_companies(self) -> LiveAnnouncement:
        if not self.ctx.companies:
            return self.i18n.announce(self.i18n.t("no_records"), aria_live="polite")
        lines = []
        for c in self.ctx.companies.values():
            pl = c.calculate_profit_loss()
            lines.append(
                f"{c.name} [{c.specialization}] | {self.i18n.t('label_status')}: {c.status} | "
                f"bank={pl['bank_balance']} | {self.i18n.t('label_profit')}: {pl['net_profit']}"
            )
        return self.i18n.announce("\n".join(lines), aria_live="polite")

    def _view_investments(self) -> LiveAnnouncement:
        rep = self.ctx.portfolio.profitability_report()
        text = (
            f"assets={rep['asset_count']} | total_value={rep['total_appraised_value']} | "
            f"net_monthly={rep['monthly_net_profit']}"
        )
        return self.i18n.announce(text, aria_live="polite")

    def _view_complexes_and_hotels(self) -> LiveAnnouncement:
        lines: List[str] = []
        for cx in self.ctx.complexes.values():
            fr = cx.financial_report()
            lines.append(
                f"[Complex] {cx.name} ({cx.complex_type}) occupancy={fr['occupancy_rate_pct']}% "
                f"NOI={fr['net_operating_income']}"
            )
        for ht in self.ctx.hotels.values():
            sm = ht.summary()
            lines.append(
                f"[Hotel] {ht.name} ({ht.hotel_type}) rooms={sm['rooms']} "
                f"revenue={sm['total_revenue']} satisfaction={sm['avg_satisfaction']}"
            )
        if not lines:
            return self.i18n.announce(self.i18n.t("no_records"), aria_live="polite")
        return self.i18n.announce("\n".join(lines), aria_live="polite")

    def _view_missions(self) -> LiveAnnouncement:
        rows = self.ctx.missions.summary(locale=self.i18n.locale)
        lines = [
            f"{r['title']} [{r['progress']}/{r['target']}] "
            f"{'DONE' if r['completed'] else 'OPEN'} reward={r['reward']}"
            for r in rows
        ]
        return self.i18n.announce("\n".join(lines), aria_live="polite")

    def _view_economic_report(self) -> LiveAnnouncement:
        rep = self.ctx.ecosystem.city_economic_report(self.ctx.adapters)
        text = (
            f"jobs={rep['hired_jobs_count']} | goods={rep['goods_market_volume']} | "
            f"credit={rep['banking_project_credit']} | tourism={rep['tourism_visitors']} | "
            f"retail_shops={rep['retail_shops_opened']} | pop_added={rep['population_added']}"
        )
        return self.i18n.announce(text, aria_live="polite")

    def run_interactive(
        self,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
    ) -> None:
        while True:
            output_fn(self.render_menu())
            choice = input_fn(self.i18n.t("prompt_choice"))
            note = self.handle_choice(choice)
            output_fn(f"[{note.aria_live}|{note.direction}] {note.text}")
            if choice.strip() == "0":
                break
