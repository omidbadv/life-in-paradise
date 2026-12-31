"""Section 1: Tax System (authorities, types, brackets, exemptions, evolving rules, anti-double-tax)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

from .core import (
    DoubleTaxationError,
    GeographyRef,
    GovernmentHook,
    ValidationError,
    dec_str,
    quantize_money,
    quantize_rate,
    to_decimal,
)


class TaxType(str, Enum):
    PERSONAL_INCOME = "personal_income"
    CORPORATE_PROFIT = "corporate_profit"
    SALES_CONSUMPTION = "sales_consumption"
    PROPERTY_ASSET = "property_asset"
    REGULATORY_FEE = "regulatory_fee"


@dataclass
class TaxBracket:
    """A single progressive tax bracket with strict Decimal bounds and rate."""

    lower_bound: Decimal
    upper_bound: Optional[Decimal]
    rate: Decimal

    def __post_init__(self) -> None:
        self.lower_bound = quantize_money(self.lower_bound, "lower_bound")
        if self.upper_bound is not None:
            self.upper_bound = quantize_money(self.upper_bound, "upper_bound")
            if self.upper_bound <= self.lower_bound:
                raise ValidationError("Bracket upper_bound must exceed lower_bound")
        self.rate = quantize_rate(self.rate, "rate")
        if self.rate < Decimal("0") or self.rate > Decimal("1"):
            raise ValidationError("Tax rate must be between 0 and 1 inclusive")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "lower_bound": dec_str(self.lower_bound),
            "upper_bound": dec_str(self.upper_bound) if self.upper_bound is not None else None,
            "rate": dec_str(self.rate),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaxBracket":
        return cls(
            lower_bound=to_decimal(data["lower_bound"], "lower_bound"),
            upper_bound=(
                to_decimal(data["upper_bound"], "upper_bound")
                if data.get("upper_bound") is not None
                else None
            ),
            rate=to_decimal(data["rate"], "rate"),
        )


@dataclass
class TaxRule:
    """Fictional configurable tax rule evolving over game time."""

    rule_id: str
    authority_id: str
    tax_type: TaxType
    currency: str
    effective_from_period: str
    effective_to_period: Optional[str] = None
    exemption_threshold: Decimal = Decimal("0.00")
    flat_rate: Optional[Decimal] = None
    brackets: List[TaxBracket] = field(default_factory=list)
    target_entity_types: List[str] = field(default_factory=list)  # e.g. ["individual", "company"]
    target_sectors: List[str] = field(default_factory=list)
    target_jobs: List[str] = field(default_factory=list)
    description_en: str = ""
    description_fa: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.tax_type, str):
            self.tax_type = TaxType(self.tax_type)
        self.exemption_threshold = quantize_money(
            self.exemption_threshold, "exemption_threshold"
        )
        if self.exemption_threshold < Decimal("0"):
            raise ValidationError("exemption_threshold cannot be negative")
        if self.flat_rate is not None:
            self.flat_rate = quantize_rate(self.flat_rate, "flat_rate")
            if self.flat_rate < Decimal("0") or self.flat_rate > Decimal("1"):
                raise ValidationError("flat_rate must be between 0 and 1 inclusive")
        if self.flat_rate is None and not self.brackets:
            raise ValidationError("TaxRule requires either flat_rate or brackets")
        self.brackets = sorted(self.brackets, key=lambda b: b.lower_bound)

    def applies_to(
        self,
        period: str,
        entity_type: str = "",
        sector: str = "",
        job_title: str = "",
    ) -> bool:
        if period < self.effective_from_period:
            return False
        if self.effective_to_period and period > self.effective_to_period:
            return False
        if self.target_entity_types and entity_type not in self.target_entity_types:
            return False
        if self.target_sectors and sector not in self.target_sectors:
            return False
        if self.target_jobs and job_title not in self.target_jobs:
            return False
        return True

    def calculate(self, gross_base: Any) -> Decimal:
        base = quantize_money(gross_base, "gross_base")
        if base <= self.exemption_threshold:
            return Decimal("0.00")
        taxable = base - self.exemption_threshold
        if self.flat_rate is not None:
            return quantize_money(taxable * self.flat_rate)
        total = Decimal("0.00")
        for bracket in self.brackets:
            if taxable <= bracket.lower_bound:
                break
            cap = bracket.upper_bound if bracket.upper_bound is not None else taxable
            slice_amt = min(taxable, cap) - bracket.lower_bound
            if slice_amt > Decimal("0"):
                total += slice_amt * bracket.rate
        return quantize_money(total)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "authority_id": self.authority_id,
            "tax_type": self.tax_type.value,
            "currency": self.currency,
            "effective_from_period": self.effective_from_period,
            "effective_to_period": self.effective_to_period,
            "exemption_threshold": dec_str(self.exemption_threshold),
            "flat_rate": dec_str(self.flat_rate) if self.flat_rate is not None else None,
            "brackets": [b.to_dict() for b in self.brackets],
            "target_entity_types": list(self.target_entity_types),
            "target_sectors": list(self.target_sectors),
            "target_jobs": list(self.target_jobs),
            "description_en": self.description_en,
            "description_fa": self.description_fa,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaxRule":
        return cls(
            rule_id=data["rule_id"],
            authority_id=data["authority_id"],
            tax_type=TaxType(data["tax_type"]),
            currency=data["currency"],
            effective_from_period=data["effective_from_period"],
            effective_to_period=data.get("effective_to_period"),
            exemption_threshold=to_decimal(
                data.get("exemption_threshold", "0.00"), "exemption_threshold"
            ),
            flat_rate=(
                to_decimal(data["flat_rate"], "flat_rate")
                if data.get("flat_rate") is not None
                else None
            ),
            brackets=[TaxBracket.from_dict(b) for b in data.get("brackets", [])],
            target_entity_types=list(data.get("target_entity_types", [])),
            target_sectors=list(data.get("target_sectors", [])),
            target_jobs=list(data.get("target_jobs", [])),
            description_en=data.get("description_en", ""),
            description_fa=data.get("description_fa", ""),
        )


@dataclass
class TaxAuthority:
    """Fictional tax authority attached to a valid game geography hierarchy."""

    authority_id: str
    name_en: str
    name_fa: str
    geography: GeographyRef
    default_currency: str = "PRD"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "authority_id": self.authority_id,
            "name_en": self.name_en,
            "name_fa": self.name_fa,
            "geography": self.geography.to_dict(),
            "default_currency": self.default_currency,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TaxAuthority":
        return cls(
            authority_id=data["authority_id"],
            name_en=data["name_en"],
            name_fa=data["name_fa"],
            geography=GeographyRef.from_dict(data["geography"]),
            default_currency=data.get("default_currency", "PRD"),
        )


class TaxSystemEngine:
    """Manages fictional tax authorities, evolving rules, calculations, and double-tax prevention."""

    def __init__(self, government_hook: Optional[GovernmentHook] = None) -> None:
        self.government_hook = government_hook
        self.authorities: Dict[str, TaxAuthority] = {}
        self.rules: Dict[str, TaxRule] = {}
        # Anti-double-taxation registry: key = "taxpayer_id|tax_type|tax_base_id|period"
        self.taxed_bases: Set[str] = set()

    @staticmethod
    def _base_key(taxpayer_id: str, tax_type: TaxType, tax_base_id: str, period: str) -> str:
        return f"{taxpayer_id}|{tax_type.value}|{tax_base_id}|{period}"

    def register_authority(self, authority: TaxAuthority) -> None:
        if self.government_hook and not self.government_hook.validate_authority_jurisdiction(
            authority.authority_id, authority.geography
        ):
            raise ValidationError(
                f"Authority {authority.authority_id} rejected by government hook"
            )
        self.authorities[authority.authority_id] = authority

    def add_rule(self, rule: TaxRule) -> None:
        if rule.authority_id not in self.authorities:
            raise ValidationError(f"Unknown authority_id: {rule.authority_id}")
        self.rules[rule.rule_id] = rule

    def resolve_rule(
        self,
        authority_id: str,
        tax_type: TaxType,
        period: str,
        entity_type: str = "",
        sector: str = "",
        job_title: str = "",
    ) -> TaxRule:
        candidates = [
            r
            for r in self.rules.values()
            if r.authority_id == authority_id
            and r.tax_type == tax_type
            and r.applies_to(period, entity_type=entity_type, sector=sector, job_title=job_title)
        ]
        if not candidates:
            raise ValidationError(
                f"No active tax rule for {authority_id}/{tax_type.value} in period {period}"
            )
        # Prefer most specific (sector/job/entity_type match) and latest effective_from_period
        candidates.sort(
            key=lambda r: (
                bool(r.target_jobs),
                bool(r.target_sectors),
                bool(r.target_entity_types),
                r.effective_from_period,
            ),
            reverse=True,
        )
        return candidates[0]

    def calculate_tax(
        self,
        authority_id: str,
        tax_type: TaxType,
        gross_base: Any,
        period: str,
        entity_type: str = "",
        sector: str = "",
        job_title: str = "",
    ) -> Tuple[TaxRule, Decimal]:
        rule = self.resolve_rule(
            authority_id, tax_type, period, entity_type=entity_type, sector=sector, job_title=job_title
        )
        return rule, rule.calculate(gross_base)

    def assert_and_mark_taxed(
        self, taxpayer_id: str, tax_type: TaxType, tax_base_id: str, period: str
    ) -> str:
        key = self._base_key(taxpayer_id, tax_type, tax_base_id, period)
        if key in self.taxed_bases:
            raise DoubleTaxationError(
                f"Double taxation prevented for {taxpayer_id} / {tax_type.value} / {tax_base_id} / {period}"
            )
        self.taxed_bases.add(key)
        return key

    def is_base_taxed(
        self, taxpayer_id: str, tax_type: TaxType, tax_base_id: str, period: str
    ) -> bool:
        return self._base_key(taxpayer_id, tax_type, tax_base_id, period) in self.taxed_bases

    def to_dict(self) -> Dict[str, Any]:
        return {
            "authorities": {k: v.to_dict() for k, v in self.authorities.items()},
            "rules": {k: v.to_dict() for k, v in self.rules.items()},
            "taxed_bases": sorted(self.taxed_bases),
        }

    @classmethod
    def from_dict(
        cls, data: Dict[str, Any], government_hook: Optional[GovernmentHook] = None
    ) -> "TaxSystemEngine":
        engine = cls(government_hook=government_hook)
        for k, v in data.get("authorities", {}).items():
            engine.authorities[k] = TaxAuthority.from_dict(v)
        for k, v in data.get("rules", {}).items():
            engine.rules[k] = TaxRule.from_dict(v)
        engine.taxed_bases = set(data.get("taxed_bases", []))
        return engine
