"""Career catalog and localized task templates for Life in Paradise job simulators."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class JobTaskTemplate:
    task_id: str
    title_fa: str
    title_en: str
    action_prompt_fa: str
    action_prompt_en: str
    base_xp: int
    base_pay: float
    energy_cost: float
    stress_delta: float
    weather_sensitive: bool = False
    is_emergency: bool = False


@dataclass(frozen=True)
class CareerDefinition:
    career_id: str
    name_fa: str
    name_en: str
    hourly_base_pay: float
    shift_hours: int
    energy_burn_per_hour: float
    stress_gain_per_hour: float
    outdoor: bool
    tasks: Tuple[JobTaskTemplate, ...]


CAREER_CATALOG: Dict[str, CareerDefinition] = {
    "transit_driver": CareerDefinition(
        career_id="transit_driver",
        name_fa="راننده متروباس و اتوبوس",
        name_en="Transit Driver",
        hourly_base_pay=24.0,
        shift_hours=8,
        energy_burn_per_hour=7.0,
        stress_gain_per_hour=6.0,
        outdoor=True,
        tasks=(
            JobTaskTemplate(
                "td_route_check",
                "بازدید فنی خط METB01",
                "Pre-trip METB01 bus check",
                "ترمزها، درها و سامانه صوتی ایستگاه را بررسی کنید.",
                "Inspect brakes, doors, and stop-announcement audio.",
                18, 12.0, 4.0, 2.0, weather_sensitive=True,
            ),
            JobTaskTemplate(
                "td_rush_stop",
                "سوار کردن مسافران در ساعت اوج",
                "Handle rush-hour boarding",
                "توقف ایمن کنار سکوی ایستگاه و باز کردن در برای مسافران.",
                "Dock cleanly at the curb and board passengers safely.",
                25, 18.0, 6.0, 7.0, weather_sensitive=True,
            ),
            JobTaskTemplate(
                "td_accessibility",
                "کمک به مسافر با ویلچر",
                "Assist wheelchair passenger",
                "رمپ سوار شدن را باز کنید و پس از ایمن‌سازی حرکت کنید.",
                "Deploy the boarding ramp and secure the bay before departing.",
                30, 20.0, 5.0, 1.0,
            ),
        ),
    ),
    "doctor_paramedic": CareerDefinition(
        career_id="doctor_paramedic",
        name_fa="پزشک و اورژانس",
        name_en="Doctor / Paramedic",
        hourly_base_pay=48.0,
        shift_hours=8,
        energy_burn_per_hour=9.0,
        stress_gain_per_hour=10.0,
        outdoor=False,
        tasks=(
            JobTaskTemplate(
                "med_triage",
                "تریاژ بیمار جدید",
                "Triage incoming patient",
                "علائم حیاتی را ثبت و اولویت درمان را مشخص کنید.",
                "Record vitals and assign treatment priority.",
                32, 30.0, 6.0, 6.0,
            ),
            JobTaskTemplate(
                "med_emergency",
                "ماموریت فوری آمبولانس",
                "Urgent ambulance dispatch",
                "بیمار را با اکسیژن پایدار کرده و به نزدیک‌ترین مرکز برسانید.",
                "Stabilize the patient and transport to the nearest hospital.",
                45, 50.0, 10.0, 12.0, weather_sensitive=True, is_emergency=True,
            ),
            JobTaskTemplate(
                "med_consult",
                "مشاوره و نسخه بیمار",
                "Patient consultation",
                "شرح حال بیمار را بشنوید و برنامه درمانی واضح ارائه دهید.",
                "Review symptoms and explain a clear care plan.",
                26, 28.0, 5.0, 3.0,
            ),
        ),
    ),
    "firefighter": CareerDefinition(
        career_id="firefighter",
        name_fa="آتش‌نشان",
        name_en="Firefighter",
        hourly_base_pay=36.0,
        shift_hours=8,
        energy_burn_per_hour=10.0,
        stress_gain_per_hour=9.0,
        outdoor=True,
        tasks=(
            JobTaskTemplate(
                "ff_gear",
                "آماده‌باش تجهیزات ایمنی",
                "Ready safety gear",
                "کپسول اکسیژن و شلنگ‌های فشار قوی را آزمایش کنید.",
                "Check breathing apparatus and high-pressure hoses.",
                20, 15.0, 5.0, 2.0,
            ),
            JobTaskTemplate(
                "ff_rescue",
                "اطفای حریق و امداد",
                "Extinguish fire and rescue",
                "منبع آتش را مهار کنید و مسیر خروج امن بسازید.",
                "Contain the blaze and clear the evacuation corridor.",
                50, 55.0, 12.0, 14.0, weather_sensitive=True, is_emergency=True,
            ),
            JobTaskTemplate(
                "ff_hazard",
                "ایمن‌سازی معبر پس از طوفان",
                "Clear storm roadway hazard",
                "شاخه‌ها و موانع خطرناک را از مسیر خودروها بردارید.",
                "Remove fallen debris and restore safe lane access.",
                28, 25.0, 8.0, 5.0, weather_sensitive=True,
            ),
        ),
    ),
    "chef": CareerDefinition(
        career_id="chef",
        name_fa="آشپز رستوران",
        name_en="Chef",
        hourly_base_pay=22.0,
        shift_hours=7,
        energy_burn_per_hour=8.0,
        stress_gain_per_hour=7.0,
        outdoor=False,
        tasks=(
            JobTaskTemplate(
                "chef_prep",
                "آماده‌سازی مواد اولیه",
                "Morning ingredient prep",
                "سبزیجات و ادویه‌ها را بر اساس منوی روز آماده کنید.",
                "Prep fresh produce and seasonings for the daily menu.",
                18, 12.0, 5.0, 2.0,
            ),
            JobTaskTemplate(
                "chef_rush",
                "سرو هم‌زمان سفارش‌های ناهار",
                "Handle lunch rush orders",
                "سفارش‌ها را با حرارت کنترل‌شده و به‌موقع تحویل دهید.",
                "Plate and deliver concurrent lunch orders on time.",
                28, 22.0, 7.0, 8.0,
            ),
            JobTaskTemplate(
                "chef_special",
                "طراحی غذای ویژه فصل",
                "Create seasonal special",
                "طعم جدیدی متناسب با فصل جاری پارادایس پیشنهاد دهید.",
                "Craft a signature dish matching the current Paradise season.",
                32, 26.0, 6.0, 3.0,
            ),
        ),
    ),
    "engineer_mechanic": CareerDefinition(
        career_id="engineer_mechanic",
        name_fa="مکانیک و مهندس",
        name_en="Engineer / Mechanic",
        hourly_base_pay=34.0,
        shift_hours=8,
        energy_burn_per_hour=7.5,
        stress_gain_per_hour=5.5,
        outdoor=False,
        tasks=(
            JobTaskTemplate(
                "eng_diag",
                "عیب‌یابی موتور خودرو",
                "Engine diagnostics",
                "کد خطاها را بررسی و علت افت توان را پیدا کنید.",
                "Read diagnostic codes and isolate the power loss.",
                24, 24.0, 5.0, 4.0,
            ),
            JobTaskTemplate(
                "eng_brakes",
                "سرویس ترمز و تایر",
                "Brake and tire service",
                "لنت‌های فرسوده را تعویض و فشار تایرها را تنظیم کنید.",
                "Replace worn pads and balance tire pressure.",
                28, 30.0, 7.0, 3.0,
            ),
            JobTaskTemplate(
                "eng_grid",
                "بازبینی ایمنی تجهیزات شهری",
                "Inspect municipal equipment",
                "عملکرد حسگرها و تغذیه اضطراری را تست کنید.",
                "Verify sensors and backup power rails.",
                34, 36.0, 6.0, 5.0, weather_sensitive=True,
            ),
        ),
    ),
    "software_developer": CareerDefinition(
        career_id="software_developer",
        name_fa="برنامه‌نویس",
        name_en="Software Developer",
        hourly_base_pay=44.0,
        shift_hours=8,
        energy_burn_per_hour=5.5,
        stress_gain_per_hour=6.0,
        outdoor=False,
        tasks=(
            JobTaskTemplate(
                "dev_feature",
                "پیاده‌سازی قابلیت دسترس‌پذیری",
                "Build accessibility feature",
                "کد اعلان صوتی جدید را پیاده‌سازی و مستند کنید.",
                "Implement and document the new screen-reader announcement flow.",
                30, 32.0, 5.0, 4.0,
            ),
            JobTaskTemplate(
                "dev_bugfix",
                "رفع باگ حیاتی مسیریابی",
                "Fix critical routing bug",
                "خطای محاسبه تاخیر را با تست واحد برطرف کنید.",
                "Resolve the delay-calculation defect and add unit tests.",
                36, 40.0, 6.0, 8.0, is_emergency=True,
            ),
            JobTaskTemplate(
                "dev_review",
                "بازبینی کد هم‌تیمی‌ها",
                "Peer code review",
                "ساختار ماژول‌ها و خوانایی کد را بررسی کنید.",
                "Audit module clarity, edge cases, and test coverage.",
                22, 20.0, 4.0, 2.0,
            ),
        ),
    ),
    "teacher": CareerDefinition(
        career_id="teacher",
        name_fa="معلم",
        name_en="Teacher",
        hourly_base_pay=26.0,
        shift_hours=6,
        energy_burn_per_hour=6.5,
        stress_gain_per_hour=5.0,
        outdoor=False,
        tasks=(
            JobTaskTemplate(
                "tch_lesson",
                "تدریس درس اصلی",
                "Deliver core lesson",
                "مبحث امروز را با مثال‌های ساده و قابل‌فهم آموزش دهید.",
                "Present today's topic with clear, accessible examples.",
                24, 18.0, 5.0, 3.0,
            ),
            JobTaskTemplate(
                "tch_support",
                "پشتیبانی فردی از دانش‌آموز",
                "One-on-one student support",
                "ابهام‌های دانش‌آموز را برطرف کرده و تمرین مناسب بدهید.",
                "Clarify sticking points and assign tailored practice.",
                28, 20.0, 4.0, 2.0,
            ),
            JobTaskTemplate(
                "tch_grade",
                "ارزیابی و بازخورد تمرین‌ها",
                "Grade assignments",
                "نقاط قوت و موارد نیازمند بهبود را ثبت کنید.",
                "Score submissions with constructive feedback.",
                20, 14.0, 4.0, 3.0,
            ),
        ),
    ),
    "shopkeeper": CareerDefinition(
        career_id="shopkeeper",
        name_fa="فروشنده و مغازه‌دار",
        name_en="Shopkeeper / Merchant",
        hourly_base_pay=20.0,
        shift_hours=8,
        energy_burn_per_hour=6.0,
        stress_gain_per_hour=4.5,
        outdoor=False,
        tasks=(
            JobTaskTemplate(
                "shop_stock",
                "چیدمان و کنترل موجودی",
                "Restock shelves",
                "کالاهای پرفروش را شمارش و قفسه‌ها را تکمیل کنید.",
                "Count fast-moving items and restock front shelves.",
                16, 12.0, 4.0, 2.0,
            ),
            JobTaskTemplate(
                "shop_serve",
                "رسیدگی به مشتری",
                "Assist customer checkout",
                "نیاز مشتری را بشنوید، فاکتور را دقیق صادر کنید.",
                "Help the customer find items and complete accurate checkout.",
                20, 18.0, 4.0, 3.0,
            ),
            JobTaskTemplate(
                "shop_rush",
                "مدیریت صف شلوغ خرید",
                "Manage busy checkout queue",
                "با آرامش و سرعت بالا خرید مشتریان را نهایی کنید.",
                "Keep the queue moving smoothly and politely.",
                26, 24.0, 6.0, 7.0, weather_sensitive=True,
            ),
        ),
    ),
}


def get_career(career_id: str) -> CareerDefinition:
    key = career_id.strip().lower()
    if key not in CAREER_CATALOG:
        raise KeyError(f"Unknown career_id: {career_id!r}. Available: {sorted(CAREER_CATALOG)}")
    return CAREER_CATALOG[key]
