"""Section A: Individual Sports — 16 Disciplines with rules, scoring, venues & gear."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Mapping

from .core import BilingualText, money, fmt_money


@dataclass
class IndividualDiscipline:
    """Definition of one individual sport discipline."""

    discipline_id: str
    name: BilingualText
    venue_id: str
    equipment: List[str]
    match_rules: BilingualText
    skill_link: str
    difficulty_level: str  # beginner | intermediate | advanced | elite
    scoring_method: str  # sets | points | time | judged | elo | rings
    entry_fee: Decimal
    equipment_rental_fee: Decimal
    prize_pool: Decimal
    safe_game_note: str = ""

    def __post_init__(self) -> None:
        self.entry_fee = money(self.entry_fee)
        self.equipment_rental_fee = money(self.equipment_rental_fee)
        self.prize_pool = money(self.prize_pool)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "discipline_id": self.discipline_id,
            "name": self.name.to_dict(),
            "venue_id": self.venue_id,
            "equipment": list(self.equipment),
            "match_rules": self.match_rules.to_dict(),
            "skill_link": self.skill_link,
            "difficulty_level": self.difficulty_level,
            "scoring_method": self.scoring_method,
            "entry_fee": fmt_money(self.entry_fee),
            "equipment_rental_fee": fmt_money(self.equipment_rental_fee),
            "prize_pool": fmt_money(self.prize_pool),
            "safe_game_note": self.safe_game_note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "IndividualDiscipline":
        return cls(
            discipline_id=str(data["discipline_id"]),
            name=BilingualText.from_dict(data["name"]),
            venue_id=str(data["venue_id"]),
            equipment=[str(e) for e in data["equipment"]],
            match_rules=BilingualText.from_dict(data["match_rules"]),
            skill_link=str(data["skill_link"]),
            difficulty_level=str(data["difficulty_level"]),
            scoring_method=str(data["scoring_method"]),
            entry_fee=money(data["entry_fee"]),
            equipment_rental_fee=money(data["equipment_rental_fee"]),
            prize_pool=money(data["prize_pool"]),
            safe_game_note=str(data.get("safe_game_note", "")),
        )


def _default_disciplines() -> Dict[str, IndividualDiscipline]:
    items = [
        IndividualDiscipline(
            discipline_id="tennis",
            name=BilingualText("Tennis", "تنیس"),
            venue_id="paradise_tennis_court",
            equipment=["tennis_racket", "tennis_balls", "court_shoes"],
            match_rules=BilingualText(
                "Best of 3 sets, tiebreak at 6-6 games.",
                "بهترین از ۳ ست، تای‌بریک در امتیاز ۶-۶.",
            ),
            skill_link="agility_racket",
            difficulty_level="intermediate",
            scoring_method="sets",
            entry_fee=money("25.00"),
            equipment_rental_fee=money("12.00"),
            prize_pool=money("250.00"),
        ),
        IndividualDiscipline(
            discipline_id="badminton",
            name=BilingualText("Badminton", "بدمینتون"),
            venue_id="central_indoor_hall",
            equipment=["badminton_racket", "shuttlecock", "indoor_shoes"],
            match_rules=BilingualText(
                "Best of 3 games to 21 points with 2-point lead.",
                "بهترین از ۳ گیم تا ۲۱ امتیاز با اختلاف ۲ امتیاز.",
            ),
            skill_link="reflex_racket",
            difficulty_level="beginner",
            scoring_method="sets",
            entry_fee=money("15.00"),
            equipment_rental_fee=money("8.00"),
            prize_pool=money("120.00"),
        ),
        IndividualDiscipline(
            discipline_id="table_tennis",
            name=BilingualText("Table Tennis", "تنیس روی میز"),
            venue_id="central_indoor_hall",
            equipment=["paddle", "ping_pong_ball"],
            match_rules=BilingualText(
                "Best of 5 games to 11 points, alternating 2 serves.",
                "بهترین از ۵ گیم تا ۱۱ امتیاز، سرویس ۲ تایی متناوب.",
            ),
            skill_link="hand_eye_precision",
            difficulty_level="beginner",
            scoring_method="sets",
            entry_fee=money("12.00"),
            equipment_rental_fee=money("6.00"),
            prize_pool=money("100.00"),
        ),
        IndividualDiscipline(
            discipline_id="competitive_chess",
            name=BilingualText("Competitive Chess", "شطرنج رقابتی"),
            venue_id="paradise_chess_club",
            equipment=["chess_board", "chess_clock"],
            match_rules=BilingualText(
                "Standard 15+10 rapid format; checkmate, resign, or flag wins.",
                "فرمت رپید ۱۵+۱۰؛ کیش‌مات، تسلیم یا اتمام زمان برنده را تعیین می‌کند.",
            ),
            skill_link="strategy_logic",
            difficulty_level="advanced",
            scoring_method="elo",
            entry_fee=money("18.00"),
            equipment_rental_fee=money("0.00"),
            prize_pool=money("300.00"),
        ),
        IndividualDiscipline(
            discipline_id="athletics",
            name=BilingualText("Athletics", "دو و میدانی"),
            venue_id="paradise_track_stadium",
            equipment=["running_shoes", "bib_number"],
            match_rules=BilingualText(
                "Track & field events scored by lowest finish time or best distance.",
                "مواد دو و میدانی بر اساس کمترین زمان یا بیشترین مسافت امتیازدهی می‌شوند.",
            ),
            skill_link="sprint_endurance",
            difficulty_level="intermediate",
            scoring_method="time",
            entry_fee=money("20.00"),
            equipment_rental_fee=money("5.00"),
            prize_pool=money("350.00"),
        ),
        IndividualDiscipline(
            discipline_id="swimming",
            name=BilingualText("Swimming", "شنا"),
            venue_id="olympic_pool_center",
            equipment=["swimsuit", "goggles", "swim_cap"],
            match_rules=BilingualText(
                "Lane-based freestyle/medley races scored by stopwatch finish time.",
                "مسابقات کرال یا مختلط در لاین‌های استاندارد با ثبت زمان کرنومتر.",
            ),
            skill_link="aquatic_stamina",
            difficulty_level="intermediate",
            scoring_method="time",
            entry_fee=money("22.00"),
            equipment_rental_fee=money("7.50"),
            prize_pool=money("280.00"),
        ),
        IndividualDiscipline(
            discipline_id="gymnastics",
            name=BilingualText("Gymnastics", "ژیمناستیک"),
            venue_id="paradise_gym_arena",
            equipment=["chalk_bag", "gymnastic_mat", "grip_wraps"],
            match_rules=BilingualText(
                "Routine scored on difficulty (D) + execution (E) on a 20-point scale.",
                "اجرای حرکتی بر اساس سختی و اجرا در مقیاس ۲۰ امتیاز داوری می‌شود.",
            ),
            skill_link="balance_flexibility",
            difficulty_level="elite",
            scoring_method="judged",
            entry_fee=money("28.00"),
            equipment_rental_fee=money("9.00"),
            prize_pool=money("400.00"),
        ),
        IndividualDiscipline(
            discipline_id="cycling",
            name=BilingualText("Cycling", "دوچرخه‌سواری"),
            venue_id="paradise_velodrome",
            equipment=["road_bike", "helmet", "cycling_gloves"],
            match_rules=BilingualText(
                "Individual time trial and lap race scored by elapsed race time.",
                "مسابقه تایم‌تریل و دوری بر اساس زمان کل طی‌شده.",
            ),
            skill_link="leg_power_endurance",
            difficulty_level="intermediate",
            scoring_method="time",
            entry_fee=money("24.00"),
            equipment_rental_fee=money("18.00"),
            prize_pool=money("320.00"),
        ),
        IndividualDiscipline(
            discipline_id="skating",
            name=BilingualText("Skating", "اسکیت"),
            venue_id="paradise_skating_rink",
            equipment=["skates", "knee_pads", "helmet"],
            match_rules=BilingualText(
                "Speed lap or artistic sequence scored by time or judge panel.",
                "مسابقه سرعت یا هنری با امتیاز زمان یا هیئت داوران.",
            ),
            skill_link="glide_balance",
            difficulty_level="intermediate",
            scoring_method="judged",
            entry_fee=money("20.00"),
            equipment_rental_fee=money("14.00"),
            prize_pool=money("240.00"),
        ),
        IndividualDiscipline(
            discipline_id="sport_boxing",
            name=BilingualText("Sport Boxing", "بوکس ورزشی"),
            venue_id="paradise_combat_gym",
            equipment=["padded_gloves", "headgear", "mouthguard"],
            match_rules=BilingualText(
                "3 timed point-sparring rounds scored by 10-point must system.",
                "۳ راند امتیازی با دستکش ایمن و سیستم داوری ۱۰ امتیازی.",
            ),
            skill_link="footwork_stamina",
            difficulty_level="advanced",
            scoring_method="points",
            entry_fee=money("30.00"),
            equipment_rental_fee=money("11.00"),
            prize_pool=money("450.00"),
        ),
        IndividualDiscipline(
            discipline_id="sport_wrestling",
            name=BilingualText("Sport Wrestling", "کشتی ورزشی"),
            venue_id="paradise_combat_gym",
            equipment=["wrestling_singlet", "mat_shoes"],
            match_rules=BilingualText(
                "Two 3-minute periods on padded mat; points for clean control holds.",
                "دو وقت ۳ دقیقه‌ای روی تشک استاندارد؛ امتیاز برای کنترل فنی مجاز.",
            ),
            skill_link="grappling_strength",
            difficulty_level="advanced",
            scoring_method="points",
            entry_fee=money("26.00"),
            equipment_rental_fee=money("8.00"),
            prize_pool=money("400.00"),
        ),
        IndividualDiscipline(
            discipline_id="judo",
            name=BilingualText("Judo", "جودو"),
            venue_id="paradise_dojo_hall",
            equipment=["judogi", "belt"],
            match_rules=BilingualText(
                "4-minute match scored by Ippon and Waza-ari sport points.",
                "مسابقه ۴ دقیقه‌ای با امتیازدهی ورزشی ایپون و وازاری.",
            ),
            skill_link="leverage_balance",
            difficulty_level="advanced",
            scoring_method="points",
            entry_fee=money("24.00"),
            equipment_rental_fee=money("9.00"),
            prize_pool=money("350.00"),
        ),
        IndividualDiscipline(
            discipline_id="karate",
            name=BilingualText("Karate", "کاراته"),
            venue_id="paradise_dojo_hall",
            equipment=["karategi", "foam_mitts"],
            match_rules=BilingualText(
                "Non-contact kata or light-touch point kumite scored by judges.",
                "کاتای غیربرخوردی یا کومیته امتیازی سبک با رای داوران.",
            ),
            skill_link="form_precision",
            difficulty_level="intermediate",
            scoring_method="judged",
            entry_fee=money("22.00"),
            equipment_rental_fee=money("8.50"),
            prize_pool=money("300.00"),
        ),
        IndividualDiscipline(
            discipline_id="taekwondo",
            name=BilingualText("Taekwondo", "تکواندو"),
            venue_id="paradise_dojo_hall",
            equipment=["dobok", "electronic_vest", "head_protector"],
            match_rules=BilingualText(
                "3 rounds scored via electronic sensor vest points.",
                "۳ راند با ثبت امتیاز توسط هوگوی الکترونیکی.",
            ),
            skill_link="kick_agility",
            difficulty_level="intermediate",
            scoring_method="points",
            entry_fee=money("24.00"),
            equipment_rental_fee=money("10.00"),
            prize_pool=money("330.00"),
        ),
        IndividualDiscipline(
            discipline_id="target_shooting",
            name=BilingualText("In-Game Light Target Sport", "مسابقه هدف‌گیری نوری بازی"),
            venue_id="arcade_target_arena",
            equipment=["optical_light_marker", "digital_score_vest"],
            match_rules=BilingualText(
                "Purely fictional arcade optical-ring scoring: 10 rounds hitting glowing rings.",
                "کاملاً خیالی و ورزشی درون بازی: ۱۰ راند ثبت امتیاز روی حلقه‌های نوری دیجیتال.",
            ),
            skill_link="focus_timing",
            difficulty_level="beginner",
            scoring_method="rings",
            entry_fee=money("18.00"),
            equipment_rental_fee=money("10.00"),
            prize_pool=money("220.00"),
            safe_game_note="Safe fictional game-world optical scoring only; zero real-world instructions.",
        ),
        IndividualDiscipline(
            discipline_id="sport_climbing",
            name=BilingualText("Sport Climbing", "صخره‌نوردی ورزشی"),
            venue_id="indoor_boulder_wall",
            equipment=["climbing_shoes", "chalk_bag", "padded_harness"],
            match_rules=BilingualText(
                "Top-rope and boulder route scoring based on holds reached and time.",
                "امتیازدهی بر اساس ارتفاع و گیره‌های طی‌شده در کمترین زمان.",
            ),
            skill_link="grip_route_reading",
            difficulty_level="advanced",
            scoring_method="points",
            entry_fee=money("27.00"),
            equipment_rental_fee=money("13.00"),
            prize_pool=money("360.00"),
        ),
    ]
    return {d.discipline_id: d for d in items}


@dataclass
class IndividualSportsModule:
    """Manages the 16 individual sport disciplines and simulated match results."""

    disciplines: Dict[str, IndividualDiscipline] = field(default_factory=_default_disciplines)
    match_history: List[Dict[str, Any]] = field(default_factory=list)

    def get_discipline(self, discipline_id: str) -> IndividualDiscipline:
        if discipline_id not in self.disciplines:
            raise KeyError(f"Unknown individual sport discipline: {discipline_id}")
        return self.disciplines[discipline_id]

    def list_disciplines(self) -> List[IndividualDiscipline]:
        return list(self.disciplines.values())

    def simulate_match(
        self,
        discipline_id: str,
        character_id: str,
        skill_level: int,
        stamina: int,
        opponent_rating: int = 50,
    ) -> Dict[str, Any]:
        """Deterministic game-world match simulation returning score, win, and prize."""
        disc = self.get_discipline(discipline_id)
        effective_power = int(skill_level * 0.75 + stamina * 0.25)
        won = effective_power >= opponent_rating
        margin = effective_power - opponent_rating

        if disc.scoring_method == "time":
            score_value: Any = round(max(12.0, 60.0 - effective_power * 0.35), 2)
        elif disc.scoring_method == "sets":
            score_value = "2-0" if margin >= 15 else ("2-1" if won else "1-2")
        elif disc.scoring_method == "judged":
            score_value = round(min(20.0, 10.0 + effective_power * 0.095), 2)
        elif disc.scoring_method == "elo":
            score_value = 12 if won else -8
        elif disc.scoring_method == "rings":
            score_value = min(100, max(20, 40 + effective_power // 2))
        else:
            score_value = max(1, 5 + margin // 5)

        prize = disc.prize_pool if won else money("0.00")
        result = {
            "discipline_id": discipline_id,
            "character_id": character_id,
            "venue_id": disc.venue_id,
            "skill_link": disc.skill_link,
            "effective_power": effective_power,
            "opponent_rating": opponent_rating,
            "won": won,
            "score": score_value,
            "scoring_method": disc.scoring_method,
            "prize_awarded": fmt_money(prize),
            "xp_earned": 25 if won else 12,
        }
        self.match_history.append(result)
        return result

    def to_dict(self) -> Dict[str, Any]:
        return {
            "disciplines": {k: v.to_dict() for k, v in self.disciplines.items()},
            "match_history": list(self.match_history),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "IndividualSportsModule":
        return cls(
            disciplines={
                k: IndividualDiscipline.from_dict(v)
                for k, v in data.get("disciplines", {}).items()
            } or _default_disciplines(),
            match_history=list(data.get("match_history", [])),
        )
