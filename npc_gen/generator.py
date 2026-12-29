"""Deterministic, seedable bilingual (fa/en) NPC generator."""

from __future__ import annotations

import random
from typing import Dict, List, Optional, Tuple

from .profiles import (
    LocationRef,
    Needs,
    NPCProfile,
    SCHEMA_VERSION,
    ScheduleSlot,
    VALID_VEHICLES,
)

# Realistic Persian & English name pools paired for bilingual consistency
MALE_FIRST_NAMES: List[Tuple[str, str]] = [
    ("امید", "Omid"),
    ("آرش", "Arash"),
    ("سیاوش", "Siavash"),
    ("مهدی", "Mehdi"),
    ("رضا", "Reza"),
    ("علی", "Ali"),
    ("پویا", "Pouya"),
    ("کامران", "Kamran"),
    ("فرهاد", "Farhad"),
    ("نیما", "Nima"),
    ("شایان", "Shayan"),
    ("پارسا", "Parsa"),
    ("بهرام", "Bahram"),
    ("مانی", "Mani"),
    ("سینا", "Sina"),
]

FEMALE_FIRST_NAMES: List[Tuple[str, str]] = [
    ("سارا", "Sara"),
    ("نگار", "Negar"),
    ("مریم", "Maryam"),
    ("لیلا", "Leila"),
    ("نرگس", "Narges"),
    ("مهسا", "Mahsa"),
    ("الهام", "Elham"),
    ("آوا", "Ava"),
    ("ترانه", "Taraneh"),
    ("شیوا", "Shiva"),
    ("پریسا", "Parisa"),
    ("رها", "Raha"),
    ("نازنین", "Nazanin"),
    ("غزل", "Ghazal"),
    ("مینا", "Mina"),
]

NEUTRAL_FIRST_NAMES: List[Tuple[str, str]] = [
    ("آوین", "Avin"),
    ("دانا", "Dana"),
    ("روژان", "Rozhan"),
    ("رادین", "Radin"),
    ("سورن", "Soren"),
    ("آترین", "Atrin"),
]

LAST_NAMES: List[Tuple[str, str]] = [
    ("رضایی", "Rezaei"),
    ("محمدی", "Mohammadi"),
    ("کریمی", "Karimi"),
    ("حسینی", "Hosseini"),
    ("مرادی", "Moradi"),
    ("فرهادی", "Farhadi"),
    ("کاظمی", "Kazemi"),
    ("صادقی", "Sadeghi"),
    ("نوری", "Nouri"),
    ("قاسمی", "Ghasemi"),
    ("شریفی", "Sharifi"),
    ("رحیمی", "Rahimi"),
    ("توکلی", "Tavakoli"),
    ("بهرامی", "Bahrami"),
    ("یزدانی", "Yazdani"),
    ("سلیمانی", "Soleimani"),
    ("زارع", "Zare"),
    ("احمدی", "Ahmadi"),
]

# Compatible with country_map/ hierarchical structure
LOCATIONS_CATALOG: Dict[str, Dict[str, object]] = {
    "tehran": {
        "name_fa": "تهران",
        "name_en": "Tehran",
        "cities": {
            "tehran_city": {
                "name_fa": "تهران",
                "name_en": "Tehran",
                "districts": [
                    ("vanak", "ونک", "Vanak"),
                    ("enghelab", "انقلاب", "Enghelab"),
                    ("tajrish", "تجریش", "Tajrish"),
                    ("saadat_abad", "سعادت‌آباد", "Saadat Abad"),
                    ("tehranpars", "تهرانپارس", "Tehranpars"),
                ],
            },
            "karaj_adj": {
                "name_fa": "شهریار",
                "name_en": "Shahriar",
                "districts": [
                    ("markazi", "مرکزی", "Central"),
                    ("andisheh", "اندیشه", "Andisheh"),
                ],
            },
        },
    },
    "isfahan": {
        "name_fa": "اصفهان",
        "name_en": "Isfahan",
        "cities": {
            "isfahan_city": {
                "name_fa": "اصفهان",
                "name_en": "Isfahan",
                "districts": [
                    ("jolfa", "جلفا", "Jolfa"),
                    ("chaharbagh", "چهارباغ", "Chaharbagh"),
                    ("sepahanshahr", "سپاهان‌شهر", "Sepahanshahr"),
                ],
            },
            "kashan": {
                "name_fa": "کاشان",
                "name_en": "Kashan",
                "districts": [
                    ("fin", "فین", "Fin"),
                    ("amir_kabir", "امیرکبیر", "Amir Kabir"),
                ],
            },
        },
    },
    "fars": {
        "name_fa": "فارس",
        "name_en": "Fars",
        "cities": {
            "shiraz": {
                "name_fa": "شیراز",
                "name_en": "Shiraz",
                "districts": [
                    ("maali_abad", "معالی‌آباد", "Maali Abad"),
                    ("afif_abad", "عفیف‌آباد", "Afif Abad"),
                    ("zand", "زند", "Zand"),
                ],
            }
        },
    },
    "khorasan_razavi": {
        "name_fa": "خراسان رضوی",
        "name_en": "Razavi Khorasan",
        "cities": {
            "mashhad": {
                "name_fa": "مشهد",
                "name_en": "Mashhad",
                "districts": [
                    ("ahmad_abad", "احمدآباد", "Ahmad Abad"),
                    ("vakil_abad", "وکیل‌آباد", "Vakil Abad"),
                    ("sajjad", "سجاد", "Sajjad"),
                ],
            }
        },
    },
    "east_azerbaijan": {
        "name_fa": "آذربایجان شرقی",
        "name_en": "East Azerbaijan",
        "cities": {
            "tabriz": {
                "name_fa": "تبریز",
                "name_en": "Tabriz",
                "districts": [
                    ("el_goli", "ائل‌گلی", "El Goli"),
                    ("valiasr", "ولیعصر", "Valiasr"),
                    ("abresan", "آبرسان", "Abresan"),
                ],
            }
        },
    },
    "gilan": {
        "name_fa": "گیلان",
        "name_en": "Gilan",
        "cities": {
            "rasht": {
                "name_fa": "رشت",
                "name_en": "Rasht",
                "districts": [
                    ("golsar", "گلسار", "Golsar"),
                    ("manzarieh", "منظریه", "Manzarieh"),
                    ("sabzeh_meydan", "سبزه‌میدان", "Sabzeh Meydan"),
                ],
            }
        },
    },
    "yazd": {
        "name_fa": "یزد",
        "name_en": "Yazd",
        "cities": {
            "yazd_city": {
                "name_fa": "یزد",
                "name_en": "Yazd",
                "districts": [
                    ("fahadan", "فهادان", "Fahadan"),
                    ("safaiyeh", "صفائیه", "Safaiyeh"),
                ],
            }
        },
    },
}

# Compatible with jobs_sim/ careers
JOBS_CATALOG: List[Dict[str, object]] = [
    {
        "job_id": "software_engineer",
        "title_fa": "مهندس نرم‌افزار",
        "title_en": "Software Engineer",
        "shift": (9, 17),
        "daily_wage": 120.0,
        "skills": ["coding", "logic", "communication"],
        "emergency": False,
        "vehicle_weights": {"none": 0.25, "bicycle": 0.15, "motorcycle": 0.15, "car": 0.45},
    },
    {
        "job_id": "doctor",
        "title_fa": "پزشک",
        "title_en": "Doctor",
        "shift": (8, 16),
        "daily_wage": 180.0,
        "skills": ["medicine", "empathy", "first_aid"],
        "emergency": True,
        "vehicle_weights": {"none": 0.10, "bicycle": 0.05, "motorcycle": 0.10, "car": 0.75},
    },
    {
        "job_id": "paramedic",
        "title_fa": "تکنسین فوریت‌های پزشکی",
        "title_en": "Paramedic",
        "shift": (7, 15),
        "daily_wage": 110.0,
        "skills": ["first_aid", "driving", "crisis_response"],
        "emergency": True,
        "vehicle_weights": {"none": 0.10, "bicycle": 0.05, "motorcycle": 0.25, "car": 0.60},
    },
    {
        "job_id": "firefighter",
        "title_fa": "آتش‌نشان",
        "title_en": "Firefighter",
        "shift": (8, 20),
        "daily_wage": 115.0,
        "skills": ["rescue", "fitness", "crisis_response"],
        "emergency": True,
        "vehicle_weights": {"none": 0.10, "bicycle": 0.10, "motorcycle": 0.25, "car": 0.55},
    },
    {
        "job_id": "teacher",
        "title_fa": "معلم",
        "title_en": "Teacher",
        "shift": (8, 14),
        "daily_wage": 75.0,
        "skills": ["teaching", "patience", "communication"],
        "emergency": False,
        "vehicle_weights": {"none": 0.40, "bicycle": 0.20, "motorcycle": 0.10, "car": 0.30},
    },
    {
        "job_id": "driver",
        "title_fa": "راننده شهری",
        "title_en": "City Driver",
        "shift": (7, 16),
        "daily_wage": 85.0,
        "skills": ["driving", "navigation", "mechanics"],
        "emergency": False,
        "vehicle_weights": {"none": 0.0, "bicycle": 0.0, "motorcycle": 0.15, "car": 0.85},
    },
    {
        "job_id": "shopkeeper",
        "title_fa": "فروشنده محلی",
        "title_en": "Local Shopkeeper",
        "shift": (9, 18),
        "daily_wage": 70.0,
        "skills": ["trading", "communication", "accounting"],
        "emergency": False,
        "vehicle_weights": {"none": 0.45, "bicycle": 0.20, "motorcycle": 0.20, "car": 0.15},
    },
    {
        "job_id": "baker",
        "title_fa": "نانوا",
        "title_en": "Baker",
        "shift": (6, 14),
        "daily_wage": 65.0,
        "skills": ["cooking", "stamina", "precision"],
        "emergency": False,
        "vehicle_weights": {"none": 0.45, "bicycle": 0.25, "motorcycle": 0.20, "car": 0.10},
    },
    {
        "job_id": "mechanic",
        "title_fa": "مکانیک خودرو",
        "title_en": "Auto Mechanic",
        "shift": (8, 17),
        "daily_wage": 90.0,
        "skills": ["mechanics", "driving", "diagnostics"],
        "emergency": False,
        "vehicle_weights": {"none": 0.10, "bicycle": 0.10, "motorcycle": 0.35, "car": 0.45},
    },
    {
        "job_id": "journalist",
        "title_fa": "خبرنگار",
        "title_en": "Journalist",
        "shift": (10, 18),
        "daily_wage": 80.0,
        "skills": ["writing", "research", "communication"],
        "emergency": False,
        "vehicle_weights": {"none": 0.30, "bicycle": 0.20, "motorcycle": 0.15, "car": 0.35},
    },
    {
        "job_id": "barista",
        "title_fa": "باریستا",
        "title_en": "Barista",
        "shift": (10, 18),
        "daily_wage": 55.0,
        "skills": ["hospitality", "communication", "speed"],
        "emergency": False,
        "vehicle_weights": {"none": 0.50, "bicycle": 0.25, "motorcycle": 0.15, "car": 0.10},
    },
    {
        "job_id": "civil_engineer",
        "title_fa": "مهندس عمران",
        "title_en": "Civil Engineer",
        "shift": (8, 16),
        "daily_wage": 125.0,
        "skills": ["planning", "math", "safety"],
        "emergency": False,
        "vehicle_weights": {"none": 0.15, "bicycle": 0.10, "motorcycle": 0.15, "car": 0.60},
    },
]

PERSONALITY_TRAITS = ("friendly", "cautious", "ambitious", "calm", "curious", "generous")

GOALS_POOL: List[Dict[str, str]] = [
    {"id": "save_home", "fa": "پس‌انداز برای خرید یا اجاره خانه بهتر", "en": "Save money for a better home"},
    {"id": "master_job", "fa": "پیشرفت شغلی و یادگیری مهارت جدید", "en": "Advance career and learn new skills"},
    {"id": "help_neighbors", "fa": "کمک به همسایگان و امنیت محله", "en": "Support neighbors and keep the district safe"},
    {"id": "explore_city", "fa": "شناخت بهتر شهر و پیدا کردن دوستان جدید", "en": "Explore the city and make new friends"},
    {"id": "healthy_life", "fa": "حفظ تعادل بین کار و استراحت", "en": "Maintain a healthy work-life balance"},
]


def _weighted_choice(rng: random.Random, weights: Dict[str, float]) -> str:
    keys = list(weights.keys())
    vals = [float(weights[k]) for k in keys]
    return rng.choices(keys, weights=vals, k=1)[0]


def _build_default_schedule(shift_start: int, shift_end: int) -> List[ScheduleSlot]:
    wake = max(5, shift_start - 2)
    commute_to = max(6, shift_start - 1)
    commute_home = shift_end % 24
    dinner_hour = (shift_end + 1) % 24
    leisure_hour = (shift_end + 2) % 24
    sleep_hour = 23 if shift_start >= 7 else 22
    slots = [
        ScheduleSlot(start_hour=sleep_hour, end_hour=wake, activity="sleeping", location_type="home"),
        ScheduleSlot(start_hour=wake, end_hour=commute_to, activity="eating", location_type="home"),
        ScheduleSlot(start_hour=commute_to, end_hour=shift_start, activity="commuting", location_type="city"),
        ScheduleSlot(start_hour=shift_start, end_hour=shift_end, activity="working", location_type="work"),
        ScheduleSlot(start_hour=commute_home, end_hour=dinner_hour, activity="commuting", location_type="city"),
        ScheduleSlot(start_hour=dinner_hour, end_hour=leisure_hour, activity="eating", location_type="home"),
        ScheduleSlot(start_hour=leisure_hour, end_hour=sleep_hour, activity="socializing", location_type="city"),
    ]
    return slots


class NPCGenerator:
    """Deterministic seedable generator for realistic bilingual NPC profiles."""

    def __init__(self, seed: Optional[int] = None) -> None:
        self.seed = seed
        self._rng = random.Random(seed)
        self._counter = 0

    def reset(self, seed: Optional[int] = None) -> None:
        if seed is not None:
            self.seed = seed
        self._rng = random.Random(self.seed)
        self._counter = 0

    def _next_id(self, city_id: str) -> str:
        self._counter += 1
        return f"npc_{city_id}_{self._counter:04d}"

    def _pick_location(
        self,
        province_id: Optional[str] = None,
        city_id: Optional[str] = None,
        district_id: Optional[str] = None,
    ) -> LocationRef:
        if province_id and province_id in LOCATIONS_CATALOG:
            prov_key = province_id
        else:
            prov_key = self._rng.choice(list(LOCATIONS_CATALOG.keys()))
        prov = LOCATIONS_CATALOG[prov_key]
        cities = prov["cities"]  # type: ignore[index]

        if city_id and city_id in cities:  # type: ignore[operator]
            c_key = city_id
        else:
            c_key = self._rng.choice(list(cities.keys()))  # type: ignore[union-attr]
        city = cities[c_key]  # type: ignore[index]
        districts = city["districts"]  # type: ignore[index]

        chosen_dist = None
        if district_id:
            for d in districts:
                if d[0] == district_id:
                    chosen_dist = d
                    break
        if chosen_dist is None:
            chosen_dist = self._rng.choice(districts)

        return LocationRef(
            province_id=prov_key,
            province_name_fa=str(prov["name_fa"]),  # type: ignore[index]
            province_name_en=str(prov["name_en"]),  # type: ignore[index]
            city_id=c_key,
            city_name_fa=str(city["name_fa"]),  # type: ignore[index]
            city_name_en=str(city["name_en"]),  # type: ignore[index]
            district_id=str(chosen_dist[0]),
            district_name_fa=str(chosen_dist[1]),
            district_name_en=str(chosen_dist[2]),
        )

    def _pick_job(self, job_id: Optional[str] = None) -> Dict[str, object]:
        if job_id:
            for job in JOBS_CATALOG:
                if job["job_id"] == job_id:
                    return job
        return self._rng.choice(JOBS_CATALOG)

    def generate_npc(
        self,
        npc_id: Optional[str] = None,
        province_id: Optional[str] = None,
        city_id: Optional[str] = None,
        district_id: Optional[str] = None,
        job_id: Optional[str] = None,
        age_range: Tuple[int, int] = (20, 62),
        pronouns: Optional[str] = None,
    ) -> NPCProfile:
        """Generate a single deterministic bilingual NPC profile."""
        home_loc = self._pick_location(province_id, city_id, district_id)
        # Work may be in same city, different district
        work_loc = self._pick_location(home_loc.province_id, home_loc.city_id)

        if pronouns is None:
            pronouns = self._rng.choices(
                ["he/him", "she/her", "they/them"],
                weights=[0.46, 0.46, 0.08],
                k=1,
            )[0]

        if pronouns == "he/him":
            first_fa, first_en = self._rng.choice(MALE_FIRST_NAMES)
        elif pronouns == "she/her":
            first_fa, first_en = self._rng.choice(FEMALE_FIRST_NAMES)
        else:
            first_fa, first_en = self._rng.choice(NEUTRAL_FIRST_NAMES)
        last_fa, last_en = self._rng.choice(LAST_NAMES)

        age = self._rng.randint(min(age_range), max(age_range))
        job = self._pick_job(job_id)
        shift_start, shift_end = job["shift"]  # type: ignore[misc]
        daily_wage = float(job["daily_wage"])  # type: ignore[arg-type]

        personality = {
            trait: round(self._rng.uniform(0.15, 0.95), 3)
            for trait in PERSONALITY_TRAITS
        }
        sorted_traits = sorted(personality.items(), key=lambda item: item[1], reverse=True)
        personality_tags = [t for t, _ in sorted_traits[:2]]

        skills: Dict[str, int] = {}
        for s in job["skills"]:  # type: ignore[union-attr]
            skills[str(s)] = self._rng.randint(45, 92)
        skills["general_knowledge"] = self._rng.randint(30, 80)

        vehicle_weights: Dict[str, float] = job["vehicle_weights"]  # type: ignore[assignment]
        preferred_vehicle = _weighted_choice(self._rng, vehicle_weights)
        if preferred_vehicle not in VALID_VEHICLES:
            preferred_vehicle = "none"

        cash = round(self._rng.uniform(40.0, 260.0), 2)
        savings = round(self._rng.uniform(200.0, 2500.0), 2)
        monthly_expenses = round(daily_wage * self._rng.uniform(10.0, 18.0), 2)

        inventory = [
            {
                "item_id": "snack_pack",
                "name_fa": "میان‌وعده خانگی",
                "name_en": "Homemade snack",
                "qty": self._rng.randint(1, 3),
                "category": "food",
            },
            {
                "item_id": "water_bottle",
                "name_fa": "بطری آب",
                "name_en": "Water bottle",
                "qty": self._rng.randint(1, 2),
                "category": "drink",
            },
        ]
        if preferred_vehicle != "none":
            inventory.append(
                {
                    "item_id": f"key_{preferred_vehicle}",
                    "name_fa": "کلید یا قفل وسیله نقلیه",
                    "name_en": f"{preferred_vehicle.title()} key/lock",
                    "qty": 1,
                    "category": "key",
                }
            )

        needs = Needs(
            hunger=round(self._rng.uniform(55.0, 95.0), 1),
            energy=round(self._rng.uniform(60.0, 95.0), 1),
            social=round(self._rng.uniform(45.0, 90.0), 1),
            safety=round(self._rng.uniform(75.0, 100.0), 1),
            money=round(self._rng.uniform(45.0, 90.0), 1),
            fun=round(self._rng.uniform(45.0, 88.0), 1),
        )

        selected_goals = self._rng.sample(GOALS_POOL, k=2)
        schedule = _build_default_schedule(int(shift_start), int(shift_end))

        profile = NPCProfile(
            npc_id=npc_id or self._next_id(home_loc.city_id),
            full_name_fa=f"{first_fa} {last_fa}",
            full_name_en=f"{first_en} {last_en}",
            first_name_fa=first_fa,
            first_name_en=first_en,
            last_name_fa=last_fa,
            last_name_en=last_en,
            age=age,
            pronouns=pronouns,
            home_location=home_loc,
            current_location=LocationRef.from_dict(home_loc.to_dict()),
            work_location=work_loc,
            job_id=str(job["job_id"]),
            job_title_fa=str(job["title_fa"]),
            job_title_en=str(job["title_en"]),
            work_shift={"start_hour": int(shift_start), "end_hour": int(shift_end)},
            personality=personality,
            personality_tags=personality_tags,
            mood="neutral",
            mood_score=0.0,
            skills=skills,
            daily_schedule=schedule,
            finances={
                "cash": cash,
                "savings": savings,
                "daily_wage": daily_wage,
                "monthly_expenses": monthly_expenses,
            },
            inventory=inventory,
            needs=needs,
            goals=[dict(g) for g in selected_goals],
            relationships={},
            preferred_vehicle=preferred_vehicle,
            current_activity="idle",
            current_action_remaining_hours=0.0,
            is_available=True,
            is_emergency_worker=bool(job.get("emergency", False)),
            schema_version=SCHEMA_VERSION,
        )
        profile.update_mood_from_needs()
        return profile
