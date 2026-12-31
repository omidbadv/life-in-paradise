"""Section C: Art Market — auctions, valuation, collectors, provenance, resale, insurance."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .models import ZERO, dec_str, require_positive, to_decimal
from .visual_arts import ArtistProfile, Artwork


@dataclass
class CollectorNPC:
    """Fictional NPC art collector."""

    collector_id: str
    name: str
    budget: Decimal
    preferred_styles: List[str] = field(default_factory=list)
    owned_artwork_ids: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.budget = to_decimal(self.budget)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "collector_id": self.collector_id,
            "name": self.name,
            "budget": dec_str(self.budget),
            "preferred_styles": list(self.preferred_styles),
            "owned_artwork_ids": list(self.owned_artwork_ids),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CollectorNPC":
        return cls(
            collector_id=data["collector_id"],
            name=data["name"],
            budget=to_decimal(data["budget"]),
            preferred_styles=list(data.get("preferred_styles", [])),
            owned_artwork_ids=list(data.get("owned_artwork_ids", [])),
        )


@dataclass
class AuctionListing:
    """Fictional auction house listing for an artwork."""

    auction_id: str
    house_name: str
    artwork_id: str
    reserve_price: Decimal
    current_bid: Decimal = field(default_factory=lambda: Decimal("0.00"))
    highest_bidder_id: Optional[str] = None
    bids: List[Dict[str, str]] = field(default_factory=list)
    status: str = "open"  # open | sold | unsold

    def __post_init__(self) -> None:
        self.reserve_price = require_positive(self.reserve_price, "reserve price")
        self.current_bid = to_decimal(self.current_bid)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "auction_id": self.auction_id,
            "house_name": self.house_name,
            "artwork_id": self.artwork_id,
            "reserve_price": dec_str(self.reserve_price),
            "current_bid": dec_str(self.current_bid),
            "highest_bidder_id": self.highest_bidder_id,
            "bids": list(self.bids),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuctionListing":
        return cls(
            auction_id=data["auction_id"],
            house_name=data["house_name"],
            artwork_id=data["artwork_id"],
            reserve_price=to_decimal(data["reserve_price"]),
            current_bid=to_decimal(data.get("current_bid", "0.00")),
            highest_bidder_id=data.get("highest_bidder_id"),
            bids=list(data.get("bids", [])),
            status=data.get("status", "open"),
        )


@dataclass
class ArtworkContract:
    """Artistic contract covering display rights, royalties, or exclusive licensing."""

    contract_id: str
    artwork_id: str
    artist_id: str
    counterparty_id: str
    contract_type: str  # display_loan | exclusive_sale | licensing
    fee: Decimal
    royalty_rate: Decimal = field(default_factory=lambda: Decimal("0.10"))
    status: str = "active"

    def __post_init__(self) -> None:
        self.fee = require_positive(self.fee, "contract fee")
        self.royalty_rate = to_decimal(self.royalty_rate)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_id": self.contract_id,
            "artwork_id": self.artwork_id,
            "artist_id": self.artist_id,
            "counterparty_id": self.counterparty_id,
            "contract_type": self.contract_type,
            "fee": dec_str(self.fee),
            "royalty_rate": dec_str(self.royalty_rate),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ArtworkContract":
        return cls(
            contract_id=data["contract_id"],
            artwork_id=data["artwork_id"],
            artist_id=data["artist_id"],
            counterparty_id=data["counterparty_id"],
            contract_type=data["contract_type"],
            fee=to_decimal(data["fee"]),
            royalty_rate=to_decimal(data.get("royalty_rate", "0.10")),
            status=data.get("status", "active"),
        )


@dataclass
class InsurancePolicy:
    """In-game artwork insurance policy."""

    policy_id: str
    artwork_id: str
    holder_id: str
    insured_value: Decimal
    annual_premium: Decimal
    active: bool = True

    def __post_init__(self) -> None:
        self.insured_value = require_positive(self.insured_value, "insured value")
        self.annual_premium = require_positive(self.annual_premium, "annual premium")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "artwork_id": self.artwork_id,
            "holder_id": self.holder_id,
            "insured_value": dec_str(self.insured_value),
            "annual_premium": dec_str(self.annual_premium),
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InsurancePolicy":
        return cls(
            policy_id=data["policy_id"],
            artwork_id=data["artwork_id"],
            holder_id=data["holder_id"],
            insured_value=to_decimal(data["insured_value"]),
            annual_premium=to_decimal(data["annual_premium"]),
            active=bool(data.get("active", True)),
        )


class ArtMarketSystem:
    """Valuation engine, fictional auctions, provenance tracking, resale, and insurance."""

    def __init__(self) -> None:
        self.collectors: Dict[str, CollectorNPC] = {}
        self.auctions: Dict[str, AuctionListing] = {}
        self.contracts: Dict[str, ArtworkContract] = {}
        self.insurance_policies: Dict[str, InsurancePolicy] = {}
        self.transactions: List[Dict[str, str]] = []
        self.house_commission_rate: Decimal = Decimal("0.10")
        self.resale_royalty_rate: Decimal = Decimal("0.08")
        self.insurance_rate: Decimal = Decimal("0.025")

    def register_collector(self, collector: CollectorNPC) -> CollectorNPC:
        self.collectors[collector.collector_id] = collector
        return collector

    def evaluate_artwork(
        self,
        artwork: Artwork,
        artist: Optional[ArtistProfile] = None,
    ) -> Decimal:
        """Compute dynamic market valuation using Decimal arithmetic."""
        quality_mult = Decimal("0.70") + (Decimal(str(round(artwork.quality_score, 2))) / Decimal("100.00"))
        fame_mult = Decimal("1.00") + (Decimal(str(round(artwork.fame, 2))) / Decimal("120.00"))
        display_bonus = Decimal("1.15") if artwork.on_public_display else Decimal("1.00")
        rep_bonus = Decimal("1.00")
        if artist is not None:
            rep_bonus = Decimal("1.00") + (Decimal(str(round(artist.reputation, 2))) / Decimal("200.00"))
        provenance_bonus = Decimal("1.00") + (Decimal(str(max(0, len(artwork.provenance) - 1))) * Decimal("0.05"))
        valuation = artwork.base_value * quality_mult * fame_mult * display_bonus * rep_bonus * provenance_bonus
        return to_decimal(valuation)

    def create_auction(
        self,
        auction_id: str,
        house_name: str,
        artwork: Artwork,
        reserve_price: Decimal,
    ) -> AuctionListing:
        listing = AuctionListing(
            auction_id=auction_id,
            house_name=house_name,
            artwork_id=artwork.artwork_id,
            reserve_price=reserve_price,
        )
        self.auctions[auction_id] = listing
        return listing

    def place_bid(self, auction_id: str, bidder_id: str, amount: Decimal) -> AuctionListing:
        listing = self.auctions[auction_id]
        if listing.status != "open":
            raise ValueError(f"Auction {auction_id} is closed")
        bid_val = require_positive(amount, "bid amount")
        if bid_val <= listing.current_bid:
            raise ValueError(f"Bid {bid_val} must exceed current bid {listing.current_bid}")
        if bidder_id in self.collectors and self.collectors[bidder_id].budget < bid_val:
            raise ValueError(f"Collector {bidder_id} has insufficient budget")
        listing.current_bid = bid_val
        listing.highest_bidder_id = bidder_id
        listing.bids.append({"bidder_id": bidder_id, "amount": dec_str(bid_val)})
        return listing

    def close_auction(
        self,
        auction_id: str,
        artwork: Artwork,
        artist: ArtistProfile,
        year: int,
    ) -> Dict[str, Any]:
        listing = self.auctions[auction_id]
        if listing.status != "open":
            raise ValueError(f"Auction {auction_id} already closed")
        if not listing.highest_bidder_id or listing.current_bid < listing.reserve_price:
            listing.status = "unsold"
            return {"status": "unsold", "auction_id": auction_id}

        buyer_id = listing.highest_bidder_id
        sale_price = listing.current_bid
        house_fee = to_decimal(sale_price * self.house_commission_rate)
        artist_proceeds = to_decimal(sale_price - house_fee)

        if buyer_id in self.collectors:
            collector = self.collectors[buyer_id]
            collector.budget = to_decimal(collector.budget - sale_price)
            if artwork.artwork_id not in collector.owned_artwork_ids:
                collector.owned_artwork_ids.append(artwork.artwork_id)

        artwork.owner_id = buyer_id
        artwork.fame = min(100.0, artwork.fame + 10.0)
        artwork.provenance.append(
            {
                "event": "auction_sale",
                "owner_id": buyer_id,
                "price": dec_str(sale_price),
                "year": year,
                "notes": f"Sold at {listing.house_name} ({auction_id})",
            }
        )
        artist.record_income(artist_proceeds, f"auction {auction_id} net of house fee")
        listing.status = "sold"

        tx = {
            "type": "auction_sale",
            "auction_id": auction_id,
            "artwork_id": artwork.artwork_id,
            "buyer_id": buyer_id,
            "sale_price": dec_str(sale_price),
            "house_fee": dec_str(house_fee),
            "artist_proceeds": dec_str(artist_proceeds),
        }
        self.transactions.append(tx)
        return {"status": "sold", **tx}

    def direct_sale(
        self,
        artwork: Artwork,
        buyer_id: str,
        price: Decimal,
        year: int,
        artist: Optional[ArtistProfile] = None,
    ) -> Dict[str, str]:
        """Execute a direct primary or secondary resale market transaction."""
        sale_price = require_positive(price, "sale price")
        previous_owner = artwork.owner_id
        is_resale = previous_owner != artwork.artist_id
        royalty = ZERO
        if is_resale and artist is not None:
            royalty = to_decimal(sale_price * self.resale_royalty_rate)
            artist.record_income(royalty, f"resale royalty {artwork.artwork_id}")
        elif not is_resale and artist is not None:
            artist.record_income(sale_price, f"primary sale {artwork.artwork_id}")

        if previous_owner in self.collectors and artwork.artwork_id in self.collectors[previous_owner].owned_artwork_ids:
            self.collectors[previous_owner].owned_artwork_ids.remove(artwork.artwork_id)
            self.collectors[previous_owner].budget = to_decimal(
                self.collectors[previous_owner].budget + (sale_price - royalty)
            )
        if buyer_id in self.collectors:
            buyer = self.collectors[buyer_id]
            if buyer.budget < sale_price:
                raise ValueError(f"Collector {buyer_id} cannot afford {sale_price}")
            buyer.budget = to_decimal(buyer.budget - sale_price)
            if artwork.artwork_id not in buyer.owned_artwork_ids:
                buyer.owned_artwork_ids.append(artwork.artwork_id)

        artwork.owner_id = buyer_id
        artwork.fame = min(100.0, artwork.fame + (5.0 if is_resale else 3.0))
        artwork.provenance.append(
            {
                "event": "secondary_resale" if is_resale else "direct_sale",
                "owner_id": buyer_id,
                "previous_owner": previous_owner,
                "price": dec_str(sale_price),
                "year": year,
                "notes": "Verified ownership transfer",
            }
        )
        tx = {
            "type": "secondary_resale" if is_resale else "direct_sale",
            "artwork_id": artwork.artwork_id,
            "previous_owner": previous_owner,
            "buyer_id": buyer_id,
            "sale_price": dec_str(sale_price),
            "artist_royalty": dec_str(royalty),
        }
        self.transactions.append(tx)
        return tx

    def insure_artwork(
        self,
        policy_id: str,
        artwork: Artwork,
        holder_id: str,
        artist: Optional[ArtistProfile] = None,
    ) -> InsurancePolicy:
        """Issue an in-game artwork insurance policy priced from Decimal valuation."""
        insured_val = self.evaluate_artwork(artwork, artist)
        premium = to_decimal(insured_val * self.insurance_rate)
        policy = InsurancePolicy(
            policy_id=policy_id,
            artwork_id=artwork.artwork_id,
            holder_id=holder_id,
            insured_value=insured_val,
            annual_premium=premium,
        )
        self.insurance_policies[policy_id] = policy
        return policy

    def sign_contract(
        self,
        contract_id: str,
        artwork: Artwork,
        artist: ArtistProfile,
        counterparty_id: str,
        contract_type: str,
        fee: Decimal,
        royalty_rate: Decimal = Decimal("0.10"),
    ) -> ArtworkContract:
        contract = ArtworkContract(
            contract_id=contract_id,
            artwork_id=artwork.artwork_id,
            artist_id=artist.artist_id,
            counterparty_id=counterparty_id,
            contract_type=contract_type,
            fee=fee,
            royalty_rate=royalty_rate,
        )
        self.contracts[contract_id] = contract
        artist.record_income(contract.fee, f"contract {contract_id}")
        return contract

    def to_dict(self) -> Dict[str, Any]:
        return {
            "collectors": {k: v.to_dict() for k, v in self.collectors.items()},
            "auctions": {k: v.to_dict() for k, v in self.auctions.items()},
            "contracts": {k: v.to_dict() for k, v in self.contracts.items()},
            "insurance_policies": {k: v.to_dict() for k, v in self.insurance_policies.items()},
            "transactions": list(self.transactions),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ArtMarketSystem":
        sys = cls()
        for k, v in data.get("collectors", {}).items():
            sys.collectors[k] = CollectorNPC.from_dict(v)
        for k, v in data.get("auctions", {}).items():
            sys.auctions[k] = AuctionListing.from_dict(v)
        for k, v in data.get("contracts", {}).items():
            sys.contracts[k] = ArtworkContract.from_dict(v)
        for k, v in data.get("insurance_policies", {}).items():
            sys.insurance_policies[k] = InsurancePolicy.from_dict(v)
        sys.transactions = list(data.get("transactions", []))
        return sys
