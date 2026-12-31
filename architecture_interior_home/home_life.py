"""Section E: Home Life Management — groceries, pantry, cooking, chores, bills, guests."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional
import uuid

from .core import PetCareHook, money, money_to_str
from .spaces import Room


@dataclass
class GroceryItem:
    sku: str
    name_en: str
    name_fa: str
    unit_price: Decimal
    calories: int
    category: str = "staple"

    def __post_init__(self) -> None:
        self.unit_price = money(self.unit_price)


GROCERY_CATALOG: Dict[str, GroceryItem] = {
    "GROC-RICE": GroceryItem("GROC-RICE", "Basmati Rice (1kg)", "برنج باسماتی (۱ کیلو)", money("4.50"), 1300, "grain"),
    "GROC-CHICKEN": GroceryItem("GROC-CHICKEN", "Chicken Breast (1kg)", "سینه مرغ (۱ کیلو)", money("8.75"), 1650, "protein"),
    "GROC-VEG": GroceryItem("GROC-VEG", "Fresh Vegetables Mix", "سبزیجات تازه مخلوط", money("5.20"), 350, "produce"),
    "GROC-BREAD": GroceryItem("GROC-BREAD", "Fresh Bakery Bread", "نان تازه", money("2.40"), 600, "bakery"),
    "GROC-MILK": GroceryItem("GROC-MILK", "Milk (1L)", "شیر (۱ لیتر)", money("2.10"), 420, "dairy"),
    "GROC-EGGS": GroceryItem("GROC-EGGS", "Eggs (12 pack)", "تخم مرغ (۱۲ عددی)", money("4.10"), 840, "protein"),
    "GROC-OIL": GroceryItem("GROC-OIL", "Olive Oil (500ml)", "روغن زیتون (۵۰۰ میل)", money("7.60"), 4400, "pantry"),
    "GROC-TEA": GroceryItem("GROC-TEA", "Persian Loose-Leaf Tea", "چای سیاه ایرانی", money("6.00"), 10, "beverage"),
    "GROC-DETERGENT": GroceryItem("GROC-DETERGENT", "Laundry Detergent", "پودر و مایع لباسشویی", money("9.50"), 0, "household"),
}

RECIPES: Dict[str, Dict[str, Any]] = {
    "joojeh_rice": {
        "name_en": "Grilled Chicken & Basmati Rice",
        "name_fa": "جوجه‌کباب با برنج باسماتی",
        "ingredients": {"GROC-RICE": 1, "GROC-CHICKEN": 1, "GROC-OIL": 1},
        "servings": 3,
    },
    "herb_omelette": {
        "name_en": "Herb Omelette & Bread",
        "name_fa": "املت سبزیجات با نان تازه",
        "ingredients": {"GROC-EGGS": 1, "GROC-VEG": 1, "GROC-BREAD": 1},
        "servings": 2,
    },
    "tea_service": {
        "name_en": "Fresh Brewed Tea",
        "name_fa": "چای دم‌کرده تازه",
        "ingredients": {"GROC-TEA": 1},
        "servings": 4,
    },
}


@dataclass
class UtilityBill:
    bill_id: str
    utility_type: str  # electricity, water, gas, internet
    amount: Decimal
    period_month: str  # e.g., "2026-12"
    paid: bool = False
    paid_day: Optional[int] = None

    def __post_init__(self) -> None:
        self.amount = money(self.amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bill_id": self.bill_id,
            "utility_type": self.utility_type,
            "amount": money_to_str(self.amount),
            "period_month": self.period_month,
            "paid": self.paid,
            "paid_day": self.paid_day,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UtilityBill":
        return cls(
            bill_id=data["bill_id"],
            utility_type=data["utility_type"],
            amount=money(data["amount"]),
            period_month=data["period_month"],
            paid=bool(data.get("paid", False)),
            paid_day=data.get("paid_day"),
        )


@dataclass
class ExpenseRecord:
    expense_id: str
    category: str
    description: str
    amount: Decimal
    day: int

    def __post_init__(self) -> None:
        self.amount = money(self.amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "expense_id": self.expense_id,
            "category": self.category,
            "description": self.description,
            "amount": money_to_str(self.amount),
            "day": self.day,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExpenseRecord":
        return cls(
            expense_id=data["expense_id"],
            category=data["category"],
            description=data["description"],
            amount=money(data["amount"]),
            day=int(data["day"]),
        )


@dataclass
class GuestEvent:
    event_id: str
    event_type: str  # guest_visit, house_party, family_activity
    title: str
    room_id: str
    guests: List[str]
    day: int
    cost: Decimal = field(default_factory=lambda: money("0.00"))
    mood_bonus: float = 15.0

    def __post_init__(self) -> None:
        self.cost = money(self.cost)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "title": self.title,
            "room_id": self.room_id,
            "guests": list(self.guests),
            "day": self.day,
            "cost": money_to_str(self.cost),
            "mood_bonus": self.mood_bonus,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GuestEvent":
        return cls(
            event_id=data["event_id"],
            event_type=data["event_type"],
            title=data["title"],
            room_id=data["room_id"],
            guests=list(data.get("guests", [])),
            day=int(data["day"]),
            cost=money(data.get("cost", "0.00")),
            mood_bonus=float(data.get("mood_bonus", 15.0)),
        )


@dataclass
class HousekeepingTask:
    task_id: str
    task_name: str
    room_id: str
    scheduled_day: int
    completed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "task_name": self.task_name,
            "room_id": self.room_id,
            "scheduled_day": self.scheduled_day,
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HousekeepingTask":
        return cls(
            task_id=data["task_id"],
            task_name=data["task_name"],
            room_id=data["room_id"],
            scheduled_day=int(data["scheduled_day"]),
            completed=bool(data.get("completed", False)),
        )


class HomeLifeManager:
    """Manages pantry, inventory, cooking, chores, utility bills, guests, and expenses."""

    def __init__(self) -> None:
        self.pantry: Dict[str, int] = {}
        self.inventory: Dict[str, int] = {}
        self.shopping_list: Dict[str, int] = {}
        self.utility_bills: Dict[str, UtilityBill] = {}
        self.expenses: List[ExpenseRecord] = []
        self.housekeeping_schedule: List[HousekeepingTask] = []
        self.events: List[GuestEvent] = []
        self.laundry_clean_loads: int = 2
        self.laundry_dirty_loads: int = 0
        self.meals_cooked: int = 0
        self.pet_hook: PetCareHook = PetCareHook()

    def record_expense(self, category: str, description: str, amount: Decimal, day: int = 1) -> ExpenseRecord:
        rec = ExpenseRecord(
            expense_id=f"exp_{uuid.uuid4().hex[:8]}",
            category=category,
            description=description,
            amount=money(amount),
            day=day,
        )
        self.expenses.append(rec)
        return rec

    def add_to_shopping_list(self, sku: str, qty: int = 1) -> None:
        if sku not in GROCERY_CATALOG:
            raise KeyError(f"Unknown grocery SKU: {sku}")
        self.shopping_list[sku] = self.shopping_list.get(sku, 0) + max(1, qty)

    def stock_pantry(self, sku: str, qty: int = 1) -> int:
        if sku not in GROCERY_CATALOG:
            raise KeyError(f"Unknown grocery SKU: {sku}")
        self.pantry[sku] = self.pantry.get(sku, 0) + max(0, qty)
        return self.pantry[sku]

    def go_grocery_shopping(
        self, items: Optional[Dict[str, int]] = None, day: int = 1
    ) -> Dict[str, Any]:
        """Purchase items (or entire shopping list), stock pantry/inventory, log expense."""
        cart = dict(items) if items is not None else dict(self.shopping_list)
        total = Decimal("0.00")
        bought: Dict[str, int] = {}
        for sku, qty in cart.items():
            if sku not in GROCERY_CATALOG or qty <= 0:
                continue
            item = GROCERY_CATALOG[sku]
            line = money(item.unit_price * qty)
            total = money(total + line)
            if item.category == "household":
                self.inventory[sku] = self.inventory.get(sku, 0) + qty
            else:
                self.pantry[sku] = self.pantry.get(sku, 0) + qty
            bought[sku] = qty
        if items is None:
            self.shopping_list.clear()
        if total > Decimal("0.00"):
            self.record_expense("groceries", f"Bought {sum(bought.values())} grocery items", total, day)
        return {"bought": bought, "total_cost": total}

    def cook_meal(self, recipe_key: str) -> Dict[str, Any]:
        if recipe_key not in RECIPES:
            raise KeyError(f"Unknown recipe: {recipe_key}")
        recipe = RECIPES[recipe_key]
        missing = [
            sku
            for sku, need in recipe["ingredients"].items()
            if self.pantry.get(sku, 0) < need
        ]
        if missing:
            return {"cooked": False, "recipe": recipe_key, "missing": missing}
        for sku, need in recipe["ingredients"].items():
            self.pantry[sku] -= need
            if self.pantry[sku] <= 0:
                self.pantry.pop(sku, None)
        self.meals_cooked += 1
        return {
            "cooked": True,
            "recipe": recipe_key,
            "name_en": recipe["name_en"],
            "name_fa": recipe["name_fa"],
            "servings": recipe["servings"],
        }

    def clean_room(self, room: Room, amount: float = 35.0) -> float:
        room.clean(amount)
        return room.cleanliness

    def do_laundry(self, loads: int = 1) -> Dict[str, Any]:
        actual = max(1, loads)
        if self.laundry_dirty_loads > 0:
            washed = min(actual, self.laundry_dirty_loads)
            self.laundry_dirty_loads -= washed
        else:
            washed = actual
        self.laundry_clean_loads += washed
        if self.inventory.get("GROC-DETERGENT", 0) > 0:
            self.inventory["GROC-DETERGENT"] -= 1
        return {
            "washed_loads": washed,
            "clean_loads": self.laundry_clean_loads,
            "dirty_loads": self.laundry_dirty_loads,
        }

    def perform_minor_repair(self, room: Room, boost: float = 12.0) -> float:
        room.condition = min(100.0, round(room.condition + boost, 2))
        return room.condition

    def generate_utility_bills(
        self,
        period_month: str,
        electricity_kwh: Decimal = Decimal("240.00"),
        water_amount: Decimal = Decimal("38.50"),
        gas_amount: Decimal = Decimal("46.00"),
        internet_amount: Decimal = Decimal("55.00"),
    ) -> List[UtilityBill]:
        elec_cost = money(electricity_kwh * Decimal("0.18"))
        specs = [
            ("electricity", elec_cost),
            ("water", money(water_amount)),
            ("gas", money(gas_amount)),
            ("internet", money(internet_amount)),
        ]
        created: List[UtilityBill] = []
        for utype, amt in specs:
            bid = f"bill_{utype}_{period_month}"
            bill = UtilityBill(bill_id=bid, utility_type=utype, amount=amt, period_month=period_month)
            self.utility_bills[bid] = bill
            created.append(bill)
        return created

    def pay_utility_bill(self, bill_id: str, day: int = 1) -> UtilityBill:
        bill = self.utility_bills[bill_id]
        if not bill.paid:
            bill.paid = True
            bill.paid_day = day
            self.record_expense("utility", f"{bill.utility_type} bill ({bill.period_month})", bill.amount, day)
        return bill

    def schedule_housekeeping(self, task_name: str, room_id: str, scheduled_day: int) -> HousekeepingTask:
        task = HousekeepingTask(
            task_id=f"hk_{uuid.uuid4().hex[:6]}",
            task_name=task_name,
            room_id=room_id,
            scheduled_day=scheduled_day,
        )
        self.housekeeping_schedule.append(task)
        return task

    def complete_housekeeping_task(self, task_id: str, room: Optional[Room] = None) -> HousekeepingTask:
        for task in self.housekeeping_schedule:
            if task.task_id == task_id:
                task.completed = True
                if room is not None:
                    room.clean(30.0)
                return task
        raise KeyError(f"Unknown housekeeping task: {task_id}")

    def invite_guest(self, guest_name: str, room: Room, day: int = 1) -> GuestEvent:
        evt = GuestEvent(
            event_id=f"evt_{uuid.uuid4().hex[:6]}",
            event_type="guest_visit",
            title=f"Visit by {guest_name}",
            room_id=room.room_id,
            guests=[guest_name],
            day=day,
            cost=money("18.00"),
            mood_bonus=15.0,
        )
        self.events.append(evt)
        room.dirty(6.0)
        self.record_expense("hospitality", evt.title, evt.cost, day)
        return evt

    def host_house_party(self, title: str, guests: List[str], room: Room, day: int = 1) -> GuestEvent:
        cost = money(Decimal("22.00") * max(1, len(guests)))
        evt = GuestEvent(
            event_id=f"evt_{uuid.uuid4().hex[:6]}",
            event_type="house_party",
            title=title,
            room_id=room.room_id,
            guests=list(guests),
            day=day,
            cost=cost,
            mood_bonus=30.0,
        )
        self.events.append(evt)
        room.dirty(18.0)
        self.record_expense("party", title, cost, day)
        return evt

    def run_family_activity(self, title: str, room: Room, day: int = 1) -> GuestEvent:
        evt = GuestEvent(
            event_id=f"evt_{uuid.uuid4().hex[:6]}",
            event_type="family_activity",
            title=title,
            room_id=room.room_id,
            guests=["family"],
            day=day,
            cost=money("0.00"),
            mood_bonus=20.0,
        )
        self.events.append(evt)
        return evt

    def expense_summary(self) -> Dict[str, Any]:
        by_cat: Dict[str, Decimal] = {}
        total = Decimal("0.00")
        for e in self.expenses:
            by_cat[e.category] = money(by_cat.get(e.category, Decimal("0.00")) + e.amount)
            total = money(total + e.amount)
        return {
            "total": money_to_str(total),
            "by_category": {k: money_to_str(v) for k, v in sorted(by_cat.items())},
            "count": len(self.expenses),
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "pantry": dict(self.pantry),
            "inventory": dict(self.inventory),
            "shopping_list": dict(self.shopping_list),
            "utility_bills": {k: v.to_dict() for k, v in self.utility_bills.items()},
            "expenses": [e.to_dict() for e in self.expenses],
            "housekeeping_schedule": [t.to_dict() for t in self.housekeeping_schedule],
            "events": [e.to_dict() for e in self.events],
            "laundry_clean_loads": self.laundry_clean_loads,
            "laundry_dirty_loads": self.laundry_dirty_loads,
            "meals_cooked": self.meals_cooked,
            "pet_hook": self.pet_hook.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HomeLifeManager":
        mgr = cls()
        mgr.pantry = dict(data.get("pantry", {}))
        mgr.inventory = dict(data.get("inventory", {}))
        mgr.shopping_list = dict(data.get("shopping_list", {}))
        mgr.utility_bills = {
            k: UtilityBill.from_dict(v) for k, v in data.get("utility_bills", {}).items()
        }
        mgr.expenses = [ExpenseRecord.from_dict(e) for e in data.get("expenses", [])]
        mgr.housekeeping_schedule = [
            HousekeepingTask.from_dict(t) for t in data.get("housekeeping_schedule", [])
        ]
        mgr.events = [GuestEvent.from_dict(e) for e in data.get("events", [])]
        mgr.laundry_clean_loads = int(data.get("laundry_clean_loads", 2))
        mgr.laundry_dirty_loads = int(data.get("laundry_dirty_loads", 0))
        mgr.meals_cooked = int(data.get("meals_cooked", 0))
        if "pet_hook" in data:
            mgr.pet_hook = PetCareHook.from_dict(data["pet_hook"])
        return mgr
