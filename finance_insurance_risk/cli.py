"""Keyboard-first, text-first, NVDA screen-reader-friendly CLI for finance_insurance_risk.

No forced custom TTS engines. Default sighted mode (`is_blind=False`).
Supports bilingual English (`en`, LTR) and Persian (`fa`, RTL) with `aria-live` labels.
"""

from __future__ import annotations

import sys
from decimal import Decimal
from typing import Callable, Optional, TextIO

from .claims import ClaimsService
from .geography import PARADISE_PROVINCE_ID, GeoRef
from .hooks import BankingPaymentHook, ClimateEcologyHook, EconomyHook
from .i18n import format_accessible_line, normalize_lang, t
from .models import (
    InsuranceType,
    Insurer,
    InsurerCategory,
    NPCProfile,
)
from .money import money
from .npc_economy import NPCEconomyService
from .risk_reinsurance import calculate_solvency_ratio, simulate_catastrophe
from .underwriting import UnderwritingService


class InsuranceCLI:
    """Interactive text-first CLI with injectable streams for easy testing."""

    def __init__(
        self,
        *,
        underwriting: UnderwritingService,
        claims: ClaimsService,
        npc_economy: Optional[NPCEconomyService] = None,
        lang: str = "en",
        is_blind: bool = False,
        input_fn: Optional[Callable[[str], str]] = None,
        output_stream: Optional[TextIO] = None,
    ) -> None:
        self.underwriting = underwriting
        self.claims = claims
        self.npc_economy = npc_economy or NPCEconomyService(underwriting=underwriting)
        self.lang = normalize_lang(lang)
        self.is_blind = is_blind
        self._input_fn = input_fn or input
        self._out = output_stream or sys.stdout

    def emit(self, text: str, *, live: str = "polite") -> None:
        line = format_accessible_line(text, lang=self.lang, live=live, is_blind=self.is_blind)
        self._out.write(line + "\n")
        self._out.flush()

    def render_menu(self) -> None:
        self.emit(t("app_title", self.lang), live="polite")
        self.emit(t("menu_header", self.lang), live="polite")
        for key in (
            "menu_1_insurers",
            "menu_2_quotes",
            "menu_3_policies",
            "menu_4_claims",
            "menu_5_catastrophe",
            "menu_6_npc_jobs",
            "menu_7_notifications",
            "menu_8_lang",
            "menu_0_exit",
        ):
            self.emit(t(key, self.lang), live="polite")

    def run(self, *, max_steps: int = 100) -> int:
        steps = 0
        while steps < max_steps:
            steps += 1
            self.render_menu()
            try:
                choice = self._input_fn(t("prompt_choice", self.lang)).strip()
            except EOFError:
                break

            if choice == "0":
                self.emit(t("exit_message", self.lang), live="polite")
                return 0
            elif choice == "1":
                self._show_insurers()
            elif choice == "2":
                self._show_quotes()
            elif choice == "3":
                self._show_policies()
            elif choice == "4":
                self._show_claims()
            elif choice == "5":
                self._run_catastrophe_demo()
            elif choice == "6":
                self._show_npc_and_jobs()
            elif choice == "7":
                self._show_notifications()
            elif choice == "8":
                self.lang = "fa" if self.lang == "en" else "en"
                self.emit(t("lang_switched", self.lang), live="assertive")
            else:
                self.emit(t("invalid_choice", self.lang), live="assertive")
        return 0

    def _show_insurers(self) -> None:
        if not self.underwriting.insurers:
            self.emit(t("no_insurers", self.lang), live="polite")
            return
        pols = list(self.underwriting.policies.values())
        for ins in self.underwriting.insurers.values():
            solv = calculate_solvency_ratio(ins, pols)
            name = ins.name_fa if self.lang == "fa" else ins.name
            self.emit(
                t(
                    "insurer_line",
                    self.lang,
                    id=ins.insurer_id,
                    name=name,
                    category=ins.category.value,
                    active=ins.active,
                    capital=ins.capital,
                    reserves=ins.reserves,
                    solvency=solv,
                ),
                live="polite",
            )

    def _show_quotes(self) -> None:
        offers = self.underwriting.compare_offers(
            insurance_type=InsuranceType.AUTO_VEHICLE,
            coverage_amount=money("25000.00"),
            deductible=money("1000.00"),
            geo=GeoRef(province_id=PARADISE_PROVINCE_ID),
        )
        if not offers:
            self.emit(t("no_insurers", self.lang), live="polite")
            return
        for offer in offers:
            self.emit(
                f"{offer.insurer_id} ({offer.insurer_name}) | "
                f"Premium: {offer.annual_premium} | Cap: {offer.liability_cap} | "
                f"Deductible: {offer.deductible} | Score: {offer.competitiveness_score}",
                live="polite",
            )

    def _show_policies(self) -> None:
        if not self.underwriting.policies:
            self.emit(t("no_policies", self.lang), live="polite")
            return
        for p in self.underwriting.policies.values():
            self.emit(
                f"{p.policy_id} | {p.insurance_type.value} | Asset: {p.asset_id} | "
                f"Status: {p.status.value} | Cap: {p.liability_cap} | Ends: {p.end_date}",
                live="polite",
            )

    def _show_claims(self) -> None:
        if not self.claims.claims:
            self.emit(t("no_claims", self.lang), live="polite")
            return
        for c in self.claims.claims.values():
            self.emit(
                f"{c.claim_id} | Policy: {c.policy_id} | Stage: {c.stage.value} | "
                f"Requested: {c.requested_amount} | Payout: {c.payout_amount}",
                live="polite",
            )

    def _run_catastrophe_demo(self) -> None:
        geo = GeoRef(province_id=PARADISE_PROVINCE_ID)
        report = simulate_catastrophe(
            event_id="cli_cat_demo",
            geo=geo,
            hazard_type="flood",
            loss_severity_ratio=Decimal("0.3000"),
            insurers=self.underwriting.insurers,
            policies=self.underwriting.policies,
            climate_hook=self.underwriting.climate_hook,
        )
        self.emit(
            t(
                "catastrophe_summary",
                self.lang,
                event_id=report.event_id,
                geo=report.geo.key(),
                gross=report.gross_loss,
                reinsured=report.reinsured_loss,
                net=report.net_loss,
                alerts=",".join(report.solvency_alerts) or "0",
            ),
            live="assertive",
        )

    def _show_npc_and_jobs(self) -> None:
        roles = self.npc_economy.list_job_roles(self.lang)
        self.emit(
            t("npc_summary", self.lang, purchased=0, skipped=0, jobs=len(roles)),
            live="polite",
        )
        for r in roles:
            self.emit(f"- {r['role']}: {r['label']}", live="polite")

    def _show_notifications(self) -> None:
        notices = self.underwriting.get_notifications(as_of_date="2026-12-20", window_days=30, lang=self.lang)
        if not notices:
            self.emit(t("no_notifications", self.lang), live="polite")
            return
        for n in notices:
            self.emit(n["message"], live=n["level"])


def build_demo_cli(*, lang: str = "en", is_blind: bool = False) -> InsuranceCLI:
    banking = BankingPaymentHook({"acct_ins_1": money("500000.00"), "acct_player": money("20000.00")})
    climate = ClimateEcologyHook()
    economy = EconomyHook()
    uw = UnderwritingService(banking_hook=banking, climate_hook=climate, economy_hook=economy)
    uw.register_insurer(
        Insurer(
            insurer_id="ins_paradise_gen",
            name="Paradise General Mutual",
            name_fa="بیمه عمومی متقابل بهشت",
            category=InsurerCategory.GENERAL,
            headquarters=GeoRef(province_id=PARADISE_PROVINCE_ID),
            bank_account_id="acct_ins_1",
            capital=money("300000.00"),
            reserves=money("200000.00"),
        )
    )
    claims = ClaimsService(insurers=uw.insurers, policies=uw.policies, banking_hook=banking)
    npc_eco = NPCEconomyService(underwriting=uw, economy_hook=economy)
    return InsuranceCLI(underwriting=uw, claims=claims, npc_economy=npc_eco, lang=lang, is_blind=is_blind)
