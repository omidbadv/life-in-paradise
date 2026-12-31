"""Section A: International Media Network.

Covers global news networks, regional networks, local country media,
international newspapers, fictional news agencies, foreign radio networks,
cultural/economic/trade/tourism/science programs, fictional interviews,
chronological news archive, text-first/listenable delivery, publication timestamps,
country/city categories, and bilingual fa/en content.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .models import AriaAnnouncement, BilingualText, LanguageCode, utc_now_iso, validate_id

OUTLET_TYPES = (
    "global_network",
    "regional_network",
    "local_media",
    "international_newspaper",
    "fictional_news_agency",
    "foreign_radio",
)

PROGRAM_CATEGORIES = (
    "cultural",
    "economic",
    "trade",
    "tourism",
    "science",
    "sports",
    "general",
)


@dataclass
class MediaOutlet:
    outlet_id: str
    name: BilingualText
    outlet_type: str
    country_code: str
    city: str
    region: str
    languages: list[str]
    listenable: bool = True
    text_first: bool = True
    programs: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        validate_id(self.outlet_id, field_name="outlet_id")
        if self.outlet_type not in OUTLET_TYPES:
            raise ValueError(f"Unsupported outlet_type: {self.outlet_type}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "outlet_id": self.outlet_id,
            "name": self.name.to_dict(),
            "outlet_type": self.outlet_type,
            "country_code": self.country_code,
            "city": self.city,
            "region": self.region,
            "languages": list(self.languages),
            "listenable": self.listenable,
            "text_first": self.text_first,
            "programs": list(self.programs),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MediaOutlet":
        return cls(
            outlet_id=str(data["outlet_id"]),
            name=BilingualText.from_dict(data["name"]),
            outlet_type=str(data["outlet_type"]),
            country_code=str(data["country_code"]),
            city=str(data["city"]),
            region=str(data["region"]),
            languages=list(data.get("languages", ["en"])),
            listenable=bool(data.get("listenable", True)),
            text_first=bool(data.get("text_first", True)),
            programs=list(data.get("programs", [])),
        )


@dataclass
class MediaProgram:
    program_id: str
    outlet_id: str
    title: BilingualText
    category: str
    description: BilingualText
    schedule_label: BilingualText
    listenable: bool = True

    def __post_init__(self) -> None:
        validate_id(self.program_id, field_name="program_id")
        if self.category not in PROGRAM_CATEGORIES:
            raise ValueError(f"Unsupported program category: {self.category}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "program_id": self.program_id,
            "outlet_id": self.outlet_id,
            "title": self.title.to_dict(),
            "category": self.category,
            "description": self.description.to_dict(),
            "schedule_label": self.schedule_label.to_dict(),
            "listenable": self.listenable,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MediaProgram":
        return cls(
            program_id=str(data["program_id"]),
            outlet_id=str(data["outlet_id"]),
            title=BilingualText.from_dict(data["title"]),
            category=str(data["category"]),
            description=BilingualText.from_dict(data["description"]),
            schedule_label=BilingualText.from_dict(data["schedule_label"]),
            listenable=bool(data.get("listenable", True)),
        )


@dataclass
class FictionalInterview:
    interview_id: str
    outlet_id: str
    interviewee_name: str
    role: BilingualText
    topic: BilingualText
    transcript: BilingualText
    country_code: str
    published_at: str

    def __post_init__(self) -> None:
        validate_id(self.interview_id, field_name="interview_id")

    def to_dict(self) -> dict[str, Any]:
        return {
            "interview_id": self.interview_id,
            "outlet_id": self.outlet_id,
            "interviewee_name": self.interviewee_name,
            "role": self.role.to_dict(),
            "topic": self.topic.to_dict(),
            "transcript": self.transcript.to_dict(),
            "country_code": self.country_code,
            "published_at": self.published_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FictionalInterview":
        return cls(
            interview_id=str(data["interview_id"]),
            outlet_id=str(data["outlet_id"]),
            interviewee_name=str(data["interviewee_name"]),
            role=BilingualText.from_dict(data["role"]),
            topic=BilingualText.from_dict(data["topic"]),
            transcript=BilingualText.from_dict(data["transcript"]),
            country_code=str(data["country_code"]),
            published_at=str(data["published_at"]),
        )


@dataclass
class NewsArticle:
    article_id: str
    source_event_id: str
    outlet_id: str
    category: str
    country_code: str
    city: str
    published_at: str
    tick: int
    headline: BilingualText
    body: BilingualText
    languages: list[str] = field(default_factory=lambda: ["en", "fa"])
    listenable_transcript: bool = True
    verified_grounded: bool = True

    def __post_init__(self) -> None:
        validate_id(self.article_id, field_name="article_id")
        validate_id(self.source_event_id, field_name="source_event_id")

    def render_accessible(self, lang: LanguageCode = "en") -> AriaAnnouncement:
        text = (
            f"[{self.category}] {self.headline.get(lang)} — "
            f"{self.city}, {self.country_code} ({self.published_at}): {self.body.get(lang)}"
        )
        return AriaAnnouncement.create(text, lang=lang, aria_live="polite")

    def to_dict(self) -> dict[str, Any]:
        return {
            "article_id": self.article_id,
            "source_event_id": self.source_event_id,
            "outlet_id": self.outlet_id,
            "category": self.category,
            "country_code": self.country_code,
            "city": self.city,
            "published_at": self.published_at,
            "tick": self.tick,
            "headline": self.headline.to_dict(),
            "body": self.body.to_dict(),
            "languages": list(self.languages),
            "listenable_transcript": self.listenable_transcript,
            "verified_grounded": self.verified_grounded,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "NewsArticle":
        return cls(
            article_id=str(data["article_id"]),
            source_event_id=str(data["source_event_id"]),
            outlet_id=str(data["outlet_id"]),
            category=str(data["category"]),
            country_code=str(data["country_code"]),
            city=str(data["city"]),
            published_at=str(data["published_at"]),
            tick=int(data["tick"]),
            headline=BilingualText.from_dict(data["headline"]),
            body=BilingualText.from_dict(data["body"]),
            languages=list(data.get("languages", ["en", "fa"])),
            listenable_transcript=bool(data.get("listenable_transcript", True)),
            verified_grounded=bool(data.get("verified_grounded", True)),
        )


class InternationalMediaNetwork:
    """Registry of global, regional, local media, newspapers, agencies, radio, programs, interviews, and archive."""

    def __init__(self) -> None:
        self.outlets: dict[str, MediaOutlet] = {}
        self.programs: dict[str, MediaProgram] = {}
        self.interviews: dict[str, FictionalInterview] = {}
        self.archive: list[NewsArticle] = []

    def register_outlet(self, outlet: MediaOutlet) -> MediaOutlet:
        self.outlets[outlet.outlet_id] = outlet
        return outlet

    def register_program(self, program: MediaProgram) -> MediaProgram:
        if program.outlet_id not in self.outlets:
            raise KeyError(f"Outlet not registered: {program.outlet_id}")
        self.programs[program.program_id] = program
        if program.program_id not in self.outlets[program.outlet_id].programs:
            self.outlets[program.outlet_id].programs.append(program.program_id)
        return program

    def publish_interview(self, interview: FictionalInterview) -> FictionalInterview:
        if interview.outlet_id not in self.outlets:
            raise KeyError(f"Outlet not registered: {interview.outlet_id}")
        self.interviews[interview.interview_id] = interview
        return interview

    def archive_article(self, article: NewsArticle) -> NewsArticle:
        if article.outlet_id not in self.outlets:
            raise KeyError(f"Outlet not registered: {article.outlet_id}")
        self.archive.append(article)
        self.archive.sort(key=lambda a: (a.tick, a.published_at, a.article_id))
        return article

    def search_archive(
        self,
        *,
        country_code: str | None = None,
        city: str | None = None,
        category: str | None = None,
        lang: str | None = None,
    ) -> list[NewsArticle]:
        results = self.archive
        if country_code:
            cc = country_code.upper()
            results = [a for a in results if a.country_code.upper() == cc]
        if city:
            c = city.lower()
            results = [a for a in results if a.city.lower() == c]
        if category:
            cat = category.lower()
            results = [a for a in results if a.category.lower() == cat]
        if lang:
            results = [a for a in results if lang in a.languages]
        return results

    def bootstrap_default_network(self) -> None:
        """Seed a complete multi-tier fictional international media ecosystem."""
        defaults = [
            MediaOutlet(
                outlet_id="OUT-GWN-01",
                name=BilingualText("Global World News Network", "شبکه جهانی اخبار دنیا"),
                outlet_type="global_network",
                country_code="SOL",
                city="Helios",
                region="Global",
                languages=["en", "fa"],
            ),
            MediaOutlet(
                outlet_id="OUT-REG-01",
                name=BilingualText("Continental Trade Network", "شبکه منطقه‌ای تجارت قاره‌ای"),
                outlet_type="regional_network",
                country_code="PRV",
                city="Tehran Nova",
                region="Eurasia",
                languages=["fa", "en"],
            ),
            MediaOutlet(
                outlet_id="OUT-LOC-01",
                name=BilingualText("Verdant Local Chronicle", "رسانه محلی وردانت"),
                outlet_type="local_media",
                country_code="VRD",
                city="Port Azure",
                region="Pacific",
                languages=["en", "fa"],
            ),
            MediaOutlet(
                outlet_id="OUT-NP-01",
                name=BilingualText("International Meridian Times", "روزنامه بین‌المللی مریدین"),
                outlet_type="international_newspaper",
                country_code="SOL",
                city="Helios",
                region="Global",
                languages=["en", "fa"],
            ),
            MediaOutlet(
                outlet_id="OUT-AG-01",
                name=BilingualText("Atlas Press Agency (Fictional)", "خبرگزاری تخیلی اطلس"),
                outlet_type="fictional_news_agency",
                country_code="PRV",
                city="Tehran Nova",
                region="Global",
                languages=["fa", "en"],
            ),
            MediaOutlet(
                outlet_id="OUT-RD-01",
                name=BilingualText("Horizon World Radio", "رادیو بین‌المللی افق"),
                outlet_type="foreign_radio",
                country_code="VRD",
                city="Port Azure",
                region="Global",
                languages=["en", "fa"],
                listenable=True,
                text_first=True,
            ),
        ]
        for outlet in defaults:
            self.register_outlet(outlet)

        default_programs = [
            MediaProgram("PRG-CULT-01", "OUT-GWN-01", BilingualText("World Cultures Hour", "ساعت فرهنگ‌های جهان"), "cultural", BilingualText("Cross-border arts and heritage", "هنر و میراث فرامرزی"), BilingualText("Daily 18:00 UTC", "روزانه ۱۸:۰۰ UTC")),
            MediaProgram("PRG-ECON-01", "OUT-NP-01", BilingualText("Global Markets Brief", "گزارش بازارهای جهانی"), "economic", BilingualText("FX, GDP, and inflation desk", "تحلیل ارز، تولید ناخالص داخلی و تورم"), BilingualText("Daily 09:00 UTC", "روزانه ۰۹:۰۰ UTC")),
            MediaProgram("PRG-TRD-01", "OUT-REG-01", BilingualText("Maritime & Customs Desk", "میز دریایی و گمرک"), "trade", BilingualText("Export corridors and tariffs", "کریدورهای صادراتی و تعرفه‌ها"), BilingualText("Mon/Wed/Fri 14:00 UTC", "دوشنبه/چهارشنبه/جمعه ۱۴:۰۰ UTC")),
            MediaProgram("PRG-TRSM-01", "OUT-RD-01", BilingualText("Passport & Horizons", "گذرنامه و افق‌ها"), "tourism", BilingualText("Accessible travel reports", "گزارش‌های گردشگری دسترس‌پذیر"), BilingualText("Weekends 12:00 UTC", "آخر هفته‌ها ۱۲:۰۰ UTC")),
            MediaProgram("PRG-SCI-01", "OUT-AG-01", BilingualText("Science Dispatch", "پیک علم"), "science", BilingualText("Global lab and expo breakthroughs", "دستاوردهای آزمایشگاهی و نمایشگاهی جهانی"), BilingualText("Tue/Thu 16:00 UTC", "سه‌شنبه/پنجشنبه ۱۶:۰۰ UTC")),
        ]
        for prog in default_programs:
            self.register_program(prog)

        self.publish_interview(
            FictionalInterview(
                interview_id="INT-001",
                outlet_id="OUT-GWN-01",
                interviewee_name="Dr. Mina Darvish",
                role=BilingualText("Director, Global Trade Desk", "مدیر میز تجارت جهانی"),
                topic=BilingualText("FX transparency in multi-country contracts", "شفافیت ارز در قراردادهای چندکشوری"),
                transcript=BilingualText(
                    "Accurate Decimal settlement keeps exporters and importers aligned across currencies.",
                    "تسویه دقیق با اعداد دهدهی (Decimal) صادرکنندگان و واردکنندگان را در ارزهای مختلف هماهنگ نگه می‌دارد.",
                ),
                country_code="PRV",
                published_at=utc_now_iso(),
            )
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "outlets": [o.to_dict() for o in self.outlets.values()],
            "programs": [p.to_dict() for p in self.programs.values()],
            "interviews": [i.to_dict() for i in self.interviews.values()],
            "archive": [a.to_dict() for a in self.archive],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "InternationalMediaNetwork":
        net = cls()
        for raw_o in data.get("outlets", []):
            net.register_outlet(MediaOutlet.from_dict(raw_o))
        for raw_p in data.get("programs", []):
            net.register_program(MediaProgram.from_dict(raw_p))
        for raw_i in data.get("interviews", []):
            net.publish_interview(FictionalInterview.from_dict(raw_i))
        for raw_a in data.get("archive", []):
            net.archive.append(NewsArticle.from_dict(raw_a))
        return net
