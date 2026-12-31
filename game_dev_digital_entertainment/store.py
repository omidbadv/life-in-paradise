"""Section D: Digital Game Store & Market.

In-world digital storefront (strictly fictional titles/publishers), Decimal pricing,
discounts, purchases, game subscription pass (Decimal), sales metrics, NPC user
ratings, fictional reviews, studio revenue share (Decimal), and competitive market
dynamics.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .core import D, d_from_str, d_to_str


@dataclass
class UserReview:
    """Fictional NPC player review and rating (1..5 stars)."""

    review_id: str
    game_id: str
    reviewer_name: str
    rating: int  # 1..5
    comment: str
    verified_purchase: bool = True

    def __post_init__(self) -> None:
        if not (1 <= self.rating <= 5):
            raise ValueError("Rating must be between 1 and 5.")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "review_id": self.review_id,
            "game_id": self.game_id,
            "reviewer_name": self.reviewer_name,
            "rating": self.rating,
            "comment": self.comment,
            "verified_purchase": self.verified_purchase,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserReview":
        return cls(
            review_id=data["review_id"],
            game_id=data["game_id"],
            reviewer_name=data["reviewer_name"],
            rating=int(data["rating"]),
            comment=data["comment"],
            verified_purchase=bool(data.get("verified_purchase", True)),
        )


@dataclass
class StoreGameListing:
    """A fictional game listed on the in-world digital storefront."""

    game_id: str
    title: str
    publisher: str
    developer: str
    genre: str
    base_price: Decimal
    discount_percent: Decimal = field(default_factory=lambda: D("0.00"))
    copies_sold: int = 0
    gross_revenue: Decimal = field(default_factory=lambda: D("0.00"))
    studio_revenue: Decimal = field(default_factory=lambda: D("0.00"))
    store_fee_rate: Decimal = field(default_factory=lambda: D("0.20"))
    in_subscription_pass: bool = False
    version: str = "1.0.0"
    reviews: List[UserReview] = field(default_factory=list)
    dlc_price: Decimal = field(default_factory=lambda: D("0.00"))
    dlc_sold: int = 0

    def __post_init__(self) -> None:
        self.base_price = D(self.base_price)
        self.discount_percent = D(self.discount_percent)
        self.gross_revenue = D(self.gross_revenue)
        self.studio_revenue = D(self.studio_revenue)
        self.store_fee_rate = D(self.store_fee_rate)
        self.dlc_price = D(self.dlc_price)

    def current_price(self) -> Decimal:
        factor = Decimal("1.00") - (self.discount_percent / Decimal("100.00"))
        return D(max(Decimal("0.00"), self.base_price * factor))

    def average_rating(self) -> Decimal:
        if not self.reviews:
            return D("0.00")
        total = sum(Decimal(r.rating) for r in self.reviews)
        return D(total / Decimal(len(self.reviews)))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "game_id": self.game_id,
            "title": self.title,
            "publisher": self.publisher,
            "developer": self.developer,
            "genre": self.genre,
            "base_price": d_to_str(self.base_price),
            "discount_percent": d_to_str(self.discount_percent),
            "copies_sold": self.copies_sold,
            "gross_revenue": d_to_str(self.gross_revenue),
            "studio_revenue": d_to_str(self.studio_revenue),
            "store_fee_rate": d_to_str(self.store_fee_rate),
            "in_subscription_pass": self.in_subscription_pass,
            "version": self.version,
            "reviews": [r.to_dict() for r in self.reviews],
            "dlc_price": d_to_str(self.dlc_price),
            "dlc_sold": self.dlc_sold,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StoreGameListing":
        return cls(
            game_id=data["game_id"],
            title=data["title"],
            publisher=data["publisher"],
            developer=data["developer"],
            genre=data["genre"],
            base_price=d_from_str(data["base_price"]),
            discount_percent=d_from_str(data.get("discount_percent", "0.00")),
            copies_sold=int(data.get("copies_sold", 0)),
            gross_revenue=d_from_str(data.get("gross_revenue", "0.00")),
            studio_revenue=d_from_str(data.get("studio_revenue", "0.00")),
            store_fee_rate=d_from_str(data.get("store_fee_rate", "0.20")),
            in_subscription_pass=bool(data.get("in_subscription_pass", False)),
            version=data.get("version", "1.0.0"),
            reviews=[UserReview.from_dict(r) for r in data.get("reviews", [])],
            dlc_price=d_from_str(data.get("dlc_price", "0.00")),
            dlc_sold=int(data.get("dlc_sold", 0)),
        )


@dataclass
class DigitalGameStore:
    """In-world digital storefront managing sales, discounts, subscriptions, and competition."""

    store_name: str
    subscription_monthly_price: Decimal = field(default_factory=lambda: D("12.99"))
    subscribers: List[str] = field(default_factory=list)
    listings: Dict[str, StoreGameListing] = field(default_factory=dict)
    total_platform_fees: Decimal = field(default_factory=lambda: D("0.00"))
    subscription_revenue_total: Decimal = field(default_factory=lambda: D("0.00"))
    _review_seq: int = 0

    def __post_init__(self) -> None:
        self.subscription_monthly_price = D(self.subscription_monthly_price)
        self.total_platform_fees = D(self.total_platform_fees)
        self.subscription_revenue_total = D(self.subscription_revenue_total)

    def list_game(self, listing: StoreGameListing) -> StoreGameListing:
        self.listings[listing.game_id] = listing
        return listing

    def set_discount(self, game_id: str, discount_percent: Decimal) -> Decimal:
        listing = self.listings[game_id]
        pct = D(discount_percent)
        if not (Decimal("0.00") <= pct <= Decimal("95.00")):
            raise ValueError("Discount percent must be between 0 and 95.")
        listing.discount_percent = pct
        return listing.current_price()

    def purchase_copies(self, game_id: str, quantity: int = 1) -> Dict[str, Decimal]:
        if quantity < 1:
            raise ValueError("Quantity must be >= 1.")
        listing = self.listings[game_id]
        unit_price = listing.current_price()
        gross = D(unit_price * Decimal(quantity))
        fee = D(gross * listing.store_fee_rate)
        studio_share = D(gross - fee)

        listing.copies_sold += quantity
        listing.gross_revenue = D(listing.gross_revenue + gross)
        listing.studio_revenue = D(listing.studio_revenue + studio_share)
        self.total_platform_fees = D(self.total_platform_fees + fee)
        return {"gross": gross, "platform_fee": fee, "studio_share": studio_share}

    def purchase_dlc(self, game_id: str, quantity: int = 1) -> Dict[str, Decimal]:
        if quantity < 1:
            raise ValueError("Quantity must be >= 1.")
        listing = self.listings[game_id]
        gross = D(listing.dlc_price * Decimal(quantity))
        fee = D(gross * listing.store_fee_rate)
        studio_share = D(gross - fee)

        listing.dlc_sold += quantity
        listing.gross_revenue = D(listing.gross_revenue + gross)
        listing.studio_revenue = D(listing.studio_revenue + studio_share)
        self.total_platform_fees = D(self.total_platform_fees + fee)
        return {"gross": gross, "platform_fee": fee, "studio_share": studio_share}

    def add_subscriber(self, subscriber_name: str, months: int = 1) -> Dict[str, Decimal]:
        if subscriber_name not in self.subscribers:
            self.subscribers.append(subscriber_name)
        gross = D(self.subscription_monthly_price * Decimal(months))
        self.subscription_revenue_total = D(self.subscription_revenue_total + gross)

        # Distribute 60% pool across games marked in_subscription_pass
        eligible = [g for g in self.listings.values() if g.in_subscription_pass]
        studio_pool = D(gross * Decimal("0.60"))
        per_game = D("0.00")
        if eligible:
            per_game = D(studio_pool / Decimal(len(eligible)))
            for g in eligible:
                g.studio_revenue = D(g.studio_revenue + per_game)
        self.total_platform_fees = D(self.total_platform_fees + (gross - (per_game * Decimal(len(eligible)))))
        return {"gross": gross, "per_game_payout": per_game}

    def add_review(
        self,
        game_id: str,
        reviewer_name: str,
        rating: int,
        comment: str,
        verified_purchase: bool = True,
    ) -> UserReview:
        listing = self.listings[game_id]
        self._review_seq += 1
        review = UserReview(
            review_id=f"rev_{self._review_seq:04d}",
            game_id=game_id,
            reviewer_name=reviewer_name,
            rating=rating,
            comment=comment,
            verified_purchase=verified_purchase,
        )
        listing.reviews.append(review)
        return review

    def market_rankings_by_genre(self, genre: Optional[str] = None) -> List[Dict[str, Any]]:
        """Rank listed games by copies_sold and rating to capture competitive dynamics."""
        candidates = list(self.listings.values())
        if genre:
            candidates = [g for g in candidates if g.genre == genre]
        candidates.sort(key=lambda g: (g.copies_sold, g.average_rating()), reverse=True)
        total_copies = sum(g.copies_sold for g in candidates) or 1
        rankings: List[Dict[str, Any]] = []
        for idx, game in enumerate(candidates, start=1):
            share = D((Decimal(game.copies_sold) / Decimal(total_copies)) * Decimal("100.00"))
            rankings.append(
                {
                    "rank": idx,
                    "game_id": game.game_id,
                    "title": game.title,
                    "genre": game.genre,
                    "copies_sold": game.copies_sold,
                    "market_share_pct": d_to_str(share),
                    "average_rating": d_to_str(game.average_rating()),
                    "studio_revenue": d_to_str(game.studio_revenue),
                }
            )
        return rankings

    def to_dict(self) -> Dict[str, Any]:
        return {
            "store_name": self.store_name,
            "subscription_monthly_price": d_to_str(self.subscription_monthly_price),
            "subscribers": list(self.subscribers),
            "listings": {gid: g.to_dict() for gid, g in self.listings.items()},
            "total_platform_fees": d_to_str(self.total_platform_fees),
            "subscription_revenue_total": d_to_str(self.subscription_revenue_total),
            "review_seq": self._review_seq,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DigitalGameStore":
        store = cls(
            store_name=data["store_name"],
            subscription_monthly_price=d_from_str(data.get("subscription_monthly_price", "12.99")),
            subscribers=list(data.get("subscribers", [])),
            listings={
                gid: StoreGameListing.from_dict(g)
                for gid, g in data.get("listings", {}).items()
            },
            total_platform_fees=d_from_str(data.get("total_platform_fees", "0.00")),
            subscription_revenue_total=d_from_str(data.get("subscription_revenue_total", "0.00")),
        )
        store._review_seq = int(data.get("review_seq", 0))
        return store
