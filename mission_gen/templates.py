"""Bilingual (fa/en) mission templates and sound_gen event key mappings."""

from __future__ import annotations

from typing import Any, Dict, List

from .models import MissionCategory

CATEGORY_LABELS: Dict[MissionCategory, Dict[str, str]] = {
    MissionCategory.DELIVERY: {"fa": "ارسال و تحویل", "en": "Delivery"},
    MissionCategory.TRANSIT_SHIFT: {"fa": "رانندگی متروباس و مسیر", "en": "Transit Shift"},
    MissionCategory.EMERGENCY: {"fa": "امداد و اورژانس", "en": "Emergency Response"},
    MissionCategory.CAREER_TASK: {"fa": "مأموریت شغلی", "en": "Career Task"},
    MissionCategory.EXPLORATION: {"fa": "سفر و کشف مناطق", "en": "Exploration"},
    MissionCategory.DRIVING_CHALLENGE: {"fa": "چالش رانندگی", "en": "Driving Challenge"},
    MissionCategory.SOCIAL_HELP: {"fa": "کمک به شهروندان", "en": "Social Help"},
    MissionCategory.WEATHER_RESPONSE: {"fa": "مدیریت شرایط جوی خاص", "en": "Weather Response"},
}

WEATHER_LABELS: Dict[str, Dict[str, str]] = {
    "clear": {"fa": "آفتابی و صاف", "en": "clear"},
    "rain": {"fa": "بارانی", "en": "rainy"},
    "storm": {"fa": "طوفانی", "en": "stormy"},
    "snow": {"fa": "برفی", "en": "snowy"},
    "heatwave": {"fa": "موج گرما", "en": "heatwave"},
    "fog": {"fa": "مه‌آلود", "en": "foggy"},
    "dust": {"fa": "گردوغبار", "en": "dusty"},
}

TIME_LABELS: Dict[str, Dict[str, str]] = {
    "morning": {"fa": "صبح", "en": "morning"},
    "afternoon": {"fa": "بعدازظهر", "en": "afternoon"},
    "evening": {"fa": "عصر", "en": "evening"},
    "night": {"fa": "شب", "en": "night"},
}

# Sound event keys aligned with sound_gen/ naming conventions
CATEGORY_SOUNDS: Dict[MissionCategory, Dict[str, str]] = {
    MissionCategory.DELIVERY: {
        "start": "mission_delivery_start",
        "step": "delivery_package_ping",
        "complete": "mission_complete_chime",
        "fail": "mission_fail_buzz",
    },
    MissionCategory.TRANSIT_SHIFT: {
        "start": "transit_bell_start",
        "step": "transit_stop_chime",
        "complete": "mission_complete_chime",
        "fail": "mission_fail_buzz",
    },
    MissionCategory.EMERGENCY: {
        "start": "emergency_dispatch_siren",
        "step": "emergency_radio_ack",
        "complete": "emergency_all_clear",
        "fail": "emergency_alert_fail",
    },
    MissionCategory.CAREER_TASK: {
        "start": "career_task_open",
        "step": "ui_tick",
        "complete": "mission_complete_chime",
        "fail": "mission_fail_buzz",
    },
    MissionCategory.EXPLORATION: {
        "start": "explore_compass_chime",
        "step": "explore_landmark_found",
        "complete": "explore_fanfare",
        "fail": "mission_fail_buzz",
    },
    MissionCategory.DRIVING_CHALLENGE: {
        "start": "driving_engine_ready",
        "step": "driving_checkpoint_ping",
        "complete": "mission_complete_chime",
        "fail": "driving_penalty_horn",
    },
    MissionCategory.SOCIAL_HELP: {
        "start": "social_call_chime",
        "step": "social_thanks_tone",
        "complete": "social_warm_chime",
        "fail": "mission_fail_buzz",
    },
    MissionCategory.WEATHER_RESPONSE: {
        "start": "weather_alert_beep",
        "step": "weather_safe_ping",
        "complete": "weather_clear_chime",
        "fail": "weather_warning_fail",
    },
}

MISSION_TEMPLATES: Dict[MissionCategory, List[Dict[str, Any]]] = {
    MissionCategory.DELIVERY: [
        {
            "title_fa": "تحویل فوری بسته دارویی در {city}",
            "title_en": "Express Medical Parcel Delivery in {city}",
            "briefing_fa": "یک بسته حساس دارویی باید در شرایط جوی {weather} و زمان {time} به مقصدهای مشخص‌شده در {city} برسد.",
            "briefing_en": "A temperature-sensitive medical parcel must reach its destinations in {city} during {weather} {time} conditions.",
            "skill": "navigation",
            "vehicle": "any",
            "base_minutes": 28,
            "base_xp": 80,
            "base_money": 120,
            "base_rep": 8,
            "objectives": [
                ("pickup", "دریافت بسته از انبار مرکزی", "Pick up the parcel at the central depot", 1, False),
                ("dropoff", "تحویل بسته به ایستگاه‌های مقصد", "Deliver to destination drop points", 2, False),
                ("receipt", "تأیید رسید دیجیتال با گیرنده", "Confirm digital receipt with recipient", 1, True),
            ],
        },
        {
            "title_fa": "پخش سفارش‌های بازار محلی در {city}",
            "title_en": "Local Market Order Run in {city}",
            "briefing_fa": "مغازه‌داران {city} سفارش‌های تازه خود را آماده کرده‌اند. آن‌ها را سالم و به‌موقع تحویل دهید.",
            "briefing_en": "Local vendors in {city} have fresh orders ready. Deliver them safely and on time.",
            "skill": "driving",
            "vehicle": "any",
            "base_minutes": 32,
            "base_xp": 75,
            "base_money": 110,
            "base_rep": 7,
            "objectives": [
                ("collect", "جمع‌آوری بسته‌ها از بازار", "Collect orders from the market", 2, False),
                ("deliver", "تحویل بسته‌ها به مشتریان", "Deliver orders to customers", 2, False),
                ("feedback", "ثبت امتیاز رضایت مشتریان", "Collect customer satisfaction ratings", 1, True),
            ],
        },
    ],
    MissionCategory.TRANSIT_SHIFT: [
        {
            "title_fa": "شیفت متروباس خط اصلی {city}",
            "title_en": "Mainline Metrobus Shift in {city}",
            "briefing_fa": "شیفت حمل‌ونقل عمومی {city} را در بازه {time} پوشش دهید و مسافران را با ایمنی جابه‌جا کنید.",
            "briefing_en": "Cover the {time} metrobus shift along the main corridor in {city} and keep passengers safe.",
            "skill": "driving",
            "vehicle": "any",
            "base_minutes": 40,
            "base_xp": 95,
            "base_money": 150,
            "base_rep": 10,
            "objectives": [
                ("inspect", "بازرسی اولیه ایمنی و اعلام صوتی ایستگاه‌ها", "Complete safety check and audio announcements", 1, False),
                ("stops", "توقف دقیق در ایستگاه‌های مسیر", "Stop accurately at route stations", 4, False),
                ("assist", "کمک به مسافر دارای نیاز ویژه برای سوار شدن", "Assist an accessibility-priority passenger boarding", 1, True),
            ],
        },
    ],
    MissionCategory.EMERGENCY: [
        {
            "title_fa": "پاسخ فوری امداد شهری در {city}",
            "title_en": "Urgent Emergency Dispatch in {city}",
            "briefing_fa": "گزارش حادثه در یکی از محله‌های {city} ثبت شده است. سریعاً به محل بروید و اقدامات ایمنی و امدادی را انجام دهید.",
            "briefing_en": "An urgent incident was reported in {city}. Reach the scene promptly and execute safety and aid procedures.",
            "skill": "medical",
            "vehicle": "any",
            "base_minutes": 22,
            "base_xp": 130,
            "base_money": 185,
            "base_rep": 18,
            "objectives": [
                ("respond", "رسیدن به محل حادثه", "Arrive at the incident location", 1, False),
                ("stabilize", "ارزیابی و تثبیت وضعیت مصدوم یا محیط", "Assess and stabilize the scene or patient", 2, False),
                ("report", "ارسال گزارش پایانی به مرکز فرماندهی", "Transmit closing report to dispatch", 1, False),
            ],
        },
    ],
    MissionCategory.CAREER_TASK: [
        {
            "title_fa": "مأموریت تخصصی شغلی در {city}",
            "title_en": "Specialist Career Assignment in {city}",
            "briefing_fa": "بر اساس شغل فعلی شما، یک پروژه کلیدی در {city} آماده انجام است که مهارت حرفه‌ای شما را محک می‌زند.",
            "briefing_en": "Based on your current career, a key assignment in {city} is ready to test your professional skills.",
            "skill": "communication",
            "vehicle": "none",
            "base_minutes": 35,
            "base_xp": 100,
            "base_money": 160,
            "base_rep": 12,
            "objectives": [
                ("brief", "بررسی نیازهای کارفرما", "Review assignment requirements", 1, False),
                ("execute", "انجام مراحل اصلی پروژه", "Complete core project milestones", 2, False),
                ("review", "تحویل و دریافت بازخورد", "Submit work and collect feedback", 1, True),
            ],
        },
    ],
    MissionCategory.EXPLORATION: [
        {
            "title_fa": "نقشه‌برداری و کشف نقاط دیدنی {city}",
            "title_en": "Landmark Survey & Exploration in {city}",
            "briefing_fa": "چند نقطه جدید و دسترسی‌پذیر در اطراف {city} را کشف کنید و مسیرهای صوتی را ثبت نمایید.",
            "briefing_en": "Discover accessible landmarks around {city} and log audio route notes.",
            "skill": "navigation",
            "vehicle": "none",
            "base_minutes": 45,
            "base_xp": 85,
            "base_money": 90,
            "base_rep": 11,
            "objectives": [
                ("landmark", "بازدید از نقاط دیدنی منطقه", "Visit regional landmarks", 3, False),
                ("note", "ثبت یادداشت راهنمای صوتی مسیر", "Record an audio route accessibility note", 1, True),
            ],
        },
    ],
    MissionCategory.DRIVING_CHALLENGE: [
        {
            "title_fa": "چالش مهارت رانندگی ایمن در {city}",
            "title_en": "Precision Safe-Driving Challenge in {city}",
            "briefing_fa": "مسیر تمرینی {city} را در هوای {weather} با کمترین خطا و کنترل سرعت دقیق به پایان برسانید.",
            "briefing_en": "Complete the {city} course in {weather} weather with minimal penalties and smooth speed control.",
            "skill": "driving",
            "vehicle": "bicycle",
            "base_minutes": 20,
            "base_xp": 95,
            "base_money": 135,
            "base_rep": 9,
            "objectives": [
                ("checkpoints", "عبور از ایستگاه‌های کنترل مسیر", "Pass route checkpoints cleanly", 4, False),
                ("finish", "توقف ایمن در خط پایان", "Finish with a safe stop at the goal", 1, False),
            ],
        },
    ],
    MissionCategory.SOCIAL_HELP: [
        {
            "title_fa": "همیاری با شهروندان محله در {city}",
            "title_en": "Neighborhood Citizen Assistance in {city}",
            "briefing_fa": "چند نفر از ساکنان {city} برای انجام کارهای روزمره و همراهی در مسیر نیاز به کمک دارند.",
            "briefing_en": "Several residents in {city} need help with errands and accessible route companionship.",
            "skill": "communication",
            "vehicle": "none",
            "base_minutes": 30,
            "base_xp": 75,
            "base_money": 85,
            "base_rep": 16,
            "objectives": [
                ("meet", "گفتگو با شهروند و شنیدن درخواست", "Meet resident and gather request details", 1, False),
                ("help", "انجام کمک‌های خواسته‌شده", "Complete requested assistance tasks", 2, False),
                ("checkin", "اطمینان از رضایت و ایمنی شهروند", "Confirm resident safety and satisfaction", 1, True),
            ],
        },
    ],
    MissionCategory.WEATHER_RESPONSE: [
        {
            "title_fa": "مدیریت هشدار هوای {weather} در {city}",
            "title_en": "Weather Alert Response ({weather}) in {city}",
            "briefing_fa": "به دلیل شرایط {weather} در {city}، بررسی مسیرها و ارسال هشدارهای ایمنی به شهروندان در اولویت است.",
            "briefing_en": "Due to {weather} conditions in {city}, inspecting routes and issuing citizen safety alerts is top priority.",
            "skill": "stamina",
            "vehicle": "any",
            "base_minutes": 26,
            "base_xp": 115,
            "base_money": 155,
            "base_rep": 15,
            "objectives": [
                ("inspect_zone", "بررسی نقاط آسیب‌پذیر شهر", "Inspect weather-impacted zones", 2, False),
                ("alert", "ارسال راهنمای ایمنی صوتی به محله", "Broadcast audio safety guidance", 1, False),
                ("supply", "تحویل بسته امدادی هواشناسی", "Deliver weather emergency supply kit", 1, True),
            ],
        },
    ],
}

STORY_ARC_TEMPLATES: List[Dict[str, Any]] = [
    {
        "arc_id": "arc_paradise_lifeline",
        "title_fa": "خط نجات بهشت",
        "title_en": "Paradise Lifeline",
        "description_fa": "یک رشته مأموریت پیوسته برای تقویت شبکه امداد و حمل‌ونقل شهر.",
        "description_en": "A connected mission chain strengthening the city's transit and emergency network.",
        "categories": [
            MissionCategory.EXPLORATION,
            MissionCategory.DELIVERY,
            MissionCategory.WEATHER_RESPONSE,
            MissionCategory.EMERGENCY,
        ],
    },
    {
        "arc_id": "arc_city_connector",
        "title_fa": "پیونددهنده محله‌ها",
        "title_en": "Neighborhood Connector",
        "description_fa": "با همکاری شهروندان و رانندگان، ارتباط محله‌ها را دسترس‌پذیرتر کنید.",
        "description_en": "Partner with residents and transit crews to make neighborhoods more accessible.",
        "categories": [
            MissionCategory.SOCIAL_HELP,
            MissionCategory.TRANSIT_SHIFT,
            MissionCategory.DRIVING_CHALLENGE,
            MissionCategory.CAREER_TASK,
        ],
    },
]
