"""Keyboard-first, text-first bilingual (fa/en) CLI compatible with NVDA / system screen readers.

Does NOT force a custom TTS engine. Emits structured text lines with
lang, dir="rtl"/"ltr", and aria-live="polite"/"assertive" attributes.
"""

from __future__ import annotations

import sys
from typing import Callable, Optional

from .i18n import format_aria_line, t
from .system import FinanceBankingSystem
from .types import AccountType, BankError


def render_banner(lang: str = "en") -> str:
    return "\n".join(
        [
            format_aria_line(t("app_title", lang), lang=lang, aria_live="polite"),
            format_aria_line(t("disclaimer", lang), lang=lang, aria_live="polite"),
        ]
    )


def render_menu(lang: str = "en") -> str:
    keys = ["menu_1", "menu_2", "menu_3", "menu_4", "menu_5", "menu_6", "menu_7"]
    return "\n".join(format_aria_line(t(k, lang), lang=lang, aria_live="polite") for k in keys)


def render_banks(system: FinanceBankingSystem, lang: str = "en") -> str:
    lines = [format_aria_line(t("bank_summary_header", lang), lang=lang, aria_live="polite")]
    for bank in system.registry.banks.values():
        text = (
            f"{bank.bank_id} | {bank.name} ({bank.bank_type.value}, {bank.status.value}) | "
            f"reserves={bank.reserves} {bank.base_currency} | branches={len(bank.branches)}"
        )
        lines.append(format_aria_line(text, lang=lang, aria_live="polite"))
    return "\n".join(lines)


def render_notifications(system: FinanceBankingSystem, lang: str = "en") -> str:
    if not system.notifications:
        return format_aria_line(t("no_notifications", lang), lang=lang, aria_live="polite")
    lines = []
    for note in system.notifications:
        rendered = note.render(lang=lang)
        lines.append(
            format_aria_line(
                rendered["text"], lang=rendered["lang"], aria_live=rendered["aria_live"]
            )
        )
    return "\n".join(lines)


def run_cli(
    system: FinanceBankingSystem,
    lang: str = "en",
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
    max_steps: Optional[int] = None,
) -> str:
    """Interactive keyboard-first CLI loop; supports injectable I/O for tests."""
    current_lang = "fa" if lang == "fa" else "en"
    output_fn(render_banner(current_lang))
    steps = 0

    while True:
        if max_steps is not None and steps >= max_steps:
            break
        output_fn(render_menu(current_lang))
        choice = input_fn(t("menu_prompt", current_lang)).strip().lower()
        steps += 1

        if choice == "q":
            output_fn(format_aria_line(t("goodbye", current_lang), current_lang, "polite"))
            break
        if choice == "l":
            current_lang = "fa" if current_lang == "en" else "en"
            output_fn(
                format_aria_line(t("lang_switched", current_lang), current_lang, "polite")
            )
            continue

        try:
            if choice == "1":
                output_fn(render_banks(system, current_lang))
            elif choice == "2":
                acc_id = input_fn("account_id: ").strip()
                bank_id = input_fn("bank_id: ").strip()
                owner_id = input_fn("owner_id: ").strip()
                acc_type_raw = input_fn("type (checking/savings/business): ").strip() or "checking"
                currency = input_fn("currency (default PRD): ").strip() or "PRD"
                acc = system.accounts.open_account(
                    account_id=acc_id,
                    bank_id=bank_id,
                    owner_ids=[owner_id],
                    account_type=AccountType(acc_type_raw),
                    currency=currency,
                )
                output_fn(
                    format_aria_line(
                        f"Opened {acc.account_id} ({acc.balance} {acc.currency})",
                        current_lang,
                        "polite",
                    )
                )
            elif choice == "3":
                op = input_fn("op (d=deposit, w=withdraw): ").strip().lower()
                acc_id = input_fn("account_id: ").strip()
                amt = input_fn("amount: ").strip()
                if op == "d":
                    entry = system.accounts.deposit(acc_id, amt)
                else:
                    entry = system.accounts.withdraw(acc_id, amt)
                output_fn(
                    format_aria_line(
                        f"{entry.entry_type}: {entry.amount} {entry.currency}, balance={entry.balance_after}",
                        current_lang,
                        "polite",
                    )
                )
            elif choice == "4":
                src = input_fn("from_account_id: ").strip()
                dst = input_fn("to_account_id: ").strip()
                amt = input_fn("amount: ").strip()
                idem = input_fn("idempotency_key: ").strip()
                rec = system.accounts.transfer(src, dst, amt, idempotency_key=idem)
                output_fn(
                    format_aria_line(
                        f"Transfer {rec.transfer_id} ({rec.transfer_kind}) sent={rec.amount_sent} {rec.currency_sent}",
                        current_lang,
                        "polite",
                    )
                )
            elif choice == "5":
                output_fn(
                    format_aria_line(
                        f"Active deposits: {len(system.savings.deposits)}",
                        current_lang,
                        "polite",
                    )
                )
                output_fn(render_notifications(system, current_lang))
            elif choice == "6":
                output_fn(
                    format_aria_line(
                        f"Loans tracked: {len(system.loans.loans)}",
                        current_lang,
                        "polite",
                    )
                )
                for loan in system.loans.loans.values():
                    output_fn(
                        format_aria_line(
                            f"{loan.loan_id} | {loan.loan_type.value} | {loan.status.value} | rem={loan.remaining_principal}",
                            current_lang,
                            "polite",
                        )
                    )
            elif choice == "7":
                ticks = int(input_fn("ticks (default 1): ").strip() or "1")
                system.tick(ticks)
                output_fn(
                    format_aria_line(
                        t(
                            "tick_advanced",
                            current_lang,
                            tick=system.clock.now(),
                            day=system.clock.day(),
                            hour=system.clock.hour(),
                        ),
                        current_lang,
                        "polite",
                    )
                )
                output_fn(render_notifications(system, current_lang))
            else:
                output_fn(
                    format_aria_line(
                        t("invalid_choice", current_lang), current_lang, "assertive"
                    )
                )
        except (BankError, ValueError) as exc:
            output_fn(
                format_aria_line(
                    f"{t('error_prefix', current_lang)} {exc}",
                    current_lang,
                    "assertive",
                )
            )
    return current_lang


if __name__ == "__main__":
    from .demo import build_sample_system

    lang_arg = "fa" if "--lang=fa" in sys.argv else "en"
    run_cli(build_sample_system(), lang=lang_arg)
