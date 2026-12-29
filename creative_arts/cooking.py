"""Cooking & Culinary Arts system (آشپزی) for Life in Paradise."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .accessibility import (
    AnnouncementBuffer,
    QualityTier,
    SkillProgress,
    clamp,
    localized,
    score_to_quality_tier,
)


class CookingMethod(str, Enum):
    """Supported culinary preparation methods."""

    BAKING = "baking"
    FRYING = "frying"
    BOILING = "boiling"
    GRILLING = "grilling"
    STEAMING = "steaming"

    def label(self, lang: str = "fa") -> str:
        mapping = {
            CookingMethod.BAKING: ("پخت در فر", "Baking"),
            CookingMethod.FRYING: ("سرخ کردن", "Frying"),
            CookingMethod.BOILING: ("جوشاندن", "Boiling"),
            CookingMethod.GRILLING: ("کباب کردن", "Grilling"),
            CookingMethod.STEAMING: ("بخارپز کردن", "Steaming"),
        }
        fa, en = mapping[self]
        return localized(fa, en, lang)


@dataclass
class Ingredient:
    """Ingredient definition in the pantry catalog."""

    id: str
    name_fa: str
    name_en: str
    unit: str
    cost: float
    shelf_life_hours: float = 72.0


@dataclass
class KitchenTool:
    """Kitchen utensil or appliance affecting cooking quality."""

    id: str
    name_fa: str
    name_en: str
    quality_bonus: float = 0.0
    cost: float = 0.0


@dataclass
class RecipeStep:
    """Single timed/temperature-controlled step in a recipe."""

    step_index: int
    instruction_fa: str
    instruction_en: str
    method: CookingMethod
    target_temp_c: int
    target_minutes: int
    critical: bool = False


@dataclass
class Recipe:
    """Persian or international dish recipe."""

    id: str
    name_fa: str
    name_en: str
    cuisine: str
    difficulty: int
    method: CookingMethod
    ingredients: dict[str, int]
    required_tools: list[str]
    steps: list[RecipeStep]
    hunger_restore: float
    health_restore: float
    mood_restore: float
    base_price: float
    spoil_hours: float = 24.0


@dataclass
class PreparedDish:
    """A cooked dish stored in inventory/fridge."""

    dish_id: str
    recipe_id: str
    name_fa: str
    name_en: str
    method: CookingMethod
    quality_score: float
    quality_tier: QualityTier
    hunger_restore: float
    health_restore: float
    mood_restore: float
    sale_value: float
    freshness: float = 1.0
    hours_elapsed: float = 0.0
    spoil_hours: float = 24.0
    burnt: bool = False
    prep_notes_fa: str = ""
    prep_notes_en: str = ""

    @property
    def spoiled(self) -> bool:
        return self.freshness <= 0.0

    def describe(self, lang: str = "fa") -> str:
        name = localized(self.name_fa, self.name_en, lang)
        tier = self.quality_tier.label(lang)
        fresh_pct = round(self.freshness * 100)
        if lang == "en":
            status = "spoiled" if self.spoiled else f"{fresh_pct}% fresh"
            return (
                f"{name} ({self.method.label('en')}), quality {self.quality_score:.0f}/100 ({tier}), "
                f"{status}, value {self.sale_value:.0f}."
            )
        status = "فاسد شده" if self.spoiled else f"تازگی {fresh_pct} درصد"
        return (
            f"{name} ({self.method.label('fa')})، کیفیت {self.quality_score:.0f} از ۱۰۰ ({tier})، "
            f"{status}، ارزش {self.sale_value:.0f}."
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "dish_id": self.dish_id,
            "recipe_id": self.recipe_id,
            "name_fa": self.name_fa,
            "name_en": self.name_en,
            "method": self.method.value,
            "quality_score": round(self.quality_score, 2),
            "quality_tier": self.quality_tier.value,
            "hunger_restore": round(self.hunger_restore, 2),
            "health_restore": round(self.health_restore, 2),
            "mood_restore": round(self.mood_restore, 2),
            "sale_value": round(self.sale_value, 2),
            "freshness": round(self.freshness, 4),
            "hours_elapsed": round(self.hours_elapsed, 2),
            "spoil_hours": round(self.spoil_hours, 2),
            "burnt": self.burnt,
            "prep_notes_fa": self.prep_notes_fa,
            "prep_notes_en": self.prep_notes_en,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PreparedDish":
        return cls(
            dish_id=str(data["dish_id"]),
            recipe_id=str(data["recipe_id"]),
            name_fa=str(data["name_fa"]),
            name_en=str(data["name_en"]),
            method=CookingMethod(data["method"]),
            quality_score=float(data["quality_score"]),
            quality_tier=QualityTier(data["quality_tier"]),
            hunger_restore=float(data["hunger_restore"]),
            health_restore=float(data["health_restore"]),
            mood_restore=float(data["mood_restore"]),
            sale_value=float(data["sale_value"]),
            freshness=float(data.get("freshness", 1.0)),
            hours_elapsed=float(data.get("hours_elapsed", 0.0)),
            spoil_hours=float(data.get("spoil_hours", 24.0)),
            burnt=bool(data.get("burnt", False)),
            prep_notes_fa=str(data.get("prep_notes_fa", "")),
            prep_notes_en=str(data.get("prep_notes_en", "")),
        )


DEFAULT_INGREDIENTS: dict[str, Ingredient] = {
    "rice": Ingredient("rice", "برنج ایرانی", "Persian rice", "cup", 4.0, 720.0),
    "saffron": Ingredient("saffron", "زعفران", "Saffron", "pinch", 12.0, 720.0),
    "herbs": Ingredient("herbs", "سبزی قورمه", "Mixed herbs", "bundle", 5.0, 72.0),
    "lamb": Ingredient("lamb", "گوشت گوسفندی", "Lamb", "portion", 14.0, 48.0),
    "beans": Ingredient("beans", "لوبیا قرمز", "Kidney beans", "cup", 3.0, 720.0),
    "dried_lime": Ingredient("dried_lime", "لیمو عمانی", "Dried lime", "piece", 2.0, 720.0),
    "walnut": Ingredient("walnut", "گردو", "Walnuts", "cup", 10.0, 360.0),
    "pomegranate_paste": Ingredient("pomegranate_paste", "رب انار", "Pomegranate molasses", "spoon", 6.0, 720.0),
    "chicken": Ingredient("chicken", "مرغ", "Chicken", "portion", 9.0, 48.0),
    "onion": Ingredient("onion", "پیاز", "Onion", "piece", 1.5, 240.0),
    "flour": Ingredient("flour", "آرد", "Flour", "cup", 2.0, 720.0),
    "butter": Ingredient("butter", "کره", "Butter", "pack", 5.0, 168.0),
    "cheese": Ingredient("cheese", "پنیر موزارلا", "Mozzarella cheese", "cup", 7.0, 120.0),
    "tomato": Ingredient("tomato", "گوجه‌فرنگی", "Tomato", "piece", 2.0, 96.0),
    "noodles": Ingredient("noodles", "نودل رامن", "Ramen noodles", "pack", 4.0, 720.0),
    "egg": Ingredient("egg", "تخم‌مرغ", "Egg", "piece", 1.0, 168.0),
    "broth": Ingredient("broth", "عصاره مرغ", "Broth", "cup", 3.0, 72.0),
}

DEFAULT_TOOLS: dict[str, KitchenTool] = {
    "pot": KitchenTool("pot", "قابلمه چدنی", "Cast-iron pot", quality_bonus=4.0, cost=25.0),
    "pan": KitchenTool("pan", "تابه نچسب", "Non-stick pan", quality_bonus=3.0, cost=20.0),
    "oven": KitchenTool("oven", "فر خانگی", "Home oven", quality_bonus=5.0, cost=120.0),
    "grill": KitchenTool("grill", "منقل زغالی", "Charcoal grill", quality_bonus=6.0, cost=80.0),
    "steamer": KitchenTool("steamer", "بخارپز", "Steamer basket", quality_bonus=4.0, cost=35.0),
    "chef_knife": KitchenTool("chef_knife", "چاقوی سرآشپز", "Chef's knife", quality_bonus=3.0, cost=30.0),
}

DEFAULT_RECIPES: dict[str, Recipe] = {
    "ghormeh_sabzi": Recipe(
        id="ghormeh_sabzi",
        name_fa="قورمه سبزی",
        name_en="Ghormeh Sabzi",
        cuisine="persian",
        difficulty=35,
        method=CookingMethod.BOILING,
        ingredients={"herbs": 2, "lamb": 1, "beans": 1, "dried_lime": 2, "onion": 1},
        required_tools=["pot", "pan"],
        steps=[
            RecipeStep(1, "سبزی‌ها را با حرارت ملایم سرخ کنید.", "Saute mixed herbs gently.", CookingMethod.FRYING, 150, 15, True),
            RecipeStep(2, "گوشت و پیاز را تفت دهید و با لوبیا و لیمو عمانی بجوشانید.", "Simmer lamb, onion, beans, and dried limes.", CookingMethod.BOILING, 95, 90, True),
        ],
        hunger_restore=48.0,
        health_restore=18.0,
        mood_restore=24.0,
        base_price=36.0,
        spoil_hours=36.0,
    ),
    "fesenjan": Recipe(
        id="fesenjan",
        name_fa="خورش فسنجان",
        name_en="Fesenjan",
        cuisine="persian",
        difficulty=45,
        method=CookingMethod.BOILING,
        ingredients={"walnut": 2, "pomegranate_paste": 1, "chicken": 1, "onion": 1},
        required_tools=["pot"],
        steps=[
            RecipeStep(1, "گردوی آسیاب‌شده را آرام تفت دهید.", "Toast ground walnuts slowly.", CookingMethod.FRYING, 140, 10, True),
            RecipeStep(2, "رب انار و مرغ را اضافه کنید و آرام بپزید.", "Add pomegranate molasses and chicken and simmer.", CookingMethod.BOILING, 92, 75, True),
        ],
        hunger_restore=46.0,
        health_restore=16.0,
        mood_restore=28.0,
        base_price=44.0,
        spoil_hours=36.0,
    ),
    "tahdig_saffron": Recipe(
        id="tahdig_saffron",
        name_fa="ته‌دیگ زعفرانی",
        name_en="Saffron Tahdig",
        cuisine="persian",
        difficulty=30,
        method=CookingMethod.STEAMING,
        ingredients={"rice": 2, "saffron": 1, "butter": 1},
        required_tools=["pot", "steamer"],
        steps=[
            RecipeStep(1, "برنج را آبکش کنید و با زعفران دم کنید.", "Parboil rice and infuse with saffron.", CookingMethod.STEAMING, 100, 35, True),
            RecipeStep(2, "کف قابلمه را طلایی و ترد کنید.", "Crisp the bottom layer evenly.", CookingMethod.FRYING, 165, 20, True),
        ],
        hunger_restore=38.0,
        health_restore=10.0,
        mood_restore=26.0,
        base_price=28.0,
        spoil_hours=24.0,
    ),
    "koobideh_kebab": Recipe(
        id="koobideh_kebab",
        name_fa="کباب کوبیده",
        name_en="Koobideh Kebab",
        cuisine="persian",
        difficulty=40,
        method=CookingMethod.GRILLING,
        ingredients={"lamb": 2, "onion": 1, "saffron": 1, "tomato": 2},
        required_tools=["grill"],
        steps=[
            RecipeStep(1, "گوشت و پیاز را ورز دهید و به سیخ بکشید.", "Mix lamb and onion and skewer tightly.", CookingMethod.GRILLING, 200, 8, False),
            RecipeStep(2, "روی منقل زغالی با چرخاندن مداوم کباب کنید.", "Grill over charcoal turning frequently.", CookingMethod.GRILLING, 230, 12, True),
        ],
        hunger_restore=52.0,
        health_restore=14.0,
        mood_restore=25.0,
        base_price=42.0,
        spoil_hours=18.0,
    ),
    "margherita_pizza": Recipe(
        id="margherita_pizza",
        name_fa="پیتزا مارگاریتا",
        name_en="Margherita Pizza",
        cuisine="international",
        difficulty=25,
        method=CookingMethod.BAKING,
        ingredients={"flour": 2, "tomato": 2, "cheese": 1},
        required_tools=["oven"],
        steps=[
            RecipeStep(1, "خمیر را پهن کنید و سس گوجه و پنیر بچینید.", "Stretch dough and top with tomato and mozzarella.", CookingMethod.BAKING, 250, 5, False),
            RecipeStep(2, "در فر داغ تا طلایی شدن لبه بپزید.", "Bake in a hot oven until edges blister.", CookingMethod.BAKING, 260, 11, True),
        ],
        hunger_restore=44.0,
        health_restore=9.0,
        mood_restore=22.0,
        base_price=26.0,
        spoil_hours=20.0,
    ),
    "ramen_bowl": Recipe(
        id="ramen_bowl",
        name_fa="رامن خانگی",
        name_en="Homemade Ramen",
        cuisine="international",
        difficulty=32,
        method=CookingMethod.BOILING,
        ingredients={"noodles": 1, "broth": 2, "egg": 1, "onion": 1},
        required_tools=["pot"],
        steps=[
            RecipeStep(1, "عصاره را آرام بجوشانید.", "Simmer the savory broth.", CookingMethod.BOILING, 95, 25, False),
            RecipeStep(2, "نودل و تخم‌مرغ عسلی را اضافه کنید.", "Cook noodles and soft-boiled egg.", CookingMethod.BOILING, 100, 6, True),
        ],
        hunger_restore=40.0,
        health_restore=13.0,
        mood_restore=20.0,
        base_price=24.0,
        spoil_hours=12.0,
    ),
    "french_croissant": Recipe(
        id="french_croissant",
        name_fa="کروسان فرانسوی",
        name_en="French Croissant",
        cuisine="international",
        difficulty=55,
        method=CookingMethod.BAKING,
        ingredients={"flour": 2, "butter": 2, "egg": 1},
        required_tools=["oven"],
        steps=[
            RecipeStep(1, "لایه کره را در خمیر تا بزنید.", "Laminate chilled butter into the dough.", CookingMethod.BAKING, 18, 25, True),
            RecipeStep(2, "در فر تا پف و رنگ کهربایی بپزید.", "Bake until flaky and golden.", CookingMethod.BAKING, 200, 18, True),
        ],
        hunger_restore=26.0,
        health_restore=6.0,
        mood_restore=24.0,
        base_price=30.0,
        spoil_hours=24.0,
    ),
}


class CookingSystem:
    """Manages culinary recipes, pantry, kitchen tools, cooking quality, spoilage, and catering."""

    def __init__(
        self,
        *,
        rng: random.Random | None = None,
        announcements: AnnouncementBuffer | None = None,
    ) -> None:
        self.rng = rng or random.Random(42)
        self.announcements = announcements or AnnouncementBuffer()
        self.skill = SkillProgress("cooking", "آشپزی", "Cooking")
        self.pantry: dict[str, int] = {
            "rice": 4,
            "saffron": 3,
            "herbs": 4,
            "lamb": 3,
            "beans": 4,
            "dried_lime": 4,
            "walnut": 3,
            "pomegranate_paste": 3,
            "chicken": 3,
            "onion": 6,
            "flour": 5,
            "butter": 4,
            "cheese": 3,
            "tomato": 5,
            "noodles": 4,
            "egg": 6,
            "broth": 4,
        }
        self.owned_tools: list[str] = ["pot", "pan", "oven", "grill", "steamer", "chef_knife"]
        self.dishes: list[PreparedDish] = []
        self._dish_counter: int = 0
        self.total_sales: float = 0.0
        self.total_cooked: int = 0

    def list_recipes(self, cuisine: str | None = None) -> list[Recipe]:
        recipes = list(DEFAULT_RECIPES.values())
        if cuisine:
            return [r for r in recipes if r.cuisine == cuisine]
        return recipes

    def buy_ingredient(self, ingredient_id: str, quantity: int = 1) -> float:
        """Add ingredients to the pantry and return total cost."""
        if ingredient_id not in DEFAULT_INGREDIENTS:
            raise KeyError(f"Unknown ingredient: {ingredient_id}")
        qty = max(1, int(quantity))
        self.pantry[ingredient_id] = self.pantry.get(ingredient_id, 0) + qty
        cost = DEFAULT_INGREDIENTS[ingredient_id].cost * qty
        return round(cost, 2)

    def has_ingredients(self, recipe: Recipe) -> bool:
        return all(self.pantry.get(k, 0) >= v for k, v in recipe.ingredients.items())

    def has_tools(self, recipe: Recipe) -> bool:
        return all(t in self.owned_tools for t in recipe.required_tools)

    def cook_recipe(
        self,
        recipe_id: str,
        *,
        actual_temp_c: int | None = None,
        actual_minutes: int | None = None,
        mood_modifier: float = 0.0,
        lang: str = "fa",
    ) -> tuple[PreparedDish, dict[str, Any]]:
        """Cook a recipe using step temperature/timing control and return the dish + XP info."""
        if recipe_id not in DEFAULT_RECIPES:
            raise KeyError(f"Unknown recipe: {recipe_id}")
        recipe = DEFAULT_RECIPES[recipe_id]
        if not self.has_ingredients(recipe):
            missing = [k for k, v in recipe.ingredients.items() if self.pantry.get(k, 0) < v]
            msg_fa = f"مواد اولیه کافی برای {recipe.name_fa} وجود ندارد."
            msg_en = f"Not enough ingredients for {recipe.name_en}: {', '.join(missing)}."
            self.announcements.emit(msg_fa, msg_en, politeness="assertive", category="cooking")
            raise ValueError(localized(msg_fa, msg_en, lang))
        if not self.has_tools(recipe):
            missing_tools = [t for t in recipe.required_tools if t not in self.owned_tools]
            msg_fa = f"ابزار لازم برای {recipe.name_fa} در دسترس نیست."
            msg_en = f"Missing tools for {recipe.name_en}: {', '.join(missing_tools)}."
            self.announcements.emit(msg_fa, msg_en, politeness="assertive", category="cooking")
            raise ValueError(localized(msg_fa, msg_en, lang))

        # Consume ingredients
        for ing_id, qty in recipe.ingredients.items():
            self.pantry[ing_id] = max(0, self.pantry.get(ing_id, 0) - qty)

        # Evaluate timing/temp against final critical step
        target_step = next((s for s in reversed(recipe.steps) if s.critical), recipe.steps[-1])
        temp_c = target_step.target_temp_c if actual_temp_c is None else int(actual_temp_c)
        minutes = target_step.target_minutes if actual_minutes is None else int(actual_minutes)

        temp_error = abs(temp_c - target_step.target_temp_c)
        time_error = abs(minutes - target_step.target_minutes)

        tool_bonus = sum(DEFAULT_TOOLS[t].quality_bonus for t in recipe.required_tools if t in DEFAULT_TOOLS)
        skill_factor = min(38.0, self.skill.level * 1.6)
        variance = self.rng.uniform(-4.5, 6.5)

        burnt = (temp_c > target_step.target_temp_c + 45) or (minutes > target_step.target_minutes * 1.8)
        raw_score = (
            48.0
            + skill_factor
            + tool_bonus * 0.7
            + mood_modifier * 0.25
            - (recipe.difficulty * 0.35)
            - (temp_error * 0.45)
            - (time_error * 0.9)
            + variance
        )
        score = clamp(8.0 if burnt else raw_score, 0.0, 100.0)
        tier = score_to_quality_tier(score, burnt=burnt)

        mult = 0.25 if burnt else (0.65 + (score / 100.0) * 0.95)
        self._dish_counter += 1
        dish = PreparedDish(
            dish_id=f"dish_{self._dish_counter}",
            recipe_id=recipe.id,
            name_fa=recipe.name_fa,
            name_en=recipe.name_en,
            method=recipe.method,
            quality_score=round(score, 2),
            quality_tier=tier,
            hunger_restore=round(recipe.hunger_restore * mult, 1),
            health_restore=round(recipe.health_restore * (0.2 if burnt else mult), 1),
            mood_restore=round(-12.0 if burnt else recipe.mood_restore * mult, 1),
            sale_value=round(0.0 if burnt else recipe.base_price * (0.5 + score / 75.0), 2),
            spoil_hours=recipe.spoil_hours,
            burnt=burnt,
            prep_notes_fa=f"دما {temp_c} درجه، زمان {minutes} دقیقه ({recipe.method.label('fa')}).",
            prep_notes_en=f"Temp {temp_c}C, time {minutes} min ({recipe.method.label('en')}).",
        )
        self.dishes.append(dish)
        self.total_cooked += 1

        xp_gain = max(6.0, (14.0 + recipe.difficulty * 0.35) * (0.4 if burnt else (0.8 + score / 140.0)))
        xp_info = self.skill.add_xp(xp_gain)

        self.announcements.emit(
            f"{recipe.name_fa} آماده شد! کیفیت: {dish.quality_score:.0f} از ۱۰۰ ({tier.label('fa')}).",
            f"{recipe.name_en} is ready! Quality: {dish.quality_score:.0f}/100 ({tier.label('en')}).",
            politeness="assertive" if burnt or tier == QualityTier.MASTERWORK else "polite",
            category="cooking",
            metadata={"dish_id": dish.dish_id, "quality_tier": tier.value},
        )
        if xp_info["leveled_up"]:
            self.announcements.emit(
                f"تبریک! مهارت آشپزی شما به سطح {xp_info['new_level']} رسید.",
                f"Level up! Cooking reached level {xp_info['new_level']}.",
                politeness="assertive",
                category="skill",
            )
        return dish, xp_info

    def advance_time(self, hours: float) -> list[str]:
        """Age prepared dishes and report newly spoiled dish IDs."""
        newly_spoiled: list[str] = []
        delta = max(0.0, float(hours))
        for dish in self.dishes:
            was_spoiled = dish.spoiled
            dish.hours_elapsed += delta
            dish.freshness = clamp(1.0 - (dish.hours_elapsed / max(1.0, dish.spoil_hours)), 0.0, 1.0)
            if not was_spoiled and dish.spoiled:
                newly_spoiled.append(dish.dish_id)
                self.announcements.emit(
                    f"غذای {dish.name_fa} فاسد شد.",
                    f"{dish.name_en} has spoiled.",
                    politeness="assertive",
                    category="cooking",
                )
        return newly_spoiled

    def eat_dish(self, dish_id: str) -> dict[str, float]:
        """Consume a prepared dish and return hunger/health/mood restoration deltas."""
        dish = self._pop_dish(dish_id)
        if dish.spoiled:
            self.announcements.emit(
                f"{dish.name_fa} فاسد بود و حال شما را بد کرد.",
                f"{dish.name_en} was spoiled and upset your stomach.",
                politeness="assertive",
                category="cooking",
            )
            return {"hunger": 5.0, "health": -18.0, "mood": -20.0}
        self.announcements.emit(
            f"{dish.name_fa} را میل کردید؛ گرسنگی {dish.hunger_restore:.0f} بهبود یافت.",
            f"Ate {dish.name_en}; restored {dish.hunger_restore:.0f} hunger.",
            politeness="polite",
            category="cooking",
        )
        return {
            "hunger": dish.hunger_restore,
            "health": dish.health_restore,
            "mood": dish.mood_restore,
        }

    def sell_dish(self, dish_id: str) -> float:
        """Sell a prepared dish and return payout."""
        dish = self._pop_dish(dish_id)
        if dish.spoiled or dish.burnt:
            payout = 0.0
        else:
            payout = round(dish.sale_value * (0.4 + 0.6 * dish.freshness), 2)
        self.total_sales = round(self.total_sales + payout, 2)
        self.announcements.emit(
            f"{dish.name_fa} به مبلغ {payout:.0f} فروخته شد.",
            f"Sold {dish.name_en} for {payout:.0f}.",
            politeness="polite",
            category="cooking",
        )
        return payout

    def cater_event(self, guest_count: int, recipe_id: str) -> dict[str, Any]:
        """Fulfill a catering order scaled by guest count and cooking skill."""
        if recipe_id not in DEFAULT_RECIPES:
            raise KeyError(f"Unknown recipe: {recipe_id}")
        guests = max(5, int(guest_count))
        recipe = DEFAULT_RECIPES[recipe_id]
        quality = clamp(50.0 + self.skill.level * 1.4 + self.rng.uniform(-6.0, 8.0), 10.0, 100.0)
        tier = score_to_quality_tier(quality)
        payout = round(guests * (recipe.base_price * 0.42) * (0.7 + quality / 120.0), 2)
        self.total_sales = round(self.total_sales + payout, 2)
        xp_info = self.skill.add_xp(12.0 + guests * 0.8)
        self.announcements.emit(
            f"سفارش پذیرایی {recipe.name_fa} برای {guests} مهمان تحویل شد؛ درآمد {payout:.0f}.",
            f"Catered {recipe.name_en} for {guests} guests; earned {payout:.0f}.",
            politeness="polite",
            category="cooking",
        )
        return {
            "recipe_id": recipe_id,
            "guests": guests,
            "quality_score": round(quality, 2),
            "quality_tier": tier.value,
            "payout": payout,
            "xp": xp_info,
        }

    def describe_dish(self, dish_id: str, lang: str = "fa") -> str:
        for dish in self.dishes:
            if dish.dish_id == dish_id:
                return dish.describe(lang)
        raise KeyError(f"Dish not found: {dish_id}")

    def _pop_dish(self, dish_id: str) -> PreparedDish:
        for idx, dish in enumerate(self.dishes):
            if dish.dish_id == dish_id:
                return self.dishes.pop(idx)
        raise KeyError(f"Dish not found: {dish_id}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill": self.skill.to_dict(),
            "pantry": dict(self.pantry),
            "owned_tools": list(self.owned_tools),
            "dishes": [d.to_dict() for d in self.dishes],
            "dish_counter": self._dish_counter,
            "total_sales": round(self.total_sales, 2),
            "total_cooked": self.total_cooked,
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        *,
        rng: random.Random | None = None,
        announcements: AnnouncementBuffer | None = None,
    ) -> "CookingSystem":
        sys = cls(rng=rng, announcements=announcements)
        if "skill" in data:
            sys.skill = SkillProgress.from_dict(data["skill"])
        sys.pantry = {str(k): int(v) for k, v in data.get("pantry", {}).items()}
        sys.owned_tools = [str(t) for t in data.get("owned_tools", [])]
        sys.dishes = [PreparedDish.from_dict(d) for d in data.get("dishes", [])]
        sys._dish_counter = int(data.get("dish_counter", len(sys.dishes)))
        sys.total_sales = float(data.get("total_sales", 0.0))
        sys.total_cooked = int(data.get("total_cooked", 0))
        return sys
