"""Section G: Culinary Arts & Food Industry — chefs, fictional recipes, competitions, P&L.

ALL recipes, restaurants, and artisanal food labels are strictly fictional / in-world.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List

from .models import ZERO, clamp_score, dec_str, require_positive, to_decimal


@dataclass
class FictionalRecipe:
    """Strictly fictional / in-world recipe."""

    recipe_id: str
    name: str
    regional_cuisine: str
    ingredients: List[str]
    ingredient_cost: Decimal
    menu_price: Decimal
    is_artisanal: bool = False
    description: str = ""

    def __post_init__(self) -> None:
        self.ingredient_cost = require_positive(self.ingredient_cost, "ingredient cost")
        self.menu_price = require_positive(self.menu_price, "menu price")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "recipe_id": self.recipe_id,
            "name": self.name,
            "regional_cuisine": self.regional_cuisine,
            "ingredients": list(self.ingredients),
            "ingredient_cost": dec_str(self.ingredient_cost),
            "menu_price": dec_str(self.menu_price),
            "is_artisanal": self.is_artisanal,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FictionalRecipe":
        return cls(
            recipe_id=data["recipe_id"],
            name=data["name"],
            regional_cuisine=data["regional_cuisine"],
            ingredients=list(data.get("ingredients", [])),
            ingredient_cost=to_decimal(data["ingredient_cost"]),
            menu_price=to_decimal(data["menu_price"]),
            is_artisanal=bool(data.get("is_artisanal", False)),
            description=data.get("description", ""),
        )


@dataclass
class ChefNPC:
    """NPC chef with culinary school training and reputation."""

    chef_id: str
    name: str
    specialty_cuisine: str
    skill: float = 55.0
    reputation: float = 35.0
    school_completed: bool = False

    def __post_init__(self) -> None:
        self.skill = clamp_score(self.skill)
        self.reputation = clamp_score(self.reputation)

    def complete_culinary_school(self, program_name: str) -> Dict[str, Any]:
        self.school_completed = True
        self.skill = clamp_score(self.skill + 15.0)
        self.reputation = clamp_score(self.reputation + 10.0)
        return {
            "chef_id": self.chef_id,
            "program_name": program_name,
            "skill": self.skill,
            "reputation": self.reputation,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chef_id": self.chef_id,
            "name": self.name,
            "specialty_cuisine": self.specialty_cuisine,
            "skill": self.skill,
            "reputation": self.reputation,
            "school_completed": self.school_completed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChefNPC":
        return cls(
            chef_id=data["chef_id"],
            name=data["name"],
            specialty_cuisine=data["specialty_cuisine"],
            skill=float(data.get("skill", 55.0)),
            reputation=float(data.get("reputation", 35.0)),
            school_completed=bool(data.get("school_completed", False)),
        )


@dataclass
class SpecialtyRestaurant:
    """Specialty restaurant with custom menu and Decimal revenue/expense P&L tracking."""

    restaurant_id: str
    name: str
    head_chef_id: str
    regional_cuisine: str
    kitchen_grade: str = "Professional"
    menu_recipe_ids: List[str] = field(default_factory=list)
    revenue: Decimal = field(default_factory=lambda: Decimal("0.00"))
    expenses: Decimal = field(default_factory=lambda: Decimal("0.00"))
    ratings: List[float] = field(default_factory=list)
    orders_served: int = 0

    def __post_init__(self) -> None:
        self.revenue = to_decimal(self.revenue)
        self.expenses = to_decimal(self.expenses)

    @property
    def net_profit(self) -> Decimal:
        return to_decimal(self.revenue - self.expenses)

    @property
    def average_rating(self) -> float:
        if not self.ratings:
            return 0.0
        return round(sum(self.ratings) / len(self.ratings), 2)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "restaurant_id": self.restaurant_id,
            "name": self.name,
            "head_chef_id": self.head_chef_id,
            "regional_cuisine": self.regional_cuisine,
            "kitchen_grade": self.kitchen_grade,
            "menu_recipe_ids": list(self.menu_recipe_ids),
            "revenue": dec_str(self.revenue),
            "expenses": dec_str(self.expenses),
            "ratings": list(self.ratings),
            "orders_served": self.orders_served,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SpecialtyRestaurant":
        return cls(
            restaurant_id=data["restaurant_id"],
            name=data["name"],
            head_chef_id=data["head_chef_id"],
            regional_cuisine=data["regional_cuisine"],
            kitchen_grade=data.get("kitchen_grade", "Professional"),
            menu_recipe_ids=list(data.get("menu_recipe_ids", [])),
            revenue=to_decimal(data.get("revenue", "0.00")),
            expenses=to_decimal(data.get("expenses", "0.00")),
            ratings=list(data.get("ratings", [])),
            orders_served=int(data.get("orders_served", 0)),
        )


class CulinaryArtsSystem:
    """Manages chefs, fictional recipes, restaurants, competitions, festivals, and P&L."""

    def __init__(self) -> None:
        self.chefs: Dict[str, ChefNPC] = {}
        self.recipes: Dict[str, FictionalRecipe] = {}
        self.restaurants: Dict[str, SpecialtyRestaurant] = {}
        self.competitions: List[Dict[str, str]] = []
        self.festivals: List[Dict[str, str]] = []

    def register_chef(self, chef: ChefNPC) -> ChefNPC:
        self.chefs[chef.chef_id] = chef
        return chef

    def register_recipe(self, recipe: FictionalRecipe) -> FictionalRecipe:
        self.recipes[recipe.recipe_id] = recipe
        return recipe

    def register_restaurant(self, restaurant: SpecialtyRestaurant) -> SpecialtyRestaurant:
        self.restaurants[restaurant.restaurant_id] = restaurant
        return restaurant

    def record_operating_expense(self, restaurant_id: str, amount: Decimal, label: str = "overhead") -> Decimal:
        rest = self.restaurants[restaurant_id]
        cost = require_positive(amount, f"expense ({label})")
        rest.expenses = to_decimal(rest.expenses + cost)
        return rest.expenses

    def serve_order(
        self,
        restaurant_id: str,
        recipe_id: str,
        quantity: int = 1,
        rating: float = 4.5,
    ) -> Dict[str, Any]:
        if quantity <= 0:
            raise ValueError("Order quantity must be positive")
        rest = self.restaurants[restaurant_id]
        recipe = self.recipes[recipe_id]
        order_revenue = to_decimal(recipe.menu_price * quantity)
        order_cost = to_decimal(recipe.ingredient_cost * quantity)
        rest.revenue = to_decimal(rest.revenue + order_revenue)
        rest.expenses = to_decimal(rest.expenses + order_cost)
        rest.orders_served += quantity
        clamped_rating = max(1.0, min(5.0, float(rating)))
        rest.ratings.append(clamped_rating)

        chef = self.chefs.get(rest.head_chef_id)
        if chef:
            if clamped_rating >= 4.0:
                chef.reputation = clamp_score(chef.reputation + 1.0)
            elif clamped_rating < 3.0:
                chef.reputation = clamp_score(chef.reputation - 0.5)

        return {
            "restaurant": rest.name,
            "dish": recipe.name,
            "quantity": quantity,
            "revenue": dec_str(order_revenue),
            "cost": dec_str(order_cost),
            "profit": dec_str(to_decimal(order_revenue - order_cost)),
            "rating": clamped_rating,
            "net_profit_total": dec_str(rest.net_profit),
        }

    def run_cooking_competition(self, title: str, chef_ids: List[str], prize_pool: Decimal) -> Dict[str, str]:
        if not chef_ids:
            raise ValueError("At least one chef required")
        prize = require_positive(prize_pool, "competition prize")
        winner = max((self.chefs[cid] for cid in chef_ids), key=lambda c: c.skill + c.reputation * 0.25)
        winner.reputation = clamp_score(winner.reputation + 8.0)
        rec = {
            "title": title,
            "winner_id": winner.chef_id,
            "winner_name": winner.name,
            "prize_pool": dec_str(prize),
        }
        self.competitions.append(rec)
        return rec

    def host_food_festival(self, title: str, restaurant_ids: List[str], revenue_per_booth: Decimal) -> Dict[str, str]:
        booth_rev = require_positive(revenue_per_booth, "festival revenue")
        total = ZERO
        for rid in restaurant_ids:
            if rid in self.restaurants:
                self.restaurants[rid].revenue = to_decimal(self.restaurants[rid].revenue + booth_rev)
                total = to_decimal(total + booth_rev)
        rec = {"title": title, "booths": str(len(restaurant_ids)), "total_revenue": dec_str(total)}
        self.festivals.append(rec)
        return rec

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chefs": {k: v.to_dict() for k, v in self.chefs.items()},
            "recipes": {k: v.to_dict() for k, v in self.recipes.items()},
            "restaurants": {k: v.to_dict() for k, v in self.restaurants.items()},
            "competitions": list(self.competitions),
            "festivals": list(self.festivals),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CulinaryArtsSystem":
        sys = cls()
        for k, v in data.get("chefs", {}).items():
            sys.chefs[k] = ChefNPC.from_dict(v)
        for k, v in data.get("recipes", {}).items():
            sys.recipes[k] = FictionalRecipe.from_dict(v)
        for k, v in data.get("restaurants", {}).items():
            sys.restaurants[k] = SpecialtyRestaurant.from_dict(v)
        sys.competitions = list(data.get("competitions", []))
        sys.festivals = list(data.get("festivals", []))
        return sys
