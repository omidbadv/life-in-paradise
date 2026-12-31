"""Section 4 (Core): Strict Conservation-of-Money Ledger.

Tracks every single mint, burn, transfer, FX conversion, open market operation,
tax settlement, wage payment, and redenomination with exact origin -> destination
accounting. Unrecorded money creation or destruction is strictly rejected.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .common import DecimalLike, SCHEMA_VERSION, ZERO, dec_to_str, quantize_money, to_decimal

VALID_ENTRY_TYPES: Tuple[str, ...] = (
    "MINT",
    "BURN",
    "TRANSFER",
    "FX_CONVERT",
    "OMO_INJECT",
    "OMO_ABSORB",
    "TAX",
    "WAGE",
    "REDENOMINATION",
    "RESERVE_ADJUST",
)

# Special systemic accounts representing currency issuance/retirement boundaries.
# Money can ONLY enter circulation from ISSUANCE_VOID via MINT (or FX_CONVERT/REDENOMINATION pair),
# and can ONLY leave circulation to RETIREMENT_VOID via BURN.
ISSUANCE_VOID: str = "SYS::ISSUANCE_VOID"
RETIREMENT_VOID: str = "SYS::RETIREMENT_VOID"
FX_CLEARING_PREFIX: str = "SYS::FX_CLEARING::"
REDENOM_CLEARING_PREFIX: str = "SYS::REDENOM_CLEARING::"


class ConservationViolationError(Exception):
    """Raised whenever an unrecorded creation/destruction or ledger imbalance is detected."""


@dataclass(frozen=True)
class LedgerEntry:
    """Immutable single origin -> destination monetary ledger record."""

    entry_id: str
    tick: int
    entry_type: str
    currency_code: str
    amount: Decimal
    origin: str
    destination: str
    reason: str
    metadata: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "tick": self.tick,
            "entry_type": self.entry_type,
            "currency_code": self.currency_code,
            "amount": dec_to_str(self.amount),
            "origin": self.origin,
            "destination": self.destination,
            "reason": self.reason,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "LedgerEntry":
        return cls(
            entry_id=str(data["entry_id"]),
            tick=int(data["tick"]),
            entry_type=str(data["entry_type"]),
            currency_code=str(data["currency_code"]),
            amount=to_decimal(data["amount"], label="ledger.amount"),
            origin=str(data["origin"]),
            destination=str(data["destination"]),
            reason=str(data["reason"]),
            metadata={str(k): str(v) for k, v in data.get("metadata", {}).items()},
        )


class MonetaryLedger:
    """Strict double-entry-equivalent conservation-of-money ledger per currency."""

    def __init__(self, precisions: Optional[Mapping[str, int]] = None) -> None:
        self._precisions: Dict[str, int] = dict(precisions or {})
        self._balances: Dict[str, Dict[str, Decimal]] = {}
        self._entries: List[LedgerEntry] = []
        self._minted: Dict[str, Decimal] = {}
        self._burned: Dict[str, Decimal] = {}
        self._seq: int = 0

    def register_currency(self, currency_code: str, precision: int = 2) -> None:
        code = currency_code.upper()
        self._precisions[code] = precision
        self._balances.setdefault(code, {})
        self._minted.setdefault(code, ZERO)
        self._burned.setdefault(code, ZERO)

    def get_precision(self, currency_code: str) -> int:
        return self._precisions.get(currency_code.upper(), 2)

    def balance_of(self, account_id: str, currency_code: str) -> Decimal:
        code = currency_code.upper()
        return self._balances.get(code, {}).get(account_id, ZERO)

    def total_circulating_supply(self, currency_code: str) -> Decimal:
        """Sum of all non-systemic (non-void) account balances for `currency_code`."""
        code = currency_code.upper()
        accts = self._balances.get(code, {})
        total = ZERO
        for acct_id, bal in accts.items():
            if acct_id in (ISSUANCE_VOID, RETIREMENT_VOID):
                continue
            total += bal
        return quantize_money(total, self.get_precision(code))

    def net_minted_supply(self, currency_code: str) -> Decimal:
        code = currency_code.upper()
        return quantize_money(
            self._minted.get(code, ZERO) - self._burned.get(code, ZERO),
            self.get_precision(code),
        )

    @property
    def entries(self) -> List[LedgerEntry]:
        return list(self._entries)

    def _next_id(self) -> str:
        self._seq += 1
        return f"LED-{self._seq:06d}"

    def _ensure_currency(self, currency_code: str) -> str:
        code = currency_code.upper()
        if code not in self._balances:
            self.register_currency(code, self._precisions.get(code, 2))
        return code

    def record_mint(
        self,
        *,
        tick: int,
        currency_code: str,
        amount: DecimalLike,
        destination: str,
        reason: str,
        metadata: Optional[Mapping[str, str]] = None,
    ) -> LedgerEntry:
        code = self._ensure_currency(currency_code)
        amt = quantize_money(amount, self.get_precision(code))
        if amt <= ZERO:
            raise ConservationViolationError(f"MINT amount must be positive, got {amt}.")
        if destination in (ISSUANCE_VOID, RETIREMENT_VOID):
            raise ConservationViolationError("Cannot mint directly into a systemic void account.")
        self._balances[code][destination] = self._balances[code].get(destination, ZERO) + amt
        self._minted[code] += amt
        entry = LedgerEntry(
            entry_id=self._next_id(),
            tick=tick,
            entry_type="MINT",
            currency_code=code,
            amount=amt,
            origin=ISSUANCE_VOID,
            destination=destination,
            reason=reason,
            metadata=dict(metadata or {}),
        )
        self._entries.append(entry)
        self.validate_conservation(code)
        return entry

    def record_burn(
        self,
        *,
        tick: int,
        currency_code: str,
        amount: DecimalLike,
        origin: str,
        reason: str,
        metadata: Optional[Mapping[str, str]] = None,
    ) -> LedgerEntry:
        code = self._ensure_currency(currency_code)
        amt = quantize_money(amount, self.get_precision(code))
        if amt <= ZERO:
            raise ConservationViolationError(f"BURN amount must be positive, got {amt}.")
        current = self._balances[code].get(origin, ZERO)
        if current < amt:
            raise ConservationViolationError(
                f"Insufficient balance to burn {amt} {code} from {origin} (has {current})."
            )
        self._balances[code][origin] = current - amt
        self._burned[code] += amt
        entry = LedgerEntry(
            entry_id=self._next_id(),
            tick=tick,
            entry_type="BURN",
            currency_code=code,
            amount=amt,
            origin=origin,
            destination=RETIREMENT_VOID,
            reason=reason,
            metadata=dict(metadata or {}),
        )
        self._entries.append(entry)
        self.validate_conservation(code)
        return entry

    def record_transfer(
        self,
        *,
        tick: int,
        currency_code: str,
        amount: DecimalLike,
        origin: str,
        destination: str,
        reason: str,
        entry_type: str = "TRANSFER",
        allow_negative_origin: bool = False,
        metadata: Optional[Mapping[str, str]] = None,
    ) -> LedgerEntry:
        if entry_type not in VALID_ENTRY_TYPES or entry_type in ("MINT", "BURN"):
            raise ConservationViolationError(f"Invalid transfer entry_type: {entry_type!r}.")
        if origin == destination:
            raise ConservationViolationError("Origin and destination cannot be identical.")
        if origin in (ISSUANCE_VOID, RETIREMENT_VOID) or destination in (ISSUANCE_VOID, RETIREMENT_VOID):
            raise ConservationViolationError(
                "Use record_mint/record_burn for systemic issuance/retirement boundary transfers."
            )
        code = self._ensure_currency(currency_code)
        amt = quantize_money(amount, self.get_precision(code))
        if amt <= ZERO:
            raise ConservationViolationError(f"Transfer amount must be positive, got {amt}.")
        cur_origin = self._balances[code].get(origin, ZERO)
        if not allow_negative_origin and cur_origin < amt:
            raise ConservationViolationError(
                f"Insufficient funds in {origin} for {amt} {code} (has {cur_origin})."
            )
        self._balances[code][origin] = cur_origin - amt
        self._balances[code][destination] = self._balances[code].get(destination, ZERO) + amt
        entry = LedgerEntry(
            entry_id=self._next_id(),
            tick=tick,
            entry_type=entry_type,
            currency_code=code,
            amount=amt,
            origin=origin,
            destination=destination,
            reason=reason,
            metadata=dict(metadata or {}),
        )
        self._entries.append(entry)
        self.validate_conservation(code)
        return entry

    def record_fx_conversion(
        self,
        *,
        tick: int,
        from_currency: str,
        to_currency: str,
        from_amount: DecimalLike,
        to_amount: DecimalLike,
        origin_account: str,
        destination_account: str,
        rate_str: str,
        spread_amount: DecimalLike = ZERO,
        spread_recipient: Optional[str] = None,
        reason: str = "FX conversion",
    ) -> Tuple[LedgerEntry, LedgerEntry]:
        """Record an atomic two-leg FX conversion with full origin -> destination traceability."""
        fc = self._ensure_currency(from_currency)
        tc = self._ensure_currency(to_currency)
        f_amt = quantize_money(from_amount, self.get_precision(fc))
        t_amt = quantize_money(to_amount, self.get_precision(tc))
        sp = quantize_money(spread_amount, self.get_precision(fc))
        if f_amt <= ZERO or t_amt <= ZERO:
            raise ConservationViolationError("FX conversion amounts must be positive.")
        if sp < ZERO or sp >= f_amt:
            raise ConservationViolationError(f"Invalid FX spread amount: {sp}.")
        net_from = f_amt - sp
        clearing_from = f"{FX_CLEARING_PREFIX}{fc}"
        clearing_to = f"{FX_CLEARING_PREFIX}{tc}"
        if sp > ZERO and spread_recipient:
            self.record_transfer(
                tick=tick,
                currency_code=fc,
                amount=sp,
                origin=origin_account,
                destination=spread_recipient,
                reason=f"{reason} (spread fee)",
                entry_type="FX_CONVERT",
                metadata={"leg": "spread", "rate": rate_str},
            )
        else:
            net_from = f_amt
        leg1 = self.record_transfer(
            tick=tick,
            currency_code=fc,
            amount=net_from,
            origin=origin_account,
            destination=clearing_from,
            reason=f"{reason} ({fc}->{tc} @ {rate_str})",
            entry_type="FX_CONVERT",
            metadata={"leg": "sell", "pair": f"{fc}/{tc}", "rate": rate_str},
        )
        # Destination clearing house supplies the target currency; if insufficient, reject
        # unbacked creation so total supply stays strictly conserved.
        clearing_bal = self.balance_of(clearing_to, tc)
        if clearing_bal < t_amt:
            # Roll back leg1 to keep atomic conservation
            self._rollback_last_entry()
            if sp > ZERO and spread_recipient:
                self._rollback_last_entry()
            raise ConservationViolationError(
                f"FX clearing reserve for {tc} insufficient: need {t_amt}, have {clearing_bal}. "
                "Unrecorded money creation is blocked."
            )
        leg2 = self.record_transfer(
            tick=tick,
            currency_code=tc,
            amount=t_amt,
            origin=clearing_to,
            destination=destination_account,
            reason=f"{reason} ({fc}->{tc} @ {rate_str})",
            entry_type="FX_CONVERT",
            metadata={"leg": "buy", "pair": f"{fc}/{tc}", "rate": rate_str},
        )
        return leg1, leg2

    def _rollback_last_entry(self) -> None:
        if not self._entries:
            return
        last = self._entries.pop()
        code = last.currency_code
        if last.entry_type == "MINT":
            self._balances[code][last.destination] -= last.amount
            self._minted[code] -= last.amount
        elif last.entry_type == "BURN":
            self._balances[code][last.origin] += last.amount
            self._burned[code] -= last.amount
        else:
            self._balances[code][last.origin] += last.amount
            self._balances[code][last.destination] -= last.amount

    def inject_unrecorded_tamper_for_test(self, account_id: str, currency_code: str, delta: DecimalLike) -> None:
        """Deliberately bypass the ledger so tests can prove `validate_conservation` catches leaks."""
        code = self._ensure_currency(currency_code)
        d = to_decimal(delta, label="tamper_delta")
        self._balances[code][account_id] = self._balances[code].get(account_id, ZERO) + d

    def validate_conservation(self, currency_code: Optional[str] = None) -> bool:
        """Validate that circulating supply == net minted AND matches replay of every ledger entry."""
        codes = [currency_code.upper()] if currency_code else sorted(self._balances.keys())
        for code in codes:
            circ = self.total_circulating_supply(code)
            expected = self.net_minted_supply(code)
            if circ != expected:
                raise ConservationViolationError(
                    f"Conservation violation in {code}: circulating={circ} != net_minted={expected} "
                    f"(drift={circ - expected})."
                )
            # Replay ledger strictly from origin -> destination to verify zero unrecorded mutations
            replay: Dict[str, Decimal] = {}
            for entry in self._entries:
                if entry.currency_code != code:
                    continue
                if entry.origin not in (ISSUANCE_VOID, RETIREMENT_VOID):
                    replay[entry.origin] = replay.get(entry.origin, ZERO) - entry.amount
                if entry.destination not in (ISSUANCE_VOID, RETIREMENT_VOID):
                    replay[entry.destination] = replay.get(entry.destination, ZERO) + entry.amount
            precision = self.get_precision(code)
            all_accts = set(self._balances.get(code, {}).keys()) | set(replay.keys())
            for acct in all_accts:
                if acct in (ISSUANCE_VOID, RETIREMENT_VOID):
                    continue
                actual_b = quantize_money(self._balances[code].get(acct, ZERO), precision)
                replay_b = quantize_money(replay.get(acct, ZERO), precision)
                if actual_b != replay_b:
                    raise ConservationViolationError(
                        f"Ledger replay mismatch for {acct} ({code}): "
                        f"balance={actual_b} != replay={replay_b}."
                    )
        return True

    def snapshot(self) -> Dict[str, Any]:
        return deepcopy(self.to_dict())

    def restore(self, snap: Mapping[str, Any]) -> None:
        restored = MonetaryLedger.from_dict(snap)
        self._precisions = restored._precisions
        self._balances = restored._balances
        self._entries = restored._entries
        self._minted = restored._minted
        self._burned = restored._burned
        self._seq = restored._seq

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "precisions": dict(self._precisions),
            "balances": {
                code: {acct: dec_to_str(bal) for acct, bal in accts.items()}
                for code, accts in self._balances.items()
            },
            "minted": {code: dec_to_str(val) for code, val in self._minted.items()},
            "burned": {code: dec_to_str(val) for code, val in self._burned.items()},
            "seq": self._seq,
            "entries": [e.to_dict() for e in self._entries],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "MonetaryLedger":
        ledger = cls(precisions={k: int(v) for k, v in data.get("precisions", {}).items()})
        ledger._balances = {
            code: {acct: to_decimal(bal, label="balance") for acct, bal in accts.items()}
            for code, accts in data.get("balances", {}).items()
        }
        ledger._minted = {code: to_decimal(val, label="minted") for code, val in data.get("minted", {}).items()}
        ledger._burned = {code: to_decimal(val, label="burned") for code, val in data.get("burned", {}).items()}
        ledger._seq = int(data.get("seq", 0))
        ledger._entries = [LedgerEntry.from_dict(e) for e in data.get("entries", [])]
        return ledger
