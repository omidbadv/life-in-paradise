"""Bilingual (fa/en) catalogs for Life in Paradise Character Creator.

All location, career, and vehicle records carry canonical IDs designed to map
cleanly onto `country_map/`, `jobs_sim/`, and `driving_sim/`.
"""

from __future__ import annotations

from typing import Dict, List

from .models import InventoryItem, LocationRef, VehicleChoice, VehicleType

SKILL_LABELS: Dict[str, Dict[str, str]] = {
    "driving": {"fa": "رانندگی", "en": "Driving"},
    "stamina": {"fa": "استقامت", "en": "Stamina"},
    "communication": {"fa": "ارتباطات", "en": "Communication"},
    "medical": {"fa": "پزشکی و امداد", "en": "Medical"},
    "engineering": {"fa": "فنی و مهندسی", "en": "Engineering"},
    "cooking": {"fa": "آشپزی", "en": "Cooking"},
    "coding": {"fa": "برنامه‌نویسی", "en": "Coding"},
    "navigation": {"fa": "مسیریابی", "en": "Navigation"},
    "finance": {"fa": "امور مالی", "en": "Finance"},
}

PRONOUN_OPTIONS: Dict[str, Dict[str, str]] = {
    "neutral": {"fa": "خنثی (ایشان / او)", "en": "they/them"},
    "she": {"fa": "او (مؤنث)", "en": "she/her"},
    "he": {"fa": "او (مذکر)", "en": "he/him"},
    "custom": {"fa": "ترجیح می‌دهم ذکر نشود", "en": "prefer not to say"},
}

CLIMATE_LABELS: Dict[str, Dict[str, str]] = {
    "coastal_humid": {"fa": "ساحلی و مرطوب", "en": "Coastal Humid"},
    "mountain_cold": {"fa": "کوهستانی و سرد", "en": "Mountain Cold"},
    "desert_arid": {"fa": "کویری و خشک", "en": "Desert Arid"},
    "temperate": {"fa": "معتدل", "en": "Temperate"},
    "subtropical": {"fa": "نیمه‌گرمسیری", "en": "Subtropical"},
}

# Compatible with country_map/ province & city IDs
LOCATIONS: Dict[str, LocationRef] = {
    "paradise_capital": LocationRef(
        province_id="central",
        province_name_fa="استان مرکزی",
        province_name_en="Central Province",
        city_id="paradise_capital",
        city_name_fa="بهشت‌شهر",
        city_name_en="Paradise Capital",
        climate_zone="temperate",
    ),
    "azadi_port": LocationRef(
        province_id="southern_coast",
        province_name_fa="ساحل جنوبی",
        province_name_en="Southern Coast",
        city_id="azadi_port",
        city_name_fa="بندر آزادی",
        city_name_en="Azadi Port",
        climate_zone="coastal_humid",
    ),
    "alborz_heights": LocationRef(
        province_id="northern_peaks",
        province_name_fa="ارتفاعات شمالی",
        province_name_en="Northern Peaks",
        city_id="alborz_heights",
        city_name_fa="کوهساران",
        city_name_en="Alborz Heights",
        climate_zone="mountain_cold",
    ),
    "saffron_oasis": LocationRef(
        province_id="eastern_desert",
        province_name_fa="دشت شرقی",
        province_name_en="Eastern Desert",
        city_id="saffron_oasis",
        city_name_fa="واحه زعفران",
        city_name_en="Saffron Oasis",
        climate_zone="desert_arid",
    ),
    "citrus_valley": LocationRef(
        province_id="caspian_green",
        province_name_fa="سبزستان",
        province_name_en="Green Valley",
        city_id="citrus_valley",
        city_name_fa="نارنج‌دره",
        city_name_en="Citrus Valley",
        climate_zone="subtropical",
    ),
}

# Compatible with jobs_sim/ career IDs
CAREERS: Dict[str, Dict[str, object]] = {
    "courier": {
        "name_fa": "پیک و ارسال سریع",
        "name_en": "Express Courier",
        "starting_money": 950,
        "starting_reputation": 12,
        "skill_bonuses": {"driving": 1, "navigation": 1, "stamina": 1},
        "items": [
            InventoryItem("thermal_bag", "کیف عایق ارسال", "Thermal Delivery Bag", 1, "work"),
            InventoryItem("rain_poncho", "بارانی سبک", "Light Rain Poncho", 1, "gear"),
        ],
    },
    "transit_driver": {
        "name_fa": "راننده متروباس",
        "name_en": "Metrobus Driver",
        "starting_money": 1100,
        "starting_reputation": 15,
        "skill_bonuses": {"driving": 2, "navigation": 1, "communication": 1},
        "items": [
            InventoryItem("transit_badge", "کارت رانندگی متروباس", "Metrobus Driver Badge", 1, "work"),
            InventoryItem("thermos", "فلاسک چای", "Tea Thermos", 1, "supply"),
        ],
    },
    "paramedic": {
        "name_fa": "امدادگر و اورژانس",
        "name_en": "Emergency Paramedic",
        "starting_money": 1250,
        "starting_reputation": 22,
        "skill_bonuses": {"medical": 2, "stamina": 1, "communication": 1},
        "items": [
            InventoryItem("first_aid_kit", "کیف کمک‌های اولیه", "First Aid Kit", 2, "medical"),
            InventoryItem("reflective_vest", "جلیقه شبرنگ", "Reflective Safety Vest", 1, "gear"),
        ],
    },
    "software_dev": {
        "name_fa": "توسعه‌دهنده نرم‌افزار",
        "name_en": "Software Developer",
        "starting_money": 1600,
        "starting_reputation": 14,
        "skill_bonuses": {"coding": 2, "finance": 1, "engineering": 1},
        "items": [
            InventoryItem("laptop", "لپ‌تاپ کاری", "Work Laptop", 1, "tech"),
            InventoryItem("noise_headphones", "هدفون حذف نویز", "Noise-Canceling Headphones", 1, "tech"),
        ],
    },
    "mechanic": {
        "name_fa": "مکانیک و مهندس شهری",
        "name_en": "Mechanic & City Engineer",
        "starting_money": 1200,
        "starting_reputation": 16,
        "skill_bonuses": {"engineering": 2, "driving": 1, "stamina": 1},
        "items": [
            InventoryItem("toolkit", "جعبه ابزار کامل", "Full Toolkit", 1, "work"),
            InventoryItem("work_gloves", "دستکش کار", "Work Gloves", 1, "gear"),
        ],
    },
    "chef": {
        "name_fa": "سرآشپز محلی",
        "name_en": "Local Chef",
        "starting_money": 1050,
        "starting_reputation": 18,
        "skill_bonuses": {"cooking": 2, "communication": 1, "finance": 1},
        "items": [
            InventoryItem("chef_knives", "ست ابزار آشپزی", "Chef Utensil Set", 1, "work"),
            InventoryItem("spice_box", "جعبه ادویه بهشتی", "Paradise Spice Box", 1, "supply"),
        ],
    },
}

# Compatible with driving_sim/ vehicle types
VEHICLES: Dict[VehicleType, VehicleChoice] = {
    "none": VehicleChoice(
        vehicle_type="none",
        model_id="on_foot",
        label_fa="بدون وسیله نقلیه (پیاده و حمل‌ونقل عمومی)",
        label_en="No Vehicle (On Foot & Public Transit)",
        cost=0,
        speed_rating=1,
        fuel_type="none",
        license_required=False,
    ),
    "bicycle": VehicleChoice(
        vehicle_type="bicycle",
        model_id="city_bike_e1",
        label_fa="دوچرخه شهری",
        label_en="City Bicycle",
        cost=180,
        speed_rating=2,
        fuel_type="human",
        license_required=False,
    ),
    "motorcycle": VehicleChoice(
        vehicle_type="motorcycle",
        model_id="commuter_moto_150",
        label_fa="موتورسیکلت شهری ۱۵۰",
        label_en="Commuter Motorcycle 150",
        cost=420,
        speed_rating=4,
        fuel_type="petrol",
        license_required=True,
    ),
    "car": VehicleChoice(
        vehicle_type="car",
        model_id="paradise_sedan_eco",
        label_fa="خودروی سواری اقتصادی",
        label_en="Economy Sedan Car",
        cost=750,
        speed_rating=5,
        fuel_type="petrol",
        license_required=True,
    ),
}

BASE_STARTER_ITEMS: List[InventoryItem] = [
    InventoryItem("phone", "گوشی هوشمند دسترس‌پذیر", "Accessible Smartphone", 1, "tech"),
    InventoryItem("transit_card", "کارت شهروندی و متروباس", "Citizen Transit Card", 1, "pass"),
    InventoryItem("water_bottle", "بطری آب", "Water Bottle", 1, "supply"),
]

# Balanced presets whose skills sum exactly to the default point budget (36)
PRESETS: Dict[str, Dict[str, object]] = {
    "city_courier": {
        "label_fa": "پیک چابک شهری",
        "label_en": "Swift City Courier",
        "career_id": "courier",
        "city_id": "paradise_capital",
        "vehicle_type": "motorcycle",
        "skills": {
            "driving": 6,
            "stamina": 5,
            "communication": 4,
            "medical": 2,
            "engineering": 3,
            "cooking": 2,
            "coding": 2,
            "navigation": 7,
            "finance": 5,
        },
    },
    "coastal_responder": {
        "label_fa": "امدادگر ساحلی",
        "label_en": "Coastal Responder",
        "career_id": "paramedic",
        "city_id": "azadi_port",
        "vehicle_type": "car",
        "skills": {
            "driving": 5,
            "stamina": 6,
            "communication": 5,
            "medical": 7,
            "engineering": 3,
            "cooking": 2,
            "coding": 2,
            "navigation": 4,
            "finance": 2,
        },
    },
    "mountain_engineer": {
        "label_fa": "مهندس کوهستان",
        "label_en": "Mountain Engineer",
        "career_id": "mechanic",
        "city_id": "alborz_heights",
        "vehicle_type": "car",
        "skills": {
            "driving": 5,
            "stamina": 5,
            "communication": 3,
            "medical": 3,
            "engineering": 7,
            "cooking": 2,
            "coding": 4,
            "navigation": 4,
            "finance": 3,
        },
    },
    "oasis_developer": {
        "label_fa": "توسعه‌دهنده واحه",
        "label_en": "Oasis Developer",
        "career_id": "software_dev",
        "city_id": "saffron_oasis",
        "vehicle_type": "bicycle",
        "skills": {
            "driving": 2,
            "stamina": 3,
            "communication": 5,
            "medical": 2,
            "engineering": 5,
            "cooking": 3,
            "coding": 8,
            "navigation": 3,
            "finance": 5,
        },
    },
    "valley_chef": {
        "label_fa": "آشپز محبوب نارنج‌دره",
        "label_en": "Valley Community Chef",
        "career_id": "chef",
        "city_id": "citrus_valley",
        "vehicle_type": "none",
        "skills": {
            "driving": 2,
            "stamina": 4,
            "communication": 6,
            "medical": 3,
            "engineering": 2,
            "cooking": 8,
            "coding": 2,
            "navigation": 3,
            "finance": 6,
        },
    },
}


def list_locations() -> List[LocationRef]:
    return list(LOCATIONS.values())


def list_careers() -> List[str]:
    return list(CAREERS.keys())


def list_presets() -> List[str]:
    return list(PRESETS.keys())
