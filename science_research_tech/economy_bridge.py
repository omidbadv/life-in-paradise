"""Section J: Economy & Jobs Integration Bridge.

Connects research commercialization, researcher hiring, corporate investment,
scientific service purchases, commissioned research orders, university revenue,
publisher revenue, book market valuation, tech economic value, and new jobs
created by fictional inventions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .core import D, money_from, money_str


@dataclass
class CommissionedResearchOrder:
    order_id: str
    buyer_company_id: str
    center_id: str
    field_id: str
    description: str
    contract_value: Decimal
    status: str = "completed"
    is_fictional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "order_id": self.order_id,
            "buyer_company_id": self.buyer_company_id,
            "center_id": self.center_id,
            "field_id": self.field_id,
            "description": self.description,
            "contract_value": money_str(self.contract_value),
            "status": self.status,
            "is_fictional": self.is_fictional,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CommissionedResearchOrder":
        return cls(
            order_id=str(data["order_id"]),
            buyer_company_id=str(data["buyer_company_id"]),
            center_id=str(data["center_id"]),
            field_id=str(data["field_id"]),
            description=str(data["description"]),
            contract_value=money_from(data["contract_value"]),
            status=str(data.get("status", "completed")),
            is_fictional=bool(data.get("is_fictional", True)),
        )


class EconomyJobsBridge:
    """Tracks economic flows and job creation across science, publishing, and tech."""

    def __init__(self) -> None:
        self.commissioned_orders: Dict[str, CommissionedResearchOrder] = {}
        self.service_purchases: List[Dict[str, Any]] = []
        self.corporate_investments: Decimal = D("0.00")
        self.university_revenue: Decimal = D("0.00")
        self.publisher_revenue: Decimal = D("0.00")
        self.book_market_value: Decimal = D("0.00")
        self.tech_economic_value: Decimal = D("0.00")
        self.researchers_hired_by_industry: int = 0
        self.jobs_created_by_inventions: int = 0
        self.commercialized_product_ids: List[str] = []

    def record_commissioned_order(
        self,
        order_id: str,
        buyer_company_id: str,
        center_id: str,
        field_id: str,
        description: str,
        contract_value: Decimal,
    ) -> CommissionedResearchOrder:
        val = D(contract_value)
        order = CommissionedResearchOrder(
            order_id=order_id,
            buyer_company_id=buyer_company_id,
            center_id=center_id,
            field_id=field_id,
            description=description,
            contract_value=val,
        )
        self.commissioned_orders[order_id] = order
        self.university_revenue = D(self.university_revenue + val)
        return order

    def record_service_purchase(self, buyer_id: str, provider_center_id: str, service: str, amount: Decimal) -> None:
        amt = D(amount)
        self.service_purchases.append(
            {
                "buyer_id": buyer_id,
                "provider_center_id": provider_center_id,
                "service": service,
                "amount": money_str(amt),
                "is_fictional": True,
            }
        )
        self.university_revenue = D(self.university_revenue + amt)

    def record_corporate_investment(self, amount: Decimal) -> Decimal:
        self.corporate_investments = D(self.corporate_investments + D(amount))
        return self.corporate_investments

    def record_researcher_hire(self, count: int = 1) -> int:
        if count <= 0:
            raise ValueError("count must be positive.")
        self.researchers_hired_by_industry += count
        return self.researchers_hired_by_industry

    def record_invention_jobs(self, count: int, product_id: str = "") -> int:
        if count <= 0:
            raise ValueError("count must be positive.")
        self.jobs_created_by_inventions += count
        if product_id and product_id not in self.commercialized_product_ids:
            self.commercialized_product_ids.append(product_id)
        return self.jobs_created_by_inventions

    def sync_valuations(
        self,
        publisher_revenue: Decimal,
        book_market_value: Decimal,
        tech_economic_value: Decimal,
    ) -> None:
        self.publisher_revenue = D(publisher_revenue)
        self.book_market_value = D(book_market_value)
        self.tech_economic_value = D(tech_economic_value)

    def summary(self) -> Dict[str, Any]:
        return {
            "corporate_investments": money_str(self.corporate_investments),
            "university_revenue": money_str(self.university_revenue),
            "publisher_revenue": money_str(self.publisher_revenue),
            "book_market_value": money_str(self.book_market_value),
            "tech_economic_value": money_str(self.tech_economic_value),
            "researchers_hired_by_industry": self.researchers_hired_by_industry,
            "jobs_created_by_inventions": self.jobs_created_by_inventions,
            "commercialized_products_count": len(self.commercialized_product_ids),
            "commissioned_orders_count": len(self.commissioned_orders),
            "service_purchases_count": len(self.service_purchases),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "commissioned_orders": {k: v.to_dict() for k, v in self.commissioned_orders.items()},
            "service_purchases": list(self.service_purchases),
            "corporate_investments": money_str(self.corporate_investments),
            "university_revenue": money_str(self.university_revenue),
            "publisher_revenue": money_str(self.publisher_revenue),
            "book_market_value": money_str(self.book_market_value),
            "tech_economic_value": money_str(self.tech_economic_value),
            "researchers_hired_by_industry": self.researchers_hired_by_industry,
            "jobs_created_by_inventions": self.jobs_created_by_inventions,
            "commercialized_product_ids": list(self.commercialized_product_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EconomyJobsBridge":
        b = cls()
        b.commissioned_orders = {
            k: CommissionedResearchOrder.from_dict(v)
            for k, v in data.get("commissioned_orders", {}).items()
        }
        b.service_purchases = list(data.get("service_purchases", []))
        b.corporate_investments = money_from(data.get("corporate_investments", "0.00"))
        b.university_revenue = money_from(data.get("university_revenue", "0.00"))
        b.publisher_revenue = money_from(data.get("publisher_revenue", "0.00"))
        b.book_market_value = money_from(data.get("book_market_value", "0.00"))
        b.tech_economic_value = money_from(data.get("tech_economic_value", "0.00"))
        b.researchers_hired_by_industry = int(data.get("researchers_hired_by_industry", 0))
        b.jobs_created_by_inventions = int(data.get("jobs_created_by_inventions", 0))
        b.commercialized_product_ids = list(data.get("commercialized_product_ids", []))
        return b
