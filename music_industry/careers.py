"""Section A: Music Careers — 14 interconnected roles with Decimal income and progression."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Optional, Tuple

from .models import LocalizedText, MusicCharacter, q_money


@dataclass(frozen=True)
class CareerRole:
    """Definition of one of the 14 music industry careers."""

    career_id: str
    title: LocalizedText
    primary_skill: str
    secondary_skills: Tuple[str, ...]
    min_skill_entry: int
    training_path: Tuple[str, ...]
    base_monthly_income: Decimal
    tools: Tuple[str, ...]
    workplace: LocalizedText
    rank_titles_en: Tuple[str, str, str, str, str]
    rank_titles_fa: Tuple[str, str, str, str, str]

    def rank_title(self, level: int, lang: str = "en") -> str:
        idx = max(0, min(4, int(level) - 1))
        return self.rank_titles_fa[idx] if lang == "fa" else self.rank_titles_en[idx]

    def calculate_monthly_income(self, level: int, skill_score: int = 0) -> Decimal:
        """Calculate Decimal monthly income based on career level (1..5) and skill."""
        lvl = max(1, min(5, int(level)))
        multiplier = Decimal("1.00") + Decimal("0.35") * Decimal(lvl - 1)
        skill_bonus = Decimal(max(0, min(100, skill_score))) * Decimal("4.50")
        return q_money(self.base_monthly_income * multiplier + skill_bonus)

    def required_skill_for_level(self, target_level: int) -> int:
        lvl = max(1, min(5, int(target_level)))
        return min(100, self.min_skill_entry + (lvl - 1) * 18)

    def to_dict(self) -> Dict[str, object]:
        return {
            "career_id": self.career_id,
            "title": self.title.to_dict(),
            "primary_skill": self.primary_skill,
            "secondary_skills": list(self.secondary_skills),
            "min_skill_entry": self.min_skill_entry,
            "training_path": list(self.training_path),
            "base_monthly_income": str(q_money(self.base_monthly_income)),
            "tools": list(self.tools),
            "workplace": self.workplace.to_dict(),
            "rank_titles_en": list(self.rank_titles_en),
            "rank_titles_fa": list(self.rank_titles_fa),
        }


CAREER_ROLES: Dict[str, CareerRole] = {
    "musician": CareerRole(
        career_id="musician",
        title=LocalizedText("Musician", "نوازنده"),
        primary_skill="instrument_performance",
        secondary_skills=("rhythm", "music_theory", "ensemble"),
        min_skill_entry=15,
        training_path=("instrument_class", "rhythm_training", "ensemble_class"),
        base_monthly_income=Decimal("1800.00"),
        tools=("instrument", "metronome", "sheet_music_stand"),
        workplace=LocalizedText("Concert Hall / Studio / Band Stage", "تالار کنسرت / استودیو / صحنه گروه"),
        rank_titles_en=("Session Rookie", "Ensemble Player", "Lead Instrumentalist", "Virtuoso", "Master Musician"),
        rank_titles_fa=("نوازنده تازه‌کار", "نوازنده گروه", "تک‌نواز اصلی", "چیره‌دست", "استاد نوازندگی"),
    ),
    "vocalist": CareerRole(
        career_id="vocalist",
        title=LocalizedText("Vocalist", "خواننده"),
        primary_skill="vocal_performance",
        secondary_skills=("rhythm", "stage_presence", "music_theory"),
        min_skill_entry=15,
        training_path=("vocal_class", "rhythm_training", "ensemble_class"),
        base_monthly_income=Decimal("1900.00"),
        tools=("condenser_mic", "pop_filter", "in_ear_monitor"),
        workplace=LocalizedText("Recording Studio / Live Venue", "استودیو ضبط / سالن اجرا"),
        rank_titles_en=("Backup Singer", "Session Vocalist", "Lead Vocalist", "Star Performer", "Iconic Voice"),
        rank_titles_fa=("هم‌خوان", "خواننده استودیویی", "خواننده اصلی", "ستاره صحنه", "صدای ماندگار"),
    ),
    "composer": CareerRole(
        career_id="composer",
        title=LocalizedText("Composer", "آهنگساز"),
        primary_skill="composition",
        secondary_skills=("music_theory", "arrangement", "instrument_performance"),
        min_skill_entry=20,
        training_path=("music_theory", "composition_class", "arrangement_class"),
        base_monthly_income=Decimal("2300.00"),
        tools=("notation_software", "midi_keyboard", "headset"),
        workplace=LocalizedText("Writing Room / Music Studio", "اتاق آهنگسازی / استودیو موسیقی"),
        rank_titles_en=("Sketch Writer", "Melody Composer", "Score Composer", "Principal Composer", "Grand Composer"),
        rank_titles_fa=("نویسنده ایده", "آهنگساز ملودی", "آهنگساز ارکسترال", "آهنگساز ارشد", "استاد آهنگسازی"),
    ),
    "arranger": CareerRole(
        career_id="arranger",
        title=LocalizedText("Arranger", "تنظیم‌کننده"),
        primary_skill="arrangement",
        secondary_skills=("music_theory", "composition", "electronic_music"),
        min_skill_entry=20,
        training_path=("music_theory", "arrangement_class", "electronic_music_class"),
        base_monthly_income=Decimal("2200.00"),
        tools=("daw_workstation", "midi_controller", "studio_monitors"),
        workplace=LocalizedText("Production Suite / Recording Studio", "اتاق تنظیم / استودیو ضبط"),
        rank_titles_en=("Junior Arranger", "Track Arranger", "Senior Arranger", "Chief Arranger", "Master Arranger"),
        rank_titles_fa=("تنظیم‌کننده تازه‌کار", "تنظیم‌کننده قطعه", "تنظیم‌کننده ارشد", "سرتنظیم‌کننده", "استاد تنظیم"),
    ),
    "conductor": CareerRole(
        career_id="conductor",
        title=LocalizedText("Conductor", "رهبر ارکستر"),
        primary_skill="conducting",
        secondary_skills=("music_theory", "ensemble", "rhythm"),
        min_skill_entry=30,
        training_path=("music_theory", "ensemble_class", "arrangement_class"),
        base_monthly_income=Decimal("3200.00"),
        tools=("baton", "full_score_binder", "podium"),
        workplace=LocalizedText("Symphony Hall / Orchestra Stage", "تالار سمفونی / صحنه ارکستر"),
        rank_titles_en=("Assistant Conductor", "Chamber Conductor", "Resident Conductor", "Principal Conductor", "Maestro"),
        rank_titles_fa=("دستیار رهبر", "رهبر مجلسی", "رهبر مقیم", "رهبر اصلی", "مایسترو"),
    ),
    "music_producer": CareerRole(
        career_id="music_producer",
        title=LocalizedText("Music Producer", "تهیه‌کننده موسیقی"),
        primary_skill="music_production",
        secondary_skills=("arrangement", "mixing", "business_management"),
        min_skill_entry=25,
        training_path=("electronic_music_class", "arrangement_class", "music_theory"),
        base_monthly_income=Decimal("3400.00"),
        tools=("daw_workstation", "audio_interface", "reference_monitors"),
        workplace=LocalizedText("Recording Studio / Record Label", "استودیو ضبط / شرکت نشر موسیقی"),
        rank_titles_en=("Beat Apprentice", "Associate Producer", "Track Producer", "Executive Producer", "Visionary Producer"),
        rank_titles_fa=("کارآموز تولید", "همیار تهیه‌کننده", "تهیه‌کننده قطعه", "تهیه‌کننده اجرایی", "تهیه‌کننده برجسته"),
    ),
    "recording_engineer": CareerRole(
        career_id="recording_engineer",
        title=LocalizedText("Recording Engineer", "مهندس ضبط"),
        primary_skill="recording_engineering",
        secondary_skills=("acoustics", "mixing", "electronic_music"),
        min_skill_entry=20,
        training_path=("electronic_music_class", "rhythm_training"),
        base_monthly_income=Decimal("2500.00"),
        tools=("microphone_kit", "mixing_console", "preamp_rack"),
        workplace=LocalizedText("Recording Studio Control Room", "اتاق کنترل استودیو ضبط"),
        rank_titles_en=("Tape Assistant", "Session Engineer", "Lead Engineer", "Chief Recording Engineer", "Acoustic Legend"),
        rank_titles_fa=("دستیار ضبط", "مهندس جلسه", "مهندس ارشد ضبط", "سرپرست مهندسی ضبط", "استاد آکوستیک ضبط"),
    ),
    "sound_engineer": CareerRole(
        career_id="sound_engineer",
        title=LocalizedText("Sound Engineer", "مهندس صدا"),
        primary_skill="live_sound",
        secondary_skills=("acoustics", "mixing", "recording_engineering"),
        min_skill_entry=20,
        training_path=("electronic_music_class", "ensemble_class"),
        base_monthly_income=Decimal("2450.00"),
        tools=("digital_mixer", "spl_meter", "stage_box"),
        workplace=LocalizedText("Concert Venue / Festival Stage", "سالن کنسرت / صحنه جشنواره"),
        rank_titles_en=("Stage Tech", "Monitor Engineer", "FOH Engineer", "Head Sound Designer", "Master Sound Engineer"),
        rank_titles_fa=("تکنسین صحنه", "مهندس مانیتورینگ", "مهندس صدای سالن", "طراح ارشد صدا", "استاد مهندسی صدا"),
    ),
    "artist_manager": CareerRole(
        career_id="artist_manager",
        title=LocalizedText("Artist Manager", "مدیر هنری هنرمند"),
        primary_skill="artist_management",
        secondary_skills=("business_management", "negotiation", "promotion"),
        min_skill_entry=18,
        training_path=("music_theory", "ensemble_class"),
        base_monthly_income=Decimal("2900.00"),
        tools=("contract_ledger", "schedule_planner", "press_kit"),
        workplace=LocalizedText("Talent Agency / Record Label", "آژانس هنری / شرکت نشر موسیقی"),
        rank_titles_en=("Junior Coordinator", "Talent Rep", "Artist Manager", "Senior Partner", "Industry Mogul"),
        rank_titles_fa=("هماهنگ‌کننده تازه‌کار", "نماینده هنرمند", "مدیر هنرمند", "شریک ارشد", "چهره کلیدی صنعت"),
    ),
    "studio_manager": CareerRole(
        career_id="studio_manager",
        title=LocalizedText("Studio Manager", "مدیر استودیو"),
        primary_skill="studio_operations",
        secondary_skills=("business_management", "recording_engineering", "acoustics"),
        min_skill_entry=20,
        training_path=("electronic_music_class", "music_theory"),
        base_monthly_income=Decimal("3000.00"),
        tools=("booking_ledger", "maintenance_log", "inventory_sheet"),
        workplace=LocalizedText("Recording Studio Facility", "مجموعه استودیو ضبط"),
        rank_titles_en=("Desk Manager", "Room Coordinator", "Studio Manager", "Facility Director", "Executive Director"),
        rank_titles_fa=("مسئول پذیرش", "هماهنگ‌کننده اتاق‌ها", "مدیر استودیو", "مدیر مجموعه", "مدیر اجرایی"),
    ),
    "music_teacher": CareerRole(
        career_id="music_teacher",
        title=LocalizedText("Music Teacher", "مدرس موسیقی"),
        primary_skill="music_pedagogy",
        secondary_skills=("music_theory", "instrument_performance", "rhythm"),
        min_skill_entry=22,
        training_path=("music_theory", "instrument_class", "vocal_class"),
        base_monthly_income=Decimal("2100.00"),
        tools=("teaching_syllabus", "metronome", "piano"),
        workplace=LocalizedText("Music School / Private Conservatory", "آموزشگاه موسیقی / هنرستان خصوصی"),
        rank_titles_en=("Practice Tutor", "Instructor", "Senior Educator", "Department Chair", "Master Pedagog"),
        rank_titles_fa=("مربی تمرین", "مدرس موسیقی", "مدرس ارشد", "مدیر گروه آموزشی", "استاد برجسته آموزش"),
    ),
    "music_critic": CareerRole(
        career_id="music_critic",
        title=LocalizedText("Music Critic", "منتقد موسیقی"),
        primary_skill="music_criticism",
        secondary_skills=("music_theory", "writing", "history"),
        min_skill_entry=15,
        training_path=("music_theory", "composition_class"),
        base_monthly_income=Decimal("1950.00"),
        tools=("review_notebook", "reference_headphones", "press_pass"),
        workplace=LocalizedText("Music Journal / Radio Studio / Concert Hall", "نشریه موسیقی / استودیو رادیو / تالار کنسرت"),
        rank_titles_en=("Freelance Reviewer", "Columnist", "Senior Critic", "Chief Editor", "Cultural Authority"),
        rank_titles_fa=("نقدنویس آزاد", "ستون‌نویس موسیقی", "منتقد ارشد", "سردبیر موسیقی", "مرجع نقد فرهنگی"),
    ),
    "concert_promoter": CareerRole(
        career_id="concert_promoter",
        title=LocalizedText("Concert Promoter", "برگزارکننده کنسرت"),
        primary_skill="concert_promotion",
        secondary_skills=("promotion", "business_management", "negotiation"),
        min_skill_entry=18,
        training_path=("ensemble_class", "music_theory"),
        base_monthly_income=Decimal("3100.00"),
        tools=("ticket_ledger", "venue_directory", "campaign_kit"),
        workplace=LocalizedText("Event Agency / Live Venue", "آژانس رویداد / سالن کنسرت"),
        rank_titles_en=("Flyer Scout", "Club Promoter", "Tour Promoter", "Festival Producer", "Head Promoter"),
        rank_titles_fa=("مبلغ رویداد", "برگزارکننده کلاب", "برگزارکننده تور", "تهیه‌کننده جشنواره", "مدیر کل برگزاری"),
    ),
    "band_manager": CareerRole(
        career_id="band_manager",
        title=LocalizedText("Band Manager", "مدیر گروه موسیقی"),
        primary_skill="band_management",
        secondary_skills=("business_management", "artist_management", "promotion"),
        min_skill_entry=18,
        training_path=("ensemble_class", "music_theory"),
        base_monthly_income=Decimal("2650.00"),
        tools=("tour_budget_sheet", "rehearsal_schedule", "setlist_binder"),
        workplace=LocalizedText("Rehearsal Space / Tour Bus / Venue", "اتاق تمرین / اتوبوس تور / سالن اجرا"),
        rank_titles_en=("Road Coordinator", "Band Rep", "Band Manager", "Tour Director", "Executive Band Manager"),
        rank_titles_fa=("هماهنگ‌کننده صحنه", "نماینده گروه", "مدیر گروه", "مدیر تور", "مدیر ارشد گروه"),
    ),
}


def list_careers() -> List[CareerRole]:
    """Return all 14 music industry career definitions."""
    return list(CAREER_ROLES.values())


def get_career(career_id: str) -> CareerRole:
    if career_id not in CAREER_ROLES:
        raise KeyError(f"Unknown career_id: {career_id}")
    return CAREER_ROLES[career_id]


def assign_career(character: MusicCharacter, career_id: str) -> Tuple[bool, str]:
    """Assign a career role to a character if they meet the entry skill."""
    role = get_career(career_id)
    current_skill = character.get_skill(role.primary_skill)
    if current_skill < role.min_skill_entry:
        return False, (
            f"Skill '{role.primary_skill}' too low ({current_skill} < {role.min_skill_entry})"
        )
    character.career_id = role.career_id
    character.career_level = 1
    return True, f"Assigned to {role.title.en} (Rank 1: {role.rank_title(1)})"


def promote_character(character: MusicCharacter) -> Tuple[bool, str]:
    """Advance character career rank if skill and fame criteria are met."""
    if not character.career_id:
        return False, "Character has no assigned career."
    role = get_career(character.career_id)
    if character.career_level >= 5:
        return False, "Already at maximum career level (5)."
    target_level = character.career_level + 1
    needed_skill = role.required_skill_for_level(target_level)
    current_skill = character.get_skill(role.primary_skill)
    if current_skill < needed_skill:
        return False, f"Need {role.primary_skill} >= {needed_skill} (currently {current_skill})."
    character.career_level = target_level
    return True, f"Promoted to Rank {target_level}: {role.rank_title(target_level)}"


def pay_monthly_salary(character: MusicCharacter) -> Optional[Decimal]:
    """Pay monthly Decimal salary for the character's current music career."""
    if not character.career_id:
        return None
    role = get_career(character.career_id)
    income = role.calculate_monthly_income(
        level=character.career_level,
        skill_score=character.get_skill(role.primary_skill),
    )
    character.credit(income)
    return income
